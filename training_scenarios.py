"""One-block, history-conditioned cycling scenarios; not causal estimates."""
import argparse
from datetime import date, timedelta
import itertools
import json
from pathlib import Path
import random
from statistics import mean
from cycling_decision import day, number, obj, token

BANDS = ("easy_min", "threshold_min", "high_min")
DRAWS = 384

def dose(record, days):
    mins = tuple(number(record.get(k), k, 0, days * 360) for k in BANDS)
    total = sum(mins)
    if not 1 <= total <= days * 360:
        raise ValueError("Report positive cycling time across all three bands.")
    strain = number(record.get("high_strain_days"), "high-strain days", 0, days) / days
    sub, high = mins[1] / total, mins[2] / total
    return mins, (total / 60, sub, high, strain, sub * strain)

def fit(rows):
    """Standardized ridge with fixed shrinkage and an unpenalized intercept."""
    xs, ys = zip(*rows)
    p = len(xs[0])
    cols = list(zip(*xs))
    center = [mean(c) for c in cols]
    scale = [max(mean((v-m)**2 for v in c)**.5, .000001) for c,m in zip(cols,center)]
    zs = [[(v-m)/s for v,m,s in zip(x,center,scale)] for x in xs]
    y0 = mean(ys)
    a = [[sum(z[i]*z[j] for z in zs) + (2 if i==j else 0) for j in range(p)]
         + [sum(z[i]*(y-y0) for z,y in zip(zs,ys))] for i in range(p)]
    for j in range(p):
        a[j] = [v/a[j][j] for v in a[j]]
        for i in range(p):
            if i != j:
                w = a[i][j]
                a[i] = [u-w*v for u,v in zip(a[i],a[j])]
    return lambda x: y0 + sum(b[-1]*(v-m)/s for b,v,m,s in zip(a,x,center,scale))

def supported(x, rows):
    points = [r[0][:4] for r in rows]
    x = x[:4]
    lows, highs = [min(c) for c in zip(*points)], [max(c) for c in zip(*points)]
    return (all(lo-1e-9 <= v <= hi+1e-9 for v,lo,hi in zip(x,lows,highs))
            and min(sum(((v-w)/max(hi-lo,1e-8))**2 for v,w,hi,lo
                        in zip(x,y,highs,lows))**.5 for y in points) <= .40)

def summarize(p):
    p = obj(p, "scenario input")
    if p.get("kind") != "kona_cycling_scenarios_v1":
        raise ValueError("Expected kona_cycling_scenarios_v1.")
    cutoff = day(p.get("as_of"), "as-of date")
    days = number(p.get("block_days"), "block days", 7, 42)
    if int(days) != days:
        raise ValueError("Use whole block days.")
    protocol = token(p.get("evidence_context_id"), "evidence context ID")
    metric = token(p.get("goal_metric"), "goal metric")
    low = number(p.get("threshold_band_from_pct"), "threshold-band floor", 50, 110)
    high = number(p.get("high_band_from_pct"), "high-band floor", 70, 150)
    if low >= high:
        raise ValueError("High-band floor must exceed threshold-band floor.")
    worthwhile = number(p.get("worthwhile_w"), "worthwhile change", 1, 100)
    history = p.get("history")
    if not isinstance(history,list) or len(history)>120:
        raise ValueError("Provide a list of at most 120 ordered history blocks.")
    good, audit, used = [], [], set()
    prev = None
    for b in history:
        b = obj(b, "block")
        start,end,before,after,known = (day(b.get(k), k) for k in
                                       ("start","end","before_date","after_date","known_on"))
        if ((end-start).days+1 != days or not 1 <= (start-before).days <= 7
                or not 1 <= (after-end).days <= 7 or known < after
                or (prev is not None and before <= prev)):
            raise ValueError("History must have ordered, disjoint protocol-length blocks and benchmark windows.")
        prev = after
        for k in ("before_id","after_id"):
            uid = token(b.get(k), "benchmark activity ID")
            if uid in used:
                raise ValueError("Reused benchmark activity.")
            used.add(uid)
        pre,post = (number(b.get(k),k,1,1500) for k in ("before_w","after_w"))
        mins,x = dose(b,days)
        flag = ("Unavailable before cutoff" if known >= cutoff else
                "Unverified or unmatched test, dose or recovery context" if
                b.get("evidence_context_id") != protocol or b.get("verified") is not True
                or b.get("confounded") is not False else None)
        audit.append(dict(end=str(end), minutes=mins, strain=b["high_strain_days"],
                          change=None if flag else post-pre, flag=flag))
        if not flag:
            good.append((x,post-pre,start,known,after))
    errors, skipped = [],0
    for i,(x,delta,start,known,after) in enumerate(good):
        earlier = [r[:2] for r in good[:i] if r[3] < start]
        if len(earlier)<8:
            continue
        if not supported(x,earlier):
            skipped += 1
            continue
        errors.append((delta-fit(earlier)(x),delta,delta-mean(y for _,y in earlier[-3:])))
    mae = [mean(abs(e[j]) for e in errors) if errors else None for j in range(3)]
    passes = len(errors)>=4 and mae[0]<min(mae[1:])
    anchor = obj(p.get("current_benchmark"),"current benchmark")
    anchor_day = day(anchor.get("date"),"current benchmark date")
    known = day(anchor.get("known_on"),"current benchmark availability")
    freshness = (cutoff-anchor_day).days <= 14
    if not anchor_day<=known<cutoff or anchor.get("verified") is not True or anchor.get("evidence_context_id")!=protocol:
        raise ValueError("Use an available, verified baseline on the same benchmark protocol.")
    if good and anchor_day < good[-1][4]:
        raise ValueError("Current benchmark predates the latest eligible benchmark.")
    anchor_w = number(anchor.get("watts"),"baseline watts",1,1500)
    plans,recovery = p.get("plans"),p.get("recovery_assumptions")
    if not isinstance(plans,list) or not 2<=len(plans)<=8 or not isinstance(recovery,dict) or not 1<=len(recovery)<=5:
        raise ValueError("Use 2–8 plans and 1–5 recovery assumptions.")
    candidates, names = [],set()
    for plan in plans:
        plan = obj(plan,"plan")
        name = token(plan.get("name"),"plan name")
        if name in names:
            raise ValueError("Plan names must be distinct.")
        names.add(name)
        for label,n in recovery.items():
            mins,x = dose({**plan,"high_strain_days":n},days)
            candidates.append((name,token(label,"recovery label"),mins,n,x))
    if max(sum(r[2]) for r in candidates)-min(sum(r[2]) for r in candidates)>1e-8:
        raise ValueError("Keep total cycling time identical across plans.")
    rows = [r[:2] for r in good]
    model = fit(rows) if passes and freshness else None
    rng = random.Random(1987)
    batches = []
    if model:
        for _ in range(DRAWS):
            boot = []
            while len(boot)<len(rows):
                i = rng.randrange(len(rows)-1)
                boot.extend(rows[i:i+2])
            batches.append((fit(boot[:len(rows)]),rng.choice(errors)[0]))
    scenarios = []
    for name,label,mins,n,x in candidates:
        why = ("Current benchmark is stale." if not freshness else
               "Training-and-strain combination is outside observed support." if not rows or not supported(x,rows) else
               "Replay is too thin or did not beat both simple baselines." if not passes else None)
        vals = sorted(b(x)+e for b,e in batches) if why is None else []
        scenarios.append(dict(plan=name,recovery=label,minutes=mins,strain_days=n,reason=why,
                              draws=len(vals),delta=model(x) if vals else None,
                              range_w=[vals[38],vals[345]] if vals else None))
    return dict(metric=metric,days=int(days),anchor_w=anchor_w,anchor_date=str(anchor_day),
                history=audit,eligible=len(rows),checked=len(errors),skipped=skipped,mae=mae,passes=passes,
                scenarios=scenarios,worthwhile_w=worthwhile,bands_pct=(low,high),
                probability=None,model_draws=len(batches))

def fictional():
    rng=random.Random(82)
    bands={"Polarized":(510,30,60),"Threshold-heavy":(420,150,30),"Mixed":(475,90,35)}
    recovery={"Better recovery":3,"Typical":8,"High strain":15}
    history=[]
    context="demo-same-meter-preload-zones-recovery"
    for i,(mins,strain) in enumerate(list(itertools.product(bands.values(),recovery.values()))*4):
        start=date(2023,1,1)+timedelta(days=32*i)
        end=start+timedelta(days=27)
        ex=end+timedelta(days=1)
        e,t,h=mins
        pre=250+rng.randrange(-5,7)
        delta=2+.044*t+.025*h-.68*strain-.004*t*strain
        history.append(dict(start=str(start),end=str(end),before_date=str(start-timedelta(days=1)),
                            after_date=str(ex),known_on=str(ex),before_id=f"demo-b{i}",after_id=f"demo-a{i}",
                            before_w=pre,after_w=round(pre+delta+rng.gauss(0,1.05),2),
                            evidence_context_id=context,verified=True,confounded=False,
                            high_strain_days=strain,**dict(zip(BANDS,mins))))
    last=history[-1]
    return dict(kind="kona_cycling_scenarios_v1",as_of=str(date.fromisoformat(last["after_date"])+timedelta(days=2)),
                block_days=28,goal_metric="12-minute power after standardized prior work",evidence_context_id=context,
                threshold_band_from_pct=90,high_band_from_pct=105,worthwhile_w=5,history=history,
                current_benchmark=dict(date=last["after_date"],known_on=last["known_on"],watts=last["after_w"],
                                       evidence_context_id=context,verified=True),
                recovery_assumptions=recovery,
                plans=[dict(name=k,**dict(zip(BANDS,v))) for k,v in bands.items()])

if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input",type=Path,nargs="?")
    parser.add_argument("--fictional-input",action="store_true")
    args=parser.parse_args()
    bundle=json.loads(args.input.read_text()) if args.input else fictional()
    print(json.dumps(bundle if args.fictional_input else summarize(bundle),indent=2,allow_nan=False))
