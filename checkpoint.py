"""Score one preselected 20-minute cycling checkpoint on fictional data."""
import argparse
from datetime import date
import json
from math import isclose

from model import predict, read_case


def score_checkpoint(raw, target_day):
    protocol = raw.get("protocol", {})
    if protocol.get("metric") != "watts" or protocol.get("duration_s") != 1200:
        raise ValueError("This checkpoint requires a 1200-second cycling power protocol.")
    efforts = read_case(raw)
    target = next((e for e in efforts if e.day == target_day and e.kind == "benchmark"), None)
    return score_prepared(efforts, target_day, target)


def score_prepared(efforts, target_day, target):
    """Shared scorer; callers must reconcile eligibility and duplicates first."""
    result = {"target_day": target_day.isoformat()}
    if target is None:
        return {**result, "status": "abstain", "reason": "No documented target benchmark"}
    # Freeze inputs at the start of the target day. Neither the held-out result
    # nor any later observation is passed into the forecast.
    prior = [e for e in efforts if e.day < target_day and e.available_on < target_day]
    forecast = predict(prior, target_day)
    if forecast["forecast"] is None:
        return {**result, "status": "abstain", "reason": forecast["reason"]}
    values = {
        "ordinary_aware": forecast["forecast"],
        "benchmark_only": forecast["benchmark_only_forecast"],
        "last_benchmark": forecast["last_benchmark"],
        "recent_mean": forecast["recent_average"],
    }
    errors = {name: abs(value - target.value) for name, value in values.items()}
    tolerance = max(5.0, 0.02 * target.value)
    error = errors["ordinary_aware"]
    wins = all(error < errors[name] and not isclose(error, errors[name], rel_tol=0.0, abs_tol=0.00005)
               for name in ("last_benchmark", "recent_mean"))
    return {
        **result, "status": "pass" if wins and error <= tolerance else "fail",
        "actual_w": target.value, "predicted_w": values,
        "absolute_error_w": {name: round(value, 4) for name, value in errors.items()},
        "tolerance_w": round(tolerance, 4),
        "prior_benchmarks": forecast["benchmark_count"],
        "ordinary_days_used": forecast["ordinary_days_used"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", help="Fictional 20-minute cycling power case")
    parser.add_argument("--target-day", type=date.fromisoformat, required=True)
    args = parser.parse_args()
    with open(args.case, encoding="utf-8") as stream:
        result = score_checkpoint(json.load(stream), args.target_day)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
