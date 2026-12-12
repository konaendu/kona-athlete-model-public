"""One-block, history-conditioned cycling scenarios; not causal estimates."""
import argparse
from datetime import date, timedelta
import itertools
import json
from pathlib import Path
import random
from statistics import mean, stdev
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

def supported(x, rows, width=4):
    # Exclude engineered interactions from the distance metric.
    keys = (0,1,2,3,5,6,7,8,9) if width == 9 else (0,1,2,3)
    points = [tuple(r[0][j] for j in keys) for r in rows]
    x = tuple(x[j] for j in keys)
    lows, highs = [min(c) for c in zip(*points)], [max(c) for c in zip(*points)]
    return (all(lo-1e-9 <= v <= hi+1e-9 for v,lo,hi in zip(x,lows,highs))
            and min(sum(((v-w)/max(hi-lo,1e-8))**2 for v,w,hi,lo
                        in zip(x,y,highs,lows))**.5 for y in points) <= .40)

def athlete_features(record, origin, high_minutes, state_protocol):
    """Dated starting state and completed (or hypothetical future) interval minutes."""
    state = obj(record.get("state"), "athlete starting state")
    interval = obj(record.get("intervals"), "interval split")
    if state.get("protocol_id") != state_protocol:
        raise ValueError("Athlete test and HRV protocols must be comparable.")
    tested = day(state.get("test_date"), "physiology test date")
    observed = day(state.get("known_on"), "starting state availability")
    hrv_date = day(state.get("hrv_date"), "HRV observation date")
    if not (tested <= observed < origin and 0 < (origin-tested).days <= 60
            and hrv_date <= observed and 0 < (origin-hrv_date).days <= 7):
        raise ValueError("Physiology and HRV must be recent and known before the block.")
    if state.get("vo2_evidence") not in ("measured", "protocol_estimate"):
        raise ValueError("Label VO2max as measured or protocol-estimated.")
    if state.get("vlamax_evidence") != "protocol_estimate":
        raise ValueError("Use a comparable protocol-labeled VLamax estimate.")
    vo2 = number(state.get("vo2_ml_kg_min"), "VO2max", 15, 100)
    vla = number(state.get("vlamax_mmol_l_s"), "VLamax estimate", .01, 3)
    ratio = number(state.get("hrv_ratio"), "HRV relative to own baseline", .25, 2)
    long = number(interval.get("long_min"), "work in long above-threshold intervals", 0, high_minutes)
    micro = number(interval.get("micro_min"), "work in 30/15-type intervals", 0, high_minutes)
    if long+micro>high_minutes + 1e-8:
        raise ValueError("Long and microinterval minutes must fit inside total high-band minutes.")
    l, m = long/max(high_minutes, 1), micro/max(high_minutes, 1)
    return (vo2,vla,ratio,l,m,l*vo2,m*vla,(l-m)*ratio)


def decision_settings(p, plans):
    raw = p.get("decision_constraints")
    if raw is None:
        return None
    raw = obj(raw, "decision constraints")
    hours = number(raw.get("weekly_cycling_hours"), "weekly cycling hours", 0, 42)
    cap = number(raw.get("hard_days_per_week"), "weekly hard-day cap", 0, 7)
    reference = token(raw.get("reference_plan"), "reference plan")
    if cap != int(cap) or reference not in {token(obj(x, "plan").get("name"), "plan name") for x in plans}:
        raise ValueError("Use a whole hard-day cap and an existing reference plan.")
    return dict(weekly_cycling_hours=hours, hard_days_per_week=cap, reference_plan=reference)


def constraint_reason(settings, week_hours, hard_days):
    if settings is None:
        return None
    reasons = []
    if week_hours > settings["weekly_cycling_hours"] + 1e-8:
        reasons.append(f'Bike time exceeds budget ({week_hours:g} vs {settings["weekly_cycling_hours"]:g} h/week on average).')
    if hard_days > settings["hard_days_per_week"]:
        reasons.append(f'Hard-day cap exceeded ({hard_days:g} vs {settings["hard_days_per_week"]:g} per week).')
    return " ".join(reasons) or None


def paired_decision(settings, scenarios, batches, features, depths, worthwhile):
    """Only prefer a route that clears all feasible rivals in all tested recovery states."""
    names = list(dict.fromkeys(c["plan"] for c in scenarios if c["feasible"]))
    risks = list(dict.fromkeys(c["recovery"] for c in scenarios))
    cases = {(c["plan"], c["recovery"]):c for c in scenarios}
    comparisons = []
    reference = settings["reference_plan"]
    for name in names:
        for other in names:
            if name == other:
                continue
            for risk in risks:
                a,b = cases[name,risk],cases[other,risk]
                if a["delta"] is None or b["delta"] is None:
                    continue
                x,y = features[name,risk],features[other,risk]
                # Pair the same fitted coefficient draws. Residual errors for two
                # unobserved counterfactuals cannot be calibrated from this replay.
                diffs = sorted(f(x)-f(y) for f,_ in batches)
                comparisons.append(dict(plan=name, versus=other, recovery=risk,
                    central_w=a["delta"]-b["delta"], band_w=[diffs[38],diffs[345]],
                    comparison=("same cycling time" if sum(a["minutes"])==sum(b["minutes"])
                                else "different cycling time")))
    robust = [name for name in names
              if len([c for c in comparisons if c["plan"]==name and c["band_w"][0]>=worthwhile])
                 == (len(names)-1)*len(risks)]
    if reference not in names:
        reason = "Reference plan exceeds the athlete’s constraints; choose a feasible reference."
    elif len(names)<2:
        reason = "Fewer than two feasible plans; no strategy comparison."
    elif any(cases[name,risk]["delta"] is None for name in names for risk in risks):
        reason = "At least one feasible plan or recovery assumption is unsupported; no robust winner."
    elif len(robust)!=1:
        reason = "No approach cleared the worthwhile difference against every feasible rival across recovery assumptions."
    else:
        reason = "This is the strongest candidate to test under the supplied constraints, not a proven prescription."
        return dict(settings=settings, candidate=robust[0], reason=reason,
                    contrasts=comparisons, nearby_history=depths, probability=None)
    return dict(settings=settings, candidate=None, reason=reason,
                contrasts=comparisons, nearby_history=depths, probability=None)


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
    state_protocol = p.get("state_protocol_id")
    width = 9 if state_protocol is not None else 4
    if state_protocol is not None:
        state_protocol = token(state_protocol, "state protocol")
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
        if state_protocol and not flag:
            try:
                x += athlete_features(b,start,mins[2],state_protocol)
                if any(b["state"][k] != p["current_state"][k]
                       for k in ("vo2_evidence","vlamax_evidence")):
                    flag = "Physiology source type differs from the current profile"
            except (ValueError, KeyError, TypeError):
                flag = "Missing, stale or unmatched starting state or interval evidence"
        audit.append(dict(end=str(end), minutes=mins, strain=b["high_strain_days"],
                          change=None if flag else post-pre, flag=flag))
        if not flag:
            good.append((x,post-pre,start,known,after))
    errors, skipped = [],0
    for i,(x,delta,start,known,after) in enumerate(good):
        earlier = [r[:2] for r in good[:i] if r[3] < start]
        if len(earlier)<(24 if state_protocol else 8):
            continue
        if not supported(x,earlier,width):
            skipped += 1
            continue
        comparisons = (delta,delta-mean(y for _,y in earlier[-3:]))
        if state_protocol:
            comparisons += (delta-fit([(z[:5],y) for z,y in earlier])(x[:5]),)
        errors.append((delta-fit(earlier)(x),)+comparisons)
    mae = [mean(abs(e[j]) for e in errors) if errors else None for j in range(4 if state_protocol else 3)]
    passes = len(errors)>=(8 if state_protocol else 4) and mae[0]<min(mae[1:])
    anchor = obj(p.get("current_benchmark"),"current benchmark")
    anchor_day = day(anchor.get("date"),"current benchmark date")
    known = day(anchor.get("known_on"),"current benchmark availability")
    freshness = (cutoff-anchor_day).days <= 14
    if not anchor_day<=known<cutoff or anchor.get("verified") is not True or anchor.get("evidence_context_id")!=protocol:
        raise ValueError("Use an available, verified baseline on the same benchmark protocol.")
    if good and anchor_day < good[-1][4]:
        raise ValueError("Current benchmark predates the latest eligible benchmark.")
    anchor_w = number(anchor.get("watts"),"baseline watts",1,1500)
    repeats = anchor.get("repeats", [])
    if not isinstance(repeats,list) or len(repeats)>5:
        raise ValueError("Supply up to five comparable baseline repeats.")
    anchor_values = [anchor_w]
    if repeats:
        repeat_ids = {token(anchor.get("activity_id"),"anchor activity ID")}
        repeat_days = {anchor_day}
        for repeat in repeats:
            r = obj(repeat,"baseline repeat")
            uid = token(r.get("activity_id"),"repeat activity ID")
            observed = day(r.get("date"),"repeat date")
            available = day(r.get("known_on"),"repeat availability")
            if (uid in repeat_ids or observed in repeat_days or not 1 <= (anchor_day-observed).days <= 14
                    or not observed <= available < cutoff or r.get("verified") is not True
                    or r.get("evidence_context_id") != protocol):
                raise ValueError("Baseline repeats must be distinct, recent, comparable and available.")
            repeat_ids.add(uid)
            repeat_days.add(observed)
            anchor_values.append(number(r.get("watts"),"repeat watts",1,1500))
        anchor_w = mean(anchor_values)
    plans,recovery = p.get("plans"),p.get("recovery_assumptions")
    if not isinstance(plans,list) or not 2<=len(plans)<=8 or not isinstance(recovery,dict) or not 1<=len(recovery)<=5:
        raise ValueError("Use 2–8 plans and 1–5 recovery assumptions.")
    settings = decision_settings(p, plans)
    current = obj(p.get("current_state"), "current starting state") if state_protocol else None
    if current is not None:
        # Validate the actual current reading before applying hypothetical alternatives.
        athlete_features({"state":current,"intervals":{"long_min":0,"micro_min":0}},
                         cutoff, 0, state_protocol)
    candidates, names = [],set()
    for plan in plans:
        plan = obj(plan,"plan")
        name = token(plan.get("name"),"plan name")
        if name in names:
            raise ValueError("Plan names must be distinct.")
        names.add(name)
        hard = None if settings is None else number(plan.get("hard_days_per_week"), "plan hard days per week", 0, 7)
        if hard is not None and hard != int(hard):
            raise ValueError("Use whole plan hard days per week.")
        for label,n in recovery.items():
            assumption = obj(n,"state-aware recovery assumption") if state_protocol else {}
            strain = assumption.get("high_strain_days") if state_protocol else n
            mins,x = dose({**plan,"high_strain_days":strain},days)
            intervals, hrv = None,None
            if state_protocol:
                hrv = number(assumption.get("hrv_ratio"),"scenario starting HRV ratio",.25,2)
                intervals = plan.get("intervals")
                x += athlete_features({"state":{**current,"hrv_ratio":hrv},
                                       "intervals":intervals}, cutoff, mins[2],state_protocol)
            candidates.append((name,token(label,"recovery label"),mins,strain,x,intervals,hrv,hard))
    if settings is None and max(sum(r[2]) for r in candidates)-min(sum(r[2]) for r in candidates)>1e-8:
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
    scenarios, features, depths = [], {}, []
    effective_w = max(worthwhile, 2*stdev(anchor_values)) if repeats else worthwhile
    for name,label,mins,n,x,intervals,hrv,hard in candidates:
        week_hours = sum(mins)*7/days/60
        limit = constraint_reason(settings, week_hours, hard)
        allowed = limit is None
        why = (limit if not allowed else
               "Current benchmark is stale." if not freshness else
               "Training-and-strain combination is outside observed support." if not rows or not supported(x,rows,width) else
               "Replay is too thin or did not beat the required comparison models." if not passes else None)
        vals = sorted(b(x)+e for b,e in batches) if why is None else []
        scenarios.append(dict(plan=name,recovery=label,minutes=mins,strain_days=n,reason=why,
                              draws=len(vals),delta=model(x) if vals else None, intervals=intervals, hrv_ratio=hrv,
                              feasible=allowed, weekly_hours=week_hours, hard_days=hard,
                              range_w=[vals[38],vals[345]] if vals else None))
        if settings:
            features[name,label] = x
            # Descriptive, strictly reviewed history: near in dose and recovery,
            # not a comparison group or an intervention effect.
            keys = (0,1,2,3,5,6,7,8,9) if width==9 else (0,1,2,3)
            spans = {i:max((z[0][i] for z in rows), default=0)-min((z[0][i] for z in rows), default=0)
                     for i in keys}
            nearby = [r[1] for r in rows if sum(((r[0][i]-x[i])/max(spans[i],1e-8))**2
                                               for i in keys)**.5 <= .40]
            if len(nearby)<3 and vals:
                scenarios[-1].update(reason="Fewer than three nearby eligible history blocks.", delta=None,
                                     range_w=None, draws=0)
            depths.append(dict(plan=name,recovery=label,blocks=len(nearby),
                              mean_change_w=mean(nearby) if nearby else None))
    decision = paired_decision(settings, scenarios, batches, features, depths, effective_w) if settings else None
    return dict(metric=metric,days=int(days),anchor_w=anchor_w,anchor_date=str(anchor_day),
                anchor_count=len(anchor_values), anchor_sd=stdev(anchor_values) if repeats else None,
                history=audit,eligible=len(rows),checked=len(errors),skipped=skipped,mae=mae,passes=passes,
                scenarios=scenarios,worthwhile_w=worthwhile,bands_pct=(low,high),
                probability=None,model_draws=len(batches), decision=decision, effective_w=effective_w,
                state=None if current is None else {k:current[k] for k in
                    ("vo2_ml_kg_min","vo2_evidence","vlamax_mmol_l_s","vlamax_evidence",
                     "test_date","hrv_ratio","hrv_date")})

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

def fictional_state(profile="aerobic-ceiling"):
    """Fictional profiles and effects to exercise ranking changes, not physiological priors."""
    if profile not in ("aerobic-ceiling", "higher-vlamax"):
        raise ValueError("Unknown fictional profile.")
    p = fictional()
    rng = random.Random(83)
    profile_values = {"aerobic-ceiling":(44,.25), "higher-vlamax":(54,.78)}
    protocols = {"Long efforts":(60,0),"30/15s":(0,60),"Mixed format":(30,30)}
    recovery = {"Higher HRV · lower stress":(1.10,3),
                "Higher HRV · higher stress":(1.10,15),
                "Lower HRV · lower stress":(.85,3),
                "Lower HRV · higher stress":(.85,15)}
    def state(origin, key, hrv):
        test = str(origin-timedelta(days=2))
        vo2,vla = profile_values[key]
        return dict(protocol_id="fictional-lab-field-and-hrv",test_date=test,known_on=test,hrv_date=test,
                    vo2_ml_kg_min=vo2,vlamax_mmol_l_s=vla,hrv_ratio=hrv,
                    vo2_evidence="measured",vlamax_evidence="protocol_estimate")
    patterns = list(itertools.product(profile_values,protocols.values(),recovery.values()))
    blocks=[]
    for i,(key,(long,micro),(ratio,strain)) in enumerate(patterns*4):
        start=date(2020,1,1)+timedelta(days=32*i)
        end=start+timedelta(days=27)
        ex=end+timedelta(days=1)
        # Arbitrary conditional effects intentionally reverse between fictional states.
        expected = (long*.13+micro*.01 if key=="aerobic-ceiling" else micro*.14+long*.01)
        delta = expected- .43*strain + (long-micro)*.14*(ratio-1) +rng.gauss(0,.65)
        pre=252+rng.randrange(-7,8)
        blocks.append(dict(start=str(start),end=str(end),before_date=str(start-timedelta(days=1)),
                           after_date=str(ex),known_on=str(ex),before_id=f"phys-b{i}",after_id=f"phys-a{i}",
                           before_w=pre,after_w=round(pre+delta,2),evidence_context_id=p["evidence_context_id"],
                           verified=True,confounded=False, easy_min=490,threshold_min=50,high_min=60,
                           high_strain_days=strain,state=state(start,key,ratio),
                           intervals=dict(long_min=long,micro_min=micro)))
    last=blocks[-1]
    cutoff=date.fromisoformat(last["after_date"])+timedelta(days=3)
    p.update(as_of=str(cutoff),history=blocks,current_state=state(cutoff,profile,1.10),
             state_protocol_id="fictional-lab-field-and-hrv",
             current_benchmark=dict(date=last["after_date"],known_on=last["known_on"],watts=last["after_w"],
                                    evidence_context_id=p["evidence_context_id"],verified=True),
             plans=[dict(name=k,easy_min=490,threshold_min=50,high_min=60,
                         intervals=dict(long_min=v[0],micro_min=v[1])) for k,v in protocols.items()],
             recovery_assumptions={k:dict(hrv_ratio=v[0],high_strain_days=v[1]) for k,v in recovery.items()})
    return p


def training_strategy_demo():
    """A fictional single athlete; designed to expose schedule and evidence limits."""
    p = fictional()
    rng = random.Random(841)
    mixes = {"Keep the current mix":(1550,100,30), "More subthreshold":(1450,200,30),
             "More easy volume":(1790,100,30), "Polarized":(1530,45,105),
             "Stretch the week":(2270,100,30)}
    rows = list(itertools.product(list(mixes.values())[:4], (3,8,15)))*4
    blocks=[]
    for i,((e,t,h),strain) in enumerate(rows):
        start=date(2022,1,1)+timedelta(days=32*i)
        after=start+timedelta(days=28)
        pre=258+rng.randrange(-5,6)
        delta=.026*(e-1550)+.088*(t-100)+.011*(h-30)-.72*strain-.007*(t-100)*strain
        blocks.append(dict(start=str(start),end=str(after-timedelta(days=1)),
                           before_date=str(start-timedelta(days=1)),after_date=str(after),known_on=str(after),
                           before_id=f"scenario-before-{i}",after_id=f"scenario-after-{i}",
                           before_w=pre,after_w=round(pre+delta+rng.gauss(0,.85),2),
                           evidence_context_id=p["evidence_context_id"],verified=True,confounded=False,
                           easy_min=e,threshold_min=t,high_min=h,high_strain_days=strain))
    last=blocks[-1]
    p.update(as_of=str(date.fromisoformat(last["after_date"])+timedelta(days=2)),history=blocks,
             current_benchmark=dict(date=last["after_date"],known_on=last["known_on"],watts=last["after_w"],
                                   evidence_context_id=p["evidence_context_id"],verified=True),
             decision_constraints=dict(weekly_cycling_hours=8.5,hard_days_per_week=2,
                                       reference_plan="Keep the current mix"),
             plans=[dict(name=k,hard_days_per_week=(2 if k in ("More subthreshold","Polarized") else 1),
                         **dict(zip(BANDS,v))) for k,v in mixes.items()])
    return p


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input",type=Path,nargs="?")
    parser.add_argument("--fictional-input",action="store_true")
    parser.add_argument("--profile", choices=("aerobic-ceiling", "higher-vlamax"))
    parser.add_argument("--strategy-demo", action="store_true")
    args=parser.parse_args()
    if sum(map(bool,(args.input,args.profile,args.strategy_demo))) > 1:
        parser.error("Choose a local input or a fictional profile, not both.")
    bundle=(json.loads(args.input.read_text()) if args.input else
            fictional_state(args.profile) if args.profile else training_strategy_demo() if args.strategy_demo else fictional())
    print(json.dumps(bundle if args.fictional_input else summarize(bundle),indent=2,allow_nan=False))
