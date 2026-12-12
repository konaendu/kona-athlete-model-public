"""Read-only local snapshot of one athlete's selected export folders or files."""
import argparse
import csv
from datetime import date, datetime, timezone
import gzip
import hashlib
from io import BytesIO, StringIO
import json
import math
from pathlib import Path
import re
import zlib
from zipfile import ZipFile, BadZipFile
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

MAX_BYTES = 32 * 1024 * 1024
SPORTS = {"cycling": "bike", "biking": "bike", "running": "run", "swimming": "swim"}
UTC = timezone.utc


class Pending(ValueError):
    pass


def digest(value):
    return hashlib.sha256(value).hexdigest()


def sport_name(raw):
    if not isinstance(raw, str) or not raw.strip() or not raw.strip().isprintable():
        raise ValueError("Missing sport.")
    value = raw.strip().lower()
    return SPORTS.get(value, value)


def quantity(value):
    n = float(value)
    if not math.isfinite(n) or n < 0:
        raise ValueError("Invalid quantity.")
    return n


def decode_fit(data, zone, athlete):
    """Use the official SDK. Only allowlisted, session-level fields leave this scope."""
    from garmin_fit_sdk import Decoder, Stream
    if len(data) < 12:
        raise Pending("Incomplete FIT header")
    if data[:1] not in (b"\x0c", b"\x0e") or data[8:12] != b".FIT":
        raise ValueError("Not FIT")
    expected = data[0] + int.from_bytes(data[4:8], "little") + 2
    if len(data) < expected:
        raise Pending("Incomplete FIT payload")
    if len(data) != expected or not Decoder(Stream.from_byte_array(bytearray(data))).check_integrity():
        raise ValueError("Invalid length or CRC")
    messages, errors = Decoder(Stream.from_byte_array(bytearray(data))).read()
    ids = messages.get("file_id_mesgs", [])
    if errors or len(ids) != 1:
        raise ValueError("Invalid FIT structure")
    file_id = ids[0]
    if file_id["type"] == "workout":
        plans = messages.get("workout_mesgs", [])
        if not plans:
            raise Pending("Missing workout")
        return [dict(kind="plan", sport=sport_name(p.get("sport")), date=None,
                     note="Workout definition only. No scheduled time supplied.") for p in plans]
    if file_id["type"] != "activity":
        return []
    sessions = messages.get("session_mesgs", [])
    if not sessions:
        raise Pending("No completed session")
    # Never expose a serial number or a location in the report.
    serial = file_id.get("serial_number")
    device = digest(f'{athlete}|{file_id.get("manufacturer")}|{serial}'.encode())[:16] if serial else None
    rows = []
    for i, item in enumerate(sessions):
        start, finish = item.get("start_time"), item.get("timestamp")
        if not isinstance(start, datetime) or not isinstance(finish, datetime) or item.get("total_timer_time") is None:
            raise Pending("Incomplete session")
        if start.tzinfo is None or finish.tzinfo is None:
            raise ValueError("A recording must have a known time basis.")
        seconds = quantity(item["total_timer_time"])
        if finish <= start or seconds <= 0 or seconds > (finish-start).total_seconds()+2:
            raise ValueError("Inconsistent timer")
        local = start.astimezone(zone)
        distance = item.get("total_distance")
        sport = sport_name(item.get("sport"))
        samples = sum(1 for r in messages.get("record_mesgs", [])
                      if r.get("timestamp") and start <= r["timestamp"] < finish
                      and any(r.get(k) is not None for k in
                              ("power", "heart_rate", "cadence", "distance", "speed", "enhanced_speed")))
        identity = None
        if device and file_id.get("time_created"):
            identity = digest(f'{device}|{file_id["time_created"]}|{i}'.encode())[:24]
        rows.append(dict(kind="trace" if samples else "session_only", date=str(local.date()),
                         sport=sport, start_local=local.isoformat(), start_utc=start.isoformat(),
                         end_utc=finish.isoformat(), seconds=seconds, samples=samples,
                         meters=quantity(distance) if distance is not None else None,
                         device=device, recording_id=identity))
    return rows


def workout_csv(data):
    """WorkoutDay is a calendar date. Never interpret it as a midnight recording."""
    if not data.strip():
        raise Pending("Empty CSV")
    reader = csv.DictReader(StringIO(data.decode("utf-8-sig"), newline=""), strict=True)
    if not reader.fieldnames:
        raise Pending("Incomplete header")
    headers = set(reader.fieldnames)
    if not {"WorkoutDay", "WorkoutType"} <= headers or not headers.intersection(
            {"PlannedDuration", "TimeTotalInHours", "DistanceInMeters", "PlannedDistanceInMeters"}):
        raise ValueError("Unrecognized Workout Summary header")
    result = []
    for row in reader:
        if None in row or None in row.values():
            raise Pending("Incomplete CSV row")
        value = row["WorkoutDay"].strip()
        try:
            observed = date.fromisoformat(value)
        except ValueError:
            observed = datetime.strptime(value, "%m/%d/%Y").date()
        sport = sport_name(row["WorkoutType"])
        for kind, duration, distance in (("plan", "PlannedDuration", "PlannedDistanceInMeters"),
                                         ("summary_only", "TimeTotalInHours", "DistanceInMeters")):
            seconds = quantity(row[duration])*3600 if row.get(duration, "").strip() else None
            meters = quantity(row[distance]) if row.get(distance, "").strip() else None
            if seconds or meters:
                result.append(dict(kind=kind, date=str(observed), sport=sport, seconds=seconds,
                                   meters=meters, start_local=None, note="Date only · CSV hours and meters"))
    if not result:
        raise Pending("No dated workout values yet")
    return result


def limited_read(stream):
    data = stream.read(MAX_BYTES+1)
    if len(data) > MAX_BYTES:
        raise ValueError("Export member too large")
    return data


def allowed(name, source, explicit):
    name = name.lower()
    if name.endswith((".fit", ".fit.gz")):
        return True
    if source != "TrainingPeaks" or not name.endswith((".csv", ".zip")):
        return False
    return explicit or name.startswith(("workout", "trainingpeaks"))


def selected_files(selections):
    """Only direct children. Never follow symlinks or extract archives."""
    for source, paths in selections.items():
        if source not in ("Garmin", "TrainingPeaks"):
            raise ValueError("Only authorized device and TrainingPeaks exports are supported.")
        for selection in paths:
            root = Path(selection)
            if root.is_symlink():
                raise ValueError("Select the original file or directory.")
            if not root.exists():
                raise ValueError("A selected path is unavailable.")
            directory = root.is_dir()
            for item in sorted(root.iterdir()) if directory else [root]:
                if item.name.startswith(".") or not allowed(item.name, source, not directory):
                    continue
                if not item.is_symlink() and item.is_file():
                    yield source, item


def snapshot(athlete, timezone_name, selections):
    """Rebuild from the selected set on demand. No database, monitor or file writes."""
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", athlete):
        raise ValueError("Use one opaque local athlete ID.")
    zone = ZoneInfo(timezone_name)
    rows, seen, issues = [], {}, []
    copies = 0

    def ingest(source, name, raw):
        nonlocal copies
        name = name.lower()
        if name.endswith(".gz"):
            with gzip.GzipFile(fileobj=BytesIO(raw)) as gz:
                raw = limited_read(gz)
        key = digest(raw)
        if key in seen:
            copies += 1
            for item in seen[key]:
                if source not in item["sources"]:
                    item["sources"].append(source)
            return
        result = workout_csv(raw) if name.endswith(".csv") else decode_fit(raw, zone, athlete)
        if not result:
            issues.append(dict(source=source, status="unsupported"))
            return
        seen[key] = result
        for index, item in enumerate(result):
            item.update(sources=[source], file_hash=key[:16])
            if item["kind"] == "trace":
                item["trace_id"] = digest(f"{athlete}|{key}|{index}".encode())[:32]
            rows.append(item)

    def handle(source, name, stream):
        try:
            ingest(source, name, limited_read(stream))
        except (Pending, EOFError, csv.Error):
            issues.append(dict(source=source, status="pending"))
        except (ValueError, KeyError, TypeError, OverflowError, OSError, BadZipFile, zlib.error):
            issues.append(dict(source=source, status="invalid"))

    for source, item in selected_files(selections):
        try:
            if item.suffix.lower() == ".zip":
                with ZipFile(item) as archive:
                    members = [m for m in archive.infolist()
                               if not m.is_dir() and m.filename.lower().endswith((".fit", ".fit.gz"))]
                    if len(members)>3000 or sum(m.file_size for m in members)>512*1024*1024:
                        raise ValueError("Archive too large")
                    if not members:
                        issues.append(dict(source=source, status="no_supported_files"))
                    for member in members:
                        with archive.open(member) as stream:
                            handle(source, member.filename, stream)
            else:
                with item.open("rb") as stream:
                    handle(source, item.name, stream)
        except (BadZipFile, EOFError):
            issues.append(dict(source=source, status="pending"))
        except (OSError, RuntimeError, ValueError):
            issues.append(dict(source=source, status="unreadable"))

    # Only exact bytes auto-collapse. Flag competing evidence instead of picking a winner.
    traces = sorted((r for r in rows if r["kind"] in ("trace","session_only")),
                    key=lambda r: r["start_utc"])
    conflicts = set()
    for i, a in enumerate(traces):
        for b in traces[i+1:]:
            start_gap = (datetime.fromisoformat(b["start_utc"])-datetime.fromisoformat(a["start_utc"])).total_seconds()
            same_id = a["recording_id"] and a["recording_id"] == b["recording_id"]
            overlap = b["start_utc"] < a["end_utc"]
            nearby = (start_gap <= 90 and abs(a["seconds"]-b["seconds"]) <= 120
                      and (not a["meters"] or not b["meters"] or abs(a["meters"]-b["meters"]) <= 250))
            if same_id or (a["sport"] == b["sport"] and (overlap or nearby)):
                conflicts.update((id(a), id(b)))
                for row in (a,b):
                    row["review"] = "Shared recording ID" if same_id else (
                        "Overlapping sessions" if overlap else "Similar time, duration and distance")
    for r in rows:
        r["counted"] = r["kind"] == "trace" and id(r) not in conflicts
    rows.sort(key=lambda row: (row.get("date") or "", row.get("start_utc") or ""), reverse=True)
    included = [r for r in rows if r["counted"]]
    periods = [r["date"] for r in included]
    return dict(athlete_id=athlete, timezone=timezone_name, scanned_at=datetime.now(UTC).isoformat(),
                covered=[min(periods),max(periods)] if periods else None, units="seconds, meters",
                completed=len(included), seconds_by_sport={s:sum(r["seconds"] for r in included if r["sport"]==s)
                for s in sorted({r["sport"] for r in included})}, duplicates=copies,
                review=len(conflicts), issues=issues, benchmark=None, records=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--athlete", required=True, help="Private local ID. One owner per scan.")
    parser.add_argument("--timezone", required=True, help="IANA zone for the selected activities")
    parser.add_argument("--trainingpeaks", action="append", default=[], metavar="PATH")
    parser.add_argument("--garmin", action="append", default=[], metavar="PATH")
    parser.add_argument("--json", action="store_true", help="Show normalized records, omitting GPS.")
    args = parser.parse_args()
    if not (args.trainingpeaks or args.garmin):
        parser.error("Select an export folder or files explicitly.")
    try:
        result = snapshot(args.athlete, args.timezone, {"TrainingPeaks":args.trainingpeaks, "Garmin":args.garmin})
    except (ValueError, ZoneInfoNotFoundError, OSError) as err:
        parser.error(str(err))
    except ImportError:
        parser.error("FIT files require the optional garmin-fit-sdk package.")
    if args.json:
        print(json.dumps(result, indent=2, allow_nan=False))
        return
    print("Local scan", result["scanned_at"], "·", result["timezone"], "· No live sync")
    print("Completed", result["completed"], "· Coverage", result["covered"] or "unavailable",
          "· Exact copies", result["duplicates"], "· Review", result["review"])
    for item in result["issues"]:
        print(item["source"], item["status"])
    rows = result["records"]
    groups = [
        ("Latest completed traces", [r for r in rows if r["counted"]]),
        ("Needs review · excluded", [r for r in rows if r.get("review")]),
        ("Summaries and plans · excluded", [r for r in rows if not r["counted"] and not r.get("review")]),
    ]
    for title, group in groups:
        print(title, "·", len(group))
        for row in group[:10]:
            stamp = row.get("start_local") or (row["date"] + " (date only)" if row["date"] else "Undated")
            duration = f'{row["seconds"]:g} s' if row.get("seconds") is not None else "time unknown"
            distance = f'{row["meters"]:g} m' if row.get("meters") is not None else "distance unknown"
            print(stamp, row["sport"], row["kind"], duration, distance,
                  ", ".join(row["sources"]), row.get("review",""))
        if len(group) > 10:
            print("Showing the latest 10. Use --json for all records.")
    print("No verified benchmark in this intake. No fitness update.")


if __name__ == "__main__":
    main()
