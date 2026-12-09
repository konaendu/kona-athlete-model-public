import unittest
from copy import deepcopy

from power_evidence import evaluate_power, fictional_power


class PowerEvidenceTests(unittest.TestCase):
    def test_five_fictional_profiles(self):
        self.assertEqual(
            [evaluate_power(fictional_power(i))["status"] for i in range(5)],
            ["insufficient", "fresh_power_candidate", "durability_candidate",
             "execution_retest", "execution_first"],
        )

    def test_raw_delta_only_for_comparable_pairs(self):
        rows = evaluate_power(fictional_power(2))["rows"]
        self.assertFalse(rows[0]["comparable"])
        self.assertIsNone(rows[0]["delta_w"])
        self.assertIn("cooling", rows[0]["reason"])
        self.assertEqual([r["delta_w"] for r in rows[1:]], [-25, -27])

    def test_no_duplicate_efforts_as_repeats(self):
        raw = fictional_power(1)
        raw["pairs"][1] = deepcopy(raw["pairs"][0])
        self.assertEqual(evaluate_power(raw)["status"], "insufficient")

    def test_no_cooling_change_accidentally_accepted(self):
        raw = fictional_power(4)
        raw["pairs"][1]["after"]["cooling"] = "other"
        self.assertEqual(evaluate_power(raw)["status"], "execution_retest")

    def test_no_different_duration_or_missing_preload_as_repeat(self):
        raw = fictional_power(2)
        raw["pairs"][1]["after"]["seconds"] = 600
        del raw["pairs"][2]["late_preload_id"]
        self.assertTrue(all(not r["comparable"] for r in evaluate_power(raw)["rows"]))

    def test_no_scoring_without_predeclared_error_margin(self):
        raw = fictional_power(1)
        del raw["worthwhile_w"]
        self.assertEqual(evaluate_power(raw)["status"], "insufficient")

    def test_contradictory_repeat_not_cherry_picked(self):
        raw = fictional_power(1)
        extra = deepcopy(raw["pairs"][0])
        extra["before"]["id"], extra["after"]["id"] = "dis-1", "dis-2"
        extra["after"]["w"] = 251
        raw["pairs"].append(extra)
        self.assertEqual(evaluate_power(raw)["status"], "no_clear_gap")

    def test_different_execution_interventions_are_not_repeats(self):
        raw = fictional_power(4)
        raw["pairs"][1]["after"]["fueling"] = "different plan C"
        self.assertEqual(evaluate_power(raw)["status"], "insufficient")
