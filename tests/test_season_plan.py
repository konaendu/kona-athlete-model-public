import unittest
from datetime import timedelta
from copy import deepcopy

from season_plan import (AS_OF, START, RACE, BLOCKS, UPDATE, capacity, measure, monday,
                         opens, review_week, season, sessions)
from season_records import activity_index, qualified_tests, sample_exports
from season_view import calendar_components


class SeasonPlanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = season()
        cls.regular, cls.extra = cls.data["paths"]

    def test_race_anchors_every_week_once(self):
        self.assertEqual((RACE - START).days, 363)
        self.assertEqual(START.weekday(), 0)
        self.assertEqual(self.regular["weeks"][-1]["end"], str(RACE))
        self.assertEqual([i for a, b, *_ in BLOCKS for i in range(a, b+1)], list(range(1, 53)))
        self.assertEqual(self.regular["weeks"][-1]["hard"], 1)
        for path in self.data["paths"]:
            for i, row in enumerate(path["weeks"], 1):
                self.assertEqual(row["start"], str(monday(i)))
                self.assertFalse(row["failures"])
                self.assertEqual(sum(row["sport"].values()), row["total"])
                self.assertLessEqual(row["hard"], row["cap"]["hard"])
                self.assertTrue(all(s["day"] > 0 for s in row["sessions"]))
                if row["latest"]:
                    self.assertLessEqual(row["latest"]["known_on"], min(row["end"], str(AS_OF)))
                if row["start"] > str(AS_OF):
                    self.assertIsNone(row["completed"])
                    self.assertIsNone(row["point"])

    def test_weekly_sheet_and_historical_knowledge_boundaries(self):
        for path in self.data["paths"]:
            for row in path["weeks"]:
                self.assertEqual(row["as_of"],min(row["end"],str(AS_OF)))
                self.assertTrue(row["focus"] and row["fallback"])
                known = [r for r in self.data["tests"] if r["known_on"]<=row["as_of"] and not r["reason"]]
                self.assertEqual(row["latest"],known[-1] if known else None)
                self.assertLessEqual(row["cap"]["source"],row["as_of"])
                if row["point"]:
                    self.assertLessEqual(row["point"]["known_on"],row["as_of"])
        self.assertEqual(self.regular["weeks"][0]["latest"]["date"], "2026-06-13")
        self.assertEqual(self.regular["weeks"][22]["latest"]["date"], "2026-11-14")

    def test_conditional_ride_never_makes_an_athlete_commitment(self):
        self.assertEqual((self.regular["peak"], self.extra["peak"]), (480,540))
        self.assertEqual(self.extra["minutes"]-self.regular["minutes"], 12*60)
        self.assertEqual(self.extra["conditional"], 12)
        for a,b in zip(self.regular["weeks"], self.extra["weeks"]):
            self.assertEqual(a["selected"], b["selected"])
            self.assertEqual(a["hard"], b["hard"])
            self.assertEqual(a["latest"], b["latest"])
            self.assertEqual(b["sport"]["bike"] - a["sport"]["bike"], 60 if opens(a["week"]) else 0)
            self.assertEqual(bool(b["current"]), opens(b["week"]))
            self.assertEqual(b["sport"]["swim"], a["sport"]["swim"])
            self.assertEqual(b["sport"]["run"], a["sport"]["run"])
            if b["current"]:
                self.assertEqual(b["choice"], "Confirm time")
        self.assertEqual(self.regular["weeks"][26]["kind"], "Travel")
        self.assertEqual(self.extra["weeks"][31]["total"], 360)

    def test_dated_exception_only_hits_the_recorded_week(self):
        current = self.regular["weeks"][24]
        self.assertEqual((current["selected"], current["cap"]["total"], current["total"]), (480,420,420))
        self.assertEqual((current["completed"],current["choice"]), (225,"Adapt"))
        self.assertEqual(current["next_check"], "2026-12-19")
        self.assertEqual(current["latest"]["change"], 18)
        self.assertEqual(capacity(26)["total"], 480)
        self.assertEqual(capacity(25, update=dict(UPDATE, reported=str(AS_OF+timedelta(days=1))))["total"], 480)
        self.assertFalse(capacity(25, update=None)["reported"])
        self.assertEqual([w["week"] for w in self.regular["weeks"] if w["choice"]=="Adapt"], [25])
        orig = measure(sessions(25),capacity(25))
        self.assertEqual(orig["failures"], ["weekly time","longest ride","Saturday time"])
        self.assertIn("hard days", measure(sessions(25),dict(capacity(25),hard=1))["failures"])

    def test_missing_log_and_incomparable_test_withhold(self):
        audit = self.data["audit"]
        self.assertEqual((audit["recordings"],audit["duplicates"],audit["missing"],audit["excluded"]), (150,1,1,1))
        w22,w23,w24 = self.regular["weeks"][21:24]
        self.assertEqual(w22["choice"], "Check records")
        self.assertIsNone(w23["point"]["change"])
        self.assertEqual(w23["latest"]["date"], "2026-11-14")
        self.assertEqual(w23["choice"], "Retest")
        self.assertEqual(w24["point"]["change"], 18)
        self.assertEqual(w24["latest"]["source_type"], "measured")

    def test_normalized_source_units_and_conflicting_copies(self):
        records, _ = sample_exports(sessions(1), AS_OF)
        result, duplicates = activity_index(records, AS_OF)
        self.assertEqual(duplicates,1)
        first = result["W1-1-swim"]
        self.assertEqual(first["seconds"], 2700)
        self.assertEqual([s["unit"] for s in first["sources"]], ["s","min"])
        self.assertEqual(first["date"],"2026-06-23")
        with self.assertRaisesRegex(ValueError, "Conflicting"):
            activity_index([records[0],dict(records[1], duration=47)], AS_OF)
        for mutation in [dict(kind="planned"),dict(unit="hr"),dict(local_start="2026-06-23")]:
            with self.assertRaises(ValueError):
                activity_index([dict(records[0], **mutation)], AS_OF)

    def test_recorded_preload_and_source_are_required(self):
        rows, tests = sample_exports(sessions(24),AS_OF)
        index,_ = activity_index(rows,AS_OF)
        point = tests[-1]
        self.assertEqual(qualified_tests([point],AS_OF,index)[0]["change"],18)
        for field in [dict(unit="s/mile"),dict(source_type="estimate"),dict(protocol="other")]:
            self.assertIsNone(qualified_tests([dict(point,**field)],AS_OF,index)[0]["change"])
        shortened = deepcopy(index)
        shortened["W24-5-bike"]["seconds"] -= 300
        self.assertIsNone(qualified_tests([point],AS_OF,shortened)[0]["change"])
        index["W24-5-run"]["sources"][0]["date"] = "2026-12-10"
        self.assertIsNone(qualified_tests([point],AS_OF,index)[0]["change"])
        self.assertTrue(review_week(24,index,[])["missing"])
        self.assertEqual(qualified_tests([point],AS_OF-timedelta(days=7),index), [])

    def test_season_fixture_has_no_rolling_physiology_or_writebacks(self):
        view, styles, script, payload = calendar_components(self.data)
        self.assertIn("Seven-day calendar",view)
        self.assertIn("Mock import only",view)
        self.assertIn("week-grid", styles)
        for text in ("ftp_w","vo2","vlamax","probability","race_splits","model_draws"):
            self.assertNotIn(text,payload)
        for api in ("fetch(", "localStorage", "Notification(", "XMLHttpRequest"):
            self.assertNotIn(api,script)
