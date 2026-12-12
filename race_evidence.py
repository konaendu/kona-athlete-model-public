"""Fictional finish-goal evidence review. No calibrated race model exists."""
from datetime import date
from math import isfinite

SPLITS = ("swim", "t1", "bike", "t2", "run")
CUTOFF = "2026-12-11"
EVENT = dict(owner="full-demo", date="2027-12-12", race_class="full triathlon",
             course="Bay loop", conditions="calm, mild", schedule="usual work week")
RESULT = dict(owner=EVENT["owner"], date="2026-12-06", known="2026-12-07",
              race_class="full triathlon", course="Bay loop", conditions="calm, mild",
              source="Fictional race timing and coach notes", unit="minutes",
              finish=840, splits=dict(swim=90, t1=10, bike=420, t2=10, run=310),
              stops="No unscheduled stops", mechanical=False,
              fueling="Practised routine", pacing="Even bike effort")
WEEKS = [
    dict(owner=EVENT["owner"], date=day, known=day, schedule="usual work week",
         source="Fictional athlete report and device log", available=available,
         completed=done, unit="minutes")
    for day, available, done in [
        ("2026-10-04", 480, 450), ("2026-10-11", 540, None), ("2026-10-18", 510, 470)
    ]
]


def duration(value):
    return type(value) in (float, int) and isfinite(value) and value > 0


def stamp(minutes):
    hours, remaining = divmod(minutes, 60)
    return f"{hours}:{remaining:02}"


def available(row, event, cutoff):
    if row.get("owner") != event["owner"] or not row.get("date") or not row.get("known"):
        return False
    return date.fromisoformat(row["date"]) <= date.fromisoformat(row["known"]) <= date.fromisoformat(cutoff)


def comparison(row, event):
    if row.get("race_class") != event["race_class"]:
        return "Outside this race class. No transfer across distances."
    if row.get("mechanical"):
        return "A mechanical affected the result. Review the recorded stop."
    if row.get("course") and row["course"] != event["course"]:
        return "The course differs. A direct time comparison is unsupported."
    if row.get("conditions") and row["conditions"] != event["conditions"]:
        return "Conditions differ. Review a rehearsal in similar conditions."
    if (not all(row.get(k) for k in ("source","course","conditions","stops","fueling","pacing"))
            or row.get("mechanical") is not False or row.get("unit") != "minutes"
            or not duration(row.get("finish")) or not isinstance(row.get("splits"),dict)
            or not all(duration(row["splits"].get(s)) for s in SPLITS)
            or sum(row["splits"][s] for s in SPLITS) != row["finish"]):
        return "Incomplete timing or execution context. Verify the original result."
    if row["stops"] != "No unscheduled stops":
        return "Review unscheduled stops before comparing elapsed times."
    return None


def evidence(event, cutoff, results, weeks):
    """No goal input. Report observations known at cutoff, never infer future times."""
    if date.fromisoformat(event["date"]) <= date.fromisoformat(cutoff):
        raise ValueError("Review a future race date.")
    known = sorted((r for r in results if available(r,event,cutoff)), key=lambda r:r["date"], reverse=True)
    exclusions, anchor = [], None
    for row in known:
        reason = comparison(row,event)
        if reason:
            exclusions.append(reason)
        elif anchor is None:
            anchor = dict(date=row["date"], finish=row["finish"], source=row["source"],
                          splits=dict(row["splits"]), unit=row["unit"], known=row["known"])
    observations = [dict(w) for w in weeks if available(w,event,cutoff) and w.get("source")
                    and w.get("schedule") == event["schedule"] and w.get("unit") == "minutes"]
    if anchor:
        next_step = "Review one comparable off-bike run after a documented sustained ride, with the same fueling and conditions."
    elif exclusions:
        next_step = "Check the original splits, course and stops with the athlete before selecting a comparable result."
    else:
        next_step = "Find one dated same-distance race or comparable rehearsal with splits and execution notes."
    # The same abstention applies to the finish, all legs, transitions and interval.
    scenarios = []
    for name, origin in [
        ("Race today", "No matched current rehearsal"),
        ("Planned block fits", "Coach scenario only"),
        ("Work limits training", "Hypothetical time change"),
    ]:
        scenarios.append(dict(name=name, provenance=origin, finish=None,
                              lower=None, upper=None, splits={s:None for s in SPLITS}))
    return dict(cutoff=cutoff, event=dict(event), last_comparable=anchor, exclusions=exclusions,
                weeks=observations, achievable_time=None, completion_estimate=None,
                scenarios=scenarios, next_step=next_step, current_capability=None)


def describe_goal(review, requested):
    """A goal changes only the descriptive comparison with observed history."""
    if type(requested) is not int or requested <= 0:
        raise ValueError("Use positive whole minutes.")
    anchor = review["last_comparable"]
    gap = anchor["finish"] - requested if anchor else None
    statement = f"{stamp(requested)} is a goal; current evidence does not support it for this race date."
    if gap is None:
        difference = "No comparable finish to quantify the gap."
    elif gap == 0:
        difference = "The goal matches a past result. A repeat is unestimated."
    else:
        difference = f"{stamp(abs(gap))} {'faster' if gap>0 else 'slower'} than the last comparable finish."
    return dict(statement=statement, difference=difference)


def examples():
    cases = []
    for title, rows in [
        ("Same course", [RESULT]),
        ("Mechanical", [dict(RESULT,mechanical=True)]),
        ("Different course", [dict(RESULT,course="Mountain loop")]),
        ("Thin context", [dict(RESULT,fueling=None)]),
        ("Different race class", [dict(RESULT,race_class="70.3")]),
        ("No records", []),
    ]:
        report = evidence(EVENT,CUTOFF,rows,WEEKS if rows else [])
        cases.append(dict(label=title, review=report,
                          goals={stamp(m):describe_goal(report,m) for m in (540,660,780)}))
    return cases
