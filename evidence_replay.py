"""Local, offline replay of a curated 20-minute cycling benchmark CSV."""
import argparse
from collections import Counter, defaultdict
import csv
from dataclasses import dataclass
from datetime import date
import json
import math

from checkpoint import score_prepared
from model import Effort

FIELDS = (
    "activity_id", "day", "available_on", "duration_s", "watts", "evidence",
    "meter", "setup", "protocol", "conditions",
)


@dataclass(frozen=True)
class Observation:
    activity_id: str
    day: date
    available_on: date
    duration_s: int
    watts: float
    evidence: str
    context: tuple[str, ...]

    @property
    def signature(self):
        return self.day, self.duration_s, self.watts, self.evidence, self.context

    def as_effort(self):
        return Effort(self.day, self.available_on, self.watts,
                      self.evidence, self.activity_id)


def read_observations(stream):
    reader = csv.DictReader(stream)
    if (reader.fieldnames is None or len(reader.fieldnames) != len(FIELDS)
            or set(reader.fieldnames) != set(FIELDS)):
        raise ValueError("CSV headers do not match the documented schema.")
    rows = []
    for row in reader:
        try:
            if None in row or any(v is None for v in row.values()):
                raise ValueError
            day, available = (date.fromisoformat(row[k]) for k in ("day", "available_on"))
            duration, watts = int(row["duration_s"]), float(row["watts"])
            identity = row["activity_id"].strip()
            evidence = row["evidence"].strip()
            if (not identity or available < day or duration <= 0
                    or not math.isfinite(watts) or watts <= 0
                    or evidence not in {"benchmark", "ordinary", "unverified"}):
                raise ValueError
            context = tuple(row[k].strip() for k in FIELDS[-4:])
            rows.append(Observation(identity, day, available, duration, watts,
                                    evidence, context))
        except (ValueError, OverflowError):
            raise ValueError(f"Invalid observation on CSV line {reader.line_num}.") from None
    return rows


def prepare(rows, target_day, target_id):
    """Reconcile visible data once for both preflight and scored replay."""
    counts = Counter()

    def abstain(reason):
        return None, (), counts, reason

    rows = tuple(rows)
    targets = [r for r in rows if r.activity_id == target_id]
    if not targets:
        return abstain("Target activity not found")
    if len({r.signature for r in targets}) != 1:
        return abstain("Target has conflicting copies")
    target = min(targets, key=lambda r: r.available_on)
    if (target.day != target_day or target.duration_s != 1200
            or target.evidence != "benchmark" or not all(target.context)):
        return abstain("Target is not a confirmed 20-minute benchmark in known context")

    visible = defaultdict(list)
    for row in rows:
        if row.activity_id == target_id:
            continue
        age = (target_day - row.day).days
        if age <= 0:
            continue
        if row.available_on >= target_day:
            counts["not_available_at_cutoff"] += 1
        else:
            visible[row.activity_id].append(row)

    eligible = []
    for copies in visible.values():
        # Ignore identities with no visible candidate in the window. For
        # candidates, older visible copies still participate in reconciliation.
        if not any((target_day - r.day).days <= 42 for r in copies):
            counts["outside_42_day_window"] += len(copies)
            continue
        if len({r.signature for r in copies}) != 1:
            counts["conflicting_activity_rows"] += len(copies)
            continue
        row = min(copies, key=lambda r: r.available_on)
        counts["duplicate_copies"] += len(copies) - 1
        if row.evidence == "unverified":
            counts["unverified_effort"] += 1
        elif row.duration_s != 1200:
            counts["different_duration"] += 1
        elif not all(row.context):
            counts["unknown_context"] += 1
        elif row.context != target.context:
            counts["different_context"] += 1
        else:
            eligible.append(row)

    benchmark_days = Counter(row.day for row in eligible if row.evidence == "benchmark")
    selected = []
    for row in eligible:
        if benchmark_days[row.day] > 1:
            counts["ambiguous_benchmark_day"] += 1
        else:
            selected.append(row.as_effort())

    return target, selected, counts, None


def evidence_counts(selected, counts):
    return {"eligible_prior_benchmarks": sum(e.kind == "benchmark" for e in selected),
            "eligible_prior_ordinary": sum(e.kind == "ordinary" for e in selected),
            "prior_exclusions": {k: v for k, v in sorted(counts.items()) if v}}


def preflight(rows, target_day, target_id):
    """Report readiness without fitting a forecast or displaying power."""
    _, selected, counts, reason = prepare(rows, target_day, target_id)
    evidence = evidence_counts(selected, counts)
    if reason is None and evidence["eligible_prior_benchmarks"] < 3:
        reason = "Fewer than three recent comparable benchmarks"
    return {"target_day": target_day.isoformat(),
            "status": "abstain" if reason else "ready_for_replay",
            **({"reason": reason} if reason else {}), **evidence}


def replay(rows, target_day, target_id):
    """Score a predeclared target; chronology gates precede prior deduplication."""
    target, selected, counts, reason = prepare(rows, target_day, target_id)
    result = ({"target_day": target_day.isoformat(), "status": "abstain", "reason": reason}
              if reason else score_prepared(selected, target_day, target.as_effort()))
    return {**result, **evidence_counts(selected, counts)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", help="One athlete's curated local CSV, or the fictional example")
    parser.add_argument("--target-day", required=True, type=date.fromisoformat)
    parser.add_argument("--target-id", required=True)
    args = parser.parse_args()
    try:
        with open(args.case, encoding="utf-8-sig", newline="") as stream:
            result = replay(read_observations(stream), args.target_day, args.target_id)
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc) if isinstance(exc, ValueError) else "Unable to read the local CSV.")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
