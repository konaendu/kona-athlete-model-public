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
