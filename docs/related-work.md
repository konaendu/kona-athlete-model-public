# Related work: what already exists?

- [WKO](https://wko5.zendesk.com/hc/en-us/articles/8039014662413-Why-Did-my-Power-Duration-Curve-or-Power-Duration-Metrics-Change-In-WKO) and [Intervals.icu](https://intervals.icu/features/power-curve/) already model power-duration profiles. A new curve calculator is not the gap.
- [TrainerRoad AI Training Simulation](https://support.trainerroad.com/hc/trainerroad-support/articles/41652509070619-how-to-use-ai-training-simulation) already shows how workout edits change projected fatigue, workouts and FTP within its forecast window. [Athletica](https://support.athletica.ai/hc/en-us/articles/21647814792475-Training-Load-MP4-Fitness-Fatigue-Form-and-Performance-Potential) adapts prescriptions to completed training, and [Xert](https://www.xertonline.com/API.html) tracks breakthroughs and planned versus completed training dose. Adaptive prescriptions and plan simulation are not new ideas.
- A [field study of elite under-23 cyclists](https://pubmed.ncbi.nlm.nih.gov/35894875/) found that accumulated best efforts tracked time-trial performance, but that training-only data sometimes needed specific tests. That supports using recorded efforts as evidence, not assuming every hard ride is a standardized test.
- [Research on the fitness–fatigue model](https://www.nature.com/articles/s41598-025-88153-7) found that fitting more parameters can make predictions worse rather than better. Compare simpler models on unseen checkpoints before adding recovery or training-load features.

## The hypothesis worth testing here

Can an auditable, coach-reviewed model use imperfect workout history to improve a specific athlete’s forecast **beyond the most recent comparable test**? Each prediction should show which observations qualified, what was excluded, and when the data are too thin to answer. This is an evaluation choice, not a claim that existing tools cannot do it.

Only after repeatable held-out wins should the project compare suggested training blocks in shadow mode. Being able to forecast the outcome of the plan someone followed does not tell us what would have happened under another plan.
