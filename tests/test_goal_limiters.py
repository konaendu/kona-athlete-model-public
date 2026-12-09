from datetime import date,timedelta
import unittest
from coach_dashboard import render_report, render_scenarios
from goal_limiters import LIMITERS, assess, demo_goal
from training_scenarios import fictional, summarize

class GoalLimiterTests(unittest.TestCase):
    def test_three_life_gates_preserve_reasons_and_never_diagnose(self):
        g=assess(demo_goal())
        self.assertEqual(g["routes"][0]["reasons"],["weekly_minutes","longest_session_minutes"])
        self.assertEqual(g["routes"][2]["reasons"],["hard_sessions_per_week"])
        self.assertFalse(g["routes"][1]["reasons"])
        self.assertEqual(len(LIMITERS),15)
        page=render_report(dict(kind="kona_goal_review_v1",**demo_goal()))
        for string in ("Not confirmed","Doesn’t fit","Not actionable under these limits",
                       "Not scored by the current model","Ventilation and gas exchange"):
            self.assertIn(string,page)
    def test_invalid_goal_and_label_escaping(self):
        g=demo_goal()
        g["event"]="<script>private()</script>"
        self.assertNotIn("<script>",render_report(dict(kind="kona_goal_review_v1",**g)))
        g["routes"][0]["weekly_peak"]["longest_session_minutes"]=240
        with self.assertRaisesRegex(ValueError,"busiest"):
            assess(g)
    def test_negative_power_is_not_persistent_fitness_loss(self):
        page=render_scenarios(fictional())
        self.assertIn("Readiness warning",page)
        self.assertIn("not an FTP estimate",page)
        self.assertIn("temporary fatigue",page)
    def test_comparable_repeats_report_mean_and_sample_spread(self):
        p=fictional()
        b=p["current_benchmark"]
        b["activity_id"]="fictional-current"
        prior=date.fromisoformat(b["date"])-timedelta(days=5)
        b["repeats"]=[dict(b,activity_id="fictional-repeat",date=str(prior),known_on=str(prior),
                           watts=b["watts"]+4)]
        r=summarize(p)
        self.assertEqual(r["anchor_w"],b["watts"]+2)
        self.assertEqual(r["anchor_count"],2)
        self.assertAlmostEqual(r["anchor_sd"],2.8284271)
        self.assertIn("average across 2 comparable tests",render_scenarios(p))
        b["repeats"].append(dict(b["repeats"][0],activity_id="same-day-other-test"))
        with self.assertRaisesRegex(ValueError,"distinct"):
            summarize(p)
