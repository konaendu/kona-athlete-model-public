from copy import deepcopy
import json
from pathlib import Path
import unittest

from coach_dashboard import dashboard_page, render_report
from cycling_decision import design_revision

FIXTURE = Path(__file__).resolve().parents[1] / "examples" / "cycling-blocks-fictional.json"

class CoachDashboardTests(unittest.TestCase):
    def setUp(self):
        self.case = json.loads(FIXTURE.read_text())
        self.digest = design_revision(self.case["design"])

    def test_frozen_direction_matches_engine(self):
        page = render_report(self.case, self.digest, fictional=True)
        self.assertIn("More subthreshold had the better observed change", page)
        self.assertIn("+8.5 W", page)
        self.assertIn("4 of 4", page)
        self.assertIn("Probability: not calibrated", page)
        self.assertIn("Fictional demo", page)

    def test_missing_and_mixed_do_not_rank(self):
        case = deepcopy(self.case)
        case["blocks"][-1].pop("after")
        page = render_report(case, self.digest)
        self.assertIn("Not enough comparable data", page)
        self.assertIn("3 of 4", page)
        self.assertIn("Withheld", page)
        self.case["blocks"][0]["after"]["mean_w"] = 253
        self.assertIn("Mixed or unresolved", render_report(self.case, self.digest))

    def test_unfrozen_and_mismatched_revision(self):
        self.assertIn("No directional call", render_report(self.case))
        with self.assertRaisesRegex(ValueError, "frozen revision"):
            render_report(self.case, "0" * 64)

    def test_direct_analyzer_import_and_no_raw_private_metadata(self):
        page = render_report({"kind": "kona_studio_session", "schema": 2, "demo": False,
                              "fields": {"mass": "70", "p3": "360", "p6": "315"},
                              "athlete": "excluded private name", "report": {"cp_w": 9999}})
        for value in ("No block comparison", "70 kg", "270 W", "illustrative unverified pair"):
            self.assertIn(value, page)
        self.assertNotIn("excluded private name", page)
        self.assertNotIn("9999", page)
        self.assertNotIn("fictional-0-0", render_report(self.case, self.digest))

    def test_live_and_offline_views_have_all_three_demos(self):
        for offline in (True, False):
            page = dashboard_page(offline)
            for name in ("Directional signal", "Mixed results", "Missing benchmark"):
                self.assertIn(name, page)
            self.assertEqual('id="file"' in page, not offline)
