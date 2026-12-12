# A coach and athlete plan a 70.3 season

Run `python3 coach_dashboard.py --demo-html Kona-Season-Lab.html` and open
the offline file. Python 3.10+ and a browser with JavaScript are sufficient.
The season has one fictional athlete. **Bike example** is a separate fictional
rider. **More demos** keeps the original three-season view, conditional race
split illustrations and lab profiles separate from this calendar.

## A minute with the calendar

1. **Open This week.** The selected plan, availability and proposal appear
   together above the map. Coast 70.3 is on 20 June 2027. Maya’s coach compares
   her first and last ten minutes on a matched run after a controlled ride.
   The 5 December test slowed by 18 s/km, 8 above the coach’s target.
2. **Open View week.** On 11 December Maya reported a work shift for the
   week of 7 December. She has 7 hours against 8 selected, with 3 h 45 min
   logged. A 2-hour Saturday ride could replace the 3-hour ride. Maya
   confirms availability and her coach approves the revision. Neither
   happens in this preview. The next matched check is 19 December.
3. **Compare paths.** Select **If Saturdays open up**. The week stays put.
   Choose **Jump to first changed week · W29** to inspect the difference.
   Twelve longer rides would add twelve hours over the year. The largest
   week rises from 8 to 9 hours. Swim, run, hard days, travel, shifts and
   recovery weeks stay fixed. The effect on the goal is unknown.
4. **Switch to Athlete.** Only the current schedule is shown, with an
   explanation of what needs confirmation. **Return to check-in** restores
   the current schedule and week 25. Arrow keys and the milestone list reach all
   seven blocks. Nothing is saved or sent.

## What the example tests

A 52-week calendar is counted back from race Sunday. Blocks and sessions
are coach-authored hypotheses. The shared season constraints check total
time, longest ride and hard days. The calendar also checks Saturday time,
groups multiple sessions on a hard day together and reserves race Sunday
separately from training hours. The chart shows the selected plan or
explicit longer-Saturday scenario alongside logged time. Proposed changes
to the current and next week stay separate until approved. The weekly rows
show date, phase, hours, one focus and a fallback. When reviewing history,
the evidence, sources, chart and schedule reports stop at the selected
week’s end. Future checks appear only as planned milestones.
A single week’s reported exception never changes the separate 28-day bike
budget. No automatic increases, injury inference or compounding of watts
into season FTP, race time, VO₂max or VLamax. A checkpoint is a coach’s
target. A calibrated forecast corridor and a required dose are unavailable.

## Between planning sessions

Use **Friday review** to see whether the 14–20 December calendar still fits.
The structured, fictional Granola example confirms five hours next week and
a 30-minute window on Wednesday. An undated Sunday suggestion stays out.
The coach sees one proposed change from 60 to 30 minutes on Wednesday and
its purpose. The Saturday test remains intact. The current week's Saturday
shift and next week's Wednesday limit are different reports. The bike
simulator's 28-day average never creates an alert.

The sample checks athlete ID, authorization, dates, speaker, confirmation
and supporting text before using a structured constraint. No meeting was
read or transcribed. The review contains a revision digest, target calendar
and empty approval fields. There is no approval control, calendar connection,
persistence or publisher. The athlete sees the selected calendar, reason and
next action. The role switch illustrates copy and layout only. All content
in the file is synthetic, including the coach view. A live service would
need invitation-only access, authentication and server-side isolation for
the existing authorized analyzer profile.

**More demos → Race evidence** uses a separate fictional Ironman result. Change the goal
or the history. A mechanical, different course, thin evidence or a different
race class prevents a direct comparison. Current capability is unknown.
See the [evidence protocol and forecast release tests](race-evidence.md).

**More demos → Illustrative race times** is a separate fictional illustration.
The 9:30 anchor on 11 December and 9:15–9:25 or 9:30–9:40 ranges on
20 June are examples. Shading draws the alternatives without estimating
intermediate times or confidence. The dated rechecks on 27 March and 29 May
are opportunities to gather evidence. The chart does not change when a
week is shortened. No test after the shift supports a revised assessment.
Before showing real bands, require comparable measured checkpoints, provenance,
course and weather context, pacing, fueling and transition assumptions.
If support is missing, withhold times. The legacy race splits stay separate.

## Source boundaries

The planner uses generated rows only. It converts duration units, matches
explicit plan and recording IDs, flags missing logs and excludes unmatched
tests. Week 22 has a missing run. Week 23 has a shorter bike preload. Only
matched trials on the same bike setup and run loop inform the timed lap
comparison. No pace or load scores are summed across sports.

The [separate local reader](local-intake.md) accepts selected FIT and CSV
exports. It does not feed this HTML or turn recordings into benchmarks.
The existing local analyzer JSON review remains separate. None of these
tools fetches private data, sends alerts or writes workouts. Later access
would require athlete authorization, provider rights and privacy review.
Personal planning does not grant cross-athlete access or permission to
train a model. That would require separate consent and permitted terms.

The header uses the [original Kona Endurance logo](https://app.konaendurance.com/kona-logo.png)
and colors from the public analyzer. The image is bundled for offline use.

## Future scope

**More demos → Trail season** shows four fictional weeks of time on feet,
ascent ranges, descending skills, fueling and fallbacks for work or travel.
This is a static example. A fuller trail workflow would need supported
terrain and tolerance checks. Do not extrapolate road pace. Other sports need their own tests and units. A
roughly $20 self-service tier is an untested pricing idea with no launch work.

## Validation

Run `python3 -m unittest discover -s tests` and `python3 stress_test.py`.
Check both path totals, the dated exception, missing and mismatched
records, the athlete view and week navigation. For optional browser
regression checks, see [the offline QA script](../checks/season_browser.py).
These checks cover functionality on fictional data only.

For a pilot, observe two consecutive weekly planning sessions, one actual
schedule exception and an unchanged day. Does the coach return unprompted,
resolve or explicitly defer the exception once, and record one decision
or a time saving? Check for repeated or unchanged-day alerts. Without an
exception, day-to-day value remains untested.

The next evidence study is one separately consented, owned-history replay.
Predeclare the outcome, test conditions, cutoff, eligibility and checkpoints.
Replay chronologically with only information available at each cutoff.
Compare held-out errors against no change and recent mean change on the
same checkpoints. Report coverage, abstentions and misses. Even a better
forecast of the chosen plan cannot establish the effect of an alternative.
