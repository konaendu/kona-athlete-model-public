"""Experimental one-athlete, one-protocol effort model; no external services."""
import argparse
from dataclasses import dataclass
from datetime import date
import json
import math

@dataclass(frozen=True)
class Effort:
    day: date
    available_on: date
    value: float
    kind: str
    source: str

def read_case(raw):
    if raw.get("schema_version") != 1 or raw.get("synthetic") is not True:
        raise ValueError("This starter only accepts synthetic cases.")
    protocol = raw["protocol"]
    if protocol["metric"] not in {"watts", "meters_per_second"} or protocol["duration_s"] <= 0:
        raise ValueError("Use a fixed positive duration, higher-is-better units and comparable context.")
    known = set()
    efforts = []
    for row in raw["efforts"]:
        if row["protocol_id"] != protocol["id"]:
            raise ValueError("Do not mix devices, units, protocols or contexts in one case.")
        source = row["source"]
        if not source or source in known:
            raise ValueError("Each observation needs a unique source id; reconcile duplicates upstream.")
        known.add(source)
        day = date.fromisoformat(row["day"])
        available = date.fromisoformat(row.get("available_on", row["day"]))
        value = float(row["value"])
        kind = row["kind"]
        if kind not in {"benchmark", "ordinary", "excluded"} or not math.isfinite(value) or value <= 0 or available < day:
            raise ValueError("Invalid observation.")
        efforts.append(Effort(day, available, value, kind, source))
    benchmarks = [e.day for e in efforts if e.kind == "benchmark"]
    if len(benchmarks) != len(set(benchmarks)):
        raise ValueError("Choose one benchmark per day before fitting.")
    return sorted(efforts, key=lambda e: (e.day, e.source))

def predict(efforts, as_of, include_ordinary=True):
    """Predict at the start of as_of; same-day observations are not available."""
    eligible = [e for e in efforts if e.available_on < as_of and 0 < (as_of - e.day).days <= 42]
    anchors = [e for e in eligible if e.kind == "benchmark"]
    ordinary = [e for e in eligible if e.kind == "ordinary"]
    floor = max((e for e in ordinary if (as_of - e.day).days <= 14),
                key=lambda e: e.value, default=None)
    if len(anchors) < 3:
        return {"forecast": None, "reason": "Fewer than three recent comparable benchmarks",
                "recent_observed_best": floor.value if floor else None,
                "observed_best_source": floor.source if floor else None}
    # A shrinkage trend over 42 days. The fit is anchored by verified tests.
    # An ordinary effort only applies a one-sided penalty if estimated capacity
    # on its own date falls below observed performance. It cannot pull a fit down.
    baseline = anchors[-1].value
    points = []
    by_day = {}
    for e in ordinary:
        by_day[e.day] = max(by_day.get(e.day, 0), e.value)
    for e in anchors:
        points.append(((e.day - as_of).days / 42, e.value / baseline, 1.0, False))
    if include_ordinary and by_day:
        weight = min(0.2, len(anchors) / (2 * len(by_day)))
        points.extend(((d - as_of).days / 42, v / baseline, weight, True) for d, v in by_day.items())
    intercept, slope = 1.0, 0.0
    for _ in range(500):
        gi, gs = 0.0, 0.4 * slope
        for x, y, w, one_sided in points:
            err = intercept + slope * x - y
            if one_sided and err >= 0:
                continue
            gi += w * err
            gs += w * x * err
        intercept -= 0.45 * gi / len(points)
        slope -= 0.45 * gs / len(points)
    return {"forecast": round(intercept * baseline, 4), "last_benchmark": baseline,
            "benchmark_count": len(anchors), "ordinary_days_used": len(by_day) if include_ordinary else 0,
            "recent_observed_best": floor.value if floor else None,
            "observed_best_source": floor.source if floor else None}

def backtest(efforts):
    """Rolling-origin evaluation; newly released labels cannot inform past runs."""
    scores = []
    for e in efforts:
        if e.kind != "benchmark":
            continue
        model = predict(efforts, e.day)
        if model["forecast"] is None:
            continue
        anchors_only = predict(efforts, e.day, include_ordinary=False)
        scores.append({"day": e.day.isoformat(), "actual": e.value,
                       "ordinary_aware": model["forecast"], "benchmarks_only": anchors_only["forecast"],
                       "last_benchmark": model["last_benchmark"]})
    return {"scored_checkpoints": len(scores), "absolute_error": {
        k: round(sum(abs(s[k] - s["actual"]) for s in scores) / len(scores), 4) if scores else None
        for k in ("ordinary_aware", "benchmarks_only", "last_benchmark")}, "checkpoints": scores}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("case")
    p.add_argument("--as-of", required=True, type=date.fromisoformat)
    args = p.parse_args()
    with open(args.case, encoding="utf-8") as stream:
        raw = json.load(stream)
    efforts = read_case(raw)
    print(json.dumps({"protocol": raw["protocol"], "as_of": args.as_of.isoformat(),
                      "estimate": predict(efforts, args.as_of),
                      "historical_replay": backtest([e for e in efforts if e.available_on < args.as_of]),
                      "warning": "Synthetic experiment, not validated. Not a training prescription."}, indent=2))

if __name__ == "__main__":
    main()
