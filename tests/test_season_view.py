from copy import deepcopy
import unittest
from coach_dashboard import render_report
from season_view import demo_seasons,prepare,render_seasons

class SeasonViewTests(unittest.TestCase):
    def setUp(self):
        self.p=demo_seasons()

    def test_same_goal_timing_but_extra_time_is_not_converted_to_watts(self):
        r=prepare(self.p)
        a,b=(x["seasons"] for x in r["results"])
        self.assertEqual([s["cap"] for s in a],[360]*3)
        self.assertEqual([s["cap"] for s in b],[360,480,540])
        self.assertEqual(b[1]["planned_hours"]-a[1]["planned_hours"],36)
        self.assertEqual(r["retests"],{})
        page=render_report(self.p)
        self.assertIn("FTP checkpoints, not predictions",page)
        self.assertIn("does not predict how many watts",page)
        self.assertIn("never converts late-test watts",page)

    def test_gates_watts_goals_when_schedule_conflicts(self):
        self.p["paths"][1]["seasons"][1]["available_minutes"]=350
        self.p["paths"][1]["seasons"][1]["max_hard_days"]=0
        point=prepare(self.p)["results"][1]["seasons"][1]
        self.assertEqual(point["failures"],["weekly time","hard days"])
        self.assertIsNone(point["goal"])
        self.assertNotIn("265 W goal",render_seasons(self.p))

    def test_comparable_test_anchoring_and_no_protocol_conversion(self):
        x=dict(season=1,watts=255,date="2027-04-16",evidence="test_protocol",
               protocol=self.p["ftp_anchor"]["protocol"])
        self.p["ftp_retests"]=[x]
        self.assertEqual(prepare(self.p)["retests"],{1:255})
        self.assertIn("255 W matched retest",render_seasons(self.p))
        x["protocol"]="ramp estimate"
        with self.assertRaisesRegex(ValueError,"same FTP"):
            prepare(self.p)

    def test_omits_unknown_targets_and_escapes_custom_labels(self):
        self.p["paths"][0]["name"]="<script>not code</script>"
        self.p["paths"][0]["seasons"][0]["ftp_goal_w"]=None
        page=render_report(self.p)
        self.assertIn("&lt;script&gt;",page)
        self.assertNotIn("<script>not code",page)
        self.assertIsNone(prepare(self.p)["results"][0]["seasons"][0]["goal"])
        wrong=deepcopy(self.p)
        wrong["paths"][1]["seasons"][2]["weeks"]=26
        with self.assertRaisesRegex(ValueError,"same training windows"):
            prepare(wrong)
