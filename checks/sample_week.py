"""Run with python -m checks.sample_week from the repository root."""
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

from checks.sample_intake import sample
from local_intake import snapshot
from weekly_reconciliation import reconcile_week

PLAN = dict(athlete_id="sample-week", week="2026-11-30", slots=[
    dict(id="ride", date="2026-12-01", sport="bike", minutes=180),
    dict(id="run", date="2026-12-03", sport="run", minutes=120),
])
WORK = dict(athlete_id="sample-week", week=PLAN["week"], slot="run",
            confirmed=True, speaker="athlete", reported="2026-12-04",
            minutes=120, reason="Work shift")


def examples():
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        def scan():
            return snapshot(PLAN["athlete_id"], "UTC", {"Garmin":[folder]})

        ride = datetime(2026,12,1,9,tzinfo=timezone.utc)
        (folder/"ride.fit").write_bytes(sample(start=ride, minutes=180, distance=72000))
        first = scan()
        links = {first["records"][0]["trace_id"]: "ride"}
        baseline = reconcile_week(PLAN, first, links)
        confirmed = reconcile_week(PLAN, first, links, skipped=[WORK])
        # A different branch of the example. A human links Friday's effort to Thursday's slot.
        run = datetime(2026,12,4,9,tzinfo=timezone.utc)
        late = sample(sport="running", start=run, minutes=90, distance=15500)
        (folder/"rescheduled.fit").write_bytes(late)
        (folder/"export-copy.fit").write_bytes(late)
        second = scan()
        links[second["records"][0]["trace_id"]] = "run"
        updated = reconcile_week(PLAN, second, links)
        # A second device reports the same run with a slightly different distance.
        (folder/"other-device.fit").write_bytes(sample(
            sport="running", start=run, serial=33, minutes=90, distance=15520))
        third = scan()
        reviewed = reconcile_week(PLAN, third, links, prior=updated)
        unresolved_pair = reconcile_week(PLAN, third, links)
        return baseline, confirmed, updated, reviewed, unresolved_pair


if __name__ == "__main__":
    print("Fictional week · 300 min selected · independent cases")
    for label, case in zip(("Files so far", "Work shift", "Late run", "Second device",
                            "No previously verified run"), examples()):
        print(label, "·", case["message"])
        for slot in case["slots"].values():
            if slot.get("confirmation"):
                note = slot["confirmation"]
                print(note["reported"], "·", note["reason"], "· original plan retained")
    print("Race pace unchanged. No new matched test.")
