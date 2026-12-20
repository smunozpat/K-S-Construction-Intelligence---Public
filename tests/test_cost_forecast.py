import unittest
import pandas as pd
from cost_forecast import demo_history, train_and_evaluate, forecast, FEATURES

class ForecastTests(unittest.TestCase):
    def test_holdout_and_prediction(self):
        history = demo_history()
        model, metrics, held = train_and_evaluate(history)
        self.assertEqual(metrics["training_jobs"] + metrics["holdout_jobs"] + metrics["excluded_unfinished_jobs"], len(history))
        self.assertEqual(len(held), metrics["holdout_jobs"])
        self.assertGreaterEqual(metrics["model_mae"], 0)
        new = history.loc[[0], FEATURES]
        result = forecast(model, new)
        self.assertGreater(result.predicted_direct_cost.iloc[0], 0)

    def test_duplicate_jobs_rejected(self):
        history = demo_history()
        history.loc[1, "job_id"] = history.loc[0, "job_id"]
        with self.assertRaises(ValueError):
            train_and_evaluate(history)

    def test_unfinished_jobs_excluded(self):
        history = demo_history()
        _, metrics, _ = train_and_evaluate(history)
        self.assertGreater(metrics["excluded_unfinished_jobs"], 0)

    def test_invalid_feature_rejected(self):
        history = demo_history()
        model, _, _ = train_and_evaluate(history)
        new = history.loc[[0], FEATURES].copy()
        new.loc[0, "labor_rate"] = -1
        with self.assertRaises(ValueError):
            forecast(model, new)

    def test_outcomes_not_used_for_prediction(self):
        history = demo_history()
        model, _, _ = train_and_evaluate(history)
        new = history.iloc[[0]].copy()
        original = forecast(model, new)
        new["actual_direct_cost"] = 999999
        pd.testing.assert_frame_equal(original, forecast(model, new))

if __name__ == "__main__":
    unittest.main()
