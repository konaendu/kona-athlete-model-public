# Compare training strategies from an athlete's history

Run `python3 coach_dashboard.py` and open the localhost address. Choose
**Compare training strategies**. For a portable fictional example only, run
`python3 coach_dashboard.py --demo-html kona-strategy-demo.html`.
The original unified lab and other demos are unchanged in purpose.

The input is one athlete's private, ordered cycling block history with
comparable pre/post benchmark tests and completed easy, threshold-band and high
minutes. This is **not** direct FIT, TrainingPeaks or WKO ingestion. Raw workouts
need trace QA and a consistent block/benchmark protocol first. Export
a synthetic template with:

```sh
python3 training_scenarios.py --strategy-demo --fictional-input > /tmp/kona-example.json
python3 training_scenarios.py /path/outside/repo/athlete-blocks.json
```

The existing scenario schema now accepts optional `decision_constraints`
with `weekly_cycling_hours`, `hard_days_per_week` and `reference_plan`;
each plan then needs `hard_days_per_week`. Cycling hours are **average weekly
hours across the block**, not a day-by-day or whole multisport schedule.
Reserve other sports and commitments before entering this budget and choose
the hard-day cap in light of the rest of training. Plans that exceed either
cap are withheld. An equal-hours substitution and an added-volume plan are
explicitly different comparisons. Compare only realistic recovery scenarios.
Use the optional starting-state protocol for verified VO₂max source,
protocol-labeled VLamax, and recent HRV relative to the athlete's own baseline.
Different HRV values are **conditional inputs**, not projected HRV or a
readiness diagnosis. A group-level study does not determine an athlete's
interval choice.

The model retains the latest comparable benchmark, shows nearby historical
block counts and changes, and scores chronological predictions against no change
and recent mean change on the same scored blocks (and the dose-only model
when physiology features are used). Retrospective replay uses completed dose,
so even strict timing is not a prospective forecast of adherence. For a future
scenario it uses planned dose, which may differ from what the athlete completes.
A stale benchmark, missing support, failed baseline gate, or fewer than three
nearby observations in opt-in mode withholds the forecast. Inputs are coach
declared, not independently certified. Nearby block averages are observational,
not a treatment effect. Use no outcome-dependent week or test selection.

Paired ranges compare the same 384 fitted coefficient draws so shared coefficient
uncertainty is handled together; they do **not** estimate residual uncertainty
for two unobserved outcomes, a calibrated win probability, or a causal effect.
The gate prefers a candidate to **test** only if its lower paired bound clears
the worthwhile margin against every feasible alternative in every supplied
recovery case. The margin is at least twice the sample SD when comparable
benchmark repeats exist; this is a conservative heuristic, not a reliability
estimate. With sparse or contradictory evidence, report no clear winner
instead of instructing the athlete to train harder. Absolute power and contrasts
are distinct: a relatively better route can still show lower near-term test power.
This is a one-block cycling-power model, not a season simulator or a model of
changes in VO₂max, VLamax, swim/run outcomes, or race performance.

The sample was intentionally generated to exercise the workflow. Its replay
scores are software QA, not performance evidence. The existing failed
Train2Adapt gate in [data sources](data-sources.md) is not replaced by this
example. Next evidence step: consented local exports, a fixed outcome and
baseline protocol, chronological checkpoints chosen before scoring, and new
held-out data after any tuning. Keep real files and reports out of the repo.

## Fictional bike budget check

Use **Compare training strategies** or export the focused example with
`python3 coach_dashboard.py --strategy-html bike-budget.html`. The rider
is independent of every dashboard selection and local file. Each menu
combination is precomputed by the original Python decision rule. Changing
recovery selects one table while the decision still considers every case.

In a one-minute review, read the reference and limits, compare the 7 and
8.5 h/week averages across the entire 28-day block, change the recovery
assumption and open the evidence. Compare each option to the current mix
and separately to the starting power test. The 8-hour alternative dropping
out leaves the 7-hour plan feasible. A 6.5-hour cap blocks the reference.
A 10-hour cap exposes a plan with insufficient evidence. No plan is saved,
no workouts change and there are no alerts. A changed weekly calendar
requires a separate dated schedule and availability report for that week.
