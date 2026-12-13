from copy import deepcopy
import unittest

from athlete_lab import make_fictional, prepare
from coach_dashboard import dashboard_page, render_report
from sprint_review import render_sprint, sprint_review


class SprintReviewTests(unittest.TestCase):
    def setUp(self):
        self.payload = make_fictional()
        self.athlete = self.payload["athletes"][0]
        self.review = self.athlete["sprint_demo"]
        self.latest = self.review["latest"]

    def test_fixed_sprint_observations_and_entry_points(self):
        before = deepcopy(self.payload)
        view = prepare(self.payload)[0]
        self.assertEqual((view["event"], view["course"]), ("Sprint", (.75, 20, 5)))
        card = view["sprint"]
        self.assertEqual(card["bike"]["delta"], 4)
        self.assertEqual(card["swim"]["delta"], -6)
        self.assertEqual(card["action"], "Keep technique first")
        for page in (dashboard_page(), dashboard_page(offline=True), render_report(self.payload)):
            self.assertEqual(page.count("data-sprint"), 1)
            self.assertLess(page.index("Keep technique first"), page.index("Training scenario <select"))
            for fact in ("2026-11-09", "2026-12-07", "202 W", "206 W", "2:30", "2:24",
                         "Training effects remain unknown", "no trace verification"):
                self.assertIn(fact, page)
        self.assertEqual(self.payload, before)

    def test_one_swim_edit_changes_only_the_later_split_and_its_difference(self):
        earlier = deepcopy(self.review["earlier"])
        expected = prepare(self.payload)
        self.latest["swim"]["last_100_s"] = 158
        actual = prepare(self.payload)
        self.assertEqual(self.review["earlier"], earlier)
        self.assertEqual(actual[0]["start"]["ftp_w"], 160)
        # Compare the entire view including bike observations, courses, all routes and splits.
        expected[0]["sprint"]["swim"]["latest"]["value"] = 158
        expected[0]["sprint"]["swim"]["delta"] = 8
        self.assertEqual(actual, expected)
        self.assertIn("Training effects remain unknown", render_sprint(actual[0]["sprint"]))

    def test_skill_is_the_switch_and_cannot_rewrite_the_plan(self):
        before = prepare(self.payload)[0]
        self.latest["swim"]["form_and_breathing_held"] = True
        after = prepare(self.payload)[0]
        self.assertEqual(after["sprint"]["action"], "Discuss longer easy repeats")
        self.assertEqual(before["plans"], after["plans"])
        self.review["earlier"]["swim"]["form_and_breathing_held"] = False
        self.assertEqual(sprint_review(self.athlete)["action"], "Keep technique first")

    def test_pool_mismatch_or_missing_cue_withholds_swim_only(self):
        raw = self.latest["swim"]
        for key, value in (("context", None), ("context", dict(raw["context"], pool_m=50)),
                           ("last_100_s", True), ("form_and_breathing_held", None)):
            with self.subTest(key=key):
                self.latest["swim"] = dict(raw, **{key: value})
                card = sprint_review(self.athlete)
                self.assertEqual(card["action"], "Hold the swim decision")
                self.assertIsNone(card["swim"]["delta"])
                self.assertEqual(card["bike"]["delta"], 4)
                self.assertIn("Comparison withheld", render_sprint(card))

    def test_no_bike_delta_for_different_context_date_or_identity(self):
        raw = self.latest["bike"]
        for key, value in (("context", dict(raw["context"], meter="B")),
                           ("context", dict(raw["context"], seconds=180)),
                           ("context", dict(raw["context"], recovery="unknown")),
                           ("day", "2026-12-06"), ("athlete", "another"),
                           ("activity", self.review["earlier"]["bike"]["activity"]),
                           ("analyzer", None)):
            with self.subTest(key=key):
                self.latest["bike"] = dict(raw, **{key: value})
                card = sprint_review(self.athlete)
                self.assertEqual(card["bike"]["earlier"]["value"], 202)
                self.assertIsNone(card["bike"]["delta"])
                self.assertEqual(card["swim"]["delta"], -6)
                self.assertNotIn("206 W", render_sprint(card))

    def test_late_date_unknown_availability_and_cutoff(self):
        self.latest["bike"]["available_on"] = "2026-12-14"
        self.latest["swim"].pop("available_on")
        card = sprint_review(self.athlete)
        self.assertIsNone(card["bike"]["delta"])
        self.assertIsNone(card["swim"]["delta"])
        self.assertNotIn("206 W", render_sprint(card))
        self.review["as_of"] = "2026-12-14"
        self.assertEqual(sprint_review(self.athlete)["bike"]["delta"], 4)
        self.review["as_of"] = "2026-11-15"
        self.assertIsNone(sprint_review(self.athlete)["bike"]["latest"])

    def test_session_report_or_ftp_cannot_replace_missing_raw_p6(self):
        s = self.latest["bike"]["analyzer"]
        s["report"] = {"p6": 999, "ftp": 400}
        s["fields"].update(ftp="400", p3="333")
        s["fields"].pop("p6")
        state = prepare(self.payload)[0]
        self.assertIsNone(state["sprint"]["bike"]["delta"])
        self.assertEqual(state["start"]["ftp_w"], 160)
        s["fields"]["p6"] = "206"
        s["demo"] = False
        self.assertIsNone(sprint_review(self.athlete)["bike"]["delta"])

    def test_incompatible_goal_course_or_profile_and_old_payload(self):
        for key, value in (("profile_id", "another"), ("case_note", "another goal"),
                           ("event", dict(self.athlete["event"], swim_km=1.5))):
            with self.subTest(key=key):
                card = sprint_review(dict(self.athlete, **{key: value}))
                self.assertIn("Comparison withheld", render_sprint(card))
                self.assertNotIn("bike", card)
        del self.athlete["sprint_demo"]
        self.assertNotIn("data-sprint", render_report(self.payload))

    def test_missing_cutoff_and_wrong_order_do_not_create_comparisons(self):
        self.review["as_of"] = None
        self.assertIn("Comparison withheld", render_sprint(sprint_review(self.athlete)))
        self.review["as_of"] = "2026-12-11"
        self.review["earlier"], self.review["latest"] = self.review["latest"], self.review["earlier"]
        card = sprint_review(self.athlete)
        self.assertIsNone(card["swim"]["delta"])
        self.assertIsNone(card["bike"]["delta"])
        self.assertEqual(card["action"], "Hold the swim decision")
