import unittest
from athlete_lab import bike_speed, make_fictional, prepare, race_splits, render_unified
from coach_dashboard import render_report

class AthleteLabTests(unittest.TestCase):
    def setUp(self):
        self.p=make_fictional()

    def test_five_profiles_and_three_scenarios(self):
        result=prepare(self.p)
        self.assertEqual(len(result),5)
        self.assertTrue(all(len(a["plans"])==3 for a in result))
        self.assertEqual(result[2]["plans"][2]["seasons"][1]["limit"],9.5)
        self.assertIsNone(result[0]["start"]["vlamax"])
        self.assertIsNone(result[3]["plans"][2]["seasons"][0]["splits"])
        page=render_report(self.p)
        self.assertIn("data-lab-profile=",page)
        self.assertIn("Not supplied. No values inferred.",page)

    def test_bike_power_resistance_and_wind_directions(self):
        speed=bike_speed(220,80,.30,.005,0,0)
        self.assertGreater(bike_speed(240,80,.30,.005,0,0),speed)
        self.assertLess(bike_speed(220,80,.30,.005,0,3),speed)
        self.assertGreater(bike_speed(220,80,.30,.005,0,-3),speed)
        self.assertLess(bike_speed(220,80,.30,.005,.03,0),speed)
        self.assertLess(bike_speed(220,80,.38,.005,0,0),speed)

    def test_bike_high_ftp_does_not_synthesize_running_or_swimming_gain(self):
        a=self.p["athletes"][1]
        st=a["current"]
        r=race_splits(st,a,a["event"])
        x=race_splits(dict(st,ftp_w=st["ftp_w"]+30,vlamax=.8,vo2=75),a,a["event"])
        self.assertLess(x["bike"],r["bike"])
        self.assertEqual((x["swim"],x["run"]),(r["swim"],r["run"]))
        self.assertAlmostEqual(x["total"],x["swim"]+x["bike"]+x["run"]+x["transitions"])
        y=race_splits(dict(st,swim_s100=None),a,a["event"])
        self.assertIsNone(y["total"])
        self.assertIsNone(y["swim"])

    def test_invalid_input_and_safe_profile_names(self):
        self.p["athletes"][0]["name"]="<script>no()</script>"
        self.assertNotIn("<script>no()</script>",render_unified(self.p))
        self.p["athletes"][0]["scenarios"][0]["seasons"][0]["max_hard_days"]=1.5
        with self.assertRaisesRegex(ValueError,"whole hard days"):
            prepare(self.p)

    def test_over_budget_voids_outcomes_but_preserves_plan(self):
        s=self.p["athletes"][1]["scenarios"][0]["seasons"][0]
        s["available_hours"]=3
        r=prepare(self.p)[1]["plans"][0]["seasons"][0]
        self.assertEqual(r["flags"],["Over total weekly time"])
        self.assertGreater(r["total"],3)
        self.assertIsNone(r["state"]["ftp_w"])
        self.assertIsNone(r["splits"])

    def test_fictional_later_season_cap_withholds_only_the_infeasible_checkpoint(self):
        # A feasible start does not create extra availability after a shift change.
        data = make_fictional()
        route = data["athletes"][0]["scenarios"][0]
        route["seasons"][1]["available_hours"] = 1
        checks = prepare(data)[0]["plans"][0]["seasons"]
        self.assertEqual([s["splits"] is not None for s in checks], [True, False, True])
        self.assertEqual(checks[1]["flags"], ["Over total weekly time"])
        self.assertIsNone(checks[1]["state"]["ftp_w"])
        page = render_unified(data, fiction=True)
        self.assertIn('<dt>S2</dt><dd aria-label="Not available">—</dd>', page)
        self.assertIn("Over total weekly time", page)
        self.assertIn("Conditional race splits by season", page)
