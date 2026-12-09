from copy import deepcopy
import unittest
from training_scenarios import fictional_state, summarize


class AthleteStateScenarioTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a = fictional_state("aerobic-ceiling")
        cls.b = fictional_state("higher-vlamax")
        cls.ra = summarize(cls.a)
        cls.rb = summarize(cls.b)

    def test_nested_model_checks_same_rows_and_format_can_reverse(self):
        for r, expected in ((self.ra,"Long efforts"),(self.rb,"30/15s")):
            self.assertTrue(r["passes"])
            self.assertLess(r["mae"][0],min(r["mae"][1:]))
            self.assertIsNone(r["probability"])
            rows=[v for v in r["scenarios"] if v["recovery"]=="Higher HRV · lower stress"]
            self.assertEqual({v["minutes"] for v in rows},{(490,50,60)})
            self.assertEqual(max(rows,key=lambda x:x["delta"])["plan"],expected)
            self.assertEqual({v["draws"] for v in rows},{384})

    def test_hrv_and_strain_are_separate_and_unfamiliar_state_withholds(self):
        f={x["recovery"]:x for x in self.ra["scenarios"] if x["plan"]=="Long efforts"}
        self.assertEqual(f["Higher HRV · lower stress"]["hrv_ratio"],
                         f["Higher HRV · higher stress"]["hrv_ratio"])
        self.assertEqual(f["Higher HRV · lower stress"]["strain_days"],
                         f["Lower HRV · lower stress"]["strain_days"])
        p=deepcopy(self.a)
        p["current_state"]["vo2_ml_kg_min"]=75
        self.assertTrue(all(x["draws"]==0 for x in summarize(p)["scenarios"]))

    def test_mixed_provenance_is_not_silently_promoted(self):
        p=deepcopy(self.a)
        p["history"][0]["state"]["vo2_evidence"]="protocol_estimate"
        r=summarize(p)
        self.assertEqual(r["eligible"], self.ra["eligible"]-1)
        self.assertIn("source type",r["history"][0]["flag"])

    def test_future_hrv_and_invalid_training_split(self):
        p=deepcopy(self.a)
        p["current_state"]["hrv_date"]=p["as_of"]
        with self.assertRaisesRegex(ValueError,"known before"):
            summarize(p)
        p=deepcopy(self.a)
        p["plans"][0]["intervals"]["micro_min"]=1
        with self.assertRaisesRegex(ValueError,"high-band"):
            summarize(p)
