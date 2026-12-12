"""Offline bike budget example. All cases come from the same Python decision gate."""
from functools import lru_cache
from html import escape

from training_scenarios import summarize, training_strategy_demo


def ordering_note(scenarios):
    """Compare like-for-like orders, including changes below the leading plan."""
    orders = []
    for label in dict.fromkeys(c["recovery"] for c in scenarios):
        viable = [c for c in scenarios if c["recovery"] == label and c["feasible"]]
        supported = [c for c in viable if c["delta"] is not None]
        if len(supported) < 2:
            return "Fewer than two supported choices in at least one case. No cross-case ranking."
        if len(supported) != len(viable):
            return "Evidence is missing for a feasible option. No overall ranking."
        if len({round(c["delta"], 1) for c in supported}) < len(supported):
            return "Some estimates tie at the displayed precision. No clear order."
        orders.append([c["plan"] for c in sorted(supported, key=lambda c: -c["delta"])])
    if len(orders) < 2 or any(set(order) != set(orders[0]) for order in orders):
        return "No matching recovery cases to compare."
    if any(order != orders[0] for order in orders):
        return "The order of the estimates changes with recovery."
    return "The same choices appear in the same order across these cases. Model estimates only."


def interval(values):
    return f"{values[0]:+.1f} to {values[1]:+.1f} W"


def budget_case(report, label, original):
    """A single fictional view. No scoring or selection logic runs in the browser."""
    review = report["decision"]
    settings = review["settings"]
    budget = settings["weekly_cycling_hours"]
    ref = settings["reference_plan"]
    rows = [c for c in report["scenarios"] if c["recovery"] == label]
    current = next(c for c in rows if c["plan"] == ref)
    fits = sum(c["feasible"] for c in rows)
    supported = sum(c["delta"] is not None for c in rows)
    compared = {c["plan"]: c for c in review["contrasts"]
                if c["recovery"] == label and c["versus"] == ref}
    nearby = {c["plan"]: c for c in review["nearby_history"] if c["recovery"] == label}
    title = f'Your current {current["weekly_hours"]:g} h/week mix still fits.'
    explanation = ""
    if not current["feasible"]:
        title = "The current mix doesn’t fit."
        explanation = current["reason"] + " Review the limits with the rider and revise the block before comparing."
    elif budget < original:
        explanation = (f"At {budget:g} instead of {original:g} h/week on average, "
                       "the 8-hour option drops out.")
    if supported < 2:
        verdict = "Fewer than two supported choices. No comparison."
    elif not review["candidate"] and any(c["feasible"] and c["delta"] is None for c in report["scenarios"]):
        verdict = "Missing evidence for a feasible choice. No overall ranking."
    elif review["candidate"]:
        verdict = f'{review["candidate"]} is a candidate to test.'
    else:
        verdict = "No clear advantage to switching."
    # Preserve proposal order. Showing one contrast is not a recommendation.
    detail = ""
    if compared:
        name, pair = next(iter(compared.items()))
        detail = (f'<div class="pair"><strong>{escape(name)} vs current mix</strong>'
                  f'<b>{pair["central_w"]:+.1f} W</b></div>'
                  f'<p>Model range {interval(pair["band_w"])}. Actual results can differ.</p>')
    cards, exclusions = [], []
    for c in rows:
        name = c["plan"]
        if c["delta"] is None:
            why = ("Insufficient evidence. " if c["feasible"] else "") + c["reason"]
            exclusions.append(f'<li><strong>{escape(name)}</strong> · {escape(why)}</li>')
            continue
        compare = "Reference" if name == ref else "Unavailable"
        if name in compared:
            pair = compared[name]
            compare = f'{pair["central_w"]:+.1f} W ({interval(pair["band_w"])})'
        e, t, h = c["minutes"]
        n = nearby[name]
        cards.append(f"""<article>
<h3>{"Current mix" if name == ref else escape(name)}</h3>
<p>{c["weekly_hours"]:g} h/week · {c["hard_days"]:g} hard {"day" if c["hard_days"] == 1 else "days"}/week</p>
<p><b>vs current mix</b> {compare}</p>
<p><b>vs starting test</b> {c["delta"]:+.1f} W ({interval(c["range_w"])})</p>
<p>{e:g} easy · {t:g} threshold · {h:g} high minutes across the block</p>
<p>{n["blocks"]} similar fictional blocks averaged {n["mean_change_w"]:+.1f} W.</p></article>""")
    action = f'Compare {fits} options that fit' if supported >= 2 and fits == supported else "Review limits and evidence"
    return f"""
<div class="budget-answer"><h2>{escape(title)}</h2>{f"<p>{escape(explanation)}</p>" if explanation else ""}
<strong>{escape(verdict)}</strong></div>
<div class="budget-pair"><p>{escape(label)} · {current["strain_days"]:g} high-strain days</p>{detail}
<p>{fits} of {len(rows)} fit · {supported} supported</p></div>
<details><summary>{action}</summary>
<div class="budget-cards">{"".join(cards)}</div>
{"<h3>Excluded from comparison</h3><ul>"+"".join(exclusions)+"</ul>" if exclusions else ""}
<p>{ordering_note(report["scenarios"])}</p>
<p>To prefer a switch, the lower end of its paired model range must beat every feasible rival
by at least {report["effective_w"]:g} W in every recovery case. Ranges show model sensitivity only.
A relative advantage can still mean lower power than at the start.</p>
<p><b>Source</b> · Fictional cycling history, {report["eligible"]} eligible blocks and {report["checked"]} historical checks.
Starting test {report["anchor_w"]:.1f} W on {report["anchor_date"]}. Repeat {escape(report["metric"])}
under matched conditions. Log actual minutes and recovery.</p></details>"""


@lru_cache(maxsize=1)
def budget_review():
    p = training_strategy_demo()
    original = p["decision_constraints"]["weekly_cycling_hours"]
    hours = (6.5, 7, 8, 8.5, 10)
    hard_days = (0, 1, 2)
    recoveries = list(p["recovery_assumptions"])
    def select(key, label, values, default):
        options = "".join(f'<option value="{i}" {"selected" if v == default else ""}>{escape(str(v))}</option>'
                          for i, v in enumerate(values))
        return f'<label>{label}<select data-{key}>{options}</select></label>'
    cases = []
    for i, budget in enumerate(hours):
        for j, cap in enumerate(hard_days):
            p["decision_constraints"].update(weekly_cycling_hours=budget, hard_days_per_week=cap)
            report = summarize(p)
            for k, label in enumerate(recoveries):
                cases.append(f'<template data-budget-case="{i}-{j}-{k}">'
                             f'{budget_case(report, label, original)}</template>')
    return f"""<section class="budget" data-budget>
<p class="budget-brand">Fictional rider · {p["block_days"]}-day example</p>
<p>Separate from the dashboard athlete. Demo only. No TrainingPeaks changes.</p>
<div class="budget-controls">
{select("hours", "Average bike hours/week", hours, 7)}
{select("hard", "Hard days/week limit", hard_days, 2)}
{select("recovery", "Recovery assumption", recoveries, "Typical")}
</div>
<p>Bike time is an average across all {p["block_days"]} days. The weekly calendar stays unchanged.</p>
<div data-output></div><p class="budget-sr" role="status" aria-live="polite" aria-atomic="true"></p>
<p class="budget-date">Last checked {p["as_of"]} · No newer data</p>
<noscript>Enable JavaScript for the fictional comparison.</noscript>{"".join(cases)}</section>"""


BUDGET_SCRIPT = """
for (const panel of document.querySelectorAll("[data-budget]")) {
  const output = panel.querySelector("[data-output]");
  const selects = [...panel.querySelectorAll("select")];
  function update(announce) {
    const key = selects.map(input => input.value).join("-");
    const template = panel.querySelector('[data-budget-case="' + key + '"]');
    const expanded = output.querySelector("details")?.open;
    output.replaceChildren(template.content.cloneNode(true));
    output.querySelector("details").open = !!expanded;
    if (announce) panel.querySelector("[role=status]").textContent =
      [...output.querySelectorAll(".budget-answer, .budget-pair")].map(el => el.innerText).join(" ");
  }
  panel.addEventListener("change", () => update(true));
  update(false);
}
"""

BUDGET_STYLE = """
.budget{background:white;border-radius:20px;padding:clamp(14px,3vw,30px);margin:16px auto;color:#10343c;
  font:16px/1.45 system-ui,sans-serif;overflow-wrap:anywhere;max-width:1060px}
.budget *{box-sizing:border-box;min-width:0}.budget :is(h2,h3,p){margin:0 0 .55rem}
.budget h2{font-size:clamp(1.55rem,4vw,2.2rem);letter-spacing:-.03em;line-height:1.15}
.budget .budget-brand,.budget-date{color:#23635a;font-weight:700}.budget .budget-date{margin:18px 0 0}
.budget-controls,.budget-cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,200px),1fr));gap:12px;margin:18px 0}
.budget label{font-size:.91rem;font-weight:650}.budget select{display:block;font:inherit;font-size:1rem;
  width:100%;min-height:44px;margin-top:5px;padding:7px 10px;border:1px solid #75939a;border-radius:9px;background:white;color:#10343c}
.budget-answer,.budget-pair,.budget article{border-radius:14px;padding:clamp(14px,3vw,24px);margin:12px 0}
.budget-answer{background:#103640;color:white}.budget-answer strong{color:#89f1d3}
.budget-pair{background:#eef7f4}.budget .pair{display:flex;flex-wrap:wrap;justify-content:space-between;gap:6px}
.budget .pair b{color:#115e51;font-size:1.25rem}.budget article{border:1px solid #b4cec9;margin:0}
.budget article b{display:block}.budget summary{background:#126559;color:white;border-radius:10px;
  cursor:pointer;font-weight:700;padding:13px}.budget :focus-visible{outline:3px solid #ad4f12;outline-offset:3px}
.budget-sr{position:absolute;clip-path:inset(50%);width:1px;height:1px;overflow:hidden}
"""


def budget_page():
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>Kona · Bike budget</title>
<style>body{{background:#edf3f5}}{BUDGET_STYLE}</style></head><body><main>{budget_review()}</main>
<script>{BUDGET_SCRIPT}</script></body></html>"""
