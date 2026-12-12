"""Synthetic intermediate records only. No FIT decoder, account access or uploads."""
from datetime import datetime
from cycling_decision import day, number, token


PROTOCOL = "90 min at 150 W on trainer A, then 30 min on loop A. Same fueling and cooling."
SPORT = {"cycling": "bike", "swimming": "swim", "running": "run"}


def activity_index(records, cutoff):
    """Match explicit plan IDs. An external copy ID is stronger than same-day similarity."""
    seen, by_plan, duplicates = {}, {}, 0
    for raw in records:
        if raw["kind"] != "completed":
            raise ValueError("Keep planned sessions separate from recordings.")
        timestamp = datetime.fromisoformat(raw["local_start"])
        if timestamp.utcoffset() is None:
            raise ValueError("Include the athlete’s local UTC offset.")
        observed = timestamp.date()
        available = day(raw["known_on"], "availability")
        if available < observed:
            raise ValueError("Recording unavailable before activity.")
        if available > cutoff:
            continue
        unit = raw["unit"]
        if unit not in ("s", "min") or raw["sport"] not in SPORT:
            raise ValueError("Unknown activity unit or sport.")
        seconds = number(raw["duration"], "duration", 1, 86400) * (60 if unit == "min" else 1)
        if seconds > 86400:
            raise ValueError("Invalid duration.")
        key = token(raw["recording_id"], "recording ID")
        link = token(raw["plan_id"], "planned session ID")
        evidence = dict(plan_id=link, date=str(observed), sport=SPORT[raw["sport"]], seconds=seconds)
        source = dict(name=token(raw["source"], "source"), unit=unit, date=str(available))
        if key in seen:
            if evidence != seen[key]:
                raise ValueError("Conflicting recording copies need review.")
            duplicates += 1
            by_plan[link]["sources"].append(source)
            continue
        if link in by_plan:
            raise ValueError("Multiple recordings for a session need manual review.")
        seen[key] = evidence
        by_plan[link] = dict(**evidence, sources=[source])
    return by_plan, duplicates


def qualified_tests(records, cutoff, recordings=None):
    """The checkpoint compares two measured run laps after the same bike preload."""
    tests = []
    seen = set()
    recorded = {}
    if recordings is not None:
        for session in recordings.values():
            first_seen = min(src["date"] for src in session["sources"])
            recorded.setdefault(session["date"], []).append((session["sport"], session["seconds"], first_seen))
    for row in records:
        observed = day(row["date"], "test date")
        available = day(row["known_on"], "test availability")
        if available < observed:
            raise ValueError("A test cannot be available before it happens.")
        if available > cutoff:
            continue
        if observed in seen:
            raise ValueError("Review duplicate test dates before comparing.")
        seen.add(observed)
        reason = ("Different protocol or conditions" if row.get("protocol") != PROTOCOL else
                  "Requires measured laps in s/km" if row.get("source_type") != "measured"
                  or row.get("unit") != "s/km" else None)
        if not reason and recordings is not None and row.get("requires_recordings", True):
            same_day = sorted((sport, seconds) for sport, seconds, known in recorded.get(str(observed), [])
                              if known <= str(available))
            if same_day != [("bike", 90*60), ("run", 30*60)]:
                reason = "Missing or unmatched recorded ride and run durations"
        delta = None
        if not reason:
            first, last = (number(row[k], k, 60, 1000) for k in ("first10", "last10"))
            delta = last - first
        tests.append(dict(date=str(observed), known_on=str(available), change=delta, reason=reason,
                          protocol=row["protocol"], source=row["source"], source_type=row["source_type"]))
    return sorted(tests, key=lambda x: x["date"])


def sample_exports(plans, cutoff):
    """Create stand-ins for post-decoding activity rows and analyzer exports."""
    activities = []
    for i, session in enumerate(plans):
        if day(session["date"], "day") > cutoff or session["id"] == "W22-3-run":
            continue
        # These are fixture values, never impute completion from a plan in an import.
        minutes = session["minutes"] - (5 if i % 11 == 1 and session["day"] != 5 else 0)
        if session["id"] == "W23-5-bike":
            minutes = 60  # Deliberately unmatched test below.
        item = dict(kind="completed", plan_id=session["id"], recording_id=f"demo-{i}",
                    sport={"bike":"cycling", "run":"running", "swim":"swimming"}[session["sport"]],
                    local_start=session["date"] + "T08:00:00-10:00", known_on=session["date"],
                    duration=minutes*60, unit="s", source="Garmin FIT")
        if session["day"] == 5 and session["sport"] == "run":
            item["local_start"] = session["date"] + "T11:00:00-10:00"
        activities.append(item)
        if i == 0:
            activities.append(dict(item, source="TrainingPeaks copy", duration=minutes, unit="min"))
    tests = [dict(date=d, known_on=d, protocol=PROTOCOL if valid else "60 min bike, hilly run",
                  unit="s/km", source_type="measured", source="Analyzer JSON · timed laps",
                  requires_recordings=d != "2026-06-13",  # pre-season analyzer baseline
                  first10=320, last10=320+gap)
             for d, gap, valid in (("2026-06-13", 27, True), ("2026-07-18", 25, True),
                                   ("2026-10-10", 21, True), ("2026-11-14", 20, True),
                                   ("2026-11-28", 6, False), ("2026-12-05", 18, True))]
    return activities, tests
