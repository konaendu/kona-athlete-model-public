from io import StringIO
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from replay_pilot import run_pilot, summarize_pilot, summarize_preflight


def series(errors, abstained=0):
    checkpoints = [{"status": "pass" if a < b and a < c and a <= 5 else "fail",
                    "actual_w": 250, "predicted_w": {
                        "ordinary_aware": 250 + a, "last_benchmark": 250 + b,
                        "recent_mean": 250 + c, "benchmark_only": 260,
                    }} for a, b, c in errors]
    return {"proposed": len(errors) + abstained, "paired_scored": len(errors),
            "passed_checkpoint_gate": sum(x["status"] == "pass" for x in checkpoints),
            "checkpoints": checkpoints}


class PilotTests(unittest.TestCase):
    def test_pass_with_paired_coverage_and_replicated_wins(self):
        good = series([(2, 6, 8)] * 4, abstained=1)
        poor = series([(4, 3, 6)] * 4, abstained=1)
        report = summarize_pilot([good, good, poor])
        self.assertEqual(report["status"], "pass")
        self.assertEqual(report["series_beating_both_baselines"], 2)
        self.assertEqual(report["paired_scored"], 12)
        self.assertEqual(report["abstained"], 3)
        self.assertEqual(report["passed_checkpoint_gate"], 8)

    def test_many_dates_from_one_series_cannot_substitute(self):
        report = summarize_pilot([series([(2, 6, 8)] * 20)])
        self.assertEqual(report["status"], "insufficient")
        self.assertIn("fewer_than_three_independent_series", report["reasons"])

    def test_below_coverage_is_insufficient_even_with_all_wins(self):
        report = summarize_pilot([series([(1, 6, 8)] * 4, abstained=2)] * 3)
        self.assertEqual(report["status"], "insufficient")
        self.assertIn("scored_coverage_below_75_percent", report["reasons"])

    def test_pool_winner_cannot_mask_losing_in_two_series(self):
        report = summarize_pilot([series([(1, 20, 20)] * 12),
                                 series([(5, 1, 1)] * 4),
                                 series([(5, 1, 1)] * 4)])
        self.assertEqual(report["status"], "fail")
        self.assertEqual(report["reasons"],
                         ["fewer_than_two_thirds_of_series_beat_both_baselines"])

    def test_aggregate_tie_with_last_benchmark_fails(self):
        report = summarize_pilot([series([(2, 2, 8)] * 4)] * 3)
        self.assertEqual(report["status"], "fail")
        self.assertIn("pooled_error_did_not_beat_both_baselines", report["reasons"])

    def test_empty_paired_cohort_reports_no_error(self):
        report = summarize_pilot([series([], abstained=4)] * 3)
        self.assertEqual(report["status"], "insufficient")
        self.assertTrue(all(x is None for x in report["paired_mae_w"].values()))

    def test_preflight_uses_same_eligibility_without_calling_scorer(self):
        fixture = Path(__file__).resolve().parents[1] / "examples"
        with (fixture / "evidence-pilot.csv").open() as handle:
            scored = run_pilot(handle, fixture)
        with patch("evidence_replay.score_prepared", side_effect=AssertionError):
            with (fixture / "evidence-pilot.csv").open() as handle:
                report = run_pilot(handle, fixture, preflight_only=True)
        self.assertEqual(report["preflight"]["status"], "insufficient")
        self.assertEqual(report["preflight"]["ready_for_replay"], 2)
        for key, result in report["results_by_series"].items():
            for actual, replayed in zip(result["checkpoints"],
                                        scored["results_by_series"][key]["checkpoints"]):
                self.assertEqual(set(actual) - {"reason"},
                                 {"target_day", "status", "eligible_prior_benchmarks",
                                  "eligible_prior_ordinary", "prior_exclusions"})
                self.assertEqual(actual["status"] == "abstain", replayed["status"] == "abstain")
                self.assertEqual(actual.get("reason"), replayed.get("reason"))
                self.assertEqual(actual["prior_exclusions"], replayed["prior_exclusions"])

    def test_preflight_ready_at_coverage_boundary_not_a_model_pass(self):
        rows = [{"proposed": 5, "ready_for_replay": 4},
                {"proposed": 5, "ready_for_replay": 4},
                {"proposed": 6, "ready_for_replay": 4}]
        self.assertEqual(summarize_preflight(rows)["status"], "ready_for_replay")
        rows[-1]["proposed"] += 1
        self.assertEqual(summarize_preflight(rows)["reasons"],
                         ["ready_coverage_below_75_percent"])

    def test_ordinary_diagnostic_tracks_eligible_and_used_on_exact_same_cases(self):
        fixture = Path(__file__).resolve().parents[1] / "examples"
        original = (fixture / "evidence-fictional.csv").read_text()
        row = next(line for line in original.splitlines() if ",ordinary," in line)
        no_ordinary = original.replace(row + "\n", "")
        # The ordinary effort only becomes available after the first scored cutoff.
        mixed = original.replace(row, row.replace("2026-01-24,2026-01-24",
                                                   "2026-01-24,2026-02-01"))
        outlier = mixed.replace(",1200,267,ordinary,", ",1200,550,ordinary,")
        manifest = "series_id,observations_csv,checkpoints_csv\ndemo,obs.csv,targets.csv\n"
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            (path / "targets.csv").write_text((fixture / "evidence-checkpoints.csv").read_text())
            for case, eligible, expected in [(no_ordinary, 0, 0), (mixed, 1, 1), (outlier, 1, 0)]:
                with self.subTest(eligible=eligible, exposed=expected):
                    (path / "obs.csv").write_text(case)
                    pre = run_pilot(StringIO(manifest), path, preflight_only=True)
                    scored = run_pilot(StringIO(manifest), path)
                    diag = scored["ordinary_exposure"]
                    self.assertEqual(pre["ordinary_exposure"],
                                     {"ready_with_eligible_ordinary": eligible})
                    self.assertEqual(diag["ready_with_eligible_ordinary"], eligible)
                    self.assertEqual(diag["paired_scored_using_ordinary"], expected)
                    self.assertEqual(scored["pilot"]["paired_scored"], 2)
                    self.assertEqual(scored["pilot"]["abstained"], 1)
                    self.assertEqual(scored["pilot"]["status"], "insufficient")
                    last = scored["results_by_series"]["demo"]["checkpoints"][-1]
                    self.assertEqual(last["ordinary_days_used"], expected)
                    if expected:
                        self.assertEqual(diag["status"], "descriptive_only")
                        self.assertEqual(diag["paired_mae_w"], {
                            name: last["absolute_error_w"][name]
                            for name in ("ordinary_aware", "benchmark_only")
                        })
                    else:
                        self.assertEqual(diag["status"], "uninformative_no_exposure")
                        self.assertTrue(all(v is None for v in diag["paired_mae_w"].values()))

    def test_manifest_rejects_reordered_copy_as_new_series(self):
        fixture = Path(__file__).resolve().parents[1] / "examples"
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            lines = (fixture / "evidence-fictional.csv").read_text().splitlines()
            (path / "first.csv").write_text("\n".join(lines) + "\n")
            (path / "copy.csv").write_text("\n".join([lines[0], *reversed(lines[1:])]) + "\n")
            (path / "roster.csv").write_text((fixture / "evidence-checkpoints.csv").read_text())
            manifest = StringIO("series_id,observations_csv,checkpoints_csv\n"
                                "first,first.csv,roster.csv\nsecond,copy.csv,roster.csv\n")
            with self.assertRaisesRegex(ValueError, "Duplicate observation series"):
                run_pilot(manifest, path)

    def test_manifest_rejects_overlapping_series_before_any_forecast(self):
        fixture = Path(__file__).resolve().parents[1] / "examples"
        source = (fixture / "evidence-fictional.csv").read_text()
        manifest = ("series_id,observations_csv,checkpoints_csv\n"
                    "first,first.csv,roster.csv\nsecond,second.csv,roster.csv\n")
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            (path / "first.csv").write_text(source)
            (path / "second.csv").write_text("\n".join(source.splitlines()[:-1]) + "\n")
            (path / "roster.csv").write_text((fixture / "evidence-checkpoints.csv").read_text())
            for preflight_only in (False, True):
                with self.subTest(preflight_only=preflight_only), patch(
                    "replay_pilot.replay_series", side_effect=AssertionError("forecast executed")
                ), patch(
                    "replay_pilot.preflight_series", side_effect=AssertionError("preflight executed")
                ):
                    with self.assertRaisesRegex(
                        ValueError, r"^Pilot row 3: Activity ID appears in multiple series\.$"
                    ):
                        run_pilot(StringIO(manifest), path, preflight_only=preflight_only)

    def test_manifest_allows_same_dates_for_distinct_activity_ids(self):
        fixture = Path(__file__).resolve().parents[1] / "examples"
        manifest = ("series_id,observations_csv,checkpoints_csv\n"
                    "first,first.csv,first-targets.csv\nsecond,second.csv,second-targets.csv\n")
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            for label in ("first", "second"):
                for source, target in (
                    ("evidence-fictional.csv", f"{label}.csv"),
                    ("evidence-checkpoints.csv", f"{label}-targets.csv"),
                ):
                    lines = (fixture / source).read_text().splitlines()
                    id_column = "activity_id" if source == "evidence-fictional.csv" else "target_id"
                    index = lines[0].split(",").index(id_column)
                    rows = [r.split(",") for r in lines[1:]]
                    for row in rows:
                        row[index] = f"{label}-{row[index]}"
                    data = [lines[0], *(",".join(row) for row in rows)]
                    (path / target).write_text("\n".join(data) + "\n")
            result = run_pilot(StringIO(manifest), path, preflight_only=True)
            self.assertEqual(result["preflight"]["series"], 2)
            self.assertEqual(result["preflight"]["ready_for_replay"], 4)

    def test_frozen_revision_detects_changes_to_either_input_before_scoring(self):
        fixture = Path(__file__).resolve().parents[1] / "examples"
        manifest = "series_id,observations_csv,checkpoints_csv\ndemo,obs.csv,targets.csv\n"
        files = {k: (fixture / name).read_bytes() for k, name in (
            ("obs.csv", "evidence-fictional.csv"),
            ("targets.csv", "evidence-checkpoints.csv"),
        )}
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            for name, content in files.items():
                (base / name).write_bytes(content)
            frozen = run_pilot(StringIO(manifest), base, preflight_only=True)["input_revision"]
            self.assertRegex(frozen, r"^[0-9a-f]{64}$")
            scored = run_pilot(StringIO(manifest), base, expected_input_revision=frozen)
            self.assertEqual(scored["input_revision"], frozen)
            self.assertEqual(scored["pilot"]["paired_scored"], 2)
            for name, content in files.items():
                with self.subTest(name=name), patch(
                    "replay_pilot.replay_series", side_effect=AssertionError("forecast executed")
                ):
                    # Simulate an otherwise valid changed file; detect any byte revision.
                    path = base / name
                    path.write_bytes(content + b"\n")
                    with self.assertRaisesRegex(ValueError, "no longer match"):
                        run_pilot(StringIO(manifest), base, expected_input_revision=frozen)
                    path.write_bytes(content)

    def test_malformed_expected_revision_rejects_before_file_reads(self):
        with self.assertRaisesRegex(ValueError, "lowercase SHA-256"):
            run_pilot(StringIO(""), Path("."), expected_input_revision="typo")
