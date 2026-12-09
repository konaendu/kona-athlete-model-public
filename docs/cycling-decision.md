# Test evidence and a training choice

The local `cycling_decision.py` report has two independent sections. A
**test snapshot** records what the athlete demonstrated fresh. The
**block review** checks how comparable late-effort power changed after two
choices. It never uses the test snapshot to manufacture a training response.
The exact 20-minute forecasting replay and its validation gate are unchanged.

## What to import

Pass a JSON object with `test`, `design`, and `blocks` as applicable. For
`test`, use an existing Cycling Analyzer Download session JSON as the value
(schema 2), or a small `kona_cycling_test_v1` object as in the example. The
analyzer export doesn't capture individual effort dates and verification.
It is evidence of entered values; its profile/fuel report isn't imported.
The manual path allows a partial ramp, preserving attempted watts/seconds
separately from the last completed stage. Other protocols are not assumed
to be convertible. Use `trace_verified_max` for P3/P6 only when both the
interval trace and maximal intent are confirmed; context ID must cover
meter, setup, warm-up and comparable conditions. Known mismatches or
ordinary efforts withhold the fit. A provisional inverse-time two-point CP
and W′ fit is not measured MLSS, FTP or VO₂max. Long trials can materially
change the estimate ([protocol comparison](https://pubmed.ncbi.nlm.nih.gov/29203319/)).
### Review the ramp record before using it

The report now checks the declared fixed-step ramp record. Supply the date,
protocol ID, actual starting watts, step watts, stage duration, and last fully
completed watts. If you also record an attempted stage, include both its watts
and elapsed seconds. Leave unknown fields blank rather than filling in a
Zwift or analyzer default. The check flags off-grid stages, an attempt that
skips a stage, and conflicts between elapsed time and completed status.
Missing and inconsistent records remain visible. A consistent record is not
an independently verified trace: the report retains your original evidence
label and does not produce VO₂max or a training decision from the ramp.

### Check the extrapolation without refitting

Optionally include `longer_effort` inside a manual test profile. Supply fresh,
marked 12–20-minute mean power in watts, duration in seconds, date,
`trace_verified_max` evidence, the same `context_id` as both short efforts,
and a distinct `activity_id` for all three. The longer effort must be on a
later day. Choose the expected duration and eligible effort before seeing its
result; the program cannot verify freshness, maximal intent, data provenance,
or whether a test was picked after the fact. The 12–20-minute band limits
this diagnostic's scope, not a claim of physiological validity.

The report prints the watts implied by the unchanged short fit (CP + W′/t),
the observed mean, and observed minus fitted watts. It withholds the check
when the short efforts lack matched trace evidence, identities are absent or
reused, or context/order do not match. It does not add the longer effort to
the fit, score the frozen 20-minute replay, certify a threshold, or establish
a training response. The fictional 15-minute example predicts 288 W and
observes 279 W (−9 W); this tests the sign and the arithmetic, not accuracy.

```sh
python cycling_decision.py examples/cycling-longer-fictional.json --coach-view
```

## Compare two choices, not two arbitrary weeks

1. Choose a goal-specific outcome before looking at results. For the
   durability example, use identical marked late-effort power after
   repeatable prior work. Freeze its duration, load, intensity pattern,
   warm-up, fuel, meter/setup, and comparison conditions. Work in kJ
   alone is not equivalent to a matched preload. Choose a worthwhile
   difference based on test repeatability and the athlete's race demands.
2. Compare the same bike time: replace a defined number of easy minutes
   with subthreshold minutes, or keep those minutes easy. Freeze dose
   definitions, planned minutes per arm, block length, order, and the
   matching protocol before baseline. Record the test/dose protocol details
   locally; the CLI checks matching IDs, not whether the protocol was
   actually followed. Adding extra easy minutes on top is a **different**
   question and is not ranked by this comparison.
3. Complete a minimum of two blocks per arm, with both switch orders;
   record actual minutes from traces, confirm other training/recovery and
   fueling were comparable, and keep a valid before/after benchmark for
   every block. Calendar titles, planned durations and TSS are not
   substitutes for verified time in zone. A missing or flagged block stays
   visible and prevents a directional claim. Don't change athlete training
   just to fill a table.
4. Keep the original design revision in a dated private record before the
   first baseline. Where possible, plan the order prospectively and
   account for period effects, race taper and carryover. Adaptation can
   persist across blocks, so even a repeated directional observation is
   **not** proof that unchosen training would have worked worse. The CLI
   does not validate the date the design was frozen, estimate causal
   effects, supply a confidence interval, or make a prescription.
   [N-of-1 design cautions](https://www.bmj.com/content/350/bmj.h1793).
   [Example research on late-effort testing](https://pubmed.ncbi.nlm.nih.gov/40640875/).

```sh
python cycling_decision.py examples/cycling-blocks-fictional.json
python cycling_decision.py examples/cycling-blocks-fictional.json --coach-view
```

For an actual preflight, run with the design and zero block outcomes, then
save the printed `design_revision` before the first benchmark. For scoring,
supply the recorded digest with `--expect-design-revision "$REVISION"`.
Without the separate digest, the report shows any descriptive contrast but
does not flag an arm. The fictional example uses the 5 W threshold and
contains both arms; it exercises the path, not a coaching rule. Replayed
history without a genuinely prospective design is exploratory only.
Keep all real test files, trace extracts and resulting reports local.
