from copy import deepcopy
import json
from pathlib import Path
import unittest

from cycling_decision import build_report, coach_summary, design_revision, test_profile


EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "cycling-blocks-fictional.json"


LONGER = EXAMPLE.with_name("cycling-longer-fictional.json")


class CyclingDecisionTests(unittest.TestCase):
    def setUp(self):
        self.case = json.loads(EXAMPLE.read_text())
        self.revision = design_revision(self.case["design"])

    def report(self):
        return build_report(self.case, expected_design_revision=self.revision)["block_review"]

    def test_ramp_only_stays_observed_with_no_limiter_or_curve_claim(self):
        result = test_profile(self.case["test"])
        self.assertEqual(result["ramp"]["attempted_w"], 375)
        self.assertEqual(result["ramp"]["last_completed_w"], 350)
        self.assertEqual(result["ramp_evidence"], "reported")
        self.assertEqual(result["short_curve"]["status"], "withheld")
        self.assertEqual(result["vo2max"], "not_estimated_here")

    def test_analyzer_v2_demo_matches_two_point_math_but_not_provenance(self):
        source = dict(kind="kona_studio_session", schema=2, demo=True,
                      fields={"mass": "75", "ramp": "400", "seconds": "20",
                              "p3": "360", "p6": "315", "date": "2026-11-11", "ftp": ""},
                      report={"profile": {"cp_w": 9999}})
        result = test_profile(source)
        self.assertEqual(result["source"], "analyzer_demo")
        self.assertEqual(result["short_curve"], {
            "status": "illustrative_unverified_pair", "cp_w": 270, "w_prime_j": 16200})
        self.assertIsNone(result["efforts"]["p3"]["date"])
        self.assertNotIn("last_completed_w", result["ramp"])
        self.assertIsNone(result["ftp_reference_w"])

    def test_stage_review_distinguishes_trace_labels_reports_and_attempts(self):
        test = {"kind": "kona_cycling_test_v1", "ramp": {
            "date": "2025-01-01", "protocol_id": "fictional-ramp", "start_w": 100,
            "step_w": 25, "step_seconds": 30, "last_completed_w": 350,
            "attempted_w": 375, "attempted_seconds": 10, "evidence": "trace_verified"}}
        profile = test_profile(test)
        self.assertEqual(profile["ramp_stage_review"], {
            "status": "consistent_trace_labeled", "missing": [], "issues": []})
        self.assertEqual(profile["vo2max"], "not_estimated_here")
        test["ramp"]["evidence"] = "reported"
        self.assertEqual(test_profile(test)["ramp_stage_review"]["status"], "consistent_unverified")
        test["ramp"].update(last_completed_w=375, attempted_seconds=30)
        self.assertEqual(test_profile(test)["ramp_stage_review"]["status"], "consistent_unverified")

    def test_stage_review_preserves_incomplete_analyzer_input(self):
        profile = test_profile({"kind": "kona_studio_session", "schema": 2, "demo": False,
                                "fields": {"ramp": "375", "seconds": "12", "date": "2025-01-01"}})
        self.assertEqual(profile["ramp_stage_review"]["status"], "incomplete")
        self.assertIn("last_completed_w", profile["ramp_stage_review"]["missing"])
        self.assertIn("start_w", profile["ramp_stage_review"]["missing"])
        self.assertNotIn("last_completed_w", profile["ramp"])
        self.assertEqual(profile["ramp_evidence"], "entered_unverified")

    def test_stage_review_flags_inconsistent_fixed_step_records(self):
        base = {"date": "2025-01-01", "protocol_id": "fictional-ramp", "start_w": 100,
                "step_w": 25, "step_seconds": 30, "last_completed_w": 350,
                "attempted_w": 375, "attempted_seconds": 15}
        for delta, flag in (
            ({"attempted_w": 377}, "attempted_not_on_declared_stage_grid"),
            ({"last_completed_w": 99}, "last_completed_not_on_declared_stage_grid"),
            ({"attempted_w": 400}, "attempt_is_not_next_stage"),
            ({"attempted_w": 350}, "partial_stage_marked_completed"),
            ({"attempted_seconds": 30}, "full_attempt_not_marked_completed"),
        ):
            with self.subTest(delta=delta):
                r = build_report({"test": {"kind": "kona_cycling_test_v1", "ramp": {**base, **delta}}})
                review = r["cycling_test"]["ramp_stage_review"]
                self.assertEqual(review["status"], "inconsistent")
                self.assertIn(flag, review["issues"])
                self.assertIn("Ramp stage record: inconsistent.", coach_summary(r))
        r = test_profile({"kind": "kona_cycling_test_v1",
                          "ramp": {k: v for k, v in base.items() if k != "attempted_seconds"}})
        self.assertEqual(r["ramp_stage_review"]["missing"], ["attempted_seconds"])

    def test_short_efforts_cannot_hide_incompatible_or_ordinary_evidence(self):
        test = self.case["test"]
        test["efforts"] = {
            "p3": dict(mean_w=380, date="2025-01-05", evidence="trace_verified_max", context_id="same"),
            "p6": dict(mean_w=320, date="2025-01-07", evidence="trace_verified_max", context_id="same"),
        }
        self.assertEqual(test_profile(test)["short_curve"]["status"], "provisional_matched_pair")
        test["efforts"]["p6"]["context_id"] = "different"
        self.assertEqual(test_profile(test)["short_curve"]["reason"], "known_effort_context_mismatch")
        test["efforts"]["p6"]["evidence"] = "ordinary"
        self.assertEqual(test_profile(test)["short_curve"]["reason"], "ordinary_effort_is_not_a_maximal_anchor")

    def test_strong_direction_is_descriptive_only(self):
        r = self.report()
        self.assertEqual(r["status"], "directional_observation")
        self.assertEqual(r["direction"], "more_subthreshold")
        self.assertEqual(r["contrast_w"], 8.5)
        self.assertFalse(r["causal_effect_established"])

    def test_no_direction_without_separately_frozen_revision(self):
        result = build_report(self.case)["block_review"]
        self.assertEqual(result["status"], "inconclusive")
        self.assertIsNone(result["direction"])
        self.case["design"]["worthwhile_delta_w"] += 1
        with self.assertRaisesRegex(ValueError, "frozen revision"):
            self.report()

    def test_overlap_confounds_and_short_data_do_not_produce_a_preference(self):
        for change in ("short", "fuel", "preload", "different_meter", "wrong_block_protocol", "prior_period"):
            with self.subTest(change=change):
                original = deepcopy(self.case)
                if change == "short":
                    self.case["blocks"].pop()
                elif change == "fuel":
                    self.case["blocks"][1]["fueling_comparable"] = False
                elif change == "preload":
                    self.case["blocks"][2]["after"]["preload_kj"] = 760
                elif change == "different_meter":
                    self.case["blocks"][3]["after"]["meter"] = "other-meter"
                elif change == "wrong_block_protocol":
                    self.case["blocks"][1]["block_protocol_id"] = "other-training-setup"
                else:
                    self.case["blocks"][1]["before"]["date"] = self.case["blocks"][0]["after"]["date"]
                self.assertEqual(self.report()["status"], "insufficient")
                self.assertIsNone(self.report()["direction"])
                self.case = original

    def test_conflicting_results_or_nonisolated_doses(self):
        first = self.case["blocks"][0]
        first["after"]["mean_w"] = 253
        self.assertEqual(self.report()["status"], "inconclusive")
        # The high-subthreshold arms also had more non-easy/non-subthreshold work.
        self.case["blocks"][1]["easy_min"] -= 60
        self.case["blocks"][2]["easy_min"] -= 60
        self.assertEqual(self.report()["reason"], "completed_blocks_did_not_isolate_the_swap")

    def test_duplicate_benchmark_is_not_replication(self):
        self.case["blocks"][1]["before"]["activity_id"] = self.case["blocks"][0]["after"]["activity_id"]
        with self.assertRaisesRegex(ValueError, "Reused benchmark"):
            self.report()

    def test_independent_longer_effort_compares_without_refit(self):
        case = json.loads(LONGER.read_text())
        profile = build_report(case)["cycling_test"]
        self.assertEqual(profile["longer_effort_check"], {
            "status": "single_longer_effort_checked", "duration_seconds": 900,
            "predicted_w": 288.0, "observed_w": 279,
            "observed_minus_predicted_w": -9.0, "validated": False})
        del case["test"]["longer_effort"]
        original = build_report(case)["cycling_test"]
        self.assertEqual(profile["short_curve"], original["short_curve"])
        self.assertEqual(original["longer_effort_check"]["status"], "not_supplied")
        self.assertEqual(profile["short_curve"]["cp_w"], 270)

    def test_longer_effort_guardrails(self):
        for mutation, reason in (
            ({"evidence": "ordinary"}, "longer_effort_not_verified_maximal"),
            ({"activity_id": "fictional-6"}, "need_three_distinct_activity_ids"),
            ({"date": "2025-01-07"}, "longer_effort_not_later_and_context_matched"),
            ({"context_id": "different"}, "longer_effort_not_later_and_context_matched"),
        ):
            with self.subTest(mutation=mutation):
                test = json.loads(LONGER.read_text())["test"]
                test["longer_effort"].update(mutation)
                self.assertEqual(test_profile(test)["longer_effort_check"],
                                 {"status": "withheld", "reason": reason})
        test = json.loads(LONGER.read_text())["test"]
        del test["efforts"]["p3"]["activity_id"]
        self.assertEqual(test_profile(test)["longer_effort_check"]["reason"],
                         "need_three_distinct_activity_ids")
        test["efforts"]["p3"]["evidence"] = "reported"
        self.assertEqual(test_profile(test)["longer_effort_check"]["reason"],
                         "need_a_matched_verified_short_pair")

    def test_invalid_longer_effort_units_and_placement(self):
        case = json.loads(LONGER.read_text())
        case["test"]["longer_effort"]["duration_seconds"] = 15
        with self.assertRaisesRegex(ValueError, "duration"):
            build_report(case)
        case["longer_effort"] = case["test"].pop("longer_effort")
        with self.assertRaisesRegex(ValueError, "inside the manual"):
            build_report(case)
