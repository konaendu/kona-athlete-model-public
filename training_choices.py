"""Explicit coaching hypotheses for the fictional athlete lab, not a selector fit."""
from html import escape
from cycling_decision import obj

LONG = ("Long/short intervals are different stimuli; either could fit. Compare the actual aerobic work "
        "and what it costs the rest of the week, not who wins the hardest rep.")
DURABLE = ("Match preload intensity and duration, fueling, cooling and setup. The same total kJ "
           "does not make two preloads interchangeable.")

# All observations below are fictional case facts, not inferred from test watts.
CASES = (
    (
        "Swim skill and repeatability before speed",
        "The athlete can finish short pool repeats but loses breathing rhythm as reps lengthen. Bike and run are consistent.",
        "Open-water anxiety and pacing can produce the same pattern. No matched pool-to-open-water comparison yet.",
        "Start with short, calm technique repeats; hold total swim time fixed while changing practice quality.",
        (
            ("Technique first", "Keep the session length. Use short, relaxed repeats with a breathing or body-position cue and enough reset.",
             "Improve how the athlete moves at repeatable effort before asking them to go faster.",
             "Compare matched pool repeats for pace, breathing and ability to reproduce the cue.",
             "Lengthen repeats only once form and breathing hold. If the issue is open-water specific, practice supported race skills instead.", 0),
            ("Build continuous easy swim", "Extend repeat duration gently once the cue is stable; keep the rest of the week easy.",
             "Increase time practicing the same movement under mild fatigue, not speed on short repeats.",
             "Compare the last and first matched repeats at the same easy effort and record loss of form.",
             "Shorten again if the cue falls apart, breathing feels rushed, or completion drops.", 0),
            ("Rehearse race transitions", "Use a short steady bike-to-run rehearsal, without adding a hard day.",
             "Test pacing and transition comfort when pool rhythm is no longer the clear bottleneck.",
             "Record first-run-minute pacing and whether it settles without an effort spike.",
             "Return to swim skill first if swim repeatability remains the bigger race constraint.", 0),
        ),
    ),
    (
        "Fresh aerobic power vs late durability",
        "Steady riding is repeatable but fresh short efforts look weaker relative to this athlete’s sustained work.",
        "A ramp estimate is not measured VO₂max. Cadence, freshness and test protocol can change the short result.",
        "If fresh testing confirms the gap, replace one bike session with rep-quality aerobic intervals; protect aerobic time.",
        (
            ("Long aerobic intervals", "Replace one bike session with controlled multi-minute above-threshold reps. Keep easy days easy.",
             "Give the aerobic system repeated sustained work while keeping the added fatigue within the existing week.",
             "Compare fresh 5-minute power under the same protocol, then check late power separately.",
             "If fresh power is repeatable but late power still fades, shift focus to durability rather than adding more intensity.", 1),
            ("Short intervals as an alternative", "Replace that same session with controlled 30/15s. Do not add another hard day.",
             LONG, "Compare fresh 5-minute power and completion/recovery against the long-rep block.",
             "Keep this a hypothesis unless it proves more repeatable or improves the matched test without costing endurance work.", 1),
            ("Easy durability block", "Keep hard time capped. If fresh power is adequate, put modest extra time into a repeatable easy long ride.",
             DURABLE, "Retest late 12-minute power after the same prior work; track whether added volume was actually absorbed.",
             "If late power holds and fresh aerobic power is still the repeatable gap, return to the interval comparison.", 0),
        ),
    ),
    (
        "Late-race power, not more short power",
        "Fresh short power is strong in this example, but late-effort power drops after a race-like bike preload.",
        "Uneven pacing, heat or inadequate intake can explain the fade. An estimated VLamax is not the diagnosis.",
        "Standardize the preload and fueling before treating the fade as a reason to add intervals.",
        (
            ("Durability and pacing first", "Keep overall time fixed initially. Make one long ride steady and follow the athlete’s practiced fueling plan.",
             "Remove execution noise before deciding the body needs a different training stimulus.",
             "Repeat the same late-effort test with the same fueling, cooling, prior intensity and duration.",
             "If the fade resolves with pacing or fueling, do not add a harder block just to chase a metabolic number.", 1),
            ("Subthreshold swap", "If the fade repeats with execution controlled, trade some easy time for controlled sustained work.",
             "Test whether the athlete can sustain race-specific output later, without increasing total time.",
             "Compare late 12-minute power and next-day ease under the same conditions and on the same meter.",
             "Drop the extra quality if completion, recovery or the next run worsens without a useful late-power gain.", 1),
            ("Longer easy alternative", "If the calendar permits, extend the easy ride rather than adding quality.",
             "Increase sustained aerobic exposure with a different load pattern; compare separately from the equal-time swap.",
             "Check matched late power, observed dose, and ability to complete the following run.",
             "If the time cannot be protected or fueling breaks down, retain the shorter steady route.", 0),
        ),
    ),
    (
        "A recoverable week comes first",
        "Shift weeks interrupt training, and good fresh sessions do not reliably carry through to the next one.",
        "One HRV value and one bad session do not diagnose low fitness or overtraining.",
        "Make an easy-first version that survives shifts; earn a quality slot by completing and recovering from it.",
        (
            ("Easy-first consistency", "Protect the easy sessions that fit after shifts. Shorten planned work before adding any intensity.",
             "An ambitious dose that repeatedly gets missed gives no repeatable stimulus or useful comparison.",
             "Track completed vs planned sessions, usual recovery, and a repeatable submax test at the same effort.",
             "Consider the quality swap only when the existing week is consistently completed and the routine has room.", 0),
            ("One steady quality swap", "If recovery settles, replace one suitable session with controlled subthreshold work, not extra hours.",
             "Probe tolerance and sustained output without expanding the calendar or stacking hard swim, bike and run days.",
             "Track the same submax benchmark and whether the next easy run still feels easy.",
             "Keep the easy-first route if schedule disruption, poor recovery or missed work returns.", 1),
            ("More hard work: comparison only", "Compare what a second hard day would cost. Do not add it when it exceeds the entered cap.",
             "A stimulus that crowds out sleep or durable aerobic work is a poor test of the training hypothesis.",
             "Check the calendar and existing readiness before any harder exposure, not a made-up FTP gain.",
             "Use the one-slot or easy-first option while the second hard day does not fit.", 2),
        ),
    ),
    (
        "Race execution before chasing FTP",
        "Fresh bike power is solid. The example athlete struggles to hold their race position and sustain the run after longer rides.",
        "Heat, fueling, bike intensity and position can all look like a fitness limiter. None is isolated yet.",
        "Rehearse race power, position and practiced intake. Change one variable so the result is interpretable.",
        (
            ("Race rehearsal first", "At the same total training time, rehearse steady bike output, race position and practiced intake, then a short controlled run.",
             "A better race can come from delivering existing fitness, without changing FTP.",
             "Compare time in position, actual fueling and matched early-run effort after the same bike preload.",
             "If the run normalizes, keep the execution change; do not infer a physiology change.", 1),
            ("Extend aerobic durability", "Only if execution is consistent and time opens up, extend the steady aerobic ride before adding another hard day.",
             "Test whether longer sustainable exposure helps the athlete preserve race-position power late.",
             "Repeat the same late-bike test and early-run check, not a fresh FTP test alone.",
             "Stop extending if the extra ride disrupts run quality, recovery or fueling tolerance.", 1),
            ("Target fresh aerobic power", "If matched race rehearsals are sound and fresh tests show a genuine ceiling, replace one bike workout with intervals.",
             "Target fresh power only when it is limiting the event rather than assuming race fade calls for more intensity.",
             "Measure fresh short power and repeat the bike-to-run rehearsal to check transfer.",
             "If fresh power rises but the race rehearsal does not improve, revisit the actual race limiter.", 1),
        ),
    ),
)


def fictional_choices(index):
    limiter,evidence,alternative,first,routes=CASES[index]
    return dict(limiter=limiter,evidence=evidence,alternative=alternative,first=first,
                routes=[dict(name=n,stimulus=s,why=w,retest=r,switch=t,hard_days=h)
                        for n,s,w,r,t,h in routes])


def validated(value, count):
    if value is None:
        return None
    entry=obj(value,"coaching review")
    review={k:token(entry.get(k),k,long=True) for k in ("limiter","evidence","alternative","first")}
    routes=entry.get("routes")
    if not isinstance(routes,list) or len(routes)!=count:
        raise ValueError("Supply one coaching rationale per training path.")
    review["routes"]=[{k:token(obj(r,"coaching route").get(k),k,long=True)
                       for k in ("name","stimulus","why","retest","switch")} for r in routes]
    return review


def token(value,label,long=False):
    # Coaching notes are allowed to be longer than identifiers, but stay bounded.
    if not isinstance(value,str) or not value.strip() or len(value)> (420 if long else 120):
        raise ValueError("Enter non-empty bounded "+label+".")
    return value.strip()


def render_review(review, *, fiction=False):
    if review is None:
        return ('<section class="panel"><h2>What limits this athlete?</h2><p>No coach-entered limiter '
                'or testable rationale supplied. Don’t choose a workout based on the plotted numbers.</p></section>')
    e=escape
    return f"""<section class="panel decision"><p class="kicker">{"Example coach judgment" if fiction else "Coach-entered hypothesis"}</p>
<h2>Likely limiter: {e(review["limiter"])}</h2>
<p><strong>What points to it:</strong> {e(review["evidence"])}</p>
<p><strong>What else could explain it:</strong> {e(review["alternative"])}</p>
<p><strong>Where I’d start:</strong> {e(review["first"])}</p></section>"""


def render_choice(route):
    if route is None:
        return ""
    e=escape
    return f"""<section class="panel"><p class="kicker">Training choice to test</p><h2>{e(route["name"])}</h2>
<p><strong>Change the stimulus:</strong> {e(route["stimulus"])}</p>
<p><strong>Why it might help:</strong> {e(route["why"])}</p>
<p><strong>Check it worked:</strong> {e(route["retest"])}</p>
<p><strong>When to switch:</strong> {e(route["switch"])}</p>
</section>"""
