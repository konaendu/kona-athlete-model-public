# First checkpoint: can ordinary training improve the forecast?

Use an existing cycling benchmark, not a new all-out test. Choose a documented 20-minute effort on the same meter, setup and protocol as at least three prior comparable benchmarks within 42 days. If that series does not exist, mark the model as abstaining. Do not relabel ordinary workouts as maximal.

Before revealing the target result, freeze the earlier inputs and compare four numbers: last comparable benchmark, mean of the last three, benchmark-only trend, and the model's forecast using comparable ordinary efforts. The benchmark-only trend is a diagnostic for the incremental contribution of ordinary efforts, not a pass criterion. Ignore files that were not available by the cutoff and flag device or condition changes. The public code accepts fictional inputs only. Keep any real-data replay local, and do not commit athlete rows or outputs.

For the pilot, a pass means the model is closer than both baselines and within the greater of 5 W or 2% of the held-out result. A tie, loss, or larger error is a failed checkpoint; incompatible or missing evidence means abstain. This is a proposed practical gate, not a physiological standard. A single checkpoint helps choose the next experiment and does not validate the model. Use a different held-out date after changing it.

Try the scorer with the fictional fixture:

```sh
python3 checkpoint.py examples/synthetic.json --target-day 2026-02-08
```

This example **fails**: the ordinary-effort forecast misses by 10.92 W; last benchmark misses by 4.00 W. Changing the target day to 2026-01-21 demonstrates an abstention: there are only two earlier benchmarks. A test run is successful when it reports the correct outcome, not when the model wins.
