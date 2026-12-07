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
   relative to the pilot manifest. Use opaque series IDs and canonical activity
   IDs unique across the pilot (namespace provider-local IDs and map known
   copies to the same canonical ID). Both modes reject identical observation
   sets or a shared activity ID across series before evaluating any series.
   Resolve overlapping exports locally, not by renaming copies. This check
   cannot verify athlete identity, consent, trace quality, or copies with
   unrelated IDs. Keep all real inputs and outputs out of this repository.

```sh
python3 replay_pilot.py examples/evidence-pilot.csv
```

## Check whether the evidence is sufficient before scoring

```sh
python3 replay_pilot.py examples/evidence-pilot.csv --preflight
```

Preflight uses the same chronology, context and copy checks as replay. It
reports eligible prior observations, abstention reasons and whether the
frozen cohort has enough ready checkpoints. It does not fit the model or
print measured watts, forecasts or errors. The input parser still reads
power to validate the rows and detect conflicting copies; this hides results
from the reviewer, not from the parser. It does not prove comparability,
consent or independence. Keep the manifest unchanged and report all frozen
candidates, including abstentions; don't use the report to remove misses.

Save the preflight report privately. To score the same input revision, copy its
`input_revision` into a local `REVISION` variable, then run:

```sh
python3 replay_pilot.py examples/evidence-pilot.csv --expect-input-revision "$REVISION"
```

The optional guard rejects a changed input before any forecasts run. The revision
covers the ordered series IDs and the exact bytes of the referenced observation
and checkpoint CSVs, not their paths; moving the same files is fine. Even a CSV
line-ending change counts as a new input revision. This is a local integrity
check, not a consent or authenticity check. Record the code commit separately
and keep real input digests and reports private.

The fictional preflight reports 2 ready and 1 abstention across 3 proposed
dates from one series, so coverage remains insufficient to judge a real
pilot.

## Check whether ordinary efforts were actually used

The separate `ordinary_exposure` diagnostic counts ready checkpoints with
eligible ordinary evidence. In the scored run it also counts paired dates
with at least one ordinary day included by the forecast after its quality
filters. On exactly those dates it compares ordinary-aware and benchmark-only
mean absolute error, using the same targets and without changing the primary
cohort or gate. Inclusion does not mean a one-sided observation changed the
forecast. If no scored dates used ordinary data, the diagnostic is
`uninformative_no_exposure` and both errors are null, not an informative tie.
Preflight reports eligibility only; it never fits the model to check use.

The existing fictional example covers ordinary evidence on both scored dates.
A test delays the ordinary file until the first scored date's cutoff, leaving
only the later date exposed. Benchmark-only and eligible-but-filtered
fixtures both give zero exposure. These checks verify reporting, not that
ordinary evidence improves predictions.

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
