from dataclasses import replace
from datetime import date
import io
from pathlib import Path
import unittest

from evidence_replay import read_observations, replay

CASE = Path(__file__).resolve().parents[1] / "examples/evidence-fictional.csv"
TARGET_DAY = date(2026, 2, 8)
TARGET_ID = "demo-target"


class EvidenceReplayTest(unittest.TestCase):
    def setUp(self):
        with CASE.open() as stream:
            self.rows = read_observations(stream)

    def run_case(self, rows):
        return replay(rows, TARGET_DAY, TARGET_ID)

    def test_example_rejects_wrong_meter_and_late_anchor_and_counts_one_copy(self):
        r = self.run_case(self.rows)
        self.assertEqual(r["status"], "fail")
        self.assertEqual(r["prior_exclusions"], {
            "different_context": 1, "duplicate_copies": 1, "not_available_at_cutoff": 1})
        self.assertEqual(r["eligible_prior_benchmarks"], 4)
        self.assertEqual(r["predicted_w"]["ordinary_aware"], 264.0795)
        self.assertEqual(r["predicted_w"]["last_benchmark"], 271)

    def test_future_conflicting_copy_cannot_erase_a_prior_anchor(self):
        base = self.run_case(self.rows)
        extra = replace(self.rows[0], watts=700, available_on=TARGET_DAY)
        r = self.run_case(self.rows + [extra])
        self.assertEqual(r["predicted_w"], base["predicted_w"])
        self.assertEqual(r["prior_exclusions"]["not_available_at_cutoff"], 2)

    def test_visible_conflicting_copies_quarantined_regardless_of_order(self):
        copy = replace(self.rows[0], watts=251)
        augmented = self.rows + [copy]
        a, b = self.run_case(augmented), self.run_case(reversed(augmented))
        self.assertEqual(a, b)
        self.assertEqual(a["prior_exclusions"]["conflicting_activity_rows"], 3)
        self.assertEqual(a["eligible_prior_benchmarks"], 3)

    def test_old_copy_visible_at_cutoff_quarantines_in_window_activity(self):
        old = replace(self.rows[0], day=date(2025, 12, 15))
        case = self.rows + [old]
        r = self.run_case(case)
        self.assertEqual(r, self.run_case(reversed(case)))
        self.assertEqual(r["prior_exclusions"]["conflicting_activity_rows"], 3)
        self.assertEqual(r["eligible_prior_benchmarks"], 3)
        self.assertNotIn("outside_42_day_window", r["prior_exclusions"])

    def test_same_old_copy_uploaded_at_or_after_cutoff_cannot_change_forecast(self):
        base = self.run_case(self.rows)
        for arrival in (TARGET_DAY, date(2026, 2, 9)):
            with self.subTest(arrival=arrival):
                old = replace(self.rows[0], day=date(2025, 12, 15), available_on=arrival)
                r = self.run_case(self.rows + [old])
                self.assertEqual(r["predicted_w"], base["predicted_w"])
                self.assertEqual(r["eligible_prior_benchmarks"], 4)
                self.assertNotIn("conflicting_activity_rows", r["prior_exclusions"])

    def test_same_day_anchor_conflict_does_not_select_larger_watts(self):
        copy = replace(self.rows[0], activity_id="ambiguous", watts=400)
        r = self.run_case(self.rows + [copy])
        self.assertEqual(r["prior_exclusions"]["ambiguous_benchmark_day"], 2)
        self.assertEqual(r["eligible_prior_benchmarks"], 3)

    def test_absence_and_conflicts_in_target_skip_scoring(self):
        for rows in (self.rows[:-1], self.rows + [replace(self.rows[-1], watts=600)],
                     self.rows[:-1] + [replace(self.rows[-1], context=("", "b", "p", "c"))]):
            with self.subTest(length=len(rows)):
                r = self.run_case(rows)
                self.assertEqual(r["status"], "abstain")
                self.assertNotIn("actual_w", r)

    def test_unverified_effort_does_not_become_an_anchor(self):
        rows = [replace(row, evidence="unverified")
                if row.activity_id in {"demo-b", "demo-c"} else row for row in self.rows]
        r = self.run_case(rows)
        self.assertEqual(r["status"], "abstain")
        self.assertEqual(r["eligible_prior_benchmarks"], 2)
        self.assertEqual(r["prior_exclusions"]["unverified_effort"], 2)
        self.assertNotIn("predicted_w", r)

    def test_boundary_dates_and_same_day_are_not_shortcuts(self):
        extras = [
            replace(self.rows[0], activity_id="older", day=date(2025, 12, 27)),
            replace(self.rows[0], activity_id="boundary", day=date(2025, 12, 28)),
            replace(self.rows[0], activity_id="same-day", watts=800,
                    day=TARGET_DAY, available_on=TARGET_DAY),
        ]
        r = self.run_case(self.rows + extras)
        self.assertEqual(r["prior_exclusions"]["outside_42_day_window"], 1)
        self.assertEqual(r["eligible_prior_benchmarks"], 5)

    def test_rejects_malformed_rows_and_duplicate_headers(self):
        content = CASE.read_text()
        cases = (content.replace("250,benchmark", "NaN,benchmark", 1),
                 content.replace(",conditions\n", ",protocol\n", 1),
                 content + "demo-invalid,2026-02-04\n")
        for case in cases:
            with self.assertRaises(ValueError):
                read_observations(io.StringIO(case))
