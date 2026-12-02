# Replay a 20-minute cycling benchmark locally

Start with the fictional example. This command makes no network requests:

```sh
python3 evidence_replay.py examples/evidence-fictional.csv --target-day 2026-02-08 --target-id demo-target
```

For a consented real pilot, keep the CSV and the output **outside the repository**. The CLI prints private benchmark results when you supply real data; do not share its output or commit it. This tool does not import TrainingPeaks or infer test intent, device calibration, altitude, cooling, fatigue, or route equivalence.

## Prepare the rows

One CSV contains one athlete. Each row is one measured candidate effort, not a planned workout or whole-ride average. Write the headers exactly as in the example:

- `activity_id`: an opaque local identity for the actual activity. Assign the same ID across copies from different exports. Do not invent that equivalence from date alone.
- `day` and `available_on`: ISO dates (YYYY-MM-DD) on the same local calendar. Availability is the first day the measurement and its qualifying evidence could have been used. Do not backdate retrospective classifications. If this is unknown, omit the row or record its later known availability. No observations from the target day enter the forecast.
- `duration_s`, `watts`: measured seconds and average power for the candidate effort, not normalized power or a target. Only 1,200-second efforts are eligible.
- `evidence`: `benchmark` requires manually verified intent, executed protocol, and trace. Use `ordinary` for a valid recorded effort that is not a confirmed benchmark, or `unverified` if its trace or intent cannot be trusted. An ordinary effort is not a failed test or proof of maximum capacity.
- `meter`, `setup`, `protocol`, `conditions`: local labels with exact equality against the target; use the same label only when comparable. The protocol label covers measurement and effort context, not a claim that ordinary rides were tests. Conditions should account for meaningful differences such as indoor versus outdoor, freshness or prior work. Leave unknown fields blank rather than writing a shared placeholder such as "unknown". Matching strings cannot independently establish comparability.

## Freeze the checkpoint

Choose the target ID, day and comparable context before looking at its measured power. Keep at least three confirmed, comparable earlier test days in the prior 42 days. Exact copies collapse; contradictory visible copies and ambiguous benchmark days are excluded instead of picking the higher reading. For a candidate activity in the window, check all copies visible at the cutoff, even if an older copy claims a day outside the window. Conflicting dates invalidate that candidate. Copies that arrived too late cannot influence the forecast. The target itself may arrive after its test date because it's used as the answer, never as an input.

The report gives the scored result or a reason for abstaining and counts exclusions from the prior data. Use the [checkpoint rules](first-checkpoint.md). For the fictional fixture, four earlier benchmarks and one ordinary effort survive; a duplicate, a late upload and a different meter do not. The model still misses by 10.92 W versus 4.00 W for the last benchmark. The workflow now handles curated input; the model has not improved or been validated on real data.
