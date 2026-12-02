# Kona Athlete Model: development loop

## Goal

Learn from ordinary endurance training and repeatable tests to forecast what an athlete can do, then help a coach decide what to change next. The first question is narrow: does ordinary cycling data improve the prediction of a comparable 20-minute effort over the last comparable test? Later, evaluate decisions such as adding easy volume, trading some easy work for subthreshold, or holding steady. A forecast about the plan an athlete followed does not show that a different plan would have been better.

## Start here

- The [checkpoint](first-checkpoint.md) defines the current test. Do not move its thresholds after seeing the result. The last benchmark won the initial synthetic replay; no real-data series has qualified yet.
- Separate a recorded effort, an estimate of capacity, and the expected response to a training decision. Keep device and protocol context and what was knowable on prediction day. Missing information is a reason to abstain, not a reason to fabricate certainty.
- Work one experiment at a time. Before testing, record the hypothesis, the fixed baseline, the split, the pass rule, and which evidence would change the next step.
- Report chronological holdout error for the model, last comparable benchmark and recent mean. Use the benchmark-only fit to isolate what ordinary workouts contribute. Report how many checkpoints were eligible, scored or skipped and why. Compare baselines on the same eligible cases. Do not reuse a holdout for confirmation after tuning on it.
- When real benchmarks are missing, prioritize reusable evidence checks, a small replay harness or reproducible synthetic stress tests. Treat synthetic results as engineering evidence only; don't tune for wins on a fixture.

## Shipping and completion

Each iteration starts from current main. Run the unit tests, stress tests and the affected command in a clean checkout. Ship one meaningful, reviewed change via a pull request with a short result and limitations. Merge only after the tests and diff check pass; never force-push or publish athlete files, real results, credentials, private notes or identifiers. Record useful negative outcomes without creating empty commits. No changes to live websites, coaching plans or external integrations.

**First useful milestone:** a coach can run a reproducible 20-minute cycling replay on consented local data and see the forecast, its evidence, baseline comparison and reasons to abstain. Before adding training-response features, demonstrate repeatable improvement over both simple baselines on multiple unseen checkpoints spanning more than one athlete or independent series. Freeze eligibility and minimum evidence in the pilot plan before scoring.

**End condition for the build loop:** a coach-reviewable model has passed that forecast gate and a prospective shadow pilot in which it records the recommended and actual choice, completed work, and a repeatable next benchmark. It must expose uncertainty and never claim a causal advantage from observational replay. If better choices have not been demonstrated, label the model as decision support and say so. Report what passed and what did not; do not graduate it to automatic prescriptions.
