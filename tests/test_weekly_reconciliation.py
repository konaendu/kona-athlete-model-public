from importlib.util import find_spec
import unittest

from checks.sample_week import PLAN, WORK, examples
from weekly_reconciliation import reconcile_week


@unittest.skipUnless(find_spec("garmin_fit_sdk"), "optional Garmin FIT SDK")
class WeeklyFilesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base, cls.work, cls.late, cls.copy, cls.unverified = examples()

    def test_absent_trace_does_not_mean_skipped(self):
        self.assertEqual(self.base["message"], "180 min logged; 120 min not yet reconciled")
        self.assertEqual(self.base["confirmed_skipped"], 0)
        for result in (self.base, self.work, self.late, self.copy, self.unverified):
            self.assertEqual(result["planned"], 300)
            self.assertIsNone(result["race_pace_update"])
            self.assertNotIn("%", result["message"])
            self.assertNotIn("adherence", result["message"].lower())

    def test_dated_work_report_explains_the_remaining_plan(self):
        self.assertEqual((self.work["logged"], self.work["confirmed_skipped"], self.work["unresolved"]),
                         (180, 120, 0))
        self.assertEqual(self.work["slots"]["run"]["confirmation"], WORK)
        self.assertEqual(self.work["plan"], PLAN)

    def test_late_rescheduled_file_and_its_exact_copy_count_once(self):
        self.assertEqual(self.late["message"], "270 min logged; 30 min not yet reconciled")
        self.assertEqual(self.late["slots"]["run"]["logged_seconds"], 5400)
        self.assertEqual(len(self.late["verified"]), 2)
        self.assertEqual(self.late["confirmed_skipped"], 0)

    def test_keep_only_a_previously_verified_primary_when_second_device_overlaps(self):
        self.assertEqual((self.copy["logged"], self.copy["unresolved"], len(self.copy["held"])),
                         (270, 30, 1))
        self.assertEqual(self.copy["verified"], self.late["verified"])
        self.assertEqual((self.unverified["logged"], len(self.unverified["held"])), (180, 2))


class ReviewBoundaries(unittest.TestCase):
    def test_require_dated_owner_confirmation_and_slot_specific_accounting(self):
        source = dict(athlete_id=PLAN["athlete_id"], timezone="UTC", scanned_at="2026-12-07T12:00:00+00:00",
                      issues=[], records=[
            dict(kind="trace", date="2026-12-01", trace_id="long", sport="bike", seconds=12600, counted=True),
            dict(kind="summary_only", date="2026-12-03", sport="run", seconds=7200),
            dict(kind="trace", date="2026-12-10", trace_id="later", sport="run", seconds=7200, counted=True)])
        result = reconcile_week(PLAN, source, {"long":"ride", "later":"run"})
        self.assertEqual((result["logged"],result["unresolved"]), (210,120))
        for edit in [dict(athlete_id="other"),dict(speaker="coach"),dict(week="2026-11-23"),
                     dict(confirmed=False),dict(reported=None),dict(reported="2026-12-10"),dict(minutes=121)]:
            with self.assertRaises(ValueError):
                reconcile_week(PLAN,source,{},skipped=[dict(WORK,**edit)])
        with self.assertRaises(ValueError):
            reconcile_week(PLAN,dict(source,athlete_id="other"),{})
        with self.assertRaises(ValueError):
            reconcile_week(PLAN,source,{"long":"run"})
