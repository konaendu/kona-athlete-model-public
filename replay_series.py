"""Score predeclared chronological checkpoints against paired baselines."""
import argparse
from collections import Counter
import csv
from datetime import date
import json
from statistics import mean

from evidence_replay import read_observations, replay

MODELS = ("ordinary_aware", "last_benchmark", "recent_mean", "benchmark_only")


def read_manifest(stream):
    reader = csv.DictReader(stream)
    if reader.fieldnames != ["target_day", "target_id"]:
        raise ValueError("Manifest headers must be target_day,target_id.")
    targets = []
    for row in reader:
        try:
            if None in row or not row["target_id"] or not row["target_id"].strip():
                raise ValueError
            targets.append((date.fromisoformat(row["target_day"]), row["target_id"].strip()))
        except (TypeError, ValueError):
            raise ValueError(f"Invalid checkpoint on manifest line {reader.line_num}.") from None
    return validate_targets(targets)


def validate_targets(targets):
    targets = tuple(targets)
    if not targets:
        raise ValueError("Manifest has no checkpoints.")
    if len({identity for _, identity in targets}) != len(targets):
        raise ValueError("Manifest repeats an activity ID.")
    if any(a[0] >= b[0] for a, b in zip(targets, targets[1:])):
        raise ValueError("Manifest days must be unique and strictly increasing.")
    return targets


def replay_series(rows, targets):
    """Walk forward on a frozen roster of checkpoints; never tune in this function."""
    targets = validate_targets(targets)
    rows = tuple(rows)
    outcomes = [replay(rows, day, identity) for day, identity in targets]
    paired = [x for x in outcomes if x["status"] in {"pass", "fail"}]
    skips = Counter(x["reason"] for x in outcomes if x["status"] == "abstain")
    return {
        "proposed": len(targets),
        "paired_scored": len(paired),
        "passed_checkpoint_gate": sum(x["status"] == "pass" for x in paired),
        "failed_checkpoint_gate": sum(x["status"] == "fail" for x in paired),
        "abstained": sum(skips.values()),
        "abstention_reasons": dict(sorted(skips.items())),
        "paired_mae_w": {
            name: round(mean(abs(x["predicted_w"][name] - x["actual_w"]) for x in paired), 4)
            if paired else None for name in MODELS
        },
        "checkpoints": outcomes,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", help="One athlete's local observation CSV")
    parser.add_argument("manifest", help="Frozen CSV of target days and activity IDs")
    args = parser.parse_args()
    try:
        with open(args.manifest, encoding="utf-8-sig", newline="") as stream:
            targets = read_manifest(stream)
        with open(args.case, encoding="utf-8-sig", newline="") as stream:
            result = replay_series(read_observations(stream), targets)
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc) if isinstance(exc, ValueError) else "Unable to read local CSV input.")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
