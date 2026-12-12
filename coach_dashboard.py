"""Local browser test bench for the Kona cycling decision report (Python 3.10+)."""
import argparse
import base64
import copy
from html import escape
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path

from cycling_decision import build_report, design_revision
from training_scenarios import summarize, fictional, fictional_state
from budget_review import budget_review, budget_page, BUDGET_STYLE, BUDGET_SCRIPT, ordering_note
from goal_limiters import assess, demo_goal, LIMITERS
from season_view import calendar_components, demo_seasons, render_seasons
from season_plan import season
from athlete_lab import make_fictional, render_unified

ROOT = Path(__file__).resolve().parent
MAX_BYTES = 2_000_000
ARMS = {"more_easy": "More easy", "more_subthreshold": "More subthreshold"}
DEMOS = {"signal": "Directional signal", "mixed": "Mixed results",
         "thin": "Missing benchmark"}

STYLE = """
*{box-sizing:border-box}body{margin:0;background:#edf3f5;color:#112a34;
font:16px/1.55 system-ui,sans-serif}main{max-width:1120px;margin:auto;padding:28px 18px 56px}
header{background:#102e3b;color:#f3fbfc;border-radius:24px;padding:clamp(22px,5vw,52px);
border-bottom:6px solid #56d6ae}h1,h2,h3,p{margin:0 0 .65rem}
h1{font-size:clamp(2.25rem,7vw,4rem);line-height:1.04;letter-spacing:-.055em}
h2{font-size:1.55rem;line-height:1.2;letter-spacing:-.025em}h3{font-size:1.02rem}
.kicker{font-size:.78rem;font-weight:750;letter-spacing:.13em;text-transform:uppercase}
header .kicker{color:#7fefca}header p:last-child{color:#d6ecee;max-width:60ch}
.controls,.panel,.next{background:#fff;padding:20px;border-radius:18px;margin-top:14px;
border:1px solid #d1e1e5}.controls{display:flex;flex-wrap:wrap;align-items:center;gap:8px}
.controls p{width:100%;margin:0;font-size:.9rem;color:#46626e}
button,label.file{font:inherit;font-weight:680;padding:8px 12px;border:1px solid #8baab1;
border-radius:9px;background:#f3f9fa;color:#133d49;cursor:pointer}
button[aria-pressed=true],label.file{background:#16526a;color:#fff;border-color:#16526a}
button:focus-visible,label.file:focus-within{outline:3px solid #167a60;outline-offset:3px}
label.file input{max-width:100%;font:inherit}input[type=text]{font:inherit;padding:7px;border:1px solid #8baab1;border-radius:8px;max-width:100%}
.decision{border-left:6px solid #388b78}.decision.hold{border-left-color:#af691e}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:14px}.grid .panel{margin-top:0}
.grid,.next{margin-top:14px}.muted{color:#46626e}.value{font-weight:750;font-variant-numeric:tabular-nums}
ul{padding-left:1.2rem}.table{overflow:auto}table{width:100%;border-collapse:collapse;text-align:left}
td,th{padding:8px 9px;border-bottom:1px solid #dbe8ea}th{font-size:.79rem;color:#365966}
tr:last-child td{border:0}.pill{display:inline-block;background:#ecf6ef;color:#225d48;
padding:2px 8px;border-radius:12px;font-weight:680}.no{color:#894610}.error{color:#922c22}
.bar{display:flex;min-width:130px;height:8px;border-radius:8px;overflow:hidden;background:#e2eef1;margin-top:5px}
.bar span:nth-child(1){background:#417b9f}.bar span:nth-child(2){background:#2f896e}
.bar span:nth-child(3){background:#b8cbd0}
[hidden]{display:none!important}code{overflow-wrap:anywhere}
@media(max-width:700px){.grid{grid-template-columns:1fr}main{padding:12px 12px 28px}td,th{padding:7px}header{border-radius:17px}.panel{padding:15px}}
"""

def html(value):
    return escape(str(value), quote=True)

def watts(value):
    return "—" if value is None else f"{value:g} W"

def overview(review):
    if review is None:
        return ("No block comparison", "Only fresh-test results were loaded.",
                "Import a completed training block and comparable before/after late-effort benchmarks.")
    status, reason = review["status"], review["reason"]
    if status == "directional_observation":
        arm = ARMS[review["direction"]]
        return ("Directional signal", f"{arm} had the better observed change in these matched blocks.",
                f"Consider {arm.lower()} as a hypothesis. Keep the time budget fixed and repeat "
                "the same late-effort benchmark before making a stronger call.")
    if status == "insufficient":
        if reason == "completed_blocks_did_not_isolate_the_swap":
            return ("Training doses not comparable", "The completed blocks didn’t isolate the easy/subthreshold swap.",
                    "Review completed minutes in the same power zones and check where the remaining time went.")
        return ("Not enough comparable data", "One or more planned blocks or comparable benchmarks are missing or flagged.",
                "Fix the flagged evidence or record the missing benchmark under the same conditions. Don’t rank the approaches yet.")
    if not review["revision_matched"]:
        return ("No directional call", "The comparison was not matched to a separately saved design digest.",
                "Use the digest saved before the first benchmark, or treat this comparison as exploratory.")
    return ("Mixed or unresolved", "These blocks don’t support a clear preference between the two approaches.",
            "Check whether the change is repeatable under the same protocol. Keep the next comparison and worthwhile change fixed in advance.")

CAPS = {"weekly_minutes":"cycling time in busiest week",
        "longest_session_minutes":"longest ride", "hard_sessions_per_week":"hard sessions per week"}

def render_goal(goal, outcomes=None, *, demo=False):
    g = assess(goal)
    evidence = ""
    for key, clue in g["hypotheses"]:
        name, mechanism, check = LIMITERS[key]
        evidence += f'<h3>{html(name)}</h3><p>{html(clue)} <strong>Not confirmed.</strong> {html(check)}</p>'
    caps = "; ".join(f"{CAPS[k]}: {v:g}" + (" min" if "min" in k else "") for k,v in g["caps"].items())
    rows = []
    candidates = outcomes or []
    for route in g["routes"]:
        why = ", ".join(CAPS[k] for k in route["reasons"])
        if why:
            flag = f'<strong class="no">Doesn’t fit:</strong> {html(why)}'
        else:
            flag = "Within the entered limits; not a safety clearance"
        matches = [c for c in candidates if c["plan"] == route["scenario_plan"] and c["delta"] is not None]
        if why:
            effect = "Not actionable under these limits"
        elif matches:
            effect = f'Broad reference: {html(route["scenario_plan"])}. ' + "; ".join(
                f'{html(c["recovery"])} {c["delta"]:+.1f} W' for c in matches)
        else:
            effect = "Not scored by the current model"
        rows.append(f'<tr><th>{html(route["name"])}</th><td>{html(route["objective"])}</td>'
                    f'<td>{flag}</td><td>{effect}</td><td>{html(route["check"])}</td></tr>')
    catalog = "".join(f'<h3>{html(v[0])}</h3><p>{html(v[1])} <strong>Check:</strong> {html(v[2])}</p>'
                      for v in LIMITERS.values())
    return f"""
<section class="panel decision"><p class="kicker">{"Fictional athlete" if demo else "Coach-entered goal review"}
· Race demands and limiters</p><h2>{html(g["event"])}</h2><p>{html(g["demand"])}</p>
<p><strong>Weekly limits:</strong> {html(caps)}.</p></section>
<section class="panel"><h2>What might be holding this athlete back?</h2>{evidence}
<p class="muted">These are hypotheses selected by the coach. A power or metabolic profile alone does not identify
a tissue, organ or cellular cause.</p></section>
<section class="panel"><h2>Which routes fit the athlete’s life?</h2>
<p>Numerical changes below, when available, refer to the target field test, not FTP or direct physiological adaptation.
The linked “threshold-heavy” and “polarized” scenarios represent broad training mixes, not exact subthreshold/VO₂ prescriptions.</p>
<div class="table" tabindex="0"><table><thead><tr><th>Route</th><th>Why test it</th><th>Constraint check</th>
<th>Modeled test change</th><th>How to tell if it helped</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>
<p class="muted">Added volume is outside the current equal-time model. Add time only as a separate, feasible experiment.</p></section>
<section class="panel"><details><summary>Full coaching checklist · {len(LIMITERS)} plausible limiters</summary>{catalog}</details></section>"""


def render_scenarios(payload, *, demo=False):
    r = summarize(payload)
    tag = "Fictional history" if demo else "Local history · coach-declared provenance"
    if isinstance(demo,str):
        tag += " / " + html(demo)
    state = r["state"]
    state_card = ""
    if state:
        state_card = (f'<p><strong>Starting profile:</strong> VO₂max {state["vo2_ml_kg_min"]:g} '
                      f'mL/kg/min ({html(state["vo2_evidence"].replace("_"," "))}); '
                      f'VLamax {state["vlamax_mmol_l_s"]:g} mmol/L/s (protocol estimate). '
                      f'Last measured HRV ratio: {state["hrv_ratio"]:.2f}× own baseline. '
                      f'Profile date {state["test_date"]}; HRV date {state["hrv_date"]}.</p>')
    mode = ("Compare long efforts, 30/15 work bouts or a mix at equal high-band minutes. "
            "The HRV values are assumptions relative to the rider’s baseline." if state else
            "VO₂max and VLamax are not used in this dose-only view. Open an athlete profile example to see the separate test.")
    low, high = r["bands_pct"]
    groups = list(dict.fromkeys(x["recovery"] for x in r["scenarios"]))
    options = "".join(f'<option value="{i}">{html(label)}</option>' for i,label in enumerate(groups))
    decision = r.get("decision")
    constraints_card = ""
    time_description = "Same scheduled cycling minutes across all plans."
    if decision:
        settings = decision["settings"]
        time_description = ("Same-time substitutions and extra-time plans are shown separately against "
                            + html(settings["reference_plan"]) + ".")
        headline = html(decision["candidate"] or "No clear winner")
        ref_case = next(c for c in r["scenarios"] if c["plan"] == settings["reference_plan"])
        explanation = (decision["reason"] if ref_case["feasible"] else
                       f'{ref_case["reason"]} Review the limits or choose a feasible reference and compare again.')
        constraints_card = (f'<section class="panel decision"><p class="kicker">Decision under constraints</p>'
                            f'<h2>{headline}</h2><p>{html(explanation)}</p>'
                            f'<p>Average bike budget over {r["days"]} days: <strong>{settings["weekly_cycling_hours"]:g} h/week</strong> and '
                            f'<strong>{settings["hard_days_per_week"]:g} hard days / week</strong>. '
                            f'Reference: {html(settings["reference_plan"])}. '
                            f'Worthwhile margin: {r["effective_w"]:.1f} W for the decision gate.</p></section>')
    sections = []
    for i,label in enumerate(groups):
        cases = [x for x in r["scenarios"] if x["recovery"] == label]
        table = []
        feasible = sum(c["feasible"] for c in cases)
        values = [c["delta"] for c in cases if c["feasible"] and c["delta"] is not None]
        takeaway = f"{feasible} of {len(cases)} fit the limits. {len(values)} supported. "
        if len(values) < 2:
            takeaway += "Fewer than two supported choices. No comparison."
        else:
            takeaway += f"Estimates span {max(values)-min(values):.1f} W among supported choices."
        for c in cases:
            e,t,h = c["minutes"]
            total = e+t+h
            if c["range_w"] is None:
                value = "Outside limits" if not c["feasible"] else "Evidence insufficient"
                band = html(c["reason"])
            else:
                lo,hi = c["range_w"]
                value, band = (f'{c["delta"]:+.1f} W', f'{lo:+.1f} to {hi:+.1f} W')
            split = (f'<br><small>{c["intervals"]["long_min"]:g} long / {c["intervals"]["micro_min"]:g} '
                     '30/15 work min</small>' if c["intervals"] else "")
            if decision:
                d = next(x for x in decision["nearby_history"] if x["plan"] == c["plan"] and x["recovery"] == label)
                ref = decision["settings"]["reference_plan"]
                contrast = next((x for x in decision["contrasts"] if x["plan"] == c["plan"]
                                 and x["versus"] == ref and x["recovery"] == label),None)
                ref_label = "current mix" if ref == "Keep the current mix" else html(ref)
                cmp = (f'<br><small>vs {ref_label}: {contrast["central_w"]:+.1f} W '
                       f'({contrast["band_w"][0]:+.1f} to {contrast["band_w"][1]:+.1f}; '
                       f'{contrast["comparison"]})</small>' if contrast else "")
                sample = (f', observed mean {d["mean_change_w"]:+.1f} W' if d["blocks"] else "")
                split += (f'<br><small>{c["weekly_hours"]:g} h/week · {c["hard_days"]:g} hard days · '
                          f'{d["blocks"]} nearby blocks{sample}</small>' + cmp)
            table.append(f'<tr><th scope="row">{html(c["plan"])}{split}</th><td>{e:g} / {t:g} / {h:g} min<br>'
                         f'<small>{100*e/total:.0f}% / {100*t/total:.0f}% / {100*h/total:.0f}%</small></td>'
                         f'<td class="value">{value}</td><td>{band}</td><td>{c["draws"]}</td></tr>')
        warning = (
            '<p class="no"><strong>Readiness warning:</strong> A negative result means lower test power '
            'under these assumptions. It could be temporary fatigue or lower readiness. '
            'Only a repeat under matched conditions after usual recovery can help separate that from lost fitness.</p>'
            if any(c["delta"] is not None and c["delta"] < 0 for c in cases) else "")
        sections.append(f'<div data-recovery-case="{i}" {"hidden" if i else ""}><p><strong>{cases[0]["strain_days"]:g} '
                        f'of {r["days"]} days</strong> classified as high strain.'
                        + (f' Starting HRV: {cases[0]["hrv_ratio"]:.2f}× own baseline (scenario).'
                           if cases[0]["hrv_ratio"] is not None else "")
                        + '</p><div class="table" tabindex="0">'
                        '<table><thead><tr><th>Plan</th><th>Easy / threshold band / high</th><th>Change vs starting test</th>'
                        '<th>Middle 80% of draws</th><th>Draws</th></tr></thead><tbody>'+"".join(table)+
                        '</tbody></table></div><p>'+html(takeaway)+'</p>'+warning+'</div>')
    replay = "No comparable holdouts yet."
    if r["checked"]:
        vals = " vs ".join(f"{v:.1f} W" for v in r["mae"])
        base = "model vs no change vs recent mean change"
        if state:
            base += " vs dose-only model on the same blocks"
        replay = f"{vals} average absolute error: {base}."
    rows = []
    for b in reversed(r["history"]):
        mins = " / ".join(f"{m:g}" for m in b["minutes"])
        value = "Withheld" if b["change"] is None else f'{b["change"]:+.1f} W'
        rows.append(f'<tr><td>{b["end"]}</td><td>{mins}</td><td>{b["strain"]:g}</td><td>{value}</td>'
                    f'<td>{html(b["flag"] or "Included")}</td></tr>')
    checks = ("The replay cleared the required comparisons. That is not prospective validation or proof of a better plan."
              if r["passes"] else "No evidence strong enough to use this model to compare plans yet.")
    sensitivity = ordering_note(r["scenarios"])
    start = (f'{r["anchor_w"]:.1f} W average across {r["anchor_count"]} comparable tests '
             f'(sample spread: {r["anchor_sd"]:.1f} W SD)' if r["anchor_count"] > 1 else
             f'{r["anchor_w"]:g} W from one test')
    goal_review = (render_goal(payload["goal_review"],r["scenarios"],demo=bool(demo))
                   if "goal_review" in payload else "")
    return f"""
<section class="panel decision signal"><p class="kicker">{tag} · Next-block simulator</p>
<h2>{r["days"]}-day projection: {html(r["metric"])}</h2>
<p>Starting point: <strong>{start}</strong>, latest test {r["anchor_date"]}. This is test power, not an FTP estimate.
{time_description} Estimates assume the dose is completed.</p>{state_card}</section>
{constraints_card}
<section class="panel" data-recovery-view><h2>Compare training mixes</h2>
<p><label>Recovery assumption <select data-recovery-choice>{options}</select></label></p>
<p role="status" aria-live="polite" aria-atomic="true" data-recovery-status></p>
{"".join(sections)}
<p class="muted">Bands relative to the recorded threshold reference: easy below {low:g}%, threshold-focused
{low:g}–under {high:g}%, high at or above {high:g}%. These cutoffs define the inputs, not recommended intensities.</p>
<p><strong>{sensitivity}</strong></p>
<p class="muted">Draws express model sensitivity, not a chance of success. A run reuses the same draw setup across plans.</p></section>
<div class="grid"><section class="panel"><h2>What the history supports</h2>
<p><strong>{r["eligible"]} of {len(r["history"])}</strong> blocks met the input checks.
<strong>{r["checked"]}</strong> chronological comparisons; {r["skipped"]} outside the training history at that point.</p>
<p>{replay}</p><p>{checks}</p><p>Historical replay uses what was actually completed, not what the coach knew before the block.
Nearby-block means are descriptive. Paired bands show fitted-model sensitivity only; they are not calibrated prediction intervals or proof of cause.</p></section>
<section class="panel"><h2>Coach’s next check</h2>
<p>Use {r["effective_w"]:g} W as the comparison margin. Repeat the configured benchmark
(<strong>{html(r["metric"])}</strong>) under matched conditions. Log completed training, recovery and confounders.</p>
<p>{mode}</p><p>The model does not diagnose a limiter, optimize physiology, or prescribe a plan.</p></section></div>
<section class="panel"><details><summary>Inspect completed training history ({len(rows)} blocks)</summary>
<div class="table" tabindex="0"><table><thead><tr><th>Block ending</th><th>Easy / threshold / high (min)</th>
<th>High-strain days</th><th>Power change</th><th>Evidence</th></tr></thead>
<tbody>{"".join(rows)}</tbody></table></div></details></section>{goal_review}"""


def render_report(payload, revision=None, fictional=False):
    if not isinstance(payload, dict):
        raise ValueError("Choose an analyzer session or a cycling evidence JSON object.")
    if payload.get("kind") == "kona_unified_athletes_v1":
        return render_unified(payload)
    if payload.get("kind") == "kona_season_plan_v1":
        return render_seasons(payload)
    if payload.get("kind") == "kona_goal_review_v1":
        return render_goal(payload)
    if payload.get("kind") == "kona_cycling_scenarios_v1":
        if revision:
            raise ValueError("The design digest is for matched-block reviews, not scenario history.")
        return render_scenarios(payload)
    if payload.get("kind") in ("kona_studio_session", "kona_cycling_test_v1"):
        payload = {"test": payload}
    result = build_report(payload, expected_design_revision=revision)
    test, review = result["cycling_test"], result["block_review"]
    title, message, next_check = overview(review)
    if fictional and review is not None:
        label = "Fictional demo"
    elif test and test["source"] == "analyzer_demo":
        label = "Analyzer demo"
    else:
        label = "Local import · input evidence labels retained"
    signal = "signal" if review and review["direction"] else "hold"
    compare = "<p>No training blocks in this import. A fresh test does not establish whether easy or subthreshold helped.</p>"
    if review:
        blocks = payload.get("blocks", [])
        rows = []
        for b, r in zip(blocks, review["blocks"]):
            total, easy, sub = r["dose_min"]
            other = total - easy - sub
            # Values already checked by the numerical engine; clamp tiny arithmetic residue.
            bar = "".join(f'<span style="width:{100*max(0, x)/total:.3f}%"></span>'
                          for x in (easy, sub, other)) if total else ""
            delta = "Withheld" if r["change_w"] is None else f'{r["change_w"]:+g} W'
            before, after = (watts((b.get(k) or {}).get("mean_w")) for k in ("before", "after"))
            flags = "; ".join(f.replace("_", " ") for f in r["flags"]) or "Comparable by recorded inputs"
            rows.append(f'<tr><td>{html(b["end"])}<br>{html(ARMS[r["arm"]])}</td>'
                        f'<td>{total:g} min<br>{easy:g} easy · {sub:g} subthreshold · {other:g} other'
                        f'<div class="bar" aria-hidden="true">{bar}</div></td>'
                        f'<td>{before} → {after}</td><td class="value">{delta}</td><td>{html(flags)}</td></tr>')
        good = sum(row["change_w"] is not None for row in review["blocks"])
        count = len(payload["design"]["order"])
        contrast = review["contrast_w"]
        extra = (f' Mean change difference (more subthreshold minus more easy): <strong>{contrast:+g} W</strong>.'
                 if contrast is not None else "")
        compare = (f'<p><strong>{good} of {count}</strong> planned blocks have comparable pairs. '
                   f'Worthwhile change for the arm comparison: {payload["design"]["worthwhile_delta_w"]:g} W.{extra}</p>')
        if rows:
            compare += ('<div class="table" tabindex="0" aria-label="Completed block evidence"><table>'
                        '<thead><tr><th scope="col">Block ending</th><th scope="col">Completed riding</th>'
                        '<th scope="col">Late effort</th><th scope="col">Change</th>'
                        '<th scope="col">Evidence check</th></tr></thead><tbody>' + "".join(rows) + '</tbody></table></div>')
    tests = "<p>No fresh-test export in this import.</p>"
    if test:
        ramp = test["ramp"]
        review_ramp = test["ramp_stage_review"]
        lines = [f'Body mass: <strong>{test["mass_kg"]:g} kg</strong>.' if test["mass_kg"] is not None else
                 "Body mass not supplied."]
        if test["session_date"]:
            lines.append(f'Session date: {html(test["session_date"])}.')
        if ramp:
            lines += [f'Ramp: <strong>{watts(ramp.get("last_completed_w"))} completed</strong>; '
                      f'{watts(ramp.get("attempted_w"))} attempted'
                      + (f' for {ramp["attempted_seconds"]:g} s' if "attempted_seconds" in ramp else "")
                      + f'. {html(review_ramp["status"].replace("_", " "))}.']
            for field in ("issues", "missing"):
                if review_ramp[field]:
                    lines.append(html(field.title() + ": " + ", ".join(
                        x.replace("_", " ") for x in review_ramp[field])) + ".")
        for field, name in (("p3", "3-min"), ("p6", "6-min")):
            e = test["efforts"].get(field)
            if e:
                lines.append(f'{name}: <strong>{watts(e["mean_w"])}</strong> '
                             f'({html(e["evidence"].replace("_", " "))}).')
        fit = test["short_curve"]
        if "cp_w" in fit:
            lines.append(f'Two-point estimate: {watts(fit["cp_w"])} CP / {fit["w_prime_j"]/1000:g} kJ W′. '
                         f'{html(fit["status"].replace("_", " "))}; not a measured threshold.')
        else:
            lines.append(f'Fit withheld: {html(fit["reason"].replace("_", " "))}.')
        longer = test["longer_effort_check"]
        if longer["status"] == "single_longer_effort_checked":
            lines.append(f'Independent longer effort: {watts(longer["observed_w"])} observed vs '
                         f'{watts(longer["predicted_w"])} fitted. One comparison is not validation.')
        elif longer["status"] == "withheld":
            lines.append(f'Longer effort check withheld: {html(longer["reason"].replace("_", " "))}.')
        tests = "".join(f"<p>{line}</p>" for line in lines)
    return f"""
<section class="panel decision {signal}">
<p class="kicker">{html(label)} · Coaching read</p><h2>{html(title)}</h2><p>{html(message)}</p>
<p class="muted"><strong>Probability: not calibrated.</strong> Comparable pairs measure evidence coverage,
not the chance that a coaching choice is correct.</p></section>
<section class="panel"><p class="kicker">01 · What was done</p><h2>Completed blocks and late-effort results</h2>{compare}</section>
<div class="grid"><section class="panel"><p class="kicker">02 · What we measured</p><h2>Fresh-test snapshot</h2>{tests}</section>
<section class="panel"><p class="kicker">03 · What to do next</p><h2>Coach’s next check</h2><p>{html(next_check)}</p>
<p class="muted">Local review only. A better observed block does not show what would have happened on the other plan. No automatic changes.</p></section></div>"""

def dashboard_page(offline=False):
    case = json.loads((ROOT / "examples" / "cycling-blocks-fictional.json").read_text())
    # This digest is pinned to the public fictional design, not generated from a real import.
    revision = design_revision(case["design"])
    mixed, thin = copy.deepcopy(case), copy.deepcopy(case)
    mixed["blocks"][0]["after"]["mean_w"] = 253
    thin["blocks"][-1].pop("after")
    demos = dict(zip(DEMOS, (case, mixed, thin)))
    buttons = "".join(f'<button type="button" data-demo="{key}" aria-pressed="{str(key=="signal").lower()}">{label}</button>'
                      for key, label in DEMOS.items())
    buttons = ('<button type="button" data-demo="seasons" aria-pressed="false">Three seasons &amp; FTP</button>'
               '<button type="button" data-demo="goal" aria-pressed="false">Goal &amp; limiters</button>'
               '<button type="button" data-demo="scenarios" aria-pressed="false">Training scenarios</button>'
               + buttons.replace('aria-pressed="true"', 'aria-pressed="false"'))
    variants = {"profile-a": ("Profile A · lower VO₂max / lower VLamax", "aerobic-ceiling"),
                "profile-b": ("Profile B · higher VLamax", "higher-vlamax")}
    profiles = "".join(f'<button type="button" data-demo="{key}" aria-pressed="false">{title}</button>'
                       for key,(title,_) in variants.items())
    marker = '</button>'
    i = buttons.index(marker, buttons.index(marker, buttons.index(marker) + len(marker)) + len(marker)) + len(marker)
    buttons = buttons[:i] + profiles + buttons[i:]
    fixture = fictional()
    logo = base64.b64encode((ROOT / "kona-logo.png").read_bytes()).decode("ascii")
    views, season_style, season_script, fixture_json = calendar_components(season())
    views += '<div id="unified" hidden>' + render_unified(make_fictional(),fiction=True) + '</div>'
    views += '<div id="strategy" hidden>' + budget_review() + '</div>'
    views += '<div id="seasons" hidden>' + render_seasons(demo_seasons(),demo=True) + '</div>'
    views += '<div id="goal" hidden>' + render_goal(demo_goal(),summarize(fixture)["scenarios"],demo=True) + '</div>'
    views += '<div id="scenarios" hidden>' + render_scenarios(fixture, demo=True) + '</div>'
    for key,(title,mode) in variants.items():
        payload = fictional_state(mode)
        payload["decision_constraints"] = dict(weekly_cycling_hours=3,hard_days_per_week=2,
                                               reference_plan="Mixed format")
        for route in payload["plans"]:
            route["hard_days_per_week"] = 2
        views += f'<div id="{key}" hidden>{render_scenarios(payload,demo=title)}</div>'
    views += "".join(f'<div id="{key}" hidden>'
                    + render_report(item, revision, fictional=True) + '</div>' for key, item in demos.items())
    controls = ('<p>This file runs the demos offline. To load your own JSON, launch '
                '<code>python3 coach_dashboard.py</code> from the project folder.</p>' if offline else
                '<label class="file">JSON export <input id="file" type="file" accept=".json,application/json"></label>'
                '<label>Saved design digest (optional) <input id="digest" type="text" maxlength="64"></label>'
                '<button id="load" type="button">Review local file</button>'
                '<p>Accepts Cycling Analyzer Download JSON Kona cycling evidence, scenario history, goal-review, season-plan, or unified athlete JSON. Processing stays on this computer.</p>')
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Kona · Season planner</title>
<style>{STYLE}{BUDGET_STYLE}{season_style}</style></head><body><main>
<div class="kona-bar">
<div class="kona-mark"><img src="data:image/png;base64,{logo}" width="144" height="48" alt="Kona Endurance"></div>
<nav aria-label="Primary view"><button type="button" data-demo="planner" aria-pressed="true">Season plan</button>
<details><summary>More demos</summary><div class="lab-views">
<button type="button" data-demo="trail" aria-pressed="false">Trail season</button>
<button type="button" data-demo="forecast-card" aria-pressed="false">Race evidence</button>
<button type="button" data-demo="race-section" aria-pressed="false">Illustrative race times</button>
<button type="button" data-demo="strategy" aria-pressed="false" title="Compare training strategies">Bike example</button>
<button type="button" data-demo="unified" aria-pressed="false">Athlete dashboard · conditional splits</button>
{buttons}</div></details></nav></div>
<section class="controls" aria-label="File import" {"hidden" if offline else ""}>{controls}<p id="status" role="status"></p></section>
{views}<div id="imported" hidden></div></main>
<script type="application/json" id="season-fixture">{fixture_json}</script>
<script>
{season_script}
{BUDGET_SCRIPT}
const keys = ["planner","trail","forecast-card","race-section","unified","strategy","seasons","goal","scenarios","profile-a","profile-b","signal","mixed","thin","imported"];
function refreshLab(node) {{
  const lab = node.closest("[data-athlete-lab]");
  if (!lab) return;
  const chosen = lab.querySelector("[data-lab-athlete]").value;
  for (const profile of lab.querySelectorAll("[data-lab-profile]")) {{
    profile.hidden = profile.dataset.labProfile !== chosen;
    const selected = profile.querySelector("[data-lab-plan-choice]").value;
    const hours = profile.querySelector("[data-lab-hours]");
    const hard = profile.querySelector("[data-lab-hard]");
    for (const plan of profile.querySelectorAll("[data-lab-plan]")) {{
      plan.hidden = plan.dataset.labPlan !== selected;
      const cap = hours.value === "" ? null : Number(hours.value);
      const warning = plan.querySelector("[data-lab-time-warning]");
      const intensityCap = hard.value === "" ? null : Number(hard.value);
      const invalid = (cap !== null && (!Number.isFinite(cap) || cap < 0 || cap > 36)) ||
        (intensityCap !== null && (!Number.isInteger(intensityCap) || intensityCap < 0 || intensityCap > 7));
      const blockedTime = cap !== null && cap < Number(plan.dataset.weeklyPeak);
      const blockedLoad = intensityCap !== null && intensityCap < Number(plan.dataset.hardPeak);
      const blocked = blockedTime || blockedLoad;
      warning.hidden = !(invalid || blocked);
      warning.textContent = invalid ? "Enter 0–36 available hours and 0–7 whole hard days, or leave blank." :
        "This path needs up to " + plan.dataset.weeklyPeak + " hours and " + plan.dataset.hardPeak +
        " hard days per week. The charts are withheld under the entered cap.";
      plan.querySelector("[data-lab-results]").hidden = (invalid || blocked);
    }}
  }}
}}
document.addEventListener("input", e => {{
  if (e.target.matches("[data-lab-hours], [data-lab-hard]")) refreshLab(e.target);
}});
document.addEventListener("change", e => {{
  if (e.target.matches("[data-lab-athlete], [data-lab-plan-choice]")) refreshLab(e.target);
  if (!e.target.matches("[data-recovery-choice]")) return;
  const view = e.target.closest("[data-recovery-view]");
  view.querySelectorAll("[data-recovery-case]").forEach(n => n.hidden = n.dataset.recoveryCase !== e.target.value);
  const current = view.querySelector("[data-recovery-case]:not([hidden])");
  view.querySelector("[data-recovery-status]").textContent =
    e.target.selectedOptions[0].text + " · " + current.querySelector(".table + p").textContent;
}});
function show(key) {{
  keys.forEach(k => document.getElementById(k).hidden = k !== key);
  document.querySelectorAll("button[data-demo]").forEach(b => b.setAttribute("aria-pressed", b.dataset.demo === key));
}}
const status = document.getElementById("status");
document.querySelectorAll("button[data-demo]").forEach(b => b.onclick = () => {{
  status.textContent = ""; show(b.dataset.demo);
  const menu = b.closest("details");
  if (menu) {{
    menu.open = false;
    const title = document.getElementById(b.dataset.demo).querySelector("h1,h2");
    if (title) {{ title.tabIndex = -1; title.focus(); }}
    else menu.querySelector("summary").focus();
  }}
}});
const load = document.getElementById("load");
if (load) load.onclick = async () => {{
  const f = document.getElementById("file").files[0];
  if (!f) {{ status.textContent = "Choose a JSON file first."; return; }}
  if (f.size > {MAX_BYTES}) {{ status.textContent = "Choose a JSON file under 2 MB."; return; }}
  load.disabled = true;
  try {{
    status.textContent = "Checking the file…";
    const response = await fetch("/review", {{ method:"POST", headers:{{"Content-Type":"application/json",
      "X-Kona-Revision": document.getElementById("digest").value.trim()}}, body:f }});
    const data = await response.text();
    if (!response.ok) throw new Error(data);
    document.getElementById("imported").innerHTML = data;
    show("imported"); status.textContent = "Local review loaded.";
  }} catch (error) {{
    document.getElementById("imported").innerHTML = "";
    show("planner");
    status.textContent = "Import not loaded. " + error.message;
  }} finally {{ load.disabled = false; }}
}};
</script></body></html>"""

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def respond(self, code, body, kind="text/plain"):
        data = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy",
                         "default-src 'none'; connect-src 'self'; style-src 'unsafe-inline'; "
                         "script-src 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(data)

    def local(self):
        expected = f"127.0.0.1:{self.server.server_port}"
        return (self.headers.get("Host") == expected and
                self.headers.get("Origin") in (None, "http://" + expected))

    def do_GET(self):
        if not self.local() or self.path != "/":
            return self.respond(404, "Not available.")
        self.respond(200, dashboard_page(), "text/html")

    def do_POST(self):
        if not self.local() or self.path != "/review":
            return self.respond(404, "Not available.")
        if self.headers.get("Content-Type") != "application/json":
            return self.respond(415, "Expected application/json.")
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 1 <= size <= MAX_BYTES:
                return self.respond(413, "Expected a JSON file under 2 MB.")
            raw = self.rfile.read(size).decode("utf-8-sig")
            revision = self.headers.get("X-Kona-Revision", "").strip() or None
            if revision is not None and (len(revision) != 64 or
                                         any(c not in "0123456789abcdef" for c in revision)):
                raise ValueError("The saved design digest must be 64 lowercase hexadecimal characters.")
            rendered = render_report(json.loads(raw), revision)
        except (ValueError, RecursionError, OverflowError) as error:
            return self.respond(400, str(error))
        self.respond(200, rendered, "text/html")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    export = parser.add_mutually_exclusive_group()
    export.add_argument("--demo-html", type=Path, help="Write the offline fictional demo and exit.")
    export.add_argument("--strategy-html", type=Path, help="Write just the fictional bike budget check and exit.")
    args = parser.parse_args()
    if args.strategy_html:
        args.strategy_html.write_text(budget_page(), encoding="utf-8")
        return
    if args.demo_html:
        args.demo_html.write_text(dashboard_page(offline=True), encoding="utf-8")
        return
    with HTTPServer(("127.0.0.1", args.port), Handler) as server:
        print(f"Open http://127.0.0.1:{server.server_port} in your browser. Ctrl-C stops it.", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass

if __name__ == "__main__":
    main()
