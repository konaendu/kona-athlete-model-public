"""Generate FIT protocol bytes in a temporary directory. Never use athlete files."""
from datetime import datetime, timezone
import gzip
from importlib.util import find_spec
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile
from local_intake import snapshot

from checks.sample_intake import sample


class ExportTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name)

    def read(self):
        return snapshot("demo-01", "Pacific/Honolulu", {"TrainingPeaks":[self.folder]})

    def test_summary_has_no_false_start_or_trace(self):
        text = ("WorkoutDay,WorkoutType,PlannedDuration,TimeTotalInHours,DistanceInMeters\n"
                "12/09/2026,Bike,1,0.75,16000\n2026-12-10,Run,0.5,,\n")
        (self.folder/"workouts.csv").write_text(text)
        (self.folder/"unrelated.csv").write_text("Unrelated")
        (self.folder/"workouts-copy.csv").write_text(text)
        r = self.read()
        self.assertEqual(r["completed"],0)
        self.assertEqual(r["duplicates"],1)
        self.assertFalse(r["issues"])
        self.assertIsNone(r["benchmark"])
        self.assertEqual([x["kind"] for x in r["records"]],["plan","plan","summary_only"])
        self.assertEqual([x["seconds"] for x in r["records"]],[1800,3600,2700])
        self.assertTrue(all(x["start_local"] is None for x in r["records"]))

    def test_rejects_unapproved_sources_and_ignores_unrelated_paths(self):
        nested = self.folder/"elsewhere"
        nested.mkdir()
        other = nested/"workouts.csv"
        other.write_text("unknown")
        (self.folder/"workouts-link.csv").symlink_to(other)
        self.assertEqual(self.read()["issues"],[])
        with self.assertRaises(ValueError):
            snapshot("demo-01","UTC",{"unsupported":[other]})

    @unittest.skipUnless(find_spec("garmin_fit_sdk"), "optional Garmin FIT SDK")
    def test_incremental_rescan_crc_zone_and_privacy(self):
        path = self.folder/"A.fit"
        data = sample()
        path.write_bytes(data[:-5])
        self.assertEqual(self.read()["issues"][0]["status"],"pending")
        path.write_bytes(data)
        first = self.read()
        self.assertEqual(first["records"],self.read()["records"])
        self.assertEqual(path.read_bytes(), data)
        self.assertEqual(first["completed"],1)
        self.assertEqual(first["records"][0]["start_local"], "2026-12-09T18:30:00-10:00")
        self.assertEqual(first["seconds_by_sport"],{"bike":3600})
        self.assertEqual(first["records"][0]["meters"],24000)
        self.assertNotIn("123456789",json.dumps(first))
        self.assertNotIn("position_",json.dumps(first))
        (self.folder/"B.fit").write_bytes(data)
        (self.folder/"C.fit").write_bytes(sample(sport="running",start=datetime(2026,12,11,4,tzinfo=timezone.utc)))
        (self.folder/"D.fit").write_bytes(data[:-1]+bytes([data[-1]^255]))
        result = self.read()
        self.assertEqual((result["completed"],result["duplicates"]),(2,1))
        self.assertEqual(result["issues"][0]["status"],"invalid")
        self.assertEqual(result["covered"],["2026-12-09","2026-12-10"])
        self.assertEqual(result["records"][0]["sport"],"run")

    @unittest.skipUnless(find_spec("garmin_fit_sdk"), "optional Garmin FIT SDK")
    def test_activity_session_vs_plan_and_archive_copies(self):
        (self.folder/"plan.fit").write_bytes(sample(kind="workout"))
        (self.folder/"session.fit").write_bytes(sample(samples=False,start=datetime(2026,12,1,3,tzinfo=timezone.utc)))
        with ZipFile(self.folder/"WorkoutFiles.zip","w") as archive:
            archive.writestr("rides/Ride.fit.gz", gzip.compress(sample()))
        second = self.folder/"garmin.fit"
        second.write_bytes(sample())
        result = snapshot("demo-01","UTC",{"TrainingPeaks":[self.folder],"Garmin":[second]})
        self.assertEqual(result["completed"],1)
        self.assertEqual(result["duplicates"],2)
        self.assertEqual([r["kind"] for r in result["records"]],["trace","session_only","plan"])
        self.assertEqual(result["records"][0]["sources"],["TrainingPeaks","Garmin"])

    @unittest.skipUnless(find_spec("garmin_fit_sdk"), "optional Garmin FIT SDK")
    def test_ambiguous_overlap_withholds_both_new_and_existing_rows(self):
        (self.folder/"A.fit").write_bytes(sample())
        later = datetime(2026,12,10,4,30,25,tzinfo=timezone.utc)
        (self.folder/"B.fit").write_bytes(sample(serial=29,start=later,distance=23930))
        result = self.read()
        self.assertEqual((result["completed"],result["review"]),(0,2))
        self.assertFalse(result["seconds_by_sport"])
        self.assertTrue(all(row.get("review") for row in result["records"]))

    def test_partial_csv_and_truncated_gzip_can_be_retried(self):
        path = self.folder/"Workout Summary.csv"
        header = "WorkoutDay,WorkoutType,PlannedDuration,TimeTotalInHours\n"
        path.write_text(header + "2026-12-11,Bike,1")
        (self.folder/"partial.fit.gz").write_bytes(gzip.compress(b"test")[:-3])
        first = self.read()
        self.assertEqual([i["status"] for i in first["issues"]], ["pending", "pending"])
        path.write_text(header + "2026-12-11,Bike,1,0.5\n")
        second = self.read()
        self.assertEqual(len(second["issues"]), 1)
        self.assertEqual(len(second["records"]), 2)
        self.assertEqual(second["completed"], 0)

    @unittest.skipUnless(find_spec("garmin_fit_sdk"), "optional Garmin FIT SDK")
    def test_cli_shows_completed_before_future_plans(self):
        from contextlib import redirect_stdout
        from io import StringIO
        from unittest.mock import patch
        from local_intake import main
        (self.folder/"A.fit").write_bytes(sample())
        (self.folder/"Workout Summary.csv").write_text(
            "WorkoutDay,WorkoutType,PlannedDuration,TimeTotalInHours\n"
            + "".join(f"2027-01-{day:02},Run,1,\n" for day in range(1,23)))
        output = StringIO()
        with patch("sys.argv", ["local_intake.py","--athlete","demo","--timezone","UTC",
                               "--trainingpeaks",str(self.folder)]), redirect_stdout(output):
            main()
        report = output.getvalue()
        self.assertIn("2026-12-10T04:30:00+00:00 bike trace 3600 s 24000 m",report)
        self.assertIn("2027-01-22 (date only) run plan",report)
        self.assertLess(report.index("bike trace"),report.index("run plan"))
        self.assertIn("No verified benchmark",report)
