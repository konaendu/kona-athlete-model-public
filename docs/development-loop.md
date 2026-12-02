# Kona Athlete Model: development loop

## Goal

Learn from ordinary endurance training and repeatable tests to forecast what an athlete can do, then help a coach decide what to change next. The first question is narrow: does ordinary cycling data improve the prediction of a comparable 20-minute effort over the last comparable test? Later, evaluate decisions such as adding easy volume, trading some easy work for subthreshold, or holding steady. A forecast about the plan an athlete followed does not show that a different plan would have been better.

## Start here

- The [checkpoint](first-checkpoint.md) defines the current test. Do not move its thresholds after seeing the result. The last benchmark won the initial synthetic replay; no real-data series has qualified yet.
- Separate a recorded effort, an estimate of capacity, and the expected response to a training decision. Keep device and protocol context and what was knowable on prediction day. Missing information is a reason to abstain, not a reason to fabricate certainty.
- Work one experiment at a time. Before testing, record the hypothesis, the fixed baseline, the split, the pass rule, and which evidence would change the next step.
- Report chronological holdout error for the model, last comparable benchmark and recent mean. Use the benchmark-only fit to isolate what ordinary workouts contribute. Report how many checkpoints were eligible, scored or skipped and why. Compare baselines on the same eligible cases. Do not reuse a holdout for confirmation after tuning on it.
- When real benchmarks are missing, prioritize reusable evidence checks, a small replay harness or reproducible synthetic stress tests. Treat synthetic results as engineering evidence only; don't tune for wins on a fixture.

## Destination: which training approach works for this athlete?

A rest day can change how much fitness the athlete can express this week. That is not the same question as whether a training approach builds the capability that matters for their goal. Keep short-term readiness, longer-term adaptation, and race relevance separate.

1. **Identify a plausible limiter.** Start with the athlete's goal and its demands. Compare fresh efforts with repeatable efforts after a fixed amount of prior work, check what the athlete can sustain on race-specific terrain or pace, and consider execution factors like fueling, pacing and adherence. Show the evidence for and against each hypothesis, and the next check that would distinguish them. A low test result alone does not establish why an athlete is limited.
2. **Compare genuinely different approaches.** For example, compare replacing some easy riding with subthreshold work versus keeping it easy, within the same time budget. Write down the expected benefit, likely cost and what result would change the recommendation. Example: if late-race power fade is the suspected limiter, compare the change in power after a standardized amount of prior work, not just a fresh FTP estimate. Track completed work, recovery and conditions; protect the athlete's ability to train consistently.
3. **Learn from the response over blocks, not from a single workout.** Predefine the comparison, when to measure, the minimum worthwhile change and the amount of repeat evidence needed. Log trade-offs and null or adverse results. Readiness, other training and carryover from earlier blocks can all explain a change. Historical observations form hypotheses; only suitable prospective comparisons support stronger claims about what caused improvement. If the evidence cannot distinguish two approaches, say what to measure next rather than ranking them.

## Shipping and completion

Each iteration starts from current main. Run the unit tests, stress tests and the affected command in a clean checkout. Ship one meaningful, reviewed change via a pull request with a short result and limitations. Merge only after the tests and diff check pass; never force-push or publish athlete files, real results, credentials, private notes or identifiers. Record useful negative outcomes without creating empty commits. No changes to live websites, coaching plans or external integrations.

**First useful milestone:** a coach can run a reproducible 20-minute cycling replay on consented local data and see the forecast, its evidence, baseline comparison and reasons to abstain. Before adding training-response features, demonstrate repeatable improvement over both simple baselines on multiple unseen checkpoints spanning more than one athlete or independent series. Freeze eligibility and minimum evidence in the pilot plan before scoring.

**End condition for the build loop:** a coach-reviewable model has passed that forecast gate and a prospective shadow pilot in which it records the recommended and actual choice, completed work, and a repeatable next benchmark. It must expose uncertainty and never claim a causal advantage from observational replay. If better choices have not been demonstrated, label the model as decision support and say so. Report what passed and what did not; do not graduate it to automatic prescriptions.
