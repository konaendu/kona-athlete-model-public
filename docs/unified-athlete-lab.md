# Unified athlete lab

Run `python3 coach_dashboard.py`. The first screen has five fictional
athletes with different backgrounds, event distances, evidence gaps and
weekly constraints. Select an athlete, then a training scenario. The
weekly-hours input checks proposed plans against the available time. It
does not optimize a plan, generate watts, or assert that a schedule is safe.
The previous focused screens remain under **Earlier test and evidence views**.

## Three separate layers

1. **Observation.** Load verified tests and workouts only through their
   compatible import. Preserve protocols and distinguish FTP, VO₂max,
   estimated VLamax, and matched late-effort power. In this unified v1,
   starting values are synthetic or coach-entered; they are not new tests.
2. **Hypothesis.** Each scenario lists hours by sport, hard days, the
   coach's reason and a check to make before progressing. The deltas on the
   page are independent, hand-entered hypothetical checkpoints, not fitted
   or recommended targets. Any should be allowed to go up, down, plateau
   or stay blank. Don't infer adaptations from thresholds alone. Hold out
   the numeric results if the scenario exceeds stated time or hard-day caps.
   A new lifestyle horizon changes what's possible, not what is guaranteed.
3. **Physics and arithmetic.** Conditional bike time solves steady wheel
   power against gravity, rolling and signed relative-wind drag by course
   leg. Use the entered FTP times the assumed race fraction, then a 0.97
   drivetrain multiplier. The prototype uses fixed air density 1.20 kg/m³,
   no drafting, no acceleration, and a simple speed cap; it does not model
   cornering, road surface changes, or safer descending decisions. Compare
   assumptions rather than promising a race result.
   [Martin et al. validated the underlying resistance model](https://pubmed.ncbi.nlm.nih.gov/28121252/);
   that does not validate this simplified course or its adaptation inputs.
   Swim and run use entered race-specific paces and known distances.
   Changing bike FTP or VO₂max does **not** automatically improve swim or run
   pace. A run pace assumption must already account for likely execution on
   the day; the current model does not estimate bike-to-run fatigue, pacing,
   heat, feeding, or technique changes. Add both transitions to the total.

## Test-first and data-building path

- Establish matched tests, their source, and reliability first; carry
  protocol-compatible ordinary efforts as a separate, more frequent signal
  against a deliberately simple baseline. Keep forecast input timestamps.
- Link actual swim volume and pace tests, bike dose and matched power,
  run exposure and standardized pace, and goal-race splits with transitions.
  Track illness, adherence, recovery and interruptions without presuming
  causality. Use planned values instead of realized values in true forecasts.
- For held-out testing, keep whole athletes out of population training folds
  and hold out later test/season/event outcomes. If simpler baselines win,
  report the miss. Train2Adapt failed the predeclared 12-week gate; it is not
  a source of multi-sport physiology effects. A larger set of race results
  helps split plausibility, not validation of which training caused it.
- At the chart layer show measured tests, entered assumptions and estimated
  results separately. Do not add a probability or personalized training
  ranking before prospective calibration and a coaching pilot.

Local JSON: use `athlete_lab.make_fictional()` as the shape for
`kona_unified_athletes_v1`. The local browser accepts it under Review local file.
Individual rows stay local. The public repository and private hosted demo have
only generated examples, not real wearable, athlete, or identifiable results.

## Start with the training decision

The dashboard now leads with **specificity, recoverable overload, adaptation
versus readiness, and the athlete's observed response**. It asks what is
limiting the event, what observations support the hypothesis, what else
could explain the same pattern, and which training change to try first.
Each route names the stimulus, rationale, matched check, and the observation
that would make a coach change course. For example, check breathing and
movement in the novice swimmer, not FTP. For a rider with a confirmed fresh
short-power gap, compare long aerobic intervals or short intervals as a
replacement rather than adding another hard day. For a late fade, hold
preload intensity/duration, fueling and cooling constant before claiming
a durability or metabolic limitation.

These are examples of **coaching reasoning**, not a trained route selector.
[Interval intensity and duration](https://pubmed.ncbi.nlm.nih.gov/21812820/),
an [effort-matched short/long interval comparison](https://pubmed.ncbi.nlm.nih.gov/24382021/),
and [experimental intensity-specific durability work](https://pmc.ncbi.nlm.nih.gov/articles/PMC11235642/)
inform the test choices, not individual predicted effects. No winner is
assigned by a group mean or a VLamax label.

Optional local field: `coaching_review` has `limiter`, `evidence`,
`alternative` and `first`, plus exactly one ordered `routes` entry per existing
scenario with `name`, `stimulus`, `why`, `retest` and `switch`. If missing,
the app does not infer athlete-specific physiology or a route. The already
implemented hypothetical watts and race arithmetic are collapsed below the
training decision and are not produced by it.

## Validate the limiter with power before choosing a lever

The unified screen keeps the fitness/race illustration visible below
the selected route. Above it, the Power check shows matched observations,
what was withheld, and the next test to run. The examples are synthetic.
Use the distinct cases to test a decision, not to fit a universal rule:

- If the fade changes with pacing, cooling or practiced fueling and the
  other evidence is comparable, fix execution first. If controls are unknown,
  repeat the test before assigning more intensity.
- If equal-duration fresh power repeatedly sits below the athlete's own
  comparable reference, while late power is relatively steady, a fresh
  aerobic-power block is a hypothesis. Compare controlled long efforts and
  shorter intervals against the same fresh test and check the cost to the
  rest of the week. A power file alone does not establish low VO₂max.
- If fresh power holds but late power falls on a matched, repeatable preload,
  test durability. Keep total time fixed to examine a sustained subthreshold
  swap versus easy time. Test **added** easy volume as a separate change,
  not as the same comparison with a larger dose. Note bike-to-run impact.
- If evidence is missing, incomparable, or smaller than the entered
  worthwhile difference, don't score a preference. Retest first, including
  a sport-specific outcome when cycling power is not the limiter.

Inputs can include `power_evidence` on the corresponding athlete in a local
`kona_unified_athletes_v1` JSON. The example generator includes a valid
synthetic shape. The panel respects protocol, duration, meter, prior work
and execution fields; do not replace missing controls with labels of convenience.
Record whether a specific exercise intervention was actually completed. A
descriptive decision gate is not a causal estimate of its benefit.

The numeric season and race illustration runs each of the 15 fictional
routes for three checkpoints, withholding infeasible/missing endpoints. It
does not fit the route to the samples. [GoldenCheetah traces](https://huggingface.co/datasets/GoldenCheetah/opendata-test)
help check power inputs and real missingness; matched athlete tests help
judge an individual limiter. Neither turns a short simulation into
multi-season adaptation data. [Steady lead-in work of equal kJ alone is not
enough for a controlled durability comparison](https://pmc.ncbi.nlm.nih.gov/articles/PMC11235642/).
See the [real-data audit](data-sources.md) for the failed held-out
Train2Adapt check; don't increase simulated draw counts to imply certainty.

## Two dated checks for the fictional sprint athlete

Run `python3 coach_dashboard.py` and open the printed local URL. The first
profile, **New to triathlon**, shows the weekly question above the routes.
Expand **Check sources and setup** to see the pool protocol, cycling setup
and December 11 review cutoff. The swim goal stays the same on the same
750 m / 20 km / 5 km course. The last 100 m was six seconds faster but
the athlete lost the cue. Only two matched sets with form and breathing
held open a discussion about longer easy repeats. That is this fictional
coach's rule. No workouts change.

The optional `sprint_demo` in the generated unified JSON is a teaching
fixture for one profile. It compares two preassigned slots without
searching for a better pair. Each sport needs distinct activities,
ordered test dates and evidence available by the end of the review day.
Missing or mismatched evidence withholds the affected comparison. A
different goal, profile or course withholds the whole review.

The two cycling inputs are schema 2 Kona Analyzer demos. The check reads
the entered `p6` field and requires a dated companion record with the
same meter, protocol and conditions. The Analyzer date alone cannot verify
when the effort happened. No trace is verified and no embedded report is
used. The pool log is separate. Neither input updates the entered FTP,
future assumptions or conditional splits. Existing single-session imports
still work independently.

To replay the isolated change, generate two fictional files locally and use
**Review local file** for each. Only the later swim split and its difference
should change. The first split stays 2:30 and the bike values stay 202 and
206 W. Do not substitute athlete files.

```sh
python3 - <<'PY'
import json
from pathlib import Path
from athlete_lab import make_fictional

case = make_fictional()
for split in (144, 158):
    case["athletes"][0]["sprint_demo"]["latest"]["swim"]["last_100_s"] = split
    Path(f"fictional-sprint-{split}.json").write_text(json.dumps(case))
PY
python3 -m unittest discover -s tests -p test_sprint_review.py -v
```
