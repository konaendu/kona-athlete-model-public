# From completed training to the next-block simulation

## Run it

```sh
python3 coach_dashboard.py
# Open http://127.0.0.1:8765 and choose Training scenarios.
python3 training_scenarios.py --fictional-input > fictional-history.json
python3 training_scenarios.py fictional-history.json
```

Use **Review local file** to load a `kona_cycling_scenarios_v1` JSON bundle
using the fictional input as a template. Do not enter a matched-block design
digest for this import. The hosted demo uses fictional records only; private
histories stay on your computer. This version does not ingest raw FIT files,
read TrainingPeaks directly, or forecast multiple blocks by feeding its own
predictions back into the model.

## What it learns

1. Compile *completed* cycling into non-overlapping, equal-length blocks
   with verified before/after tests for one chosen outcome (the example
   uses late 12-minute power). Sum actual minutes in three bands using a
   documented, consistently applied threshold-reference protocol. Do not
   count scheduled workouts or estimated TSS as measured time in zone.
   Mark protocol, setup, timing and fueling changes or major disruptions;
   do not assume they match. Keep the original threshold reference at each
   session, not today's threshold projected backward.
2. Record high-strain days on a definition fixed before the comparison,
   such as a consistent daily rating of sleep/recovery/external stress.
   Include this rule, benchmark setup and zone definition in the shared
   evidence context ID. No missing value is interpreted as zero.
3. Fit a small ridge model of observed watt change using hours, relative
   training time above the easy band, strain and one threshold/strain
   interaction. The unused easy share sets the reference. For each historical
   check, train only on records available before its start. Compare model MAE,
   no-change MAE and the recent mean-change MAE on the **same cases**. Only check
   supported combinations. This is a **conditional retrospective replay**:
   the completed training and recovery of the scored block are inputs, so its
   error is not what a coach would have achieved at that block's start.
4. Compare equal cycling minutes under multiple explicit assumptions. Require
   at least four supported replay scores and lower MAE than both baselines,
   a recent anchor (14 days) and observed support for each combination.
   The support checks, minimum history and shrinkage are engineering
   guardrails, not physiology or a validated release standard. Sensitivity
   ranges come from 384 adjacent-pair resamples and earlier replay errors.
   They are not prediction intervals with verified coverage, and increasing
   the draw count does not add evidence. The engine does not endorse a winner.

## Where metabolism belongs

Use measured VO₂max and clearly labeled VLamax estimates as potential
limiter evidence. Do not treat ramp-estimated VO₂max as measured, impute
missing values, or assume they explain the historical dose-response. Add
either only as a dated, protocol-comparable input and test incremental value
against the same simpler model on untouched checkpoints. Training mix names
are illustrative, not prescriptions. Group trial evidence (e.g.
[Neal et al.](https://pubmed.ncbi.nlm.nih.gov/23264537/)) motivates comparisons,
not an athlete-specific effect size.

Next gate: record plan, assumptions and an objective result before a real
block begins, then score it on arrival. Accumulate prospective forecasts for
a defined event (such as exceeding a worthwhile late-power change) before
showing probability; forecast calibration alone still cannot tell us what
the unchosen plan would have done. The independent 20-minute replay and
matched-block comparison are unchanged.

## Optional state and workout-format comparison

Generate a second fixture with:
```sh
python3 training_scenarios.py --profile aerobic-ceiling --fictional-input > state-example.json
python3 training_scenarios.py --profile higher-vlamax
```

In a state-aware bundle, use a single consistent `state_protocol_id`,
a current starting profile and matching dated starting state per historical
block. Both VO₂max and VLamax must have declared provenance. Do not mix measured
VO₂max and protocol estimates in one fit. VLamax is a protocol-specific
estimate here. HRV is a recent ratio against the athlete's own pre-established
baseline from a consistent measurement setup. The ratio used in a simulated
scenario is hypothetical; it is not an observed reading. Scenario definitions
can vary HRV and high-strain days independently.

Keep total time and high-band minutes fixed if the question is workout format.
Track minutes spent actually above the defined high cutoff in marked long
efforts versus the work portions of 30/15s. Do not count their recovery reps
as work minutes. Keep target power, long-effort duration range, microinterval
timing, meter, and dose definitions in the local protocol record. Different
formats with identical coarse zone totals are otherwise indistinguishable.
This does not prescribe twice-weekly sessions or select an optimal fraction
of threshold.

The optional fit has separate features for format and starting VO₂max,
VLamax, and HRV, with a few fixed state–format interactions. To show a
state-aware scenario it needs 24 prior comparable records for each replay
fit, at least eight supported comparisons, and lower error than the dose-only
fit on the same blocks **as well as** both simple baselines. These are
heuristics, not established sport-science thresholds. If a test is stale,
incomparable, or the athlete cannot provide enough history, the view abstains.
The two public profiles are counterfactual starting snapshots of one synthetic
history; the response differences were deliberately planted in the generator
to test behavior. They do not imply that low VO₂max/low VLamax dictates long
intervals or that a higher VLamax dictates microintervals. Model next-block
power only; separate outcomes would be needed to claim an improvement in
VO₂max, VLamax, efficiency or race performance.
