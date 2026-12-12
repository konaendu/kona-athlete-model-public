"""Exercise the reader with synthetic FIT and CSV, all in temporary storage."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
from subprocess import run
from sys import executable
from tempfile import TemporaryDirectory


def sample(kind="activity", start=None, sport="cycling", serial=22, distance=24000, samples=True, minutes=60):
    from garmin_fit_sdk import Encoder, Profile
    start = start or datetime(2026,12,10,4,30,tzinfo=timezone.utc)
    seconds = minutes * 60
    finish = start + timedelta(seconds=seconds)
    writer = Encoder()
    def add(key, **fields):
        writer.write_mesg({"mesg_num": Profile["mesg_num"][key], **fields})
    add("FILE_ID", type=kind, manufacturer="garmin", product=123, serial_number=serial, time_created=start)
    if kind == "workout":
        add("WORKOUT", sport=sport, num_valid_steps=1)
        add("WORKOUT_STEP", message_index=0, duration_type="time", duration_value=3600000,
            target_type="open", intensity="active")
    else:
        if samples:
            for i in (0, seconds//3, 2*seconds//3, seconds-1):
                add("RECORD", timestamp=start+timedelta(seconds=i), position_lat=123456789,
                    position_long=123450001, power=145, heart_rate=135)
        add("SESSION", sport=sport, start_time=start, timestamp=finish, total_timer_time=seconds,
            total_elapsed_time=seconds, total_distance=distance)
        add("ACTIVITY", timestamp=finish, num_sessions=1, total_timer_time=seconds)
    return bytes(writer.close())


def demo():
    with TemporaryDirectory() as tmp:
        base = Path(tmp)
        exports = base / "exports"
        exports.mkdir()
        activity = sample()
        (exports / "ride.fit").write_bytes(activity)
        (exports / "plan.fit").write_bytes(sample(kind="workout"))
        (exports / "Workout Summary.csv").write_text(
            "WorkoutDay,WorkoutType,PlannedDuration,TimeTotalInHours,DistanceInMeters\n"
            "2026-12-09,Bike,1,1,24000\n", encoding="utf8")
        original = base / "original.fit"
        original.write_bytes(activity)
        latest = exports / "run.fit"
        data = sample(sport="running", distance=11000, start=datetime(2026,12,11,4,tzinfo=timezone.utc))
        latest.write_bytes(data[:-3])
        cmd = [executable, "-B", str(Path(__file__).resolve().parents[1] / "local_intake.py"),
               "--athlete", "sample-01", "--timezone", "Pacific/Honolulu",
               "--garmin", str(original), "--trainingpeaks", str(exports)]
        print("Fictional exports · run file still incomplete", flush=True)
        run(cmd, check=True)
        latest.write_bytes(data)
        print("\nFictional exports · same folder after the file finishes copying", flush=True)
        run(cmd, check=True)


if __name__ == "__main__":
    demo()
