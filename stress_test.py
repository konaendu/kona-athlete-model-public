"""Fictional stress test. From the repository root: python3 stress_test.py."""
from datetime import date
import json
from pathlib import Path
from model import Effort, predict, read_case

root = Path(__file__).resolve().parent
case = read_case(json.loads((root / "examples/synthetic.json").read_text()))
target = date(2026, 2, 1)
day = date(2026, 1, 30)
baseline = predict(case, target)["forecast"]

def trial(value, kind):
    row = Effort(day, day, value, kind, "fictional-stress-effort")
    return predict(case + [row], target)

strong = trial(270, "ordinary")
unflagged = trial(500, "ordinary")
excluded = trial(500, "excluded")
print(json.dumps({
    "fictional_watts": {"baseline": baseline, "plausible_strong_effort": strong["forecast"],
                        "unflagged_spike": unflagged["forecast"], "excluded_spike": excluded["forecast"]},
    "pilot_checks": {"strong_effort_still_matters": strong["forecast"] > baseline,
                     "excluded_spike_changes_nothing": excluded["forecast"] == baseline,
                     "unverified_spike_moves_at_most_5w": abs(unflagged["forecast"] - baseline) <= 5,
                     "unverified_spike_is_flagged": bool(unflagged["ordinary_review_required"])},
    "flagged_evidence": unflagged["ordinary_review_required"],
    "note": "5 W is an example sensitivity budget, not a physiological limit."
}, indent=2))
