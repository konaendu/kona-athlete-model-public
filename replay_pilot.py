"""Run a frozen, local multi-athlete cycling replay without publishing results."""
import argparse
import csv
from fractions import Fraction
import hashlib
import io
import json
import re
from pathlib import Path

from evidence_replay import preflight, read_observations
from replay_series import MODELS, read_manifest, replay_series

MIN_SERIES = 3
MIN_SCORED_PER_SERIES = 4
MIN_COVERAGE = Fraction(3, 4)


def coverage_shortfalls(counts, proposed):
    insufficient = []
    if len(counts) < MIN_SERIES:
        insufficient.append("fewer_than_three_independent_series")
    if any(n < MIN_SCORED_PER_SERIES for n in counts):
        insufficient.append("fewer_than_four_scored_checkpoints_in_a_series")
    if not proposed or Fraction(sum(counts), proposed) < MIN_COVERAGE:
        insufficient.append("scored_coverage_below_75_percent")
    return insufficient


def summarize_preflight(series):
    proposed = sum(r["proposed"] for r in series)
    counts = [r["ready_for_replay"] for r in series]
    gaps = coverage_shortfalls(counts, proposed)
    labels = {
        "fewer_than_four_scored_checkpoints_in_a_series":
            "fewer_than_four_ready_checkpoints_in_a_series",
        "scored_coverage_below_75_percent": "ready_coverage_below_75_percent",
    }
    return {
        "status": "insufficient" if gaps else "ready_for_replay",
        "reasons": [labels.get(gap, gap) for gap in gaps], "series": len(series), "proposed": proposed,
        "ready_for_replay": sum(counts), "abstained": proposed - sum(counts),
    }


def preflight_series(observations, targets):
    checkpoints = [preflight(observations, day, identity) for day, identity in targets]
    ready = sum(x["status"] == "ready_for_replay" for x in checkpoints)
    return {"proposed": len(checkpoints), "ready_for_replay": ready,
            "abstained": len(checkpoints) - ready, "checkpoints": checkpoints}


def summarize_pilot(series):
    """Use the same checkpoints for every model; count losses and abstentions."""
    series = tuple(series)
    scored = [r for r in series if r["paired_scored"]]
    count = sum(r["paired_scored"] for r in series)
    proposed = sum(r["proposed"] for r in series)
    passes = sum(r["passed_checkpoint_gate"] for r in series)

    # Do not round aggregate errors before comparing them.
    def errors(result):
        return [x for x in result["checkpoints"] if x["status"] in {"pass", "fail"}]

    def means(paired):
        return {
            name: sum(abs(Fraction(str(x["predicted_w"][name]))
                          - Fraction(str(x["actual_w"]))) for x in paired)
            / len(paired) if paired else None for name in MODELS
        }

    def beats_baselines(mae):
        return mae["ordinary_aware"] is not None and all(
            mae["ordinary_aware"] < mae[name]
            for name in ("last_benchmark", "recent_mean")
        )

    paired_mae = means([x for r in series for x in errors(r)])
    series_wins = sum(beats_baselines(means(errors(r))) for r in scored)
    insufficient = coverage_shortfalls(
        [r["paired_scored"] for r in series], proposed)
    failures = []
    if not insufficient:
        if not beats_baselines(paired_mae):
            failures.append("pooled_error_did_not_beat_both_baselines")
        if 3 * series_wins < 2 * len(series):
            failures.append("fewer_than_two_thirds_of_series_beat_both_baselines")
        if 2 * passes <= count:
            failures.append("no_majority_of_checkpoint_passes")

    return {
        "status": "insufficient" if insufficient else "fail" if failures else "pass",
        "reasons": insufficient or failures,
        "series": len(series),
        "series_beating_both_baselines": series_wins,
        "proposed": proposed,
        "paired_scored": count,
        "passed_checkpoint_gate": passes,
        "failed_checkpoint_gate": count - passes,
        "abstained": proposed - count,
        "paired_mae_w": {k: round(float(v), 4) if v is not None else None
                         for k, v in paired_mae.items()},
    }


def summarize_ordinary_exposure(results, *, preflight_only=False):
    """Report ordinary-evidence coverage separately from the frozen pilot gate."""
    checkpoints = [x for r in results for x in r["checkpoints"]]
    ready = {"ready_for_replay"} if preflight_only else {"pass", "fail"}
    eligible = [x for x in checkpoints
                if x["status"] in ready and x["eligible_prior_ordinary"] > 0]
    report = {"ready_with_eligible_ordinary": len(eligible)}
    if preflight_only:
        return report

    exposed = [x for x in eligible if x["ordinary_days_used"] > 0]
    report.update({
        "paired_scored_using_ordinary": len(exposed),
        "status": "descriptive_only" if exposed else "uninformative_no_exposure",
        "paired_mae_w": {
            name: round(float(sum(abs(Fraction(str(x["predicted_w"][name]))
                                      - Fraction(str(x["actual_w"]))) for x in exposed)
                              / len(exposed)), 4) if exposed else None
            for name in ("ordinary_aware", "benchmark_only")
        },
    })
    return report


def run_pilot(stream, base_directory, *, preflight_only=False, expected_input_revision=None):
    """One manifest row per independently verified, consented athlete series."""
    if expected_input_revision is not None and not re.fullmatch(
            r"[0-9a-f]{64}", expected_input_revision):
        raise ValueError("Expected input revision must be a lowercase SHA-256 digest.")
    reader = csv.DictReader(stream)
    if reader.fieldnames != ["series_id", "observations_csv", "checkpoints_csv"]:
        raise ValueError("Pilot headers must be series_id,observations_csv,checkpoints_csv.")
    prepared = {}
    input_members = []
    seen = set()
    seen_activity_ids = set()
    for row in reader:
        line = reader.line_num
        if None in row or any(not v or not v.strip() for v in row.values()):
            raise ValueError(f"Invalid pilot row {line}.")
        label = row["series_id"].strip()
        if label in prepared:
            raise ValueError(f"Duplicate series ID on pilot row {line}.")
        try:
            case = base_directory / row["observations_csv"].strip()
            roster = base_directory / row["checkpoints_csv"].strip()
            # Reject identical copies and semantically identical files even if
            # the input rows were reordered. This is not an identity resolver.
            # Hash the same bytes we parse, not a second read after validation.
            case_bytes = case.read_bytes()
            observations = tuple(read_observations(
                io.StringIO(case_bytes.decode("utf-8-sig"), newline="")))
            identity = hashlib.sha256(
                repr(sorted(map(repr, set(observations)))).encode("utf-8")
            ).digest()
            if identity in seen:
                raise ValueError("Duplicate observation series.")
            seen.add(identity)
            activity_ids = {observation.activity_id for observation in observations}
            if not seen_activity_ids.isdisjoint(activity_ids):
                raise ValueError("Activity ID appears in multiple series.")
            seen_activity_ids.update(activity_ids)
            roster_bytes = roster.read_bytes()
            targets = read_manifest(io.StringIO(roster_bytes.decode("utf-8-sig"), newline=""))
            prepared[label] = (observations, targets)
            input_members.append([label, hashlib.sha256(case_bytes).hexdigest(),
                                  hashlib.sha256(roster_bytes).hexdigest()])
        except (OSError, ValueError, csv.Error) as exc:
            message = "Unable to read local CSV." if isinstance(exc, OSError) else str(exc)
            raise ValueError(f"Pilot row {line}: {message}") from None
    if not prepared:
        raise ValueError("Pilot manifest has no series.")
    revision = hashlib.sha256(json.dumps(
        ["kona-pilot-input-v1", input_members], separators=(",", ":"), ensure_ascii=True
    ).encode("ascii")).hexdigest()
    if expected_input_revision is not None and revision != expected_input_revision:
        raise ValueError("Pilot inputs no longer match the frozen input revision.")

    # Validate the entire manifest before evaluating any series.
    evaluate = preflight_series if preflight_only else replay_series
    results = {label: evaluate(*inputs) for label, inputs in prepared.items()}
    diagnostic = summarize_ordinary_exposure(
        results.values(), preflight_only=preflight_only)
    if preflight_only:
        return {"preflight": summarize_preflight(tuple(results.values())),
                "results_by_series": results, "ordinary_exposure": diagnostic,
                "input_revision": revision}
    return {"pilot": summarize_pilot(results.values()), "results_by_series": results,
            "ordinary_exposure": diagnostic, "input_revision": revision}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pilot_manifest", type=Path)
    parser.add_argument("--preflight", action="store_true",
                        help="Check coverage without fitting forecasts or printing power.")
    parser.add_argument("--expect-input-revision", metavar="SHA256",
                        help="Reject changed observations or checkpoint roster before scoring.")
    args = parser.parse_args()
    try:
        with args.pilot_manifest.open(encoding="utf-8-sig", newline="") as stream:
            report = run_pilot(stream, args.pilot_manifest.resolve().parent,
                               preflight_only=args.preflight,
                               expected_input_revision=args.expect_input_revision)
    except (OSError, ValueError, csv.Error) as exc:
        parser.error("Unable to read local pilot manifest." if isinstance(exc, OSError)
                     else str(exc))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
