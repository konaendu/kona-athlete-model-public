# Calibration data map

Checked December 9, 2026. This is a source and permissions map, not a claim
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
