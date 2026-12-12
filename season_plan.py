"""One synthetic, coach-authored season. Hours describe time, never adaptation."""
from datetime import date, timedelta

from season_records import activity_index, qualified_tests, sample_exports
from season_view import weekly_conflicts
from race_evidence import examples as race_examples
from friday_review import CALL, OWNER, call_constraints, friday_preview, propose


RACE = date(2027, 6, 20)
START = RACE - timedelta(weeks=52) + timedelta(days=1)
AS_OF = date(2026, 12, 11)
GOAL = 10  # seconds/km, last ten minutes minus first ten in a matched run
SPORTS = ("swim", "bike", "run")

# First week, last week, block, hypothesis, alternative, stimulus, signal, switch, athlete-facing focus.
BLOCKS = [
    (1, 4, "Assess", "The bike start may be too fast for a steady run.",
     "Heat or a different run route could explain the slowdown.",
     "Standardize the bike effort, cooling and run loop.",
     "A repeatable difference between early and late run pace.",
     "If the setup changes, repeat the check before changing the training.",
     "Find a starting pace you can repeat after the bike."),
    (5, 16, "Base", "Inconsistent easy running may make the transition feel unfamiliar.",
     "A rushed transition could explain the same pattern.",
     "Keep easy runs regular and practise a calm transition off the bike.",
     "A smaller late slowdown with similar effort and completed easy runs.",
     "If sessions keep slipping, simplify the schedule before adding work.",
     "Practise a relaxed transition and protect the easy days."),
    (17, 26, "Build", "Early surges may be costing pace late in the run.",
     "Missed fueling or a short night could produce the same result.",
     "Rehearse steady bike pacing and the first ten minutes of the run.",
     "A smaller slowdown on two matched checks with the same fueling.",
     "If the gap persists with controlled pacing, review recovery and endurance with Maya.",
     "Start the run smoothly. Record the first and last ten minutes on test days."),
    (27, 28, "Reset", "Travel may disrupt routine and recovery.",
     "A slower run could reflect a different route rather than fatigue.",
     "Protect days off. Keep only short, familiar sessions while travelling.",
     "Maya reports normal recovery and can resume the usual routine.",
     "If the schedule or recovery is uncertain, defer the next build and check in.",
     "Keep travel days free and share how the easy sessions feel."),
    (29, 40, "Race build", "Holding an even bike effort for longer may be the constraint.",
     "A change in cooling or food timing can mimic a durability problem.",
     "Practise even pacing. Compare an extra easy hour only with confirmed Saturday time.",
     "A smaller matched run gap without losing the following easy session.",
     "If the longer ride displaces a run or recovery, return to the shorter rehearsal.",
     "Practise a steady finish on the bike and leave room for the next run."),
    (41, 49, "Rehearse", "Race-day transitions may disrupt pacing and fueling.",
     "A different course or a windy ride may explain a slower run.",
     "Rehearse equipment, fueling and bike-to-run transitions at familiar effort.",
     "Two matched runs within the coach’s pace target and a repeatable transition.",
     "If execution varies, practise the sequence before testing more intensity.",
     "Practise the gear and fueling sequence you plan to use on race day."),
    (50, 52, "Taper", "Residual fatigue may mask a well-rehearsed pace.",
     "Travel stress or unfamiliar gear may explain heavy legs.",
     "Keep familiar cues, lighten training and reserve race Sunday.",
     "Maya confirms a manageable routine and a clear pacing plan.",
     "If travel or recovery changes, simplify with the coach and avoid a last-minute test.",
     "Keep the familiar routine and check the race plan with your coach.")
]
TESTS = {4, 16, 21, 23, 24, 26, 34, 40, 45, 49}
# Fixed proposals. Positions are Tuesday swim through Sunday run, with two Saturday slots.
SLOTS = ((1, "swim"), (2, "bike"), (3, "run"), (4, "swim"),
         (5, "bike"), (5, "run"), (6, "run"))
MINUTES = {
    "Assess": (45, 60, 40, 45, 120, 0, 60),
    "Base": (50, 75, 45, 40, 150, 0, 60),
    "Build": (60, 75, 45, 45, 180, 0, 75),
    "Race build": (60, 75, 45, 45, 180, 0, 75),
    "Rehearse": (60, 75, 30, 45, 150, 30, 75),
    "Recovery": (40, 45, 30, 30, 90, 0, 45),
    "Travel": (45, 60, 30, 0, 0, 0, 45),
    "Shift": (45, 60, 35, 40, 120, 0, 60),
    "Checkpoint": (45, 60, 30, 30, 90, 30, 45),
    "Taper": (40, 45, 25, 30, 90, 0, 50),
    "Race": (30, 30, 20, 20, 15, 0, 0),
}
UPDATE = dict(week="2026-12-07", reported="2026-12-11", total=420, saturday=120,
              note="Maya reported a Saturday work shift on 11 Dec.")
EXCEPTIONS = {11: "Travel", 27: "Travel", 32: "Shift", 38: "Travel"}


def monday(week):
    return START + timedelta(weeks=week-1)


def block(week):
    return next(i for i, (start, end, *_) in enumerate(BLOCKS) if start <= week <= end)


def pattern(week):
    if week in EXCEPTIONS:
        return EXCEPTIONS[week]
    if week in TESTS:
        return "Checkpoint"
    if week == 52:
        return "Race"
    if week in (8, 12, 20, 28, 36, 44, 48):
        return "Recovery"
    return BLOCKS[block(week)][2]


def opens(week):
    return 29 <= week <= 49 and pattern(week) in ("Race build", "Rehearse")


def capacity(week, extra=False, update=UPDATE):
    """A one-week report cannot rewrite another week's commitment."""
    key = pattern(week)
    total, sat, hard = {"Travel": (240, 0, 0), "Shift": (360, 120, 1)}.get(key, (480, 180, 2))
    note = {"Travel": "Away Friday and Saturday.", "Shift": "Saturday shift. One hard day."}.get(key, "")
    source = "2026-06-19"
    if extra and opens(week):
        total += 60
        sat += 60
    reported = bool(update and update["week"] == str(monday(week))
                    and date.fromisoformat(update["reported"]) <= AS_OF)
    if reported:
        total, sat, note, source = update["total"], update["saturday"], update["note"], update["reported"]
    return dict(total=total, saturday=sat, ride=max(sat, 60), hard=hard, note=note, source=source, reported=reported)


def sessions(week, *, extra=False, revision=False):
    """Hand-authored alternatives. The selected plan survives a proposed revision."""
    key = pattern(week)
    times = list(MINUTES[key])
    if extra and opens(week):
        times[4] += 60
    if revision and str(monday(week)) == UPDATE["week"]:
        times[4] = 120
    labels = ["Technique", "Steady effort", "Easy pace", "Easy laps", "Even pacing",
              "Transition run", "Easy distance"]
    if key == "Checkpoint":
        labels[4:6] = ["Controlled ride", "Timed run"]
    if key in ("Recovery", "Taper", "Race", "Travel"):
        labels = ["Easy session"] * len(SLOTS)
    hard = {2, 5} if key in ("Build", "Race build", "Rehearse") else (
        {5} if key == "Checkpoint" else {2} if key in ("Base", "Shift") else set())
    return [dict(id=f"W{week}-{d}-{sport}", date=str(monday(week)+timedelta(days=d)),
                 day=d, sport=sport, minutes=duration, hard=d in hard, label=label)
            for (d, sport), duration, label in zip(SLOTS, times, labels) if duration]


def measure(rows, cap, *, race=False):
    sport = {k: sum(r["minutes"] for r in rows if r["sport"] == k) for k in SPORTS}
    hard = len({r["day"] for r in rows if r["hard"]}) + int(race)
    longest = max((r["minutes"] for r in rows if r["sport"] == "bike"), default=0)
    total = sum(sport.values())
    failures = weekly_conflicts(total, cap["total"], longest, cap["ride"], hard, cap["hard"])
    if sum(r["minutes"] for r in rows if r["day"] == 5) > cap["saturday"]:
        failures.append("Saturday time")
    return dict(sport=sport, total=total, hard=hard, failures=failures)


# Short weekly prompts are written for this example only. No inferred prescriptions.
GUIDE = {
    "Assess": ("Repeat the same setup", "If the setup changes, defer comparison."),
    "Base": ("Practise a relaxed transition", "If rushed, protect recovery."),
    "Build": ("Start the run evenly", "If time is tight, review the ride first."),
    "Reset": ("Restore the routine", "If travel runs late, keep the day off."),
    "Race build": ("Hold an even bike effort", "If recovery slips, review the shorter option."),
    "Rehearse": ("Practise fueling and transitions", "If time is short, preserve the rehearsal cues."),
    "Recovery": ("Keep easy days easy", "Leave missed time behind."),
    "Travel": ("Protect travel days", "If delayed, keep the next rest day."),
    "Shift": ("Work around Saturday’s shift", "If the window closes, review with the coach."),
    "Checkpoint": ("Match the ride and run", "If the setup differs, defer comparison."),
    "Taper": ("Keep familiar routines", "If disrupted, skip catch-up work."),
    "Race": ("Review the race routine", "If conditions change, revisit execution together."),
}


def review_week(week, recordings, tests, extra=False, friday=None):
    start = monday(week)
    end = start + timedelta(days=6)
    original = sessions(week)
    cap = capacity(week, extra)
    proposed = sessions(week, extra=extra, revision=cap["reported"])
    preview = friday and friday["week"] == str(start)
    if preview:
        cap = dict(cap, total=friday["limits"]["total"], source=friday["date"],
                   note="Wednesday limited to 30 minutes. Coach review pending.")
        proposed = propose(original, friday)
    selected = measure(original, cap, race=week == 52)
    view = measure(proposed, cap, race=week == 52)
    actual_limits = measure(proposed, capacity(week), race=week == 52)
    if view["failures"]:
        raise ValueError(f"Coach draft exceeds declared constraints in week {week}")
    missing, completed, logged = [], 0, 0
    for plan, candidate in zip(original, proposed, strict=True):
        candidate["planned"] = plan["minutes"]
        record = recordings.get(plan["id"])
        if record and min(src["date"] for src in record["sources"]) > str(min(end, AS_OF)):
            record = None
        if record and (record["date"], record["sport"]) != (plan["date"], plan["sport"]):
            raise ValueError("Recording and plan differ in sport or local date.")
        candidate["actual"] = None
        if record:
            candidate["actual"] = record["seconds"]/60
            completed += candidate["actual"]
            logged += 1
        elif plan["date"] <= str(AS_OF):
            missing.append(plan["id"])
    due = str(start + timedelta(days=5)) if week in TESTS else None
    known = [t for t in tests if t["known_on"] <= str(min(end, AS_OF))]
    point = next((t for t in known if t["date"] == due), None)
    latest = next((t for t in reversed(known) if not t["reason"]), None)
    if preview:
        choice, reason = "Coach review", "Discuss shortening Wednesday’s ride by 30 minutes. Keep the matched check on Saturday."
    elif cap["reported"] and selected["failures"]:
        choice, reason = "Adapt", ("Review Saturday with Maya. The selected ride exceeds the new window "
                                   f'by {selected["total"]-cap["total"]} minutes.')
    elif missing:
        choice, reason = "Check records", "A recording is missing. Ask what happened before interpreting the week."
    elif due and due <= str(AS_OF) and (not point or point["reason"]):
        choice, reason = "Retest", "No comparable result. Repeat with the same bike setup and run loop."
    elif extra and actual_limits["failures"]:
        choice, reason = "Confirm time", "Maya must confirm a longer Saturday before the coach considers this option."
    elif start > AS_OF:
        choice = "Proposed"
        reason = cap["note"] or ("A matched check is planned. No result yet." if due else
                                 "Confirm availability and recovery before this week starts.")
    elif point and point["change"] > GOAL:
        choice, reason = "Retest", "The run gap exceeds the checkpoint. Repeat under matched conditions before changing the approach."
    elif end <= AS_OF:
        choice, reason = "Keep", "The schedule fit and all planned sessions have recordings. Continue reviewing the same focus."
    else:
        choice, reason = "Review", "The week is incomplete. Confirm availability and recovery with Maya."
    next_check = next((str(monday(w)+timedelta(days=5)) for w in sorted(TESTS)
                       if monday(w)+timedelta(days=5) > min(end, AS_OF) and w >= week), None)
    focus, fallback = GUIDE[pattern(week)]
    return dict(week=week, start=str(start), end=str(end), block=block(week), kind=pattern(week),
                as_of=str(min(end, AS_OF)), focus=focus, fallback=fallback,
                selected=selected["total"], cap=cap, sessions=proposed, logged=logged,
                completed=completed if logged else None, missing=len(missing), current=actual_limits["failures"],
                choice=choice, reason=reason, due=due, point=point, latest=latest, next_check=next_check, **view)


def season():
    planned = [session for w in range(1, 53) for session in sessions(w)]
    records, raw_tests = sample_exports(planned, AS_OF)
    index, duplicates = activity_index(records, AS_OF)
    tests = qualified_tests(raw_tests, AS_OF, index)
    friday = call_constraints([CALL], OWNER, str(monday(26)), AS_OF)
    paths = []
    for extra in (False, True):
        weeks = [review_week(w, index, tests, extra, friday) for w in range(1, 53)]
        paths.append(dict(weeks=weeks, minutes=sum(w["total"] for w in weeks),
                          peak=max(w["total"] for w in weeks),
                          conditional=sum(bool(w["current"]) for w in weeks)))
    keys = ("first", "last", "name", "hypothesis", "alternative", "stimulus", "signal", "switch", "athlete")
    return dict(race=str(RACE), asOf=str(AS_OF), goal=GOAL, paths=paths,
                friday=friday_preview(paths[0]["weeks"], friday), race_examples=race_examples(),
                blocks=[dict(zip(keys, b)) for b in BLOCKS], tests=tests,
                audit=dict(imported=len(records), recordings=len(index), duplicates=duplicates,
                           missing=sum(w["missing"] for w in paths[0]["weeks"]),
                           excluded=sum(bool(t["reason"]) for t in tests)))
