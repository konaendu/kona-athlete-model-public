# Read selected activity exports locally

This optional command shows the most recent completed traces for **one**
local athlete ID. It works offline once installed. It neither changes the
calendar nor sends data to the fictional planner. The sample uses generated
bytes and needs no accounts, credentials or athlete records.

## Try a two-scan example

From the repository root with Python 3.10+ and IANA time zone data installed,
use an isolated Python environment and the [Garmin FIT SDK](https://developer.garmin.com/fit/get-the-sdk).

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-fit.txt
.venv/bin/python checks/sample_intake.py
```

The example creates temporary FIT files with Garmin’s encoder and an example
Workout Summary CSV. The first scan counts a ride once, even with a copy from
a second source. A partly copied run is pending. After the file finishes, the
second scan counts two activities. The plan and summary stay outside totals.
The temporary directory is discarded. The SDK is optional for CSV-only scans.

## How a manual import works

Use only authorized exports for one owner, in a dedicated private directory
**outside the checkout**. The command cannot establish ownership or infer
which person a file belongs to. The ID is a local label, not authentication.
Use a separate scan for each athlete and time zone. Treat the output as private.

1. For history, an authorized coach or athlete can obtain **Workout Files**
   and **Workout Summary** in periods of up to 12 months per export.
   For an individual file, use the workout’s Files download. See the
   [TrainingPeaks export instructions](https://help.trainingpeaks.com/hc/en-us/articles/204985370-Data-Export).
2. Put device-original FIT files in a dedicated Garmin folder or add
   TrainingPeaks exports to their own folder. Select directories or individual
   files. Repeat either flag to include additional paths. For a new activity,
   drop in the completed export and rerun the same command.
3. Read **Latest completed traces** first. Check dates, units, sources,
   pending files and flagged overlaps before using totals. The scan time is
   when the reader ran. Coverage spans the accepted recording dates only.
   No new file does not establish that no workout happened.

```sh
.venv/bin/python local_intake.py --athlete rider-01 --timezone Pacific/Honolulu \
  --trainingpeaks /private/rider-01/trainingpeaks \
  --garmin /private/rider-01/device
```

Each run rebuilds the snapshot from the selected files. Keep older exports
in the selection if you want them included. No watcher, database, uploads
or login. Use `--json` to print every normalized row to standard output.
The terminal summary shows up to ten rows per group.

## What counts

| Input | Interpretation |
| --- | --- |
| FIT activity | A valid session with timed samples contributes its timer duration. UTC and local start, source, sport, seconds and distance in meters are retained in the report. A session without qualifying samples is `session_only`. |
| FIT workout | An undated workout definition stays a plan. No calendar time is inferred. |
| Workout Summary CSV | `WorkoutDay` is a date, either YYYY-MM-DD or MM/DD/YYYY. `WorkoutType` supplies the sport. `PlannedDuration` and `PlannedDistanceInMeters` are plan fields. `TimeTotalInHours` and `DistanceInMeters` are summary fields. Durations use decimal hours. A row may yield both a plan and a `summary_only` row. Neither counts as a trace. |
| Analyzer test | No benchmark is inferred. The existing analyzer JSON review stays separate. The fictional planner illustrates matching within one athlete, sport, protocol and test context. |

Only direct children of selected directories are considered. Hidden files
and symlink entries are skipped. FIT and FIT.GZ are supported. TrainingPeaks
CSV and ZIP filenames in folders must start with Workout or TrainingPeaks.
Pass a differently named CSV or ZIP explicitly. ZIPs are read in memory for
FIT and FIT.GZ entries only. No archive paths are extracted. A file or
expanded member may be up to 32 MiB. Each archive is limited to 3,000 selected
members and 512 MiB of declared selected member sizes. Other formats, chained
FIT streams and arbitrary CSV layouts are outside this slice. CSV support
has been tested against synthetic rows with the indicated column names.

The reader checks the FIT length and CRC. Short files and incomplete rows
are pending and can be retried. Invalid or unreadable data stays out.
Identical decompressed bytes collapse by SHA-256 and retain the source list.
A derived device and creation-time key, same-sport overlap or nearby start
with similar duration and distance can flag distinct files for review.
Both candidates are withheld. A flagged recording requires human resolution.
An exact copy is the only automatic merge. Overlapping CSV exports with
different bytes may repeat summaries. They cannot inflate completed time.

GPS coordinates, raw device serials, notes and individual samples are
discarded from the report. Files remain untouched. The reader does not
establish trace quality, test comparability, readiness or fitness. Provider
terms and athlete permission still govern each use. Restricted details stay
withheld. No other athlete has access through this prototype and no records
are used to train a model.

## A missing file in a 300-minute week

Run `.venv/bin/python -m checks.sample_week` from the repository root. The
example uses temporary FIT files and explicit, fictional trace-to-workout
links. The weekly review is a separate Python function. It needs the
selected plan and a human-verified match for each recording. The scanner
does not guess which workout happened or modify a calendar.

| Evidence available | Logged | Unresolved | Coach action |
| --- | ---: | ---: | --- |
| Only a verified ride | 180 min | 120 min | Ask whether the run happened. |
| Athlete confirms the run was skipped for work | 180 min | 0 min | Retain the original 300-minute plan and the dated reason for the change. |
| Instead, a late run on Friday is linked to Thursday’s slot | 270 min | 30 min | Check the remaining time. The same FIT copied twice contributes once. |
| A second device also recorded the verified run | 270 min | 30 min | Inspect the candidate copy. Only the previously verified trace is retained. |

These are alternative cases. Without a verified primary, the two overlapping
files are both withheld. Prior verification must be supplied explicitly for
the same athlete, calendar, time zone and recording. Extra minutes in one
session do not explain another missing log. No case changes race pace or
produces an adherence score. This example runs locally, apart from the
fictional season calendar.

## Future automation

TrainingPeaks remains the coaching calendar. The export workflow needs no
partner API. After developer approval, athlete authorization, verification
of data rights and privacy review, the [Garmin Activity API](https://developer.garmin.com/gc-developer-program/enterprise/activity-api/)
could supply completed activities alongside an existing Garmin-to-TrainingPeaks
connection. Any direct [TrainingPeaks API](https://help.trainingpeaks.com/hc/en-us/articles/234441128-TrainingPeaks-API)
access needs separate approval. Verify any hidden-draft behavior before
designing a publisher. Require an explicit coach decision for the exact
revision and a single destination. Consider a licensed intermediary only
after verifying field coverage, rights and cost. None of these routes is
connected or enabled here.
