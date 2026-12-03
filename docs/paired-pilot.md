# Freeze the first multi-athlete replay

**Hypothesis:** ordinary-effort evidence improves the forecast of a comparable
20-minute cycling effort over both simple baselines on future unseen
checkpoints. A pass here would justify a larger replication, not a training
prescription or a claim that one training approach causes more improvement.

Before inspecting held-out power or results:

1. Choose at least three distinct, consented athletes with comparable
   recorded efforts. An athlete can only contribute one series. Verify the
   same meter, test protocol and material conditions within each series;
   don't assume an ordinary best effort was maximal. Do not collect data
   without separate authorization.
2. Freeze the commit, candidate list (including questionable tests to be
   abstained on), comparable context, candidate-day cutoffs and availability
   evidence. Use the [single-checkpoint protocol](first-checkpoint.md) and
   [CSV inputs](local-evidence-replay.md). Select all candidate dates within
   the fixed window before scoring, not just well-paced days. Preserve the
   manifest and input revision locally; don't alter eligibility or backdate
   inputs after seeing errors. If outcomes already guided a model change,
   use a fresh holdout to test the changed model.
3. Prepare one local pilot manifest with
   `series_id,observations_csv,checkpoints_csv`. Paths may be absolute or
   relative to the pilot manifest. Use opaque series IDs. The CLI rejects
   identical observation sets, but it cannot verify identity, consent,
   trace quality, or whether differently exported files came from the same
   athlete. Keep all real inputs and outputs out of this repository.

```sh
python3 replay_pilot.py examples/evidence-pilot.csv
```

## Decision rule fixed before the real pilot

- **Insufficient:** fewer than three independent athlete series, fewer than
  four paired scored dates for any series, or less than 75% of all proposed
  dates scored. Three scored dates from one rider don't become three athletes.
- **Pass:** on that fixed scored cohort, ordinary-aware mean absolute error
  is strictly lower than both simple baselines pooled; it also beats both
  in at least two-thirds of the series; and more than half of scored
  checkpoints pass the existing per-date gate. Otherwise, **fail**.
- **Per date:** a win against both baselines within the greater of 5 W or
  2% of measured result, as previously defined. The benchmark-only trend
  remains diagnostic, not a pass criterion.

These are provisional engineering thresholds, not statistical significance
or a physiological standard. Dates within an athlete remain correlated.
Report pooled and series errors, wins, losses, abstentions and coverage.
Make no claim based on insufficient evidence, and record negatives without
tuning on the same holdout. Even a pass needs independent replication and a
separate prospective coaching pilot.

## First dry run

The bundled fictional series gives 3 proposed, 2 scored (both losses) and
1 abstention. The pilot correctly reports **insufficient**, and its paired
errors match the existing single-series report. Separate synthetic tests
exercise the pass and fail paths and verify that a strong single series
cannot carry the pilot.
