"""Release regressions. All results are fictional."""
from copy import deepcopy
import unittest

from race_evidence import CUTOFF, EVENT, RESULT, SPLITS, WEEKS, describe_goal, evidence, examples


class RaceEvidenceTests(unittest.TestCase):
    def check_withheld(self, report):
        self.assertIsNone(report["current_capability"])
        self.assertTrue(report["next_step"])
        self.assertEqual(len(report["scenarios"]), 3)
        for case in report["scenarios"]:
            self.assertTrue(case["provenance"])
            self.assertEqual(case["splits"], {k:None for k in SPLITS})
            for field in ("finish", "lower", "upper"):
                self.assertIsNone(case[field])
            for field in ("odds", "probability", "gain_cap"):
                self.assertNotIn(field, case)

    def test_nine_hour_goal_cannot_create_a_forecast_from_a_fourteen_hour_result(self):
        result = evidence(EVENT, CUTOFF, [RESULT], WEEKS)
        self.assertEqual(result["last_comparable"]["finish"], 14*60)
        answer = describe_goal(result, 9*60)
        self.assertEqual(answer["statement"],
            "9:00 is a goal; current evidence does not support it for this race date.")
        self.assertIn("5:00 faster", answer["difference"])
        self.check_withheld(result)

    def test_requested_goals_cannot_affect_any_forecast_bound_or_historical_value(self):
        for case in examples():
            report = case["review"]
            frozen = deepcopy(report)
            for goal in (480, 540, 660, 780, 840, 960):
                self.assertEqual(set(describe_goal(report,goal)), {"statement", "difference"})
                self.assertEqual(report, frozen)
            self.check_withheld(report)
        # Exercise nonempty fields with sentinel inputs confined to this test.
        populated = deepcopy(examples()[0]["review"])
        populated["scenarios"][0].update(finish=2, lower=1, upper=3)
        frozen = deepcopy(populated)
        self.assertNotEqual(describe_goal(populated,540), describe_goal(populated,660))
        self.assertEqual(populated,frozen)

    def test_no_evidence_no_anchor_no_imputed_load(self):
        empty = evidence(EVENT,CUTOFF,[],[])
        self.assertIsNone(empty["last_comparable"])
        self.assertEqual(empty["weeks"],[])
        self.assertIsNone(empty["achievable_time"])
        self.assertIsNone(empty["completion_estimate"])
        self.assertIn("No comparable",describe_goal(empty,540)["difference"])
        self.check_withheld(empty)

    def test_exclude_noncomparable_or_out_of_distribution_history(self):
        for field,reason in [
                (dict(mechanical=True),"mechanical"),(dict(course="Hill"),"course differs"),
                (dict(conditions="gale"),"Conditions"),(dict(race_class="70.3"),"Outside"),
                (dict(source=""),"Incomplete"),(dict(splits={}),"Incomplete"),
                (dict(finish=839),"Incomplete"),(dict(pacing=None),"Incomplete"),
                (dict(stops="Road closure"),"stops"),(dict(fueling=None),"Incomplete")]:
            with self.subTest(field=field):
                result = evidence(EVENT,CUTOFF,[dict(RESULT,**field)],WEEKS)
                self.assertIsNone(result["last_comparable"])
                self.assertIn(reason,result["exclusions"][0])
                self.check_withheld(result)

    def test_known_at_cutoff_and_within_athlete_only(self):
        rows = [dict(RESULT,known="2026-12-13"),dict(RESULT,owner="different"),
                dict(RESULT,date="2026-12-14",known="2026-12-14")]
        weeks = WEEKS + [dict(WEEKS[0],owner="other"),dict(WEEKS[0],known="2026-12-14"),
                         dict(WEEKS[0],schedule="travel")]
        report = evidence(EVENT,CUTOFF,rows,weeks)
        self.assertIsNone(report["last_comparable"])
        self.assertEqual(report["weeks"],WEEKS)
        self.assertIsNone(report["weeks"][1]["completed"])
        self.assertIsNone(report["achievable_time"])
        self.check_withheld(report)

    def test_use_most_recent_qualified_result_without_promoting_it_to_current_fitness(self):
        older = dict(RESULT,date="2025-11-01",known="2025-11-03")
        broken = dict(RESULT,date="2026-12-08",known="2026-12-09",mechanical=True)
        result = evidence(EVENT,CUTOFF,[older,broken,RESULT],[])
        self.assertEqual(result["last_comparable"]["date"],RESULT["date"])
        self.assertIn("mechanical",result["exclusions"][0])
        self.check_withheld(result)
