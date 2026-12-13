"""Unified multi-sport coaching hypotheses and conditional race arithmetic."""
from html import escape
import math

from cycling_decision import number, obj, token
from goal_limiters import LIMITERS
from training_choices import fictional_choices, validated, render_review, render_choice, token as coaching_text
from power_evidence import evaluate_power, fictional_power
from sprint_review import fictional_review, render_sprint, sprint_review

METRICS = (
    ("ftp_w", "FTP", "W", 50, 800),
    ("vo2", "VO₂max", "mL/kg/min", 15, 100),
    ("vlamax", "VLamax estimate", "mmol/L/s", .01, 3),
)
SPORTS = ("swim", "bike", "run")


def bike_speed(power, mass, cda, crr, grade, wind):
    """Steady wheel-power balance with signed wind; return m/s."""
    def required(v):
        slope = math.atan(grade)
        air = v + wind
        forces = (mass * 9.80665 * (math.sin(slope) + crr * math.cos(slope))
                  + .5 * 1.20 * cda * air * abs(air))
        return v * forces
    lo, hi = 0., 17.
    if required(hi) <= power:
        return hi  # simple 61.2 km/h speed cap; not a descent model
    for _ in range(42):
        mid = (lo + hi) / 2
        if required(mid) < power:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def race_splits(state, rider, event):
    """Use supplied paces and FTP fraction independently, never VO2/VLamax."""
    ftp, swim, run = [state.get(k) for k in ("ftp_w","swim_s100","run_skm")]
    mass = number(rider.get("system_kg"), "system mass kg", 40, 200)
    cda = number(rider.get("cda"), "CdA", .12, .65)
    crr = number(rider.get("crr"), "rolling coefficient", .001, .025)
    fraction = number(rider.get("bike_fraction"), "race power share of FTP", .35, 1.1)
    swim_km = number(event.get("swim_km"), "swim km", .1, 10)
    run_km = number(event.get("run_km"), "run km", 1, 100)
    transitions = number(event.get("transition_s"), "transition seconds", 0, 3600)
    legs = event.get("bike_legs")
    if not isinstance(legs,list) or not 1 <= len(legs) <= 40:
        raise ValueError("Enter one to forty steady bike legs.")
    bike, distance = 0., 0.
    for item in legs:
        leg = obj(item, "bike leg")
        km = number(leg.get("km"), "bike leg kilometres", .1, 200)
        grade = number(leg.get("grade"), "bike grade fraction", -.08, .08)
        wind = number(leg.get("headwind_mps"), "headwind m/s", -8, 12)
        distance += km
        if ftp is not None:
            bike += km * 1000 / bike_speed(ftp * fraction * .97, mass,cda,crr,grade,wind)
    if distance > 250:
        raise ValueError("The event bike course must be 250 km or less.")
    tt = [swim * swim_km * 10 if swim is not None else None,
          bike if ftp is not None else None, run * run_km if run is not None else None]
    total = sum(tt) + transitions if None not in tt else None
    return dict(zip(SPORTS,tt), total=total, transitions=transitions, bike_km=distance)


def athlete_state(x):
    x = obj(x,"state")
    result = {}
    for key,label,_,lo,hi in (*METRICS, ("swim_s100","swim sec/100 m","s",40,400),
                                       ("run_skm","run sec/km","s",130,1000)):
        v = x.get(key)
        result[key] = number(v,label,lo,hi) if v is not None else None
    return result


def plan(path, athlete, event):
    path = obj(path,"scenario")
    name = token(path.get("name"),"scenario name")
    phases = path.get("seasons")
    if not isinstance(phases,list) or len(phases)!=3:
        raise ValueError("Use three season checkpoints.")
    notes = coaching_text(path.get("hypothesis"),"scenario hypothesis",long=True)
    output = []
    for s in phases:
        s = obj(s,"season")
        hours = obj(s.get("hours"),"weekly sport hours")
        if set(hours)!=set(SPORTS):
            raise ValueError("Enter hours separately for swim, bike and run.")
        actual = {k:number(hours[k],k+" hours",0,24) for k in SPORTS}
        total = sum(actual.values())
        limit = number(s.get("available_hours"),"available total weekly hours",0,36)
        hard = number(s.get("hard_days"),"hard days across sports",0,7)
        max_hard = number(s.get("max_hard_days"),"allowed hard days across sports",0,7)
        if any(int(v)!=v for v in (hard,max_hard)):
            raise ValueError("Use whole hard days.")
        state = athlete_state(s.get("hypothetical"))
        flags = (["Over total weekly time"] if total > limit else []) + (
                 ["Over allowed hard days"] if hard > max_hard else [])
        # The explanation and workload survive a failed feasibility check, all outcome projections do not.
        splits = race_splits(state,athlete,event) if not flags else None
        output.append(dict(hours=actual,total=total,limit=limit,hard=hard,max_hard=max_hard,flags=flags,
                           state=state if not flags else {k:None for k in state},splits=splits,
                           retest=coaching_text(s.get("retest"),"planned retest",long=True)))
    return dict(name=name,hypothesis=notes,seasons=output)


def make_fictional():
    specs = [
        ("New to triathlon","Sprint",(.75,20,5),160,42,None,148,390,5.5,70,.34,.65,
         ("economy","pacing"),"Swim comfort and sustainable pacing before adding hard work."),
        ("Endurance rider, smaller aerobic ceiling","70.3",(1.9,90,21.1),238,46,.25,127,314,8,80,.31,.72,
         ("aerobic_ceiling","durability"),"Check fresh aerobic power separately from late-race durability."),
        ("Strong short power, fades late","Olympic",(1.5,40,10),260,52,.78,121,313,8,86,.30,.80,
         ("durability","glycolytic"),"Check pacing, fueling and late power before targeting a lower VLamax."),
        ("Shift worker, limited recovery","70.3",(1.9,90,21.1),212,47,.41,137,357,6,78,.34,.66,
         ("recovery","economy"),"The feasible week comes first; high life load can depress test expression."),
        ("Experienced long-course athlete","Full distance",(3.8,180,42.2),282,58,.38,106,281,11,77,.26,.69,
         ("fueling","position"),"Fueling, heat and race position may matter even when FTP is steady."),
    ]
    roster = []
    for idx,(name,event,dist,f,v,l,sw,ru,cap,mass,cd,frac,limitations,why) in enumerate(specs):
        sk,bk,rk = dist
        a=dict(name=name,case_note=why,limiters=list(limitations),system_kg=mass,cda=cd,crr=.004,bike_fraction=frac,
               current=dict(ftp_w=f,vo2=v,vlamax=l,swim_s100=sw,run_skm=ru),
               event=dict(name=event,swim_km=sk,run_km=rk,transition_s=330,
                          bike_legs=[dict(km=bk*.6,grade=0,headwind_mps=0),
                                     dict(km=bk*.2,grade=.02,headwind_mps=1),
                                     dict(km=bk*.2,grade=-.02,headwind_mps=-1)]))
        routes=[]
        review=fictional_choices(idx)
        for j,route in enumerate(review["routes"]):
            label,hypothesis=route["name"],route["why"]
            snapshots=[]
            for k in (1,2,3):
                adds_volume = (idx,j) in {(1,2),(2,2),(4,1)}
                add = (0,1.5,2.5)[k-1] if adds_volume else 0
                total = cap - .5 + add
                # Deliberate tradeoff, never an inferred benefit from the hours.
                swim = round(total * (.20 if idx==0 else .18),1)
                run = round(total * .28,1)
                bike = round(total-swim-run,1)
                hard = route["hard_days"]
                max_hard = 1 if idx in (0,3) else 2
                # Independent illustrative checkpoints, not a trained response model.
                # Preserve missing VLamax; include plateau and a higher VLamax example.
                change = ((3,5,5),(3,9,13),(5,8,9))[j][k-1]
                factor = (1.3,1,.9,.7,.6)[idx]
                dq = ((.4,.5,.5),(.4,1.0,1.2),(.7,1.5,1.9))[j][k-1]
                d_l = ((0,0,0),(0,-.02,-.04),(0,.02,.02))[j][k-1]
                pace_sw = sw - ((1,2,3),(1,3,4),(0,1,1))[j][k-1]
                pace_ru = ru - ((2,3,4),(2,5,8),(1,2,3))[j][k-1]
                snapshots.append(dict(available_hours=cap+add,max_hard_days=max_hard,hard_days=hard,
                                      hours=dict(swim=swim,bike=bike,run=run),
                                      hypothetical=dict(ftp_w=round(f+factor*change,1),vo2=round(v+factor*dq,1),
                                                        vlamax=None if l is None else round(l+d_l,2),
                                                        swim_s100=pace_sw,run_skm=pace_ru),
                                      retest=route["retest"]))
            routes.append(dict(name=label,hypothesis=hypothesis,seasons=snapshots))
        a["scenarios"]=routes
        a["coaching_review"]=review
        a["power_evidence"]=fictional_power(idx)
        if idx == 0:
            a["profile_id"] = "demo-sprint"
            a["sprint_demo"] = fictional_review(a)
        roster.append(a)
    return dict(kind="kona_unified_athletes_v1",athletes=roster)


def pretty_time(value):
    if value is None:
        return "—"
    s = round(value)
    return f"{s//3600}:{s//60%60:02d}:{s%60:02d}"


def prepare(payload):
    p = obj(payload,"athlete lab")
    if p.get("kind") != "kona_unified_athletes_v1":
        raise ValueError("Expected kona_unified_athletes_v1.")
    data = p.get("athletes")
    if not isinstance(data,list) or not 1<=len(data)<=5:
        raise ValueError("Use one to five athlete profiles.")
    athletes=[]
    for a in data:
        a=obj(a,"athlete")
        name=token(a.get("name"),"name")
        event=obj(a.get("event"),"event")
        start=athlete_state(a.get("current"))
        race0=race_splits(start,a,event)
        scenario=a.get("scenarios")
        if not isinstance(scenario,list) or not 1<=len(scenario)<=5:
            raise ValueError("Use one to five scenarios for each athlete.")
        limiters=a.get("limiters")
        if (not isinstance(limiters,list) or not 1<=len(limiters)<=5
                or not all(isinstance(k,str) and k in LIMITERS for k in limiters)):
            raise ValueError("Use known coach-selected limiter hypotheses.")
        athletes.append(dict(name=name,event=token(event.get("name"),"event name"),
                             course=(event["swim_km"],race0["bike_km"],event["run_km"]),
                             note=token(a.get("case_note"),"case note"),limiters=limiters,
                             start=start,race0=race0,cda=a["cda"],fraction=a["bike_fraction"],
                             coaching=validated(a.get("coaching_review"),len(scenario)),
                             power=evaluate_power(a.get("power_evidence")),
                             sprint=sprint_review(a),
                             plans=[plan(x,a,event) for x in scenario]))
    return athletes


def trend(label, unit, values, decimals=0):
    esc=lambda v:escape(str(v),quote=True)
    observed=[v for v in values if v is not None]
    if not observed:
        return f'<section class="panel"><h3>{esc(label)}</h3><p>Not supplied. No values inferred.</p></section>'
    readout = []
    for name, value in zip(("Start", "S1", "S2", "S3"), values):
        display = ("—" if value is None else pretty_time(value*60) if unit == "h:mm:ss"
                   else f"{value:.{decimals}f}")
        value_label = ' aria-label="Not available"' if value is None else ""
        readout.append(f'<div><dt>{name}</dt><dd{value_label}>{display}</dd></div>')
    minimum,maximum=min(observed),max(observed)
    pad=max((maximum-minimum)*.22,10**(-decimals))
    low,high=minimum-pad,maximum+pad
    x=lambda j:42+90*j
    y=lambda v:83-(v-low)*64/(high-low)
    nodes=[]
    for j,v in enumerate(values):
        if v is None:
            nodes.append(f'<text x="{x(j)}" y="115" text-anchor="middle">—</text>')
            continue
        if j and values[j-1] is not None:
            nodes.append(f'<path d="M{x(j-1)},{y(values[j-1]):.2f} L{x(j)},{y(v):.2f}" fill="none" '
                         'stroke="#327d70" stroke-width="2" stroke-dasharray="5 4"/>')
        val=pretty_time(v*60) if unit=="h:mm:ss" else f"{v:.{decimals}f}"
        nodes.append(f'<circle cx="{x(j)}" cy="{y(v):.2f}" r="4" fill="#267668"/>'
                     f'<text x="{x(j)}" y="{max(12,y(v)-8):.2f}" text-anchor="middle">{val}</text>')
    nodes += [f'<text x="{x(i)}" y="104" text-anchor="middle">{s}</text>'
              for i,s in enumerate(("Start","S1","S2","S3"))]
    return (f'<section class="panel"><h3>{esc(label)}</h3><p class="kicker">{esc(unit)}</p>'
            f'<svg width="100%" viewBox="0 0 355 123" role="img" aria-label="{esc(label)} by season" '
            'style="font:12px system-ui;fill:#23434a">'+"".join(nodes)+"</svg>"
            '<dl class="checkpoint-values" aria-label="Checkpoint values">'
            +"".join(readout)+"</dl></section>")


def render_power(result, *, fiction=False):
    label = "Synthetic matched-test example" if fiction else "Coach-supplied test records"
    e = escape
    guidance = {
        "durability_candidate": "Compare sustained subthreshold against the same time easy; score the same late effort. Treat extra volume as a separate test.",
        "fresh_power_candidate": "A weaker fresh 20-minute result is not a short-power diagnosis. First verify comparable short and sustained tests. If short power is the event-relevant gap, compare controlled long reps with a shorter-interval alternative without adding a hard day.",
        "execution_first": "Keep the execution change and repeat it. Extra threshold or interval work is not the first lever in this case.",
        "execution_retest": "Reset the test conditions before choosing more easy time, threshold, or short intervals.",
        "insufficient": "Use the sport-specific check in the coaching card; don't manufacture a cycling-power limiter.",
    }.get(result["status"], "Keep the present plan until a goal-relevant comparison gives a reason to change it.")
    rows = []
    for row in result["rows"]:
        fmt = lambda w: "—" if w is None else f"{w:g} W"
        delta = row.get("delta_w")
        change = f"{delta:+.1f} W" if delta is not None and row["comparable"] else "Withheld"
        reason = row.get("reason")
        flag = (reason or "Comparable on supplied fields") if row["comparable"] else (reason or "Cannot compare")
        rows.append(f'<tr><th scope="row">{e(row["label"])}</th>'
                    f'<td>{fmt(row["before_w"])}</td><td>{fmt(row["after_w"])}</td>'
                    f'<td>{change}</td><td>{e(flag)}</td></tr>')
    table = ('<div class="table" tabindex="0" aria-label="Power validation comparisons"><table>'
             '<thead><tr><th>Test comparison</th><th>Reference</th><th>Check</th>'
             '<th>Change</th><th>Comparability</th></tr></thead>'
             '<tbody>' + "".join(rows) + '</tbody></table></div>') if rows else ""
    return f"""<section class="panel"><p class="kicker">Power check · {label}</p>
<h2>{e(result["headline"])}</h2><p>{e(result["explanation"])}</p>
<p><strong>Next check:</strong> {e(result["next_step"])}</p>
<p><strong>Training decision:</strong> {e(guidance)}</p>{table}
<p class="muted">Matched power can help distinguish the limiter. It does not prove a specific
interval format or threshold block will work better.</p></section>"""


def render_unified(payload, *, fiction=False):
    athletes=prepare(payload)
    esc=lambda x:escape(str(x),quote=True)
    options="".join(f'<option value="{i}">{esc(a["name"])}</option>' for i,a in enumerate(athletes))
    sections=[]
    for i,a in enumerate(athletes):
        intro=", ".join(LIMITERS[k][0] for k in a["limiters"])
        paths="".join(f'<option value="{j}">{esc(p["name"])}</option>' for j,p in enumerate(a["plans"]))
        result=[]
        for j,path in enumerate(a["plans"]):
            seasons=path["seasons"]
            graph="".join(trend(label,unit,[a["start"][key]]+[s["state"][key] for s in seasons],
                                {"vo2":1,"vlamax":2}.get(key,0)) for key,label,unit,_,_ in METRICS)
            total=[a["race0"]["total"]]+[(s["splits"] or {}).get("total") for s in seasons]
            graph+=trend("Conditional total race time","h:mm:ss",
                         [v/60 if v is not None else None for v in total])
            lines=[]; split_rows=[]
            for k,s in enumerate(seasons,1):
                display=" · ".join(f"{v:g} h {key}" for key,v in s["hours"].items())
                why=", ".join(s["flags"]) if s["flags"] else "Within entered limits"
                times=s["splits"] or {}
                fields="".join(f'<td>{pretty_time(times.get(key))}</td>' for key in (*SPORTS,"total"))
                split_rows.append(f"<tr><th>Season {k}</th>{fields}</tr>")
                lines.append(f'<tr><th>Season {k}</th><td>{display}<br><strong>{s["total"]:g} '
                             f'of {s["limit"]:g} h/wk · {s["hard"]}/{s["max_hard"]} hard days</strong><br>{why}</td>'
                             f'<td>{esc(s["retest"])}</td></tr>')
            t0=a["race0"]
            seed=" / ".join(pretty_time(t0.get(x)) for x in SPORTS)
            decision = render_choice(a["coaching"]["routes"][j]) if a["coaching"] else ""
            summary = (f'<h2>{esc(path["name"])}</h2><p>{esc(path["hypothesis"])}</p>'
                       if not a["coaching"] else "")
            first_season=seasons[0]
            budget_note = ("This route is currently blocked by: " + ", ".join(first_season["flags"])
                           if first_season["flags"] else
                           "Fits the first modeled season’s entered limits. This is not a clearance to add load.")
            peak=max(s["total"] for s in seasons)
            hardpeak=max(s["hard"] for s in seasons)
            result.append(f"""
<div data-lab-plan="{j}" data-weekly-peak="{peak:g}" data-hard-peak="{hardpeak:g}" {"hidden" if j else ""}>
{decision}
<section class="panel decision">{summary}
<p{"" if first_season["flags"] else " data-lab-fit"}><strong>Practical check:</strong> {esc(budget_note)}</p>
<p data-lab-time-warning role="status" class="no" hidden></p></section>
<div data-lab-results>
<section class="panel decision"><p class="kicker">Illustration · not a fitness forecast</p>
<h2>Fitness checkpoints and race splits</h2>
<p>Starting conditional race split (swim / bike / run): <strong>{seed}</strong>; total {pretty_time(t0.get("total"))}
including {pretty_time(t0["transitions"])} transitions.</p>
<p>Future fitness, swim pace and run pace are entered assumptions. The scenario calculates race splits
from those inputs; the training evidence above does not generate the dashed lines.</p></section>
<div class="grid">{graph}</div>
<section class="panel"><h3>Conditional race splits by season</h3>
<div class="table" tabindex="0" aria-label="Conditional race splits"><table><thead><tr><th>Checkpoint</th><th>Swim</th><th>Bike</th><th>Run</th><th>Total</th></tr></thead>
<tbody>{"".join(split_rows)}</tbody></table></div></section>
<section class="panel"><h2>Training hours and season checkpoints</h2>
<p>Change one lever at a time. Compare what the athlete completed against how they responded.</p>
<div class="table" tabindex="0" aria-label="Training hours and season checkpoints"><table><thead><tr><th>Checkpoint</th><th>Planned training</th>
<th>What to check</th></tr></thead>
<tbody>{"".join(lines)}</tbody></table></div></section>
</div></div>""")
        intro_details="".join(f'<li><strong>{esc(LIMITERS[k][0])}:</strong> {esc(LIMITERS[k][2])}</li>'
                              for k in a["limiters"])
        sections.append(f"""
<div data-lab-profile="{i}" {"hidden" if i else ""}>
{render_sprint(a["sprint"])}
<section class="panel"><p class="kicker">{esc("Fictional athlete" if fiction else "Coach-entered profile")} · {esc(a["event"])}</p>
<h2>{esc(a["name"])}</h2><p>{esc(a["note"])}</p>
<p><strong>Hypotheses:</strong> {esc(intro)}. <strong>Course:</strong>
{a["course"][0]:g} km swim / {a["course"][1]:g} km bike / {a["course"][2]:g} km run.</p>
<details><summary>Other useful checks</summary><ul>{intro_details}</ul></details></section>
{render_review(a["coaching"],fiction=fiction)}
{render_power(a["power"],fiction=fiction)}
<section class="controls" data-lab-controls><label>Training scenario <select data-lab-plan-choice>{paths}</select></label>
<label>Weekly hours available (optional cap)
<input type="number" min="0" max="36" step="0.5" placeholder="Use scenario limits" data-lab-hours></label>
<label>Hard days available (optional cap)
<input type="number" min="0" max="7" step="1" placeholder="Use scenario limits" data-lab-hard></label>
<p>Changing the cap checks feasibility. It cannot manufacture a fitness gain.</p></section>
{"".join(result)}</div>""")
    return f"""
<div data-athlete-lab><section class="panel"><p class="kicker">Unified athlete lab · {len(athletes)} profiles</p>
<h2>What should this athlete train next?</h2>
<label>Starting profile <select data-lab-athlete>{options}</select></label>
<p>Start with the limiter, then compare a training stimulus, what it costs, and the test that would change the decision.
The examples are coaching hypotheses, not validated prescriptions.</p>
</section>{"".join(sections)}
<section class="panel"><h2>Training principles behind the decisions</h2>
<p><strong>Specificity:</strong> choose the ability the event actually asks for. <strong>Recoverable overload:</strong>
change a dose the athlete can repeat without losing other important work. <strong>Adaptation vs. readiness:</strong>
use comparable tests after usual recovery. <strong>Individual response:</strong> group-based research suggests alternatives,
not a rule for this athlete.</p>
<p>Research examples: <a href="https://pubmed.ncbi.nlm.nih.gov/21812820/">interval intensity × duration</a>,
<a href="https://pubmed.ncbi.nlm.nih.gov/24382021/">short vs. long intervals</a>, and
<a href="https://pmc.ncbi.nlm.nih.gov/articles/PMC11235642/">prior intensity and later power</a>.</p></section>
<details class="panel"><summary>Optional: bike split assumptions and model limits</summary>
<p>Bike time uses entered FTP × race fraction, wheel losses, slope, mass, aero and rolling resistance.
Swim and run use separately entered race paces; total adds transitions. This is a conditional split,
not a prediction of how well the athlete runs off the bike. Fueling, heat, drafting, fatigue carryover and pacing execution aren’t modeled.</p>
<p>Training hours do not predict FTP, VO₂max or VLamax yet. Stress and recovery gate what can realistically fit;
we don’t convert them into watts or infer one sport’s pace from another sport’s physiology.
See <a href="https://pubmed.ncbi.nlm.nih.gov/28121252/">Martin et al. on cycling power</a>
and the <a href="https://github.com/konaendu/kona-athlete-model-public/blob/main/docs/data-sources.md">current data checks</a>.</p>
<p>GoldenCheetah is useful for power-trace checks, not personalized outcome training in this demo.
The 27-rider real paired benchmark did not beat its simple mean-change baseline. The five profiles and
15 routes remain scenario fixtures. Local imports can supply an athlete’s matched power tests; nothing
identifiable is uploaded by the demo.</p>
</details></div>"""
