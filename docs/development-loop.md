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

## Simulation, recommendation and athlete view

- **Model first, language second.** Start with a shared, inspectable numerical model and a separate state for each athlete. Start from conservative assumptions when history is sparse; update an athlete's estimates only from eligible observations. Compare each additional input against the current model on unseen data. More rows or inputs are not automatically more information. Use research to set plausible hypotheses and ranges, not to assign a universal response to subthreshold work.
- **Simulate comparable choices in shadow mode.** Use a small set of coach-approved alternatives, the same time budget and goal-specific outcome, and explicit assumptions about completed workload, fueling and recovery. Show predicted ranges, trade-offs and what would reverse the ranking. Treat these as scenarios, not proof of what an unchosen plan would do. If ranges overlap too much, the inputs are outside prior experience, or evidence is thin, recommend the next useful measurement rather than a training change. Keep the coach in charge.
- **Make it a learning tool.** Start with a local three-part athlete view: (1) what we saw and why a limiter is plausible, (2) how two scenarios differ and how uncertain the comparison is, (3) what the coach chose and which later test will tell us if the approach worked. Distinguish measured points from model projections visually. Log the prediction before the block and compare it with the result afterward. Prototype the display on fictional data before showing real results.
- **No per-athlete LLM needed for the first version.** An optional language model could later retrieve approved training literature and explain structured evidence, with citations and no ability to modify numeric estimates or training plans. Keep athlete-specific state in the numerical model and keep private inputs local or in a separately approved environment. An LLM explanation is not additional validation.

## Scenario prototype on main

The [local test bench](training-scenarios.md) now runs equal-time, one-block comparisons using longitudinal training and recovery exposure. Its chronological replay is conditional on completed dose; the prospective completion gate below is unchanged.

## Shipping and completion

Each iteration starts from current main. Run the unit tests, stress tests and the affected command in a clean checkout. Ship one meaningful, reviewed change via a pull request with a short result and limitations. Merge only after the tests and diff check pass; never force-push or publish athlete files, real results, credentials, private notes or identifiers. Record useful negative outcomes without creating empty commits. No changes to live websites, coaching plans or external integrations.

**First useful milestone:** a coach can run a reproducible 20-minute cycling replay on consented local data and see the forecast, its evidence, baseline comparison and reasons to abstain. Before adding training-response features, demonstrate repeatable improvement over both simple baselines on multiple unseen checkpoints spanning more than one athlete or independent series. Freeze eligibility and minimum evidence in the [paired pilot plan](paired-pilot.md) before scoring.

**End condition for the build loop:** a coach-reviewable model has passed that forecast gate and a prospective shadow pilot in which it records the recommended and actual choice, completed work, and a repeatable next benchmark. It must expose uncertainty and never claim a causal advantage from observational replay. If better choices have not been demonstrated, label the model as decision support and say so. Report what passed and what did not; do not graduate it to automatic prescriptions.

## December 10 dashboard iteration

- Baseline: d6dc4b3, 98 unit tests. The unified bench placed scenario
  and cap controls in a wrapping flex row and put exact annual values
  only inside a scaled SVG. The revised view uses one column at narrow
  widths, gives the athlete/scenario inputs 44px minimum height, and adds
  readable text values under the fitness and race illustrations. No
  simulation math or frozen validation gate changed.
- Expected and observed for the fictional mid-plan shift change: Season 1
  and 3 remain illustrative; Season 2 exceeds its entered hours and yields
  neither fitness nor race projections. The missing text value shows a dash;
  workload and review evidence remain visible. The local GET, fictional
  import POST, generated HTML, route-switch/cap/clear script behavior
  (DOM stubs), 99 unit tests and four stress checks passed.
- Desktop and 390/320px layout rules were inspected but not browser-rendered
  in this run: the Chromium binary was not available. Next check: run the full
  athlete → route → limiter → fitness/race walkthrough at all three widths,
  including file import, long select labels, text-value wrapping and narrow
  table scrolling. Source screen: [graded lab ramp](data-sources.md).

## December 12 rendered dashboard check

At 320 CSS pixels both main (`d6dc4b3`) and the first draft (`488edcd`)
needed 371 pixels of page width. The file picker overflowed and the draft
cut off long selections. An entered cap could hide the charts while the
original fit message stayed visible. The revised page fits 320 pixels,
wraps the selected names and hides that message while the cap blocks
the route. Wide tables have their own keyboard scrolling and a visible hint.

To repeat, run `python3 coach_dashboard.py` with the fictional examples.
In Chromium 133 we checked all five profiles and three routes each at
1440 × 1000, 390 × 844, 320 × 800 and 640 × 480 CSS pixels at scale 2
(effective 200% reflow on 1280 × 960). Use Tab and the arrow keys to select
the endurance rider and short intervals. Check the limiter, next test,
fitness and race values against the text below each chart. Enter one hour,
clear it, then try zero hard days. Each cap should explain the block and
clearing it should restore the illustration. In the fictional Season 2
import regression only S2 should be blank. These are browser checks on
fictional assumptions. The frozen forecast criteria are unchanged.

## December 13 · dated sprint review

Main `0238f96` had 99 passing unit tests and no dated pair on the unified
screen. The preselected fictional case held the course and swim goal fixed.
The expected 2:30 to 2:24 last-repeat change and 202 to 206 W entered
six-minute comparison were reproduced through the coach page. Form or
breathing still broke down, so the weekly discussion stayed on technique.
Changing only the later swim time to 2:38 left the earlier cells and all
fitness and race results identical. A meter change or late upload withheld
the bike difference. A missing swim or changed pool withheld the swim call.

See the [two-check demo](unified-athlete-lab.md#two-dated-checks-for-the-fictional-sprint-athlete).
Chromium checks covered desktop, 390 and 320 CSS pixels, keyboard access,
six fictional file reviews, and the existing limiter, routes and charts.
The forecast test remains separate. Reproduce it with
`python3 replay_series.py examples/evidence-fictional.csv examples/evidence-checkpoints.csv`.
Two of three checkpoints scored, both failed and one abstained. Mean
absolute errors were 13.2389 W with ordinary evidence, 9.5 W for the last
benchmark, 16.5 W for the recent mean and 14.0135 W for benchmark trend.
The next issue is verifying the actual effort date and setup independently
of a session export. This fixture has companion records only.
