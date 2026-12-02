"""Only fictional rows. Cohort and chronological holdout checks."""
from dataclasses import replace
from datetime import date
from io import StringIO
from pathlib import Path
from unittest import TestCase

from evidence_replay import read_observations
from replay_series import MODELS, read_manifest, replay_series


class ReplaySeriesTest(TestCase):
    def setUp(self):
        examples = Path(__file__).resolve().parents[1] / "examples"
        with (examples / "evidence-fictional.csv").open(newline="") as stream:
            self.rows = read_observations(stream)
        with (examples / "evidence-checkpoints.csv").open(newline="") as stream:
            self.targets = read_manifest(stream)

    def test_same_denominator_and_losses_are_kept(self):
        result = replay_series(self.rows, self.targets)
        self.assertEqual([result[key] for key in (
            "proposed", "paired_scored", "passed_checkpoint_gate",
            "failed_checkpoint_gate", "abstained")], [3, 2, 0, 2, 1])
        self.assertEqual(sum(result["abstention_reasons"].values()), 1)
        self.assertEqual(set(result["paired_mae_w"]), set(MODELS))
        self.assertEqual(result["paired_mae_w"]["last_benchmark"], 9.5)
        self.assertAlmostEqual(result["paired_mae_w"]["ordinary_aware"], 13.2389, places=4)

    def test_target_value_does_not_enter_its_own_or_earlier_forecast(self):
        base = replay_series(self.rows, self.targets)["checkpoints"]
        rows = [replace(r, watts=301) if r.activity_id == "demo-e" else r for r in self.rows]
        new = replay_series(rows, self.targets)["checkpoints"]
        self.assertEqual(new[0], base[0])
        self.assertEqual(new[1]["predicted_w"], base[1]["predicted_w"])
        self.assertEqual(new[1]["actual_w"], 301)
        self.assertNotEqual(new[2]["predicted_w"], base[2]["predicted_w"])

    def test_past_target_is_not_prior_evidence_until_available(self):
        base = replay_series(self.rows, self.targets)["checkpoints"]
        rows = [replace(r, available_on=date(2026, 2, 8)) if r.activity_id == "demo-e" else r
                for r in self.rows]
        new = replay_series(rows, self.targets)["checkpoints"]
        self.assertEqual(new[:2], base[:2])
        self.assertEqual(new[2]["predicted_w"]["last_benchmark"], 256)
        self.assertEqual(new[2]["prior_exclusions"]["not_available_at_cutoff"], 2)

    def test_empty_paired_set_is_not_zero_error(self):
        result = replay_series(self.rows, [(date(2026, 1, 21), "missing")])
        self.assertEqual(result["paired_scored"], 0)
        self.assertEqual(result["abstention_reasons"], {"Target activity not found": 1})
        self.assertTrue(all(v is None for v in result["paired_mae_w"].values()))

    def test_reject_invalid_manifests(self):
        for content in ("wrong,headers\n", "target_day,target_id\n",
                        "target_day,target_id\n2026-01-02,x\n2026-01-02,y\n",
                        "target_day,target_id\n2026-01-03,x\n2026-01-02,y\n",
                        "target_day,target_id\n2026-01-02,x\n2026-01-03,x\n",
                        "target_day,target_id\n2026-01-02, ,extra\n"):
            with self.subTest(content=content), self.assertRaises(ValueError):
                read_manifest(StringIO(content))
