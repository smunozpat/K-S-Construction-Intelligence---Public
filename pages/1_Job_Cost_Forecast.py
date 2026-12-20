import pandas as pd
import streamlit as st
from cost_forecast import (
    SCOPES, COMPLEXITIES, demo_history, train_and_evaluate, forecast,
)

st.set_page_config(page_title="Job Cost Forecast | K&S", layout="wide")
st.title("Job Cost Forecast")
st.caption("Estimate potential direct-cost variance before submitting a construction bid.")
source = st.file_uploader("Completed-job history CSV (optional)", type="csv")
history = pd.read_csv(source) if source else demo_history()
if source is None:
    st.info("Simulation only — sample data and predictions are not actual K&S results.")
else:
    st.warning("Use authorized, de-identified job records. The forecast is an internal estimate, not an approved bid.")
st.download_button("Download sample history CSV", demo_history().to_csv(index=False), "synthetic_job_history.csv", "text/csv")
try:
    model, metrics, holdout = train_and_evaluate(history)
except (ValueError, TypeError) as exc:
    st.error(str(exc))
    st.stop()

st.subheader("Out-of-sample evaluation")
a, b, c = st.columns(3)
a.metric("Manual estimate MAE", f"${metrics['baseline_mae']:,.2f}")
b.metric("Model MAE", f"${metrics['model_mae']:,.2f}")
c.metric("Held-out jobs", metrics["holdout_jobs"])
st.caption(f"Trained on {metrics['training_jobs']} completed earlier jobs; tested on bids from {metrics['holdout_start']}. Jobs unfinished at the cutoff are excluded from training. Lower mean absolute error is better.")
if metrics["model_mae"] >= metrics["baseline_mae"]:
    st.warning("Model did not beat the manual estimate on the holdout. Do not rely on it for bidding.")
st.line_chart(holdout.set_index("job_id")[["actual_cost", "baseline_cost", "predicted_cost"]])
st.download_button("Download holdout predictions", holdout.to_csv(index=False), "forecast_holdout.csv", "text/csv")

st.subheader("New construction estimate")
a, b = st.columns(2)
scope = a.selectbox("Scope", SCOPES)
complexity = b.selectbox("Complexity", COMPLEXITIES)
a, b, c = st.columns(3)
material = a.number_input("Estimated materials ($)", min_value=0.0, value=3132.15, step=100.0)
hours = b.number_input("Estimated labor hours", min_value=0.0, value=75.73, step=1.0)
rate = c.number_input("Direct labor cost per hour ($)", min_value=0.0, value=35.0, step=1.0)
job = pd.DataFrame([dict(scope=scope, complexity=complexity,
    estimated_material_cost=material, estimated_labor_hours=hours, labor_rate=rate)])
try:
    result = forecast(model, job).iloc[0]
except ValueError as exc:
    st.error(str(exc))
    st.stop()
a, b, c = st.columns(3)
a.metric("Manual direct cost", f"${result.estimated_direct_cost:,.2f}")
b.metric("Forecast direct cost", f"${result.predicted_direct_cost:,.2f}")
c.metric("Forecast variance", f"${result.predicted_variance:,.2f}")
st.caption("Direct cost only; excludes overhead, taxes, profit and any unmodeled subcontractor or equipment costs. No uncertainty interval or production validation.")
