"""Experimental one-athlete, one-protocol effort model; no external services."""
import argparse
from dataclasses import dataclass
from datetime import date
import json
import math
from statistics import mean

# Experimental guardrail, not a physiological limit.
ORDINARY_REVIEW_FRACTION = 0.15
ORDINARY_DAILY_WEIGHT = 0.15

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

def _fit(anchors, ordinary, as_of):
    """Ridge-regularized line, with one-sided ordinary-effort residuals."""
    unit = anchors[-1].value
    x = [(e.day - as_of).days / 42 for e in anchors]
    y = [e.value / unit for e in anchors]
    x_bar, y_bar = mean(x), mean(y)
    slope = sum((a - x_bar) * (b - y_bar) for a, b in zip(x, y)) / (
        0.4 + sum((a - x_bar) ** 2 for a in x))
    intercept = y_bar - slope * x_bar
    if not ordinary:
        return intercept, slope
    points = list(zip(x, y, [1.0] * len(x), [False] * len(x)))
    points.extend(((e.day - as_of).days / 42, e.value / unit,
                   ORDINARY_DAILY_WEIGHT, True) for e in ordinary)
    # Fixed step depends on anchors and the maximum 42 ordinary days, not on
    # counts of easy workouts. Nonbinding observations have zero gradient.
    step = 0.24 / (1 + 42 * ORDINARY_DAILY_WEIGHT / len(anchors))
    for _ in range(1800):
        gi, gs = 0.0, 0.4 * slope
        for xx, yy, weight, one_sided in points:
            residual = intercept + slope * xx - yy
            if one_sided and residual >= 0:
                continue
            gi += weight * residual
            gs += weight * xx * residual
        intercept -= step * gi / len(anchors)
        slope -= step * gs / len(anchors)
    return intercept, slope

def predict(efforts, as_of, include_ordinary=True):
    """Predict at the start of as_of; same-day observations are not available."""
    eligible = sorted((e for e in efforts if e.available_on < as_of and
                       0 < (as_of - e.day).days <= 42),
                      key=lambda e: (e.day, e.source))
    anchors = [e for e in eligible if e.kind == "benchmark"]
    ordinary = [e for e in eligible if e.kind == "ordinary"]
    raw_best = max((e for e in ordinary if (as_of - e.day).days <= 14),
                   key=lambda e: e.value, default=None)
    evidence = {"recent_observed_best": raw_best.value if raw_best else None,
                "observed_best_source": raw_best.source if raw_best else None,
                "observed_best_is_unverified": raw_best is not None}
    if len(anchors) < 3:
        return {"forecast": None, "reason": "Fewer than three recent comparable benchmarks",
                **evidence}
    unit = anchors[-1].value
    b0, b1 = _fit(anchors, [], as_of)
    review, by_day = [], {}
    if include_ordinary:
        for e in ordinary:
            expected = (b0 + b1 * ((e.day - as_of).days / 42)) * unit
            if expected <= 0 or e.value > expected * (1 + ORDINARY_REVIEW_FRACTION):
                review.append({"source": e.source, "day": e.day.isoformat(),
                               "observed": e.value, "benchmark_trend": round(expected, 4),
                               "reason": "High relative to benchmark trend; verify before use"})
                continue
            if e.day not in by_day or e.value > by_day[e.day].value:
                by_day[e.day] = e
    intercept, _ = _fit(anchors, list(by_day.values()), as_of)
    return {"forecast": round(intercept * unit, 4),
            "benchmark_only_forecast": round(b0 * unit, 4),
            "last_benchmark": unit, "recent_average": round(mean(e.value for e in anchors[-3:]), 4),
            "benchmark_count": len(anchors), "ordinary_days_used": len(by_day),
            "ordinary_review_required": review, **evidence}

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
                       "last_benchmark": model["last_benchmark"],
                       "recent_average": model["recent_average"]})
    return {"scored_checkpoints": len(scores), "absolute_error": {
        k: round(sum(abs(s[k] - s["actual"]) for s in scores) / len(scores), 4) if scores else None
        for k in ("ordinary_aware", "benchmarks_only", "last_benchmark", "recent_average")}, "checkpoints": scores}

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
