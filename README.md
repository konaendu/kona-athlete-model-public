# Kona Athlete Model

## Try the fictional season planner

Run `python3 coach_dashboard.py --demo-html Kona-Season-Lab.html` and open the
file in a browser. The offline demo opens on Maya’s 52-week 70.3 plan.
Compare the original week to a proposed adjustment, switch to Athlete,
then explore what a longer Saturday would allow. Switching paths keeps the
week selected. Use **Jump to first changed week · W29** to compare the first
longer ride. **Return to check-in** resets the path and week.
Open **Friday review** for a day-by-day comparison. **More demos** contains
the separate bike rider, trail example, illustrative race times and earlier
research views. Under **Race evidence**, change a 9:00 goal after
a 14:00 finish. Only the historical gap changes. Real forecasts are withheld.
[Walkthrough](docs/season-walkthrough.md) · [Forecast release requirements](docs/race-evidence.md).

Try the [read-only local export reader](docs/local-intake.md) separately.
After installing the optional FIT SDK, run `python3 checks/sample_intake.py`
to see two scans of generated files. The HTML never reads private activity
files. The reader does not log in, watch folders or publish workouts.

**Can ordinary training data tell us which coaching decision to make next?**

The goal is to learn from the workouts an athlete actually does, not just the rare days with a perfect test. First, test whether ordinary training data improves predictions of a comparable effort. Later, compare coaching choices like adding easy volume, swapping some for subthreshold work, or holding steady, then check whether the chosen plan moved the athlete toward their goal.

**Start with the code:** [model.py](model.py) · [checkpoint.py](checkpoint.py) · [stress_test.py](stress_test.py) · [unit tests](tests/test_model.py) · [fictional training history](examples/synthetic.json).

## What already exists

| Tool | What it answers |
| --- | --- |
| [Cycling Performance Analyzer](https://app.konaendurance.com/) | What can ramp and short field efforts tell us about an athlete’s cycling profile and likely fueling demands? |
| [Run Performance Analyzer](https://app.konaendurance.com/run/) | What can running test data tell us about the athlete’s current profile, pace and fueling scenarios? |
| **Kona Athlete Model** | Given all the evidence available before today, can we predict a comparable effort better than a simple baseline? Later: can those predictions lead to better decisions? |

The calculators start with a test or a set of inputs. The model starts with **a history of workouts**. We want an ordinary ride to contribute what it actually demonstrates without pretending it was a maximum. One unusually high file should be reviewed, not accepted as new fitness by default.

## What runs today

- A small cycling prototype for one athlete, one comparable protocol, with fictional inputs only.
- A trend anchored by comparable benchmarks. Ordinary training efforts can contribute one-sided evidence. An unusually high ordinary observation is listed for review and excluded from the forecast; it is not labeled a false reading. The 15% review threshold is an experimental setting relative to the model’s benchmark trend, not a universal wattage limit or a validated detector.
- A chronological replay compares the ordinary-effort model with a benchmark-only fit, the last benchmark, and the mean of the last three benchmarks. It only uses evidence available before the checkpoint and withholds a point estimate when fewer than three comparable recent benchmarks are available.
- A runnable checkpoint scores a preselected 20-minute effort against two simple baselines, or abstains if the fixture lacks comparable benchmarks. The stress tests and unit tests check for outliers, same-day data leakage, late uploads and other failure modes.

## Run it

Python 3.10 or newer. The core demo needs no extra packages or accounts.
FIT decoding uses the optional dependency in `requirements-fit.txt`.

```sh
python3 model.py examples/synthetic.json --as-of 2026-02-10
python3 checkpoint.py examples/synthetic.json --target-day 2026-02-08
python3 stress_test.py
python3 -m unittest discover -s tests -v
```

**Stress test:** In this fictional example, the 500 W reading is surfaced for review and leaves the forecast at 255.44 W. The plausible 270 W effort still moves it to 256.86 W. **Replay:** Across two fictional checkpoints, the ordinary-effort model averaged 13.24 W absolute error versus 9.50 W for the last-benchmark baseline. The new guardrail works on the fixture; the model has not earned a claim of better predictive accuracy.

See [related work](docs/related-work.md) for what current tools already do and what this project still needs to prove.

For curated cycling records, start with the [local evidence replay](docs/local-evidence-replay.md). Use the same toolchain to [compare predeclared checkpoints on the same scored dates](docs/local-evidence-replay.md#replay-several-predeclared-checkpoints). The examples are fictional; any real data stays outside the repository.

For a runnable browser view, use the [unified athlete lab](docs/unified-athlete-lab.md) in the [local coaching test bench](docs/coach-dashboard.md).
It runs [history-based training scenarios](docs/training-scenarios.md), preserves the three matched-block examples, and reviews local JSON exports without uploading them. Start with the [race goal and limiter review](docs/goal-limiters.md) or [three-season planning view](docs/season-planning.md); the [calibration data map](docs/data-sources.md) separates reference sources from response-validation data.

For post-test coaching review, see the [cycling test and block comparison](docs/cycling-decision.md).
It accepts complete analyzer sessions or partial test evidence and reports
a separate, time-matched comparison of more subthreshold versus more easy
work. It does not infer a training response from a fresh test.

Before scoring real held-out data, [freeze the multi-athlete pilot](docs/paired-pilot.md). Its local CLI reports whether there is enough paired evidence to judge progress.

## Where this goes next

1. **Replay a small real series locally.** Freeze an existing comparable 20-minute effort, hold it out, and compare the four forecasts in the [checkpoint protocol](docs/first-checkpoint.md). Do not force a prediction if the meter, conditions or testing protocol changed.
2. **Estimate how work was absorbed.** Add completed training dose and recovery context only when they improve forecasts on held-out data. Check calibration before showing uncertainty ranges.
3. **Test coaching choices in shadow mode.** Record the coach's choice, the model's suggestion, what actually happened and the next benchmark. Predicting the outcome of the chosen plan is not evidence that another plan would have worked better.

No athlete data, logins, or live training integrations are in this repository. This is research code, not a race predictor or a training prescription.

### Compare next-block strategies under a time budget

The local test bench now has a **Bike example** view. It keeps
the athlete's comparable power benchmark visible, shows nearby historical
blocks, gates against baselines, and compares feasible training choices under
different recovery assumptions. Run `python3 coach_dashboard.py` or generate
an offline fictional demo with `--demo-html`. See [the strategy review guide](docs/strategy-review.md)
for the local history format, HRV assumptions, and what makes the model abstain.
