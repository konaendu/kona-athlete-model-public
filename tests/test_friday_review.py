from datetime import date
import unittest

from friday_review import CALL, OWNER, call_constraints, propose
from season_plan import AS_OF, season, sessions


class FridayReviewTests(unittest.TestCase):
    def test_only_confirmed_dated_athlete_inputs(self):
        extract = lambda calls: call_constraints(calls, OWNER, "2026-12-14", AS_OF)
        context = extract([CALL])
        self.assertEqual(context["limits"], dict(wednesday=30,total=300))
        self.assertEqual(len(context["unresolved"]),1)
        self.assertNotIn("transcript",context)
        for change in [dict(athlete_id="other"), dict(authorized=False),
                       dict(date="2026-12-13"), dict(items=[])]:
            self.assertIsNone(extract([dict(CALL,**change)]))
        self.assertIsNone(call_constraints([CALL],OWNER,"2026-12-21",AS_OF))
        self.assertIsNone(call_constraints([CALL],OWNER,"2026-12-14",date(2026,12,10)))
        for field in [{"confirmed":False},{"speaker":"coach"},{"week":None},{"evidence":""}]:
            modified = [dict(CALL["items"][0],**field), *CALL["items"][1:]]
            self.assertIsNone(extract([dict(CALL,items=modified)]))

    def test_overfull_draft_does_not_move_minutes(self):
        with self.assertRaises(ValueError):
            propose(sessions(26),{"limits":{"total":240,"wednesday":30}})

    def test_preview_does_not_replace_calendar_or_approve_itself(self):
        result = season()
        f = result["friday"]
        for path in result["paths"]:
            row = path["weeks"][25]
            self.assertEqual((row["selected"],row["total"],row["cap"]["total"]), (330,300,300))
            self.assertEqual(row["choice"], "Coach review")
            self.assertEqual(path["weeks"][26]["kind"],"Travel")
        self.assertEqual(f["destination"],"TrainingPeaks")
        self.assertFalse(f["publishing_enabled"])
        self.assertIsNone(f["approved_at"])
        self.assertIsNone(f["approved_by"])
        self.assertEqual(len(f["revision"]),64)
        self.assertEqual([r["day"] for r in f["changes"] if r["after"]!=r["before"]],[2])
        self.assertEqual(sum(r["after"] for r in f["changes"] if r["day"]==5),120)
