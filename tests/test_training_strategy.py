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

    def test_excluded_plan_does_not_hide_changes_below_the_leader(self):
        p = training_strategy_demo()
        page = render_report(p)
        self.assertIn("4 of 5 fit the limits. 4 supported.", page)
        self.assertIn("order of the estimates changes", page)
        self.assertIn("Bike time exceeds budget", page)
        p["decision_constraints"].update(hard_days_per_week=1, weekly_cycling_hours=7)
        page = render_report(p)
        self.assertIn("Hard-day cap exceeded", page)
        self.assertIn("Fewer than two supported choices", page)
        self.assertNotIn("same order", page)

    def test_no_order_when_blocked_or_missing_evidence(self):
        p = training_strategy_demo()
        p["goal_metric"] = "fresh 5-minute test"
        p["decision_constraints"].update(weekly_cycling_hours=6.5, hard_days_per_week=0)
        page = render_report(p)
        self.assertIn("0 supported", page)
        self.assertIn("fresh 5-minute test", page)
        self.assertNotIn("late-effort", page)
        self.assertNotIn("stable ordering", page)
        self.assertNotIn("same order", page)
        p["decision_constraints"].update(weekly_cycling_hours=10, hard_days_per_week=2)
        page = render_report(p)
        self.assertIn("5 of 5 fit the limits. 4 supported.", page)
        self.assertIn("Evidence is missing", page)
        self.assertIsNone(summarize(p)["decision"]["candidate"])
        p["history"] = []
        page = render_report(p)
        self.assertIn("5 of 5 fit the limits. 0 supported.", page)
        self.assertNotIn("same order", page)

    def test_fictional_budget_restores_gate_and_never_ranks_missing_data(self):
        from budget_review import budget_case
        p = training_strategy_demo()
        outputs = []
        for hours in (8.5, 7, 8.5, 6.5):
            p["decision_constraints"]["weekly_cycling_hours"] = hours
            outputs.append(budget_case(summarize(p), "High strain", 8.5))
        self.assertEqual(outputs[0], outputs[2])
        self.assertIn("Compare 4 options", outputs[0])
        self.assertIn("Compare 3 options", outputs[1])
        self.assertIn("-3.2 W", outputs[1])
        self.assertIn("vs starting test", outputs[1])
        self.assertNotIn("still fits", outputs[3])
        self.assertIn("No comparison", outputs[3])
        self.assertNotIn("same order", outputs[3])
