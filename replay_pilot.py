"""Run a frozen, local multi-athlete cycling replay without publishing results."""
import argparse
import csv
from fractions import Fraction
import hashlib
import json
from pathlib import Path

from evidence_replay import read_observations
from replay_series import MODELS, read_manifest, replay_series

MIN_SERIES = 3
MIN_SCORED_PER_SERIES = 4
MIN_COVERAGE = Fraction(3, 4)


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
    insufficient = []
    if len(series) < MIN_SERIES:
        insufficient.append("fewer_than_three_independent_series")
    if any(r["paired_scored"] < MIN_SCORED_PER_SERIES for r in series):
        insufficient.append("fewer_than_four_scored_checkpoints_in_a_series")
    if not proposed or Fraction(count, proposed) < MIN_COVERAGE:
        insufficient.append("scored_coverage_below_75_percent")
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


def run_pilot(stream, base_directory):
    """One manifest row per independently verified, consented athlete series."""
    reader = csv.DictReader(stream)
    if reader.fieldnames != ["series_id", "observations_csv", "checkpoints_csv"]:
        raise ValueError("Pilot headers must be series_id,observations_csv,checkpoints_csv.")
    results = {}
    seen = set()
    for row in reader:
        line = reader.line_num
        if None in row or any(not v or not v.strip() for v in row.values()):
            raise ValueError(f"Invalid pilot row {line}.")
        label = row["series_id"].strip()
        if label in results:
            raise ValueError(f"Duplicate series ID on pilot row {line}.")
        try:
            case = base_directory / row["observations_csv"].strip()
            roster = base_directory / row["checkpoints_csv"].strip()
            # Reject identical copies and semantically identical files even if
            # the input rows were reordered. This is not an identity resolver.
            with case.open(encoding="utf-8-sig", newline="") as handle:
                observations = tuple(read_observations(handle))
            identity = hashlib.sha256(
                repr(sorted(map(repr, set(observations)))).encode("utf-8")
            ).digest()
            if identity in seen:
                raise ValueError("Duplicate observation series.")
            seen.add(identity)
            with roster.open(encoding="utf-8-sig", newline="") as handle:
                targets = read_manifest(handle)
            results[label] = replay_series(observations, targets)
        except (OSError, ValueError, csv.Error) as exc:
            message = "Unable to read local CSV." if isinstance(exc, OSError) else str(exc)
            raise ValueError(f"Pilot row {line}: {message}") from None
    if not results:
        raise ValueError("Pilot manifest has no series.")
    return {"pilot": summarize_pilot(results.values()), "results_by_series": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pilot_manifest", type=Path)
    args = parser.parse_args()
    try:
        with args.pilot_manifest.open(encoding="utf-8-sig", newline="") as stream:
            report = run_pilot(stream, args.pilot_manifest.resolve().parent)
    except (OSError, ValueError, csv.Error) as exc:
        parser.error("Unable to read local pilot manifest." if isinstance(exc, OSError)
                     else str(exc))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
