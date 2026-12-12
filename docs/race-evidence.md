# Release requirement for race forecasts

A coach should be able to tell what the athlete has demonstrated, what the
athlete wants, and which measurement would change the assessment. A forecast
must earn its place against simple predictions on independent race dates.

**Current decision — withhold numerical forecasts.** No qualifying evaluation
has been run. The [fictional review](../race_evidence.py) checks an observed
result and keeps every proposed finish, split and uncertainty limit empty.
The one-block cycling decision rule remains independent. Its watts cannot
be accumulated into race outcomes or a physiological trajectory.

## Acceptance examples

Open **More demos → Race evidence** in the offline walkthrough. The full-distance example
is separate from Maya’s 70.3 and from the illustrative time chart.

* A credible 14:00 result and a 9:00 goal about a year later show
  “9:00 is a goal; current evidence does not support it for this race date.”
  Five hours is the difference from the recorded result. Current race
  capability is unknown. No ceiling, impossibility judgment or odds.
* Changing only the goal may change that text and the gap. It must leave the
  evidence, scenario inputs, numerical estimates, bounds, supported group
  and next measurement unchanged. Keep goals outside feature construction,
  matching, fitting, inference and calibration.
* With a mechanical, unaccounted stop, different course or conditions,
  incomplete splits or thin execution notes, state the comparability
  problem. With no valid history, omit the gap. Outside the supported race
  class, athlete range, course or horizon, abstain. Do not borrow a faster
  athlete's response or extrapolate another distance.
* When every estimate is withheld, replace the empty grid with a sentence
  explaining what to check next. Under **Scenario sources and training records**
  retain the provenance column for each scenario. Do not render unsupported
  numerical splits. Changing capacity or finding a missing
  recording cannot by itself justify a new estimate.
* The 9:30 anchor, 9:15–9:25 and 9:30–9:40 ranges in **Illustrative race times** are
  explicitly fictional inputs. They never populate this evidence review,
  act as priors, or vary with a requested goal. No statistical meaning is
  attached to the shading.

The [Python regressions](../tests/test_race_evidence.py) exercise the
abstention and goal boundary. [Browser checks](../checks/season_browser.py)
change the goal and compare the entire rendered evidence area. The tests
show the behavior of a prototype. They cannot establish forecasting skill.

## Evidence before estimates

Keep one authorized identity. For each record retain original source ID,
sport, protocol and version, observation date and local offset, when the
record became available, device, units, measured or estimated status,
conditions, current and previous values, and the coach’s reason to accept
or exclude the comparison. Retain missing fields explicitly. Separate race,
rehearsal, training, planned workout, availability and readiness records.

| Question | Evidence to review | Limitation |
| --- | --- | --- |
| What has the athlete done? | Last comparable race or rehearsal with elapsed finish, swim, T1, bike, T2 and run. Record course profile, distance, surface, water, weather, stops, mechanicals, transitions, pacing and fueling. | Check timing totals and execution context. Keep a historical result separate from current capability. |
| What time is achievable? | Dated actual minutes by sport and confirmed time windows in similar work, travel, recovery and season weeks. Include the largest week and hard-day limits. | Summarize observed ranges or distributions only with prespecified comparable coverage. Keep future availability and conditional completion separate. The example has too little evidence to estimate either. |
| What does the swim support? | Existing timed 400/200 checks in the same pool length with the same setup, timing, rests, starts and equipment. | Do not turn a pool check directly into a 3.8 km open-water split. |
| What does the bike support? | Existing short-power analyzer profile. Separately compare one safe coach-defined sustained or late-effort marker with matched preload, device, conditions and fueling. | A short effort alone does not establish durability. |
| What does the run support? | Repeat a coach-defined controlled effort on the same measured course with matched setup, conditions and timing. Review a relevant off-bike rehearsal when available. | Open-run pace alone does not establish off-bike pace. |
| Why did the week change? | Dated reports of available time and recovery, planned exposure, verified logs and any explicit explanation. | Keep short-term readiness separate from adaptation. Missing load is unknown. Require a matched result for a fitness revision. |

Start with the largest unresolved question. Retrieve an existing result
before suggesting a repeat. If a repeat would materially help, explain
one check and leave selection and timing to the coach and athlete. No
automatic programming, required battery of hard tests or causal claim
about an unchosen plan.

## Validation plan before any release

1. Freeze the evaluation manifest **before inspecting held-out outcomes**.
   Define the primary target as elapsed finish time in minutes including
   transitions and stops. Score swim, both transitions, bike and run
   separately. Start with a declared full-distance triathlon course class
   and a fixed one-year forecast origin. Register more recent update horizons
   separately. Freeze the consented roster, exact course and horizon rules,
   eligibility, matching tolerances, missingness and withdrawal rules,
   cutoffs, versions, outcome sources and failure handling. Do not remove a
   hard race after seeing its result.
2. Lock two baselines. Use the last eligible comparable finish and segments.
   Also sum frozen, comparable rehearsal splits and observed transition
   durations when available. Predefine any allowed conversion by event class
   from training data only. Withhold where unsupported. Score every method
   on the same eligible held-out race dates. Report how many at-risk cases
   each method misses and the intersection size.
3. Keep athletes disjoint across fitting, calibration and generalization
   evaluation. For within-athlete updates replay in date order, admitting
   only data available at each forecast origin. Never substitute completed
   future load for the then-known plan. Test achievable time separately from
   completion given the plan. Preserve other sports' units and protocols.
4. For finish and each segment report absolute error, signed bias, interval
   coverage and width, eligibility, forecasts issued, abstentions and failure
   examples. Break out course class, horizon, data sufficiency, execution
   problems and disrupted weeks. Quantify uncertainty by athlete and show
   missing or non-finish outcomes separately.
5. Require improvement in held-out finish absolute error over **both**
   baselines at the registered horizon, with athlete-level uncertainty
   excluding no improvement. Require each displayed segment to pass its own
   comparison. Prespecify minimum independent evidence, bias tolerances,
   acceptable coverage, interval width, calibration tolerance and maximum
   abstention for each group with the coach before evaluation. Fail closed
   if these are unset, a subgroup lacks support, a gate fails, or the model
   relies on avoiding harder cases. Freeze a new holdout after tuning.

No roster or numerical tolerances have been approved. Until validation
passes, withhold a numerical one-year trajectory, precision claims and
confidence percentages. Probabilities additionally need enough relevant
out-of-sample outcomes and calibration on independent data. One consented,
time-ordered owned-history replay against simple baselines is the first
feasibility check. It cannot demonstrate generalization or a training effect.
