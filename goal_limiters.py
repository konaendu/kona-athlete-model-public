"""Coach-declared limiter hypotheses and schedule feasibility, never diagnoses."""
from cycling_decision import number, obj, token

LIMITERS = {
    "aerobic_ceiling": ("Aerobic ceiling", "A low measured VO₂max or repeatable fresh short power can justify checking aerobic power. Ramp estimates and watts alone do not identify the mechanism.",
                        "Compare repeatable fresh 5-minute power and, if available, measured gas exchange. Compare long intervals and microintervals only when the actual dose is distinguishable."),
    "threshold_fraction": ("Sustainable fraction", "A strong fresh test but relatively weak repeatable sustained power makes this worth checking.",
                           "Compare a protocol-matched sustained test; compare subthreshold work with the same time easy."),
    "economy": ("Aerobic economy / efficiency", "Power at a given heart rate is a useful field proxy, not measured mechanical efficiency.",
                "Repeat submaximal stages at matched cooling, cadence, fueling and fatigue. Gas exchange is needed to estimate oxygen cost directly."),
    "durability": ("Late-race durability", "A late fade despite a normal fresh benchmark could reflect training, pacing, fueling or heat.",
                   "Repeat late-effort power after the same duration, work and intensity pattern. Compare longer aerobic work with a time-matched quality block."),
    "fueling": ("Fuel availability and gut tolerance", "Late fade, missed fueling or GI symptoms can look like lack of fitness.",
                "Rehearse practiced intake and pacing with matched training load; log what actually went in and what stayed tolerated."),
    "heat": ("Heat, cooling and hydration", "Unmatched temperature, airflow or hydration can distort a power/HR comparison.",
             "Compare like conditions first; distinguish heat execution from adaptation."),
    "glycolytic": ("Short-power contribution / VLamax", "A protocol estimate can prompt a question, not set the direction. Lower is not universally better; the event and needed surge power matter.",
                   "Check repeated short and sustained efforts together; use a consistent lab/field protocol before interpreting any VLamax change."),
    "strength": ("Force, torque and local muscle fatigue", "A low-cadence fade can reflect position, gearing or local muscular load. It does not prove a strength deficit.",
                 "Test cadence/gearing and position first. Use a coach-reviewed force or strength assessment before making this the primary target."),
    "surges": ("Surge repeatability", "Strong first efforts with weaker repeats may matter more for a stochastic race than for steady flat pacing.",
               "Compare repeated short bouts with fixed work and recovery; track the loss across repeats and later sustained power."),
    "position": ("Position, aerodynamics and mechanics", "A sustainable speed gap can be mechanical rather than metabolic.",
                 "Check whether the athlete can hold the race position and power; compare routes or a controlled aero test."),
    "pacing": ("Pacing and specificity", "Early spikes or unfamiliar terrain can create late fade without a fitness change.",
               "Use a race-like rehearsal with a defined cap; compare late effort and execution."),
    "recovery": ("Recovery and life load", "Sleep, work stress and other training can change readiness. One HRV reading does not diagnose under-recovery.",
                 "Check whether the target dose fits the week and compare the next test after consistent recovery."),
    "central": ("Oxygen delivery / cardiovascular", "Ordinary power, HR and an estimated VO₂max cannot identify cardiac output or oxygen delivery as the bottleneck.",
                "Keep this unscored without appropriate testing. Concerning exercise symptoms warrant clinical evaluation, not a harder training block."),
    "pulmonary": ("Ventilation and gas exchange", "A low VO₂max alone is not evidence of small lungs or a need to increase lung capacity.",
                  "Do not assign respiratory training from power files. Use appropriate testing if breathing symptoms or a genuine gas-exchange concern warrant it."),
    "peripheral": ("Muscle oxygen use, capillaries and fiber traits", "These are plausible mechanisms, not quantities that can be recovered from a power curve.",
                   "Track a reproducible submaximal or durability outcome; leave the tissue mechanism unclassified without direct evidence."),
}

def constraints(value):
    v=obj(value,"lifestyle constraints")
    return {k:number(v.get(k),k,*bounds) for k,bounds in {
        "weekly_minutes":(0,2520),"longest_session_minutes":(0,480),"hard_sessions_per_week":(0,14)}.items()}

def assess(goal):
    g=obj(goal,"goal review")
    title=token(g.get("event"),"goal event")
    demand=token(g.get("demand"),"event demand")
    caps=constraints(g.get("constraints"))
    chosen=g.get("hypotheses")
    if not isinstance(chosen,list) or not 1<=len(chosen)<=8:
        raise ValueError("Choose one to eight coach-declared limiter hypotheses.")
    picks=[]
    for h in chosen:
        h=obj(h,"hypothesis")
        k=token(h.get("id"),"hypothesis ID")
        if k not in LIMITERS or k in [o[0] for o in picks]:
            raise ValueError("Use distinct recognized limiter IDs.")
        picks.append((k,token(h.get("evidence"),"hypothesis evidence")))
    routes=g.get("routes")
    if not isinstance(routes,list) or not 2<=len(routes)<=8:
        raise ValueError("Describe two to eight candidate routes.")
    result=[]; names=set()
    for r in routes:
        r=obj(r,"route")
        name=token(r.get("name"),"route name")
        if name in names:
            raise ValueError("Route names must be distinct.")
        names.add(name)
        loads=constraints(r.get("weekly_peak"))
        if loads["longest_session_minutes"]>loads["weekly_minutes"]:
            raise ValueError("The longest ride cannot exceed the busiest week’s total.")
        reasons=[k for k in caps if loads[k]>caps[k]]
        compare=r.get("scenario_plan")
        if compare is not None:
            compare=token(compare,"linked scenario plan")
        result.append(dict(name=name,objective=token(r.get("objective"),"route objective"),
                           check=token(r.get("next_check"),"repeatable check"),reasons=reasons,
                           loads=loads,scenario_plan=compare))
    return dict(event=title,demand=demand,caps=caps,hypotheses=picks,routes=result)

def demo_goal():
    return dict(event="Fictional athlete · hilly 70.3 bike leg",
                demand="Hold sustainable power late without losing the run.",
                constraints=dict(weekly_minutes=155,longest_session_minutes=105,hard_sessions_per_week=1),
                hypotheses=[
                    dict(id="economy",evidence="At the same submaximal watts, HR was higher late; heat and fueling weren’t controlled."),
                    dict(id="durability",evidence="Late 12-minute power faded after prior work; only one controlled comparison."),
                    dict(id="recovery",evidence="Shift work restricts long sessions and the number of quality days.")],
                routes=[
                    dict(name="More easy aerobic volume",objective="Build repeatable aerobic work if extra time really exists.",
                         next_check="Repeat the same late-effort test with matched fueling and conditions.",
                         weekly_peak=dict(weekly_minutes=210,longest_session_minutes=145,hard_sessions_per_week=0)),
                    dict(name="Subthreshold swap",objective="Swap some easy minutes for steady subthreshold work; do not add total time.",
                         next_check="Repeat submaximal HR/power and late power under matched conditions.",
                         scenario_plan="Threshold-heavy",weekly_peak=dict(weekly_minutes=150,longest_session_minutes=80,hard_sessions_per_week=1)),
                    dict(name="VO₂-focused route",objective="Test a short-power response if a confirmed fresh test points to an aerobic ceiling.",
                         next_check="Measure fresh short power as well as whether it carries over to late power.",
                         scenario_plan="Polarized",weekly_peak=dict(weekly_minutes=150,longest_session_minutes=75,hard_sessions_per_week=2)),
                    dict(name="Aerobic-first, same time",objective="Keep one quality slot and use the remaining time for sustainable aerobic work.",
                         next_check="Repeat the late benchmark; log completion, sleep and actual fueling.",
                         scenario_plan="Mixed",weekly_peak=dict(weekly_minutes=150,longest_session_minutes=95,hard_sessions_per_week=1))])
