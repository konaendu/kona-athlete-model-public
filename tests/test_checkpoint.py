from copy import deepcopy
from datetime import date
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from checkpoint import score_checkpoint

RAW = json.loads((Path(__file__).parents[1] / "examples/synthetic.json").read_text())
TARGET = date(2026, 2, 8)


class CheckpointTest(unittest.TestCase):
    def test_fixture_loses_to_last_benchmark(self):
        result = score_checkpoint(RAW, TARGET)
        self.assertEqual(result["status"], "fail")
        self.assertEqual(result["absolute_error_w"]["last_benchmark"], 4)
        self.assertEqual(result["prior_benchmarks"], 4)

    def test_prior_only(self):
        raw = deepcopy(RAW)
        raw["efforts"] += [
            dict(raw["efforts"][0], day="2026-02-07", available_on="2026-02-08",
                 value=900, source="late"),
            dict(raw["efforts"][0], day="2026-02-09", value=900, source="future"),
            dict(raw["efforts"][1], day="2026-02-08", value=900, source="same-day"),
        ]
        self.assertEqual(score_checkpoint(RAW, TARGET), score_checkpoint(raw, TARGET))
        # Changing the answer can change the score, but never the forecasts.
        raw["efforts"][7]["value"] = 800
        self.assertEqual(score_checkpoint(RAW, TARGET)["predicted_w"],
                         score_checkpoint(raw, TARGET)["predicted_w"])

    def test_no_target_or_too_few_anchors(self):
        for day in (date(2026, 1, 21), date(2026, 2, 3)):
            result = score_checkpoint(RAW, day)
            self.assertEqual(result["status"], "abstain")
            self.assertNotIn("actual_w", result)
            self.assertNotIn("predicted_w", result)

    def test_strict_tie_is_not_a_pass(self):
        raw = deepcopy(RAW)
        for row in raw["efforts"]:
            row["value"] = 250
        result = score_checkpoint(raw, TARGET)
        self.assertEqual(result["absolute_error_w"]["ordinary_aware"], 0)
        self.assertEqual(result["status"], "fail")

    def test_close_and_strict_win_is_a_pass(self):
        raw = deepcopy(RAW)
        forecast = score_checkpoint(raw, TARGET)["predicted_w"]["ordinary_aware"]
        raw["efforts"][7]["value"] = forecast
        self.assertEqual(score_checkpoint(raw, TARGET)["status"], "pass")

    def test_winning_far_outside_tolerance_is_not_a_pass(self):
        with patch("checkpoint.predict", return_value={
            "forecast": 267, "benchmark_only_forecast": 265,
            "last_benchmark": 263, "recent_average": 260, "benchmark_count": 4,
            "ordinary_days_used": 0,
        }):
            result = score_checkpoint(RAW, TARGET)
        self.assertEqual(result["absolute_error_w"]["ordinary_aware"], 8)
        self.assertEqual(result["status"], "fail")

    def test_reject_non_synthetic_and_wrong_duration(self):
        for raw in (dict(RAW, synthetic=False),
                    dict(RAW, protocol=dict(RAW["protocol"], duration_s=600))):
            with self.assertRaises(ValueError):
                score_checkpoint(raw, TARGET)
