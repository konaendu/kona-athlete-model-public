# A coach and athlete plan a 70.3 season

Run `python3 coach_dashboard.py --demo-html Kona-Season-Lab.html` and open
the offline file. Python 3.10+ and a browser with JavaScript are sufficient.
The season has one fictional athlete. **Bike example** is a separate fictional
rider. **More demos** keeps the original three-season view, conditional race
split illustrations and lab profiles separate from this calendar.

## A minute with the calendar

1. **Read the goal.** Coast 70.3 is on 20 June 2027. Maya’s coach compares
   her first and last ten minutes on a matched run after a controlled ride.
   The 5 December test slowed by 18 s/km, 8 above the coach’s target.
2. **Open View week.** On 11 December Maya reported a work shift for the
   week of 7 December. She has 7 hours against 8 selected, with 3 h 45 min
   logged. A 2-hour Saturday ride could replace the 3-hour ride. Maya
   confirms availability and her coach approves the revision. Neither
   happens in this preview. The next matched check is 19 December.
3. **Compare paths.** Select **If Saturdays open up** to inspect week 29.
   Twelve longer rides would add twelve hours over the year. The largest
   week rises from 8 to 9 hours. Swim, run, hard days, travel, shifts and
   recovery weeks stay fixed. The effect on the goal is unknown.
4. **Switch to Athlete.** Only the current schedule is shown, with an
   explanation of what needs confirmation. Check-in week returns to the
   dated exception. The calendar, arrow keys and milestone list reach all
   seven blocks. Nothing is saved or sent.

## What the example tests

A 52-week calendar is counted back from race Sunday. Blocks and sessions
are coach-authored hypotheses. The shared season constraints check total
time, longest ride and hard days. The calendar also checks Saturday time,
groups multiple sessions on a hard day together and reserves race Sunday
separately from training hours. The chart shows drafts and recorded time.
A single week’s reported exception never changes the separate 28-day bike
budget. No automatic increases, injury inference or compounding of watts
into season FTP, race time, VO₂max or VLamax. A checkpoint is a coach’s
target. A calibrated forecast corridor and a required dose are unavailable.

The local import is a **mock**. Only generated intermediate rows run today.
The proposed path is a local Garmin or TrainingPeaks FIT export plus analyzer
test JSON. A future decoder must preserve local offset, date, sport, source,
original units, availability and recording identity. The sample normalizes
seconds and minutes, deduplicates by recording ID, matches explicit plan IDs
and rejects ambiguous copies. Missing logs remain unknown. Same-day tasks
do not become duplicates just because they share a sport. W22 has a missing
run and W23 has an unmatched bike preload. The pre-season analyzer baseline
predates calendar recordings. During the season, measured laps require the
same protocol and matching recorded ride and run durations. Source labels and
conditions are synthetic declarations.

No raw FIT parsing, connector sync, uploads, notifications, model training
or plan writeback. Future sync requires verified provider rights, explicit
athlete authorization and privacy review. Model training requires separate
consent and provider terms allowing that use.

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
