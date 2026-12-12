# Calibration data map

Checked December 10, 2026. This is a source and permissions map, not a claim
that these datasets have been imported or validate Kona's recommendations.

| Source | First use | What it does not establish |
|---|---|---|
| [GoldenCheetah OpenData, publisher’s Parquet release](https://huggingface.co/datasets/GoldenCheetah/opendata-test) / [original OSF](https://osf.io/6hfpz/) | CC0 release shows ~2.61M activities across 6,613 contributors (not all cycling and not all with power). Start with activity availability flags and a small rider-disjoint sample. Use traces for cadence, duration, power and HR ingestion and chronological coverage. | Not a lab test cohort. Estimated CP, selected best efforts and missing wellness are not verified max tests, measured VO₂max or a causal training baseline. |
| [Graded Incremental Test Data, Zenodo](https://zenodo.org/records/10841412) | Protocol-aware laboratory stage parsing and plausible HR/VO₂/lactate relationships; split cycling from running, rowing and kayaking. | Stage duration and ergometer differ from Kona’s field ramp. Do not claim numerical protocol equivalence or longitudinal training response. |
| [PhysioNet graded cycle-ergometer tests](https://physionet.org/content/actes-cycloergometer-exercise/1.0.0/) | Cross-check physiological signal units, gas-exchange and HRV provenance against measured exercise tests. | Exercise HRV is not the same as home morning HRV, and a CPET sample is not an athlete training intervention. |
| [PhysioNet treadmill cardiopulmonary exercise tests](https://physionet.org/content/treadmill-exercise-cardioresp/1.0.0/) | Independent future validation of running test ingestion and measurement labels. | Not cycling power or a training-response series; don't pool populations or sports. |
| [UCSD FitRec / Endomondo](https://cseweb.ucsd.edu/~jmcauley/datasets/fitrec.html) | Potential out-of-domain HR/pace data quality check. Review reuse terms and strip GPS/location first. | Not a power meter dataset or evidence for VO₂max/VLamax, recovery or an individual's response. |
| [Neal et al. randomized crossover cycling trial](https://journals.physiology.org/doi/full/10.1152/japplphysiol.00652.2012) and [Javaloyes et al. HRV-guided trial](https://pubmed.ncbi.nlm.nih.gov/29809080/) | Reference outcomes, protocols and effect sizes to set comparison priorities. Confirm participant-level availability and rights separately. | Group reviews and small trial means are not an individual effect, an equal-time fit or a guaranteed response for a stressed athlete. |
| Consented Kona repeated field/optional lab tests linked to completed dose, readiness, confounders and race outcome | **Required pairing** for within-athlete response, projection calibration and a prospective shadow comparison. Keep data local with documented permission, protocol and device history. | Repeated outcomes are not counterfactuals. Don't infer why VLamax changed or force a recommendation from incomplete blocks. |

**Additional domain-specific references:** [Professional road sprinting data](https://zenodo.org/records/895556) for event demands and prior-work effects, not triathlon adaptation; [cycling motion-capture data](https://zenodo.org/records/10668611) for position and movement method checks, not strength diagnosis; [wrist PPG during exercise](https://archive.physionet.org/physiobank/database/wrist/) for sensor-quality checks, not readiness; and [BUT CGM](https://physionet.org/content/but-cgm/1.0.0/) for potential exercise/CPET alignment research only after access and data minimization review. The prototype does not need dietary, glucose or clinical fields.

## Use averages without turning them into prescriptions

1. Use within-athlete repeated comparable tests first: median or mean matched
   values, variability, n, date and conditions. Honor method/source
   distinctions (measured gas exchange, protocol estimate, field proxy).
2. Use compatible group data as a weak starting prior, not a merged grand
   average. Keep protocol, age/training background, event and sex strata only
   when reliably recorded and supported. Quantify missingness, self-selection
   and sensor gaps. Do not compare physiology across devices/protocols without
   separate validation. Database breadth helps transfer checks; it doesn't
   substitute for paired outcomes on the athlete of interest.
3. Start with metadata and minimal non-identifying columns. Audit license and
   consent before acquisition; keep source versions, methods and exclusions.
   Hold out by athlete then time; prevent duplicate uploads or shared
   workouts crossing a split. Benchmark both the fit and its abstentions.
4. A real calibration set must link **starting test, actual exposure,
   recovery/constraints, and comparable outcome** on the same athlete.
   Prospective blocks and logged coach decisions are needed before showing a
   calibrated chance of response or ranking otherwise unidentifiable plans.

## Verified acquisition pass (December 9)

- **GoldenCheetah:** retrieved 1,400 samples in 14 systematically spaced
  windows of 100 from the publisher API, spanning 14 activities and 14
  contributors. Power was present in 900 rows (634 positive values); HR and
  cadence each appeared in 1,200. Zeros and nulls are distinct. This is a
  transport/schema smoke check, not a representative sample. The time-series
  API reports roughly 13.3 billion rows. Next pull should use an athlete-level
  activity index and select power/time/cadence/HR only, not a bulk mirror.
- **Graded lab tests:** pulled the exact Zenodo v2 archive. The authors report
  835 test files: 285 cycling, 284 running, 266 rowing/kayaking; an additional
  workbook indexes them. Stages are three minutes, not the Kona field ramp.
  The record metadata says CC BY 4.0 but its description says research and
  education; keep the archive out of the product and confirm reuse terms
  before commercial modeling or redistribution.
- **PhysioNet cycle-ergometer:** pulled the provider’s beat-aligned test file
  (52,062 rows, 18 IDs). Power, oxygen uptake and RR intervals support unit
  and test-parser verification. The participants were adolescent athletes;
  do not average them into a reference cohort for adult FTP.
- **[Train2Adapt](https://doi.org/10.5281/zenodo.15115940):** retrieved and
  checked the exact CC BY 4.0 archive. [Vos et al.](https://doi.org/10.1080/08839514.2025.2565167)
  measured 4 km time-trial power before and after 12 weeks in recreational
  cyclists. It tests whether we can predict a short intervention outcome;
  it does not validate late-effort watts or FTP over three seasons. Keep
  full-block training/stress summaries out of any start-of-block forecast.

No individual data is stored in this repository or the hosted test bench.
The season view remains a planning tool: these sources do not provide
validated three-season FTP responses to a change in available training time.

### Train2Adapt external check: baseline-only 12-week outcome

Exact Zenodo archive 15115940 (CC BY 4.0), MD5
`9f81b4c83fa55ba3f839ba925f189812`. Both pre/post tables have 27 complete
matches by a unique rider code; no row-order match. The endpoint is change
in 4 km mean power in W/kg, normalized with the body mass at each test.
Source files only; no data rows or author executable code added here.
Baseline cohort means, 4.085 W/kg and 52.653 mL/kg/min VO₂max, reconcile with
the publication. The observed group mean change was +0.0763 W/kg
(sample SD 0.1785). It is neither an individual forecast nor an FTP gain.

| Fixed leave-one-rider-out comparison (same 27 riders) | MAE, W/kg |
|---|---:|
| No change | 0.140940 |
| Mean change of training-fold riders | 0.131550 |
| Baseline-only ridge | 0.139902 |

Before opening outcomes, the gate required lower MAE than **both** simple
baselines. The ridge did not pass. For reproducibility: features were the
starting 4 km W/kg and measured baseline VO₂max (raw mL/min divided by
baseline kg). Within each training fold center and scale by population SD,
center training labels, and compute
`beta = solve(Z.T @ Z + 4 * I, Z.T @ (y - mean(y)))`.
Add the training-label mean to the held-out standardized prediction. No
arm indicator, completed load, full-block stress/adherence, post result, or
change feature was used at prediction time. No hyperparameter selection.
Compare to zero and fold mean on the exact same pairs. This small independent
outcome trial does not score the Kona 20-minute model or establish an effect
of prescribing a different plan, and cannot be propagated across seasons.

**Multisport endpoint candidate, not yet imported:** the
[Seffrin et al. IRONMAN split and transition compilation](https://doi.org/10.3390/sci8090265)
documents ~2.7 million 70.3/full records; use only aggregate plausibility
checks for split sums, transition coverage, distance and course differences
after rights and privacy review. The
[de-identified v3 release](https://doi.org/10.5281/zenodo.22097794)
does not pair verified training, lab physiology or a lawful longitudinal
rider identity. Do not reidentify or link bibs/names, and do not learn a
training-response rule from finish results.


### December 10 source screen: graded lab ramp

[Donne et al., Zenodo v2](https://doi.org/10.5281/zenodo.10841412) lists 285 cycling
laboratory test files, with 100/120 W starting loads and 20/30/40 W increments
every 180 s. Extract only stage power (W), duration (s), directly measured VO₂
(L/min or mL/kg/min, stored separately) and blood lactate (mmol/L) if the
original research/education terms permit the intended local analysis. Do not
redistribute files. No files downloaded; exact per-file field names,
missingness, and repeat participant IDs were not verified. This is a
single-visit protocol candidate with **zero qualifying longitudinal blocks**;
neither an athlete holdout nor an availability-cutoff replay was scored.
The longer stages do not validate the Kona/Zwift ramp or training response.
