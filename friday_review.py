"""Coach-only synthetic Friday inputs. No account, transcript, approval or publisher."""
from datetime import date
from hashlib import sha256
import json

OWNER = "demo-703"
CALL = dict(athlete_id=OWNER, authorized=True, date="2026-12-11", source="Granola · example",
            items=[
                dict(confirmed=True, speaker="athlete", week="2026-12-14", key="total",
                     minutes=300, evidence="Maya confirmed five hours for 14–20 Dec."),
                dict(confirmed=True, speaker="athlete", week="2026-12-14", key="wednesday",
                     minutes=30, evidence="Maya confirmed a 30-minute window on Wed 16 Dec."),
                dict(confirmed=False, speaker="athlete", week=None, key="sunday",
                     minutes=60, evidence="An extra Sunday slot was mentioned without a date.")
            ])


def call_constraints(calls, owner, week, cutoff):
    # Use only confirmed, dated statements from the latest permitted structured sample.
    available = [c for c in calls if c.get("athlete_id") == owner and c.get("authorized") is True
                 and c.get("date") and date.fromisoformat(c["date"]) <= cutoff]
    if not available:
        return None
    call = max(available, key=lambda c:c["date"])
    limits, evidence, uncertain = {}, [], []
    for item in call["items"]:
        key = item.get("key")
        if (item.get("confirmed") is not True or item.get("speaker") != "athlete"
                or item.get("week") != week or key not in ("total", "wednesday")
                or not item.get("evidence") or type(item.get("minutes")) is not int or item["minutes"] < 0):
            uncertain.append("Confirm the date and availability of any extra slot. Excluded from the draft.")
            continue
        if key in limits:
            return None
        limits[key] = item["minutes"]
        evidence.append(item["evidence"])
    if set(limits) != {"total", "wednesday"}:
        return None
    return dict(source=call["source"], date=call["date"], week=week,
                limits=limits, evidence=evidence, unresolved=uncertain)


def propose(current, context):
    """Only shorten the preselected Wednesday ride. Never move volume to another day."""
    rows = [dict(r) for r in current]
    for r in rows:
        if r["day"] == 2 and r["sport"] == "bike":
            r["minutes"] = min(r["minutes"], context["limits"]["wednesday"])
    if sum(row["minutes"] for row in rows) > context["limits"]["total"]:
        raise ValueError("No fitting draft. Coach review needed.")
    return rows


def friday_preview(weeks, context):
    current, draft = weeks[24], weeks[25]
    if not context or draft["start"] != context["week"]:
        return None
    purposes = {
        (1,"swim"): "Relaxed technique and breathing. Easy effort.",
        (2,"bike"): "Keep the legs moving within the shift window. Easy spin, 120–135 W.",
        (3,"run"): "Practise an easy start. Conversational pace.",
        (4,"swim"): "Relaxed technique before the test. Easy effort.",
        (5,"bike"): "Repeat the same bike preload at 150 W on trainer A.",
        (5,"run"): "Measure pace in the first and final ten minutes on loop A. No target pace.",
        (6,"run"): "Easy recovery. Use conversational pace."
    }
    changes = [dict(day=s["day"], sport=s["sport"], before=s["planned"], after=s["minutes"],
                    purpose=purposes[s["day"],s["sport"]]) for s in draft["sessions"]]
    preview = dict(athlete_id=OWNER, week=draft["start"], context=context,
                   completed=current["completed"], selected=current["selected"], changes=changes,
                   destination="TrainingPeaks", approved_by=None, approved_at=None,
                   state="Coach review pending", publishing_enabled=False)
    preview["revision"] = sha256(json.dumps(preview,sort_keys=True).encode()).hexdigest()
    return preview
