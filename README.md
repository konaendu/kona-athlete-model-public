# Kona Athlete Model

How much can ordinary endurance training tell us about fitness when most sessions are not all-out? This project, from Florian Bögge at Kona Endurance, starts with that question.

The runnable demonstration uses fictional cycling efforts. A comparable benchmark is an anchor. An ordinary effort is evidence of what was demonstrated under those conditions, not a maximal test. The model withholds a point forecast when evidence is too thin. This is research, not a race predictor or a training prescription.

## Run the demo

Requires Python 3.10 or newer; no packages or login.

```sh
python3 model.py examples/synthetic.json --as-of 2026-02-10
python3 -m unittest discover -s tests -v
```

On two fictional holdouts, adding ordinary efforts helped the fitted model versus fitting benchmarks alone, but simply using the last benchmark did better than either. This is a software example, not proof of accuracy.

## What comes next

1. Freeze a historical checkpoint and the training evidence available before it. Compare the model with the last comparable benchmark and the mean of the last three. Reject inconsistent meters, mismatched protocols, and questionable measurements.
2. Report the forecast errors or say why the model abstained. Change one thing at a time and test it on a different holdout. Report failures as well as improvements.
3. Only after prediction is useful, evaluate coaching choices prospectively. Forecasting an outcome does not establish what a different training block would have done.

See [First checkpoint](docs/first-checkpoint.md) for the test. Real athlete data, workouts, identifiers, and credentials stay out of this public repository.
