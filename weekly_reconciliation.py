"""Reconcile verified recordings against one selected week. Never score fitness."""
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo


def reconcile_week(plan, snapshot, links, *, prior=None, skipped=()):
    """Links map a verified trace ID to a plan slot, including a confirmed reschedule.

    An overlapping file can only keep an earlier match if the identical trace was
    previously verified for this exact plan, owner and time zone. No automatic
    choice between ambiguous recordings. Nothing is persisted.
    """
    start = date.fromisoformat(plan["week"])
    if start.weekday() != 0 or plan["athlete_id"] != snapshot["athlete_id"]:
        raise ValueError("Use the same athlete and a Monday week start.")
    end = start + timedelta(days=6)
    checked = datetime.fromisoformat(snapshot["scanned_at"]).astimezone(ZoneInfo(snapshot["timezone"])).date()

    def in_week(day):
        return start <= date.fromisoformat(day) <= end

    slots = {}
    for slot in plan["slots"]:
        if (slot["id"] in slots or not in_week(slot["date"]) or not slot["sport"]
                or type(slot["minutes"]) is not int or slot["minutes"] <= 0):
            raise ValueError("Invalid dated plan slot.")
        slots[slot["id"]] = dict(slot, logged_seconds=0, skipped_minutes=0)
    if not slots:
        raise ValueError("No selected calendar for this week.")
    if prior and (prior["plan"] != plan or prior["timezone"] != snapshot["timezone"]):
        raise ValueError("Previous verification belongs to a different plan or time zone.")
    previous = prior["verified"] if prior else {}
    verified, held, unlinked = {}, [], []
    for row in snapshot["records"]:
        if row["kind"] != "trace" or not in_week(row["date"]) or date.fromisoformat(row["date"]) > checked:
            continue
        key = row["trace_id"]
        target = links.get(key)
        if not row["counted"] and not (target and previous.get(key) == target and row.get("review")):
            held.append(key)
            continue
        if not target:
            unlinked.append(key)
            continue
        if target not in slots or row["sport"] != slots[target]["sport"] or key in verified:
            raise ValueError("Review the trace identity, sport and plan link.")
        verified[key] = target
        slots[target]["logged_seconds"] += row["seconds"]
    for entry in skipped:
        slot = slots.get(entry["slot"])
        if (not slot or entry.get("athlete_id") != plan["athlete_id"]
                or entry.get("week") != plan["week"] or entry.get("confirmed") is not True
                or entry.get("speaker") != "athlete" or not entry.get("reason")
                or not entry.get("reported") or not date.fromisoformat(slot["date"]) <= date.fromisoformat(entry["reported"]) <= checked
                or type(entry.get("minutes")) is not int or entry["minutes"] <= 0
                or slot["skipped_minutes"] or slot["logged_seconds"]+entry["minutes"]*60 > slot["minutes"]*60):
            raise ValueError("A dated athlete confirmation must match the remaining plan.")
        slot["skipped_minutes"] = entry["minutes"]
        slot["confirmation"] = dict(entry)
    for slot in slots.values():
        # Extra time in a different session cannot explain an absent log.
        remaining = (slot["minutes"]-slot["skipped_minutes"])*60 - slot["logged_seconds"]
        slot["unresolved_seconds"] = max(0, remaining)
    planned = sum(s["minutes"] for s in slots.values())
    logged = sum(s["logged_seconds"] for s in slots.values()) / 60
    unresolved = sum(s["unresolved_seconds"] for s in slots.values()) / 60
    confirmed = sum(s["skipped_minutes"] for s in slots.values())
    message = f"{logged:g} min logged"
    if unresolved:
        message += f"; {unresolved:g} min not yet reconciled"
    if confirmed:
        message += f". Athlete confirmed {confirmed} min skipped."
    if held:
        message += f" · {len(held)} held for review"
    return dict(plan=dict(plan, slots=[dict(x) for x in plan["slots"]]), timezone=snapshot["timezone"],
                planned=planned, logged=logged, unresolved=unresolved, confirmed_skipped=confirmed,
                slots=slots, verified=verified, held=held, unlinked=unlinked,
                issues=snapshot["issues"], message=message, race_pace_update=None)
