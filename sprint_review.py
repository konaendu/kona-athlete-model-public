"""A fictional, read-only sprint review. No values flow back to the scenario inputs."""
from copy import deepcopy
from html import escape

from cycling_decision import day, obj, test_profile
from power_evidence import known

BIKE = dict(seconds=360, protocol="fresh seated", meter="A", setup="indoor trainer",
            cooling="fan", fueling="usual", recovery="usual")
POOL = dict(pool_m=25, repeats=4, distance_m=100, effort="easy", rest_s=30, start="push")


def fictional_review(athlete):
    def check(when, swim_day, watts, seconds, steady):
        return {
            "bike": dict(day=when, available_on=when, activity="ride-" + when,
                         athlete="demo-sprint", context=BIKE.copy(),
                         analyzer=dict(kind="kona_studio_session", schema=2, demo=True,
                                       fields={"date": when, "p6": str(watts)})),
            "swim": dict(day=swim_day, available_on=swim_day, activity="pool-" + swim_day,
                         athlete="demo-sprint", context=POOL.copy(), last_100_s=seconds,
                         form_and_breathing_held=steady),
        }

    return dict(as_of="2026-12-11", goal=athlete["case_note"], course=deepcopy(athlete["event"]),
                earlier=check("2026-11-09", "2026-11-11", 202, 150, True),
                latest=check("2026-12-07", "2026-12-09", 206, 144, False))


def _observation(slot, sport, cutoff):
    """The companion record supplies context and the actual test day, never the app report."""
    if not isinstance(slot, dict) or not isinstance(slot.get(sport), dict):
        raise ValueError(f"Supply the missing {sport} record.")
    row = slot[sport]
    tested = day(row.get("day"), "test date")
    available = day(row.get("available_on"), "availability date")
    if not tested <= available <= cutoff:
        raise ValueError("Unavailable at this review.")
    if row.get("athlete") != "demo-sprint" or not known(row.get("activity")):
        raise ValueError("Check the athlete and activity.")
    point = dict(date=tested.isoformat(), activity=row["activity"].strip())
    if sport == "bike":
        if row.get("context") != BIKE:
            raise ValueError("Match the meter and fresh 6-minute setup.")
        session = row.get("analyzer")
        if (not isinstance(session, dict) or session.get("kind") != "kona_studio_session"
                or session.get("demo") is not True):
            raise ValueError("Use a fictional Analyzer session.")
        profile = test_profile(session)
        if profile["session_date"] != point["date"] or "p6" not in profile["efforts"]:
            raise ValueError("Check the effort date and 6-minute watts.")
        point["value"] = profile["efforts"]["p6"]["mean_w"]
    else:
        if row.get("context") != POOL:
            raise ValueError("Match the pool, set and rest.")
        seconds, steady = row.get("last_100_s"), row.get("form_and_breathing_held")
        if type(seconds) is not int or seconds <= 0 or type(steady) is not bool:
            raise ValueError("Record the last split, form and breathing.")
        point.update(value=seconds, steady=steady)
    return point


def _compare(review, sport, cutoff):
    result = dict(earlier=None, latest=None, delta=None, reason=None)
    for key in ("earlier", "latest"):
        try:
            point = _observation(review.get(key), sport, cutoff)
        except ValueError as error:
            result["reason"] = str(error)
            break
        before = result["earlier"]
        if before and (before["date"] >= point["date"] or before["activity"] == point["activity"]):
            result["reason"] = "Check dates and duplicate activities."
            break
        result[key] = point
    if result["latest"]:
        result["delta"] = result["latest"]["value"] - result["earlier"]["value"]
    return result


def sprint_review(athlete):
    if "sprint_demo" not in athlete:
        return None
    review = obj(athlete["sprint_demo"], "sprint demo")
    if (athlete.get("profile_id") != "demo-sprint" or review.get("goal") != athlete["case_note"]
            or review.get("course") != athlete["event"]):
        return {"reason": "Confirm the same athlete, goal and course before comparing tests."}
    try:
        cutoff = day(review.get("as_of"), "review date")
    except ValueError:
        return {"reason": "Supply a valid review date before comparing tests."}
    bike = _compare(review, "bike", cutoff)
    swim = _compare(review, "swim", cutoff)
    if swim["reason"] or not athlete.get("coaching_review"):
        action = "Hold the swim decision"
        why = "Check both pool records and the coach’s goal before choosing a route."
    elif swim["earlier"]["steady"] and swim["latest"]["steady"]:
        action = "Discuss longer easy repeats"
        why = "Form and breathing held in both sets. Check available time with the coach first."
    else:
        action = "Keep technique first"
        why = ("Form or breathing broke down. Consider longer easy repeats only when both "
               "hold through two matched sets.")
    return dict(as_of=cutoff.isoformat(), bike=bike, swim=swim, action=action, why=why)


def render_sprint(review):
    if not review:
        return ""
    if review.get("reason"):
        return ('<section class="panel decision hold" data-sprint><h2>Comparison withheld</h2>'
                f'<p>{escape(review["reason"])}</p></section>')

    def row(label, pair, bike=False):
        def cell(point):
            if not point:
                return '<td aria-label="Unavailable">—</td>'
            value = point["value"]
            shown = f"{value:g} W" if bike else f"{value//60}:{value%60:02d}"
            cue = "" if bike else "<br>" + ("Cue held" if point["steady"] else "Cue lost")
            return f'<td>{point["date"]}<br><strong>{shown}</strong>{cue}</td>'

        if pair["reason"]:
            change = "Comparison withheld. " + escape(pair["reason"])
        else:
            change = f'{pair["delta"]:+g} {"W" if bike else "s"}'
        return (f'<tr><th colspan="2" scope="rowgroup">{label} · {change}</th></tr>'
                f'<tr>{cell(pair["earlier"])}{cell(pair["latest"])}</tr>')

    return f"""<section class="panel decision" data-sprint>
<p class="kicker">This week · Fictional sprint</p>
<h2>{review["action"]}</h2><p>{review["why"]}</p>
<table aria-label="Dated observations"><thead><tr><th>Earlier</th><th>Latest</th></tr></thead>
<tbody>{row("Swim · last 100 m", review["swim"])}</tbody>
<tbody>{row("Bike · fresh 6 min", review["bike"], True)}</tbody></table>
<p class="muted">Bike watts are entered. FTP stays unchanged. Training effects remain unknown.</p>
<details><summary>Check sources and setup</summary>
<p>Reviewed through {review["as_of"]}. The swim goal is steady form and breathing.</p>
<p>Pool log · 4 × 100 m easy in a 25 m pool, push starts and 30 s rests.
The last split alone cannot justify a switch.</p>
<p>Kona Analyzer demo · entered 6-minute watts, no trace verification.
The fictional activity log supplies the dates and setup. Compare seated efforts on
the same indoor trainer and meter A with fan cooling, usual fueling and recovery.</p>
</details></section>"""
