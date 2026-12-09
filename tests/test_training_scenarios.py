import unittest
from copy import deepcopy
from datetime import date, timedelta
from coach_dashboard import dashboard_page, render_report
from training_scenarios import fictional, summarize


class ScenarioTests(unittest.TestCase):
    def setUp(self):
        self.p = fictional()

    def test_reproducible_plan_and_strain_comparison(self):
        out = summarize(self.p)
        self.assertEqual(out, summarize(self.p))
        self.assertEqual(out["checked"], 27)
        self.assertLess(out["mae"][0], min(out["mae"][1:]))
        self.assertIsNone(out["probability"])
        self.assertEqual({x["draws"] for x in out["scenarios"]}, {384})
        better, _, high = out["scenarios"][:3]
        self.assertGreater(better["delta"], high["delta"])

    def test_future_delivery_does_not_leak_power(self):
        p = self.p
        p["history"][0]["known_on"] = p["as_of"]
        a = summarize(p)
        p["history"][0]["after_w"] = 999
        self.assertEqual(a, summarize(p))
        self.assertEqual(a["eligible"], 35)
        self.assertIsNone(a["history"][0]["change"])

    def test_thin_history_and_unsupported_assumption(self):
        p = self.p
        p["recovery_assumptions"]["Unsupported extreme"] = 27
        r = summarize(p)
        self.assertEqual([x["draws"] for x in r["scenarios"]
                          if x["recovery"] == "Unsupported extreme"], [0]*3)
        p["history"] = p["history"][:4]
        r = summarize(p)
        self.assertFalse(r["passes"])
        self.assertEqual(r["model_draws"], 0)

    def test_total_time_and_duplicate_identity(self):
        p = self.p
        unequal = deepcopy(p)
        unequal["plans"][0]["threshold_min"] += 2
        with self.assertRaisesRegex(ValueError,"identical"):
            summarize(unequal)
        p["history"][1]["before_id"] = p["history"][0]["after_id"]
        with self.assertRaisesRegex(ValueError,"Reused"):
            summarize(p)

    def test_stale_current_benchmark_withholds(self):
        p = self.p
        p["as_of"] = (date.fromisoformat(p["as_of"])+timedelta(days=30)).isoformat()
        r = summarize(p)
        self.assertTrue(r["passes"])
        self.assertTrue(all(x["reason"] == "Current benchmark is stale." for x in r["scenarios"]))

    def test_ui_escapes_imported_labels_and_retains_prior_views(self):
        self.p["goal_metric"] = "<script>HIDDEN</script>"
        page = render_report(self.p)
        self.assertNotIn("<script>HIDDEN", page)
        self.assertIn("&lt;script&gt;HIDDEN", page)
        self.assertIn('data-recovery-case="2"', page)
        demo = dashboard_page(offline=True)
        self.assertIn('data-demo="scenarios"', demo)
        self.assertIn('data-demo="thin"', demo)
