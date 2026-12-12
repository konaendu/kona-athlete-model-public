import unittest
from training_scenarios import training_strategy_demo, summarize, fictional_state
from coach_dashboard import render_report


class StrategyTests(unittest.TestCase):
    def test_constraints_and_no_winner(self):
        r = summarize(training_strategy_demo())
        self.assertEqual((r["eligible"],r["checked"]),(48,36))
        self.assertTrue(r["passes"])
        self.assertIsNone(r["decision"]["candidate"])
        self.assertIsNone(r["probability"])
        self.assertTrue(all(s["draws"] == 0 and not s["feasible"]
                            for s in r["scenarios"] if s["plan"] == "Stretch the week"))
        self.assertEqual({c["comparison"] for c in r["decision"]["contrasts"]},
                         {"same cycling time","different cycling time"})

    def test_hard_day_cap_and_candidate(self):
        p = training_strategy_demo()
        p["decision_constraints"]["hard_days_per_week"] = 1
        p["worthwhile_w"] = 2
        r = summarize(p)
        self.assertEqual(r["decision"]["candidate"],"More easy volume")
        self.assertTrue(all(not s["feasible"] for s in r["scenarios"]
                            if s["plan"] in ("Polarized","More subthreshold")))
        p["decision_constraints"]["weekly_cycling_hours"] = 7
        r = summarize(p)
        self.assertIn("Fewer than two",r["decision"]["reason"])

    def test_missing_support_is_not_repaired_by_more_draws(self):
        p = training_strategy_demo()
        p["recovery_assumptions"]["Outside"] = 24
        r = summarize(p)
        self.assertIsNone(r["decision"]["candidate"])
        self.assertIn("unsupported",r["decision"]["reason"])
        self.assertTrue(all(s["delta"] is None for s in r["scenarios"] if s["recovery"] == "Outside"))

    def test_paired_changes_are_symmetric_and_descriptive(self):
        p = training_strategy_demo()
        r = summarize(p)
        c = {(x["plan"],x["versus"],x["recovery"]):x for x in r["decision"]["contrasts"]}
        for (a,b,k),v in c.items():
            w = c[b,a,k]
            self.assertAlmostEqual(v["central_w"],-w["central_w"])
            self.assertAlmostEqual(v["band_w"][0],-w["band_w"][1])
        self.assertTrue(all(x["blocks"] == 4 for x in r["decision"]["nearby_history"]
                            if x["plan"]=="Keep the current mix"))
        self.assertIn("No clear winner",render_report(p))
        self.assertIn("different cycling time",render_report(p))

    def test_physiology_path_uses_explicit_hrv_assumptions(self):
        p=fictional_state()
        p["decision_constraints"]=dict(weekly_cycling_hours=3,hard_days_per_week=2,reference_plan="Mixed format")
        for plan in p["plans"]:
            plan["hard_days_per_week"]=2
        r=summarize(p)
        self.assertEqual({s["hrv_ratio"] for s in r["scenarios"]},{.85,1.1})
        self.assertTrue(all(s["feasible"] for s in r["scenarios"]))
        self.assertIsNone(r["decision"]["probability"])

    def test_invalid_reference_and_fractional_hard_days(self):
        p=training_strategy_demo()
        p["decision_constraints"]["reference_plan"]="Unknown"
        with self.assertRaises(ValueError):
            summarize(p)
        p["decision_constraints"]["reference_plan"]="Keep the current mix"
        p["plans"][0]["hard_days_per_week"]=1.5
        with self.assertRaises(ValueError):
            summarize(p)
