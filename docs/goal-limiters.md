# Goal event → evidence → feasible next experiment

1. Start with event demands and a measurable performance outcome. This demo
   uses late 12-minute power after standardized prior work, **not FTP**.
   Fresh 5-minute power, submaximal oxygen cost, late aerobic durability and
   race execution are separate targets. Power at matched HR is a field proxy
   for economy, not direct metabolic efficiency.
2. Name plausible limiters as coach hypotheses, citing a specific observation
   and at least one alternative explanation. A low VO₂max is not evidence to
   train lung capacity; it does not locate the limitation. Peak oxygen uptake,
   the fraction sustained and economy are distinct. Likewise, there is no
   universal target to lower VLamax: a protocol-specific estimate must be
   interpreted against the goal and the short power the event demands.
3. Enter maximum cycling time in the **busiest week**, longest available ride
   and sustainable hard sessions per week. Consider shift work, sleep, travel,
   access, swim/run load, baseline tolerance and training history when setting
   the caps. The current tool checks only the three entered caps and does not
   infer safety, symptoms or injury from a power file. A path failing a cap is
   not actionable even if a hypothetical watt estimate looked good.
4. Compare candidate routes and state what would change your mind. If aerobic
   durability looks weak, compare feasible extra easy time, an equal-time
   subthreshold swap, and a VO₂-focused route only if fresh evidence warrants
   it. Extra time is a different question from redistribution at a fixed time
   budget. A negative simulated result is a warning about **test expression**,
   not proof of long-term loss: retest after usual recovery with matched
   preload, fueling, cooling and pacing. For context on test outcomes and
   interacting physiological factors, see the
   [888-athlete analysis](https://pubmed.ncbi.nlm.nih.gov/42071093/) and this
   [controlled cycling training comparison](https://pubmed.ncbi.nlm.nih.gov/23264537/).
5. Record the coach decision and the same subsequent benchmark. This is a
   structured coaching experiment, not a diagnosis or automatic plan. Keep
   unmeasured mechanisms (central delivery, ventilation, capillaries, fiber
   traits) separate from measured test outcomes.

The local dashboard accepts standalone `kona_goal_review_v1` JSON (schema
mirrored by `goal_limiters.demo_goal()`, with `kind` added), or a
`goal_review` field on a `kona_cycling_scenarios_v1` bundle. An optional
`scenario_plan` on each route refers to a named scenario **as a broad
reference**, not a prescribed session. Busiest-week caps are verified only
against coach-entered route descriptions, not derived from a weekly calendar.

The scenario import can also take up to five `current_benchmark.repeats`.
Give the anchor and each repeat a distinct activity ID and use the same
benchmark evidence context, different dates within 14 days of the anchor, and
verified power/availability before cutoff. It shows the within-athlete mean,
count, and sample SD. These repeats summarize a baseline; they do not create
extra independent training blocks or change the modeled *delta*.
