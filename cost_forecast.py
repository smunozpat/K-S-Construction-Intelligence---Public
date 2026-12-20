"""Estimate actual direct job cost using only information available at bid time."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import Ridge
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

NUMERIC = ["estimated_material_cost", "estimated_labor_hours", "labor_rate"]
CATEGORICAL = ["scope", "complexity"]
FEATURES = NUMERIC + CATEGORICAL
TARGET = "actual_direct_cost"
SCOPES = ["basement_finish", "flooring", "drywall", "painting", "deck"]
COMPLEXITIES = ["standard", "complex"]
MIN_JOBS = 40


def validate_features(rows: pd.DataFrame) -> pd.DataFrame:
    missing = sorted(set(FEATURES) - set(rows.columns))
    if missing:
        raise ValueError(f"Missing columns: {missing}")
    if rows.empty:
        raise ValueError("At least one job is required.")
    data = rows[FEATURES].copy()
    for col in NUMERIC:
        data[col] = pd.to_numeric(data[col], errors="coerce")
        if not np.isfinite(data[col]).all() or (data[col] < 0).any():
            raise ValueError(f"{col} must contain finite, nonnegative numbers.")
    for col, allowed in zip(CATEGORICAL, [SCOPES, COMPLEXITIES]):
        if not data[col].isin(allowed).all():
            raise ValueError(f"{col} must be one of {allowed}.")
    if (direct_cost(data) <= 0).any():
        raise ValueError("Every job must have a positive direct-cost estimate.")
    return data


def direct_cost(rows: pd.DataFrame) -> pd.Series:
    return rows["estimated_material_cost"] + rows["estimated_labor_hours"] * rows["labor_rate"]


def demo_history(n: int = 180, seed: int = 42) -> pd.DataFrame:
    """Generate simulated completed jobs; no real K&S data or claimed performance."""
    rng = np.random.default_rng(seed)
    scope = rng.choice(SCOPES, n)
    complexity = rng.choice(COMPLEXITIES, n, p=[0.65, 0.35])
    material = rng.uniform(400, 8000, n).round(2)
    hours = rng.uniform(12, 180, n).round(2)
    rate = rng.choice([30, 35, 40, 45, 50], n)
    base = material + hours * rate
    scope_effect = pd.Series(scope).map(dict(zip(SCOPES, [.08, .02, .11, -.02, .06]))).to_numpy()
    factor = 1 + scope_effect + np.where(complexity == "complex", .16, .02) + rng.normal(0, .045, n)
    dates = pd.date_range("2024-01-01", periods=n, freq="3D")
    completed = dates + pd.to_timedelta(rng.integers(7, 31, n), unit="D")
    return pd.DataFrame({
        "job_id": [f"SIM-{i+1:03}" for i in range(n)],
        "bid_date": dates.date.astype(str),
        "completed_date": completed.date.astype(str),
        "scope": scope, "complexity": complexity,
        "estimated_material_cost": material, "estimated_labor_hours": hours,
        "labor_rate": rate, TARGET: (base * factor).round(2),
    })


def train_and_evaluate(history: pd.DataFrame):
    required = {"job_id", "bid_date", "completed_date", TARGET} | set(FEATURES)
    missing = sorted(required - set(history.columns))
    if missing:
        raise ValueError(f"Missing history columns: {missing}")
    if len(history) < MIN_JOBS:
        raise ValueError(f"Need at least {MIN_JOBS} completed jobs for this demonstration.")
    if history["job_id"].isna().any() or history["job_id"].duplicated().any():
        raise ValueError("Each completed job must have a unique job_id.")
    data = history.copy()
    data["bid_date"] = pd.to_datetime(data["bid_date"], errors="coerce")
    data["completed_date"] = pd.to_datetime(data["completed_date"], errors="coerce")
    if data["completed_date"].isna().any() or (data["completed_date"] < data["bid_date"]).any():
        raise ValueError("Completed dates must be valid and on or after the bid date.")
    data[TARGET] = pd.to_numeric(data[TARGET], errors="coerce")
    if data["bid_date"].isna().any() or not np.isfinite(data[TARGET]).all() or (data[TARGET] <= 0).any():
        raise ValueError("History requires valid bid dates and positive actual direct costs.")
    data = data.sort_values("bid_date", kind="stable").reset_index(drop=True)
    x = validate_features(data)
    actual = data[TARGET]
    base = direct_cost(x)
    # Learn the historical cost multiplier, not revenue or profit.
    ratio = actual / base
    cutoff = data["bid_date"].iloc[int(len(data) * .8)]
    # Do not learn from jobs whose actual costs were not yet known at the cutoff.
    train = (data["bid_date"] < cutoff) & (data["completed_date"] < cutoff)
    test = data["bid_date"] >= cutoff
    if train.sum() < 20 or test.sum() < 8:
        raise ValueError("Need sufficient distinct bid dates for a chronological holdout.")
    preprocess = ColumnTransformer([
        ("numeric", StandardScaler(), NUMERIC),
        ("category", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CATEGORICAL),
    ])
    model = Pipeline([("preprocess", preprocess), ("regression", Ridge(alpha=2.0))])
    model.fit(x.loc[train], ratio.loc[train])
    predicted = base.loc[test] * np.maximum(model.predict(x.loc[test]), 0)
    results = pd.DataFrame({
        "job_id": data.loc[test, "job_id"], "bid_date": data.loc[test, "bid_date"],
        "actual_cost": actual.loc[test], "baseline_cost": base.loc[test],
        "predicted_cost": predicted,
    }).reset_index(drop=True)
    baseline_mae = float((results.actual_cost - results.baseline_cost).abs().mean())
    model_mae = float((results.actual_cost - results.predicted_cost).abs().mean())
    metrics = {"training_jobs": int(train.sum()), "holdout_jobs": int(test.sum()),
               "excluded_unfinished_jobs": int((~train & ~test).sum()),
               "holdout_start": str(cutoff.date()), "baseline_mae": round(baseline_mae, 2),
               "model_mae": round(model_mae, 2)}
    # Keep the evaluated model fixed; no fitting on the holdout.
    return model, metrics, results


def forecast(model, rows: pd.DataFrame) -> pd.DataFrame:
    data = validate_features(rows)
    baseline = direct_cost(data)
    predicted = baseline * np.maximum(model.predict(data), 0)
    return pd.DataFrame({"estimated_direct_cost": baseline.round(2),
                         "predicted_direct_cost": predicted.round(2),
                         "predicted_variance": (predicted - baseline).round(2)}, index=data.index)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--history", help="Completed job CSV; omit for synthetic demo")
    parser.add_argument("--job", help="New bid features CSV; omit for sample basement")
    parser.add_argument("--output", default="forecast_holdout.csv")
    args = parser.parse_args()
    history = pd.read_csv(args.history) if args.history else demo_history()
    model, metrics, results = train_and_evaluate(history)
    results.to_csv(args.output, index=False)
    job = pd.read_csv(args.job) if args.job else pd.DataFrame([{
        "scope": "basement_finish", "complexity": "complex",
        "estimated_material_cost": 3132.15, "estimated_labor_hours": 75.73, "labor_rate": 35,
    }])
    print(json.dumps({"data_source": "user_supplied" if args.history else "synthetic",
                      **metrics, "forecast": forecast(model, job).to_dict("records")}, indent=2))


if __name__ == "__main__":
    main()
