"""Three-season cycling planning view. Does not extrapolate the block model."""
from html import escape
import json
from pathlib import Path
from cycling_decision import day, number, obj, token

COLORS=("#27718e","#267d5f","#946529")

def weekly_conflicts(dose, cap, ride, ride_cap, hard, hard_cap):
    """Shared by the three-season illustration and the dated multisport calendar."""
    limits = (("weekly time", dose, cap), ("longest ride", ride, ride_cap),
              ("hard days", hard, hard_cap))
    return [label for label, value, limit in limits if value > limit]


def calendar_components(season):
    """Render the dated planning view separately from conditional FTP illustrations."""
    root = Path(__file__).resolve().parent
    def read(suffix):
        return (root / ("season_calendar." + suffix)).read_text(encoding="utf-8")
    fixture = json.dumps(season, separators=(",", ":"), allow_nan=False).replace("<", "\\u003c")
    return read("html"), read("css"), read("js"), fixture


def prepare(payload):
    p=obj(payload,"season plan")
    if p.get("kind")!="kona_season_plan_v1":
        raise ValueError("Expected kona_season_plan_v1.")
    anchor=obj(p.get("ftp_anchor"),"FTP anchor")
    watts=number(anchor.get("watts"),"FTP watts",50,800)
    protocol=token(anchor.get("protocol"),"FTP protocol")
    baseline_date=day(anchor.get("date"),"FTP date")
    evidence=anchor.get("evidence")
    if evidence not in ("test_protocol","device_estimate","reported"):
        raise ValueError("Label the FTP source as a test, device estimate or reported value.")
    paths=p.get("paths")
    if not isinstance(paths,list) or not 1<=len(paths)<=3:
        raise ValueError("Use one to three planning paths.")
    weeks_match=None
    result=[]; names=set()
    for path in paths:
        q=obj(path,"path")
        name=token(q.get("name"),"path name")
        if name in names:
            raise ValueError("Distinct paths only.")
        names.add(name)
        steps=q.get("seasons")
        if not isinstance(steps,list) or len(steps)!=3:
            raise ValueError("Enter exactly three season checkpoints per path.")
        out=[]
        for i,s in enumerate(steps,1):
            s=obj(s,"season row")
            weeks=number(s.get("weeks"),"planned weeks",1,52)
            if weeks!=int(weeks):
                raise ValueError("Use whole planned weeks.")
            cap=number(s.get("available_minutes"),"available minutes per week",0,2520)
            dose=number(s.get("planned_minutes"),"planned minutes per week",0,2520)
            ride_cap=number(s.get("longest_available_minutes"),"longest available ride",0,480)
            ride=number(s.get("longest_planned_minutes"),"longest planned ride",0,dose)
            hard_cap=number(s.get("max_hard_days"),"hard-day limit",0,7)
            hard=number(s.get("hard_days"),"planned hard days",0,7)
            if any(v!=int(v) for v in (hard,hard_cap)):
                raise ValueError("Use whole hard days.")
            failures=weekly_conflicts(dose, cap, ride, ride_cap, hard, hard_cap)
            target=s.get("ftp_goal_w")
            if target is not None:
                number(target,"FTP checkpoint goal",50,800)
            out.append(dict(season=i,weeks=weeks,cap=cap,dose=dose,ride=ride,hard=hard,
                            planned_hours=weeks*dose/60,failures=failures,
                            goal=target if not failures else None,
                            focus=token(s.get("focus"),"focus"),
                            check=token(s.get("check"),"test checkpoint")))
        weeks_now=[s["weeks"] for s in out]
        if weeks_match is not None and weeks_match!=weeks_now:
            raise ValueError("Compare the same training windows across paths.")
        weeks_match=weeks_now
        result.append(dict(name=name,seasons=out))
    actual=p.get("ftp_retests",[])
    if not isinstance(actual,list) or len(actual)>3:
        raise ValueError("Use at most one qualified retest per season.")
    seen=set();last=baseline_date;points={}
    for record in sorted(actual,key=lambda x:x.get("season",0) if isinstance(x,dict) and type(x.get("season")) is int else 0):
        x=obj(record,"retest")
        season=x.get("season")
        observed=day(x.get("date"),"retest date")
        if (type(season) is not int or not 1<=season<=3 or season in seen or observed<=last
                or x.get("protocol")!=protocol or x.get("evidence")!="test_protocol"
                or evidence!="test_protocol"):
            raise ValueError("Retest must be on a later date, unique season, and the same FTP test protocol.")
        seen.add(season)
        last=observed
        points[season]=number(x.get("watts"),"retested FTP",50,800)
    return dict(watts=watts,protocol=protocol,evidence=evidence,date=str(baseline_date),results=result,retests=points)

def svg(series, title, ylabel, *, force_zero=False):
    esc=lambda x:escape(str(x),quote=True)
    values=[v for _,_,points,_ in series for v in points if v is not None]
    if not values:
        return "<p>No qualified results or targets yet.</p>"
    low=0 if force_zero else max(0,min(values)-5)
    high=max(low+10,max(values)*1.1 if force_zero else max(values)+5)
    start,end=70,530
    lefts=[start+k*(end-start)/3 for k in range(4)]
    def y(v):return 155-(v-low)*112/(high-low)
    shapes=[]
    for i in range(4):
        v=low+(high-low)*i/3
        row=y(v)
        shapes.append(f'<path d="M{start} {row:.2f}H{end}" stroke="#dae8eb"/>'
                      f'<text x="62" y="{row+4:.2f}" text-anchor="end">{v:.0f}</text>')
    for name,color,points,dash in series:
        for j,v in enumerate(points):
            if v is None:
                continue
            if j and points[j-1] is not None:
                shapes.append(f'<path d="M{lefts[j-1]:.2f},{y(points[j-1]):.2f} '
                              f'L{lefts[j]:.2f},{y(v):.2f}" stroke="{color}" stroke-width="2.8" '
                              + ('stroke-dasharray="6 4"' if dash else "")+' fill="none"/>')
            shapes.append(f'<circle cx="{lefts[j]:.2f}" cy="{y(v):.2f}" r="4" fill="{color}">'
                          f'<title>{esc(name)} · {v:g} {esc(ylabel)}</title></circle>')
    for j,label in enumerate(("Start","Season 1","Season 2","Season 3")):
        shapes.append(f'<text x="{lefts[j]:.2f}" y="177" text-anchor="middle">{label}</text>')
    return (f'<svg viewBox="0 0 564 189" width="100%" role="img" aria-label="{esc(title)}"'
            ' style="font:13px system-ui;fill:#345665"><text x="18" y="24">'
            +esc(ylabel)+'</text>'+"".join(shapes)+'</svg>')

def render_seasons(payload,*,demo=False):
    r=prepare(payload)
    esc=lambda x:escape(str(x),quote=True)
    badges={"test_protocol":"Protocol test","device_estimate":"Device estimate","reported":"Athlete-reported"}
    paths=r["results"]; chart=[]; goals=[]; rows=[]; legend=[]
    for i,path in enumerate(paths):
        color=COLORS[i]; name=esc(path["name"])
        caps=[None]+[s["cap"]/60 for s in path["seasons"]]
        chart.append((path["name"],color,caps,False))
        goals.append((path["name"]+" goal",color,[r["watts"]]+[s["goal"] for s in path["seasons"]],True))
        legend.append(f'<span style="color:{color};font-weight:700">● {name}</span>')
        for s in path["seasons"]:
            state=("Exceeds "+", ".join(s["failures"])) if s["failures"] else "Within entered limits"
            target=(f'{s["goal"]:g} W goal' if s["goal"] is not None else "—")
            seen=r["retests"].get(s["season"])
            rows.append(f'<tr><th scope="row">{name}<br>Season {s["season"]}</th>'
                        f'<td>{s["dose"]/60:g} planned / {s["cap"]/60:g} available h/wk<br>{s["weeks"]:g} weeks'
                        f'<br>{s["planned_hours"]:g} h planned total</td><td>{s["ride"]:g} min, {s["hard"]:g} hard days/wk'
                        f'<br>{esc(state)}</td><td>{esc(s["focus"])}</td><td>{target}'
                        +(f'<br>{seen:g} W matched retest' if seen is not None else "")
                        +f'<br>{esc(s["check"])}</td></tr>')
    goals.append(("Same-protocol tested FTP","#152a30",[r["watts"] if r["evidence"]=="test_protocol" else None]
                  +[r["retests"].get(i) for i in (1,2,3)],False))
    evidence_card = """
<section class="panel"><p class="kicker">Real-data check · not part of the fictional charts</p>
<h2>Why these aren’t FTP forecasts</h2>
<p>On 27 riders from <a href="https://doi.org/10.5281/zenodo.15115940">Train2Adapt</a>, we predicted the change
in 12-week 4 km test power using only starting 4 km power and VO₂max. The model missed by
<strong>0.140 W/kg</strong> on average; the simple group mean from the training riders missed by
<strong>0.132 W/kg</strong> on the same holdouts (no-change baseline: 0.141 W/kg).</p>
<p class="muted">No 12-week forecast is displayed as validated. Ride traces and graded lab tests were checked
separately; they do not link increased weekly time to later same-protocol FTP across seasons.</p></section>"""
    return f"""
<section class="panel decision"><p class="kicker">{"Fictional example" if demo else "Local season plan"}</p>
<h2>Three-season training plan</h2><p><strong>Starting FTP: {r["watts"]:g} W.</strong>
{badges[r["evidence"]]} · {esc(r["protocol"])} · {r["date"]}. FTP stays separate from late-effort power and VO₂max.</p>
<p class="muted">This planning view does not predict how many watts more training buys, or roll a short-block forecast forward.</p></section>
<div class="grid"><section class="panel"><h2>What the schedule makes possible</h2>
{svg(chart,"Available cycling hours by path and season","h/week",force_zero=True)}
<p>{" &nbsp; ".join(legend)}</p><p class="muted">The lines are available weekly hours, not completed training or prescribed intensity.</p></section>
<section class="panel"><h2>FTP checkpoints, not predictions</h2>
{svg(goals,"FTP planning goals and observed protocol test points by season","W")}
<p><strong>Dashed:</strong> coach-entered goals, not model outputs. <strong>Dark:</strong> same-protocol observed results, only where supplied.</p>
<p class="muted">A missed or incompatible test stays blank. The graph never converts late-test watts to FTP.</p></section></div>
<section class="panel"><h2>What would change each season?</h2>
<div class="table" tabindex="0" aria-label="Season training comparison"><table>
<thead><tr><th>Path and season</th><th>Cycling dose</th><th>Practical limits</th><th>Focus if feasible</th><th>What to retest</th></tr></thead>
<tbody>{"".join(rows)}</tbody></table></div>
<p class="muted">Complete the volume you can absorb before adding more. Track actual easy hours, hard sessions, sleep and other sports, then reassess the next season's plan. A schedule opening up is not evidence of a physiological gain.</p></section>{evidence_card}"""

def demo_seasons():
    def season(cap,dose,ride,hard,goal,focus,check):
        return dict(weeks=24,available_minutes=cap,planned_minutes=dose,
                    longest_available_minutes=ride,longest_planned_minutes=ride-10,
                    max_hard_days=1,hard_days=hard,ftp_goal_w=goal,focus=focus,check=check)
    common=season(360,330,115,1,255,"Improve consistency without making the week harder.",
                  "Repeat the FTP protocol and late power after the same prior work.")
    return dict(kind="kona_season_plan_v1",ftp_anchor=dict(date="2026-12-01",watts=250,evidence="test_protocol",
                protocol="Fictional athlete’s repeatable 20-minute FTP protocol (same setup and calculation)"),
                paths=[
                  dict(name="Schedule stays tight",seasons=[dict(common),
                       season(360,330,115,1,260,"Keep aerobic consistency; one quality slot if recovered.",
                              "Retest FTP and submaximal HR/power under matched conditions."),
                       season(360,330,115,1,263,"Rehearse event pacing and fueling within the same time.",
                              "Look for better late power and execution, not only a higher FTP.")]),
                  dict(name="More ride time from Season 2",seasons=[dict(common),
                       season(480,420,145,1,265,"Use the available time for easy riding, without adding another hard day.",
                              "Check actual volume, recovery and repeatable late power before adding more."),
                       season(540,480,165,1,273,"If the extra easy dose was absorbed, extend race-specific endurance.",
                              "Retest FTP and late test power separately; check race execution.")])])
