"""Local coaching research: cycling test evidence and a time-matched block comparison."""
import argparse
from datetime import date
import hashlib
import json
import math
from pathlib import Path
from statistics import mean


ARMS = ("more_subthreshold", "more_easy")
CHECKS = ("recovery_comparable", "fueling_comparable", "no_major_disruption")


def obj(value, label):
    if not isinstance(value, dict):
        raise ValueError(f"{label} must be an object.")
    return value


def number(value, label, lo, hi):
    if (type(value) not in (int, float) or not lo <= value <= hi
            or not math.isfinite(value)):
        raise ValueError(f"Invalid {label}.")
    return value


def day(value, label):
    try:
        result = date.fromisoformat(value)
        if result.isoformat() != value:
            raise ValueError
        return result
    except (ValueError, TypeError):
        raise ValueError(f"Invalid {label}; use YYYY-MM-DD.") from None


def token(value, label):
    if not isinstance(value, str) or not value.strip() or len(value) > 120:
        raise ValueError(f"Invalid {label}.")
    return value.strip()


def analyzer_input(session):
    """Import raw form values only, never the embedded calculated report."""
    if (session.get("kind") != "kona_studio_session"
            or type(session.get("schema")) is not int or session["schema"] != 2
            or type(session.get("demo")) is not bool):
        raise ValueError("Expected an analyzer session with schema 2.")
    fields = obj(session.get("fields"), "analyzer fields")

    def field(key):
        value = fields.get(key, "")
        if not isinstance(value, str):
            raise ValueError(f"Invalid analyzer field {key}.")
        if not value.strip():
            return None
        try:
            return float(value)
        except ValueError:
            raise ValueError(f"Invalid analyzer field {key}.") from None

    return {
        "source": "analyzer_demo" if session["demo"] else "analyzer_entered",
        "mass_kg": field("mass"),
        "session_date": fields.get("date") or None,
        "configured_ftp_w": field("ftp"),
        "ramp": {"attempted_w": field("ramp"), "attempted_seconds": field("seconds")},
        "efforts": {k: {"mean_w": field(k), "evidence": "entered_unverified"}
                    for k in ("p3", "p6") if field(k) is not None},
    }


def review_ramp_stages(ramp, evidence):
    """Check declared fixed stages without upgrading the original evidence."""
    if not ramp:
        return {"status": "not_supplied", "missing": [], "issues": []}
    required = ("date", "protocol_id", "start_w", "step_w", "step_seconds",
                "last_completed_w")
    missing = [key for key in required if key not in ramp]
    attempted = ramp.get("attempted_w")
    elapsed = ramp.get("attempted_seconds")
    if attempted is not None and elapsed is None:
        missing.append("attempted_seconds")
    if elapsed is not None and attempted is None:
        missing.append("attempted_w")
    complete = ramp.get("last_completed_w")
    start, step, duration = (ramp.get(k) for k in ("start_w", "step_w", "step_seconds"))
    issues = []
    # Exactly matched stages only. Do not infer the start or apply a device default.
    if start is not None:
        for key, watts in (("last_completed", complete), ("attempted", attempted)):
            if watts is not None:
                index = (watts - start) / step if step is not None else None
                if watts < start or (index is not None and
                                    not math.isclose(index, round(index), abs_tol=1e-6, rel_tol=0)):
                    issues.append(key + "_not_on_declared_stage_grid")
    if None not in (complete, attempted, duration, elapsed):
        if elapsed < duration and complete == attempted:
            issues.append("partial_stage_marked_completed")
        elif elapsed >= duration and complete < attempted:
            issues.append("full_attempt_not_marked_completed")
    if (complete is not None and attempted is not None and step is not None and
            attempted > complete and
            not math.isclose(attempted - complete, step, abs_tol=1e-6, rel_tol=0)):
        issues.append("attempt_is_not_next_stage")
    status = ("inconsistent" if issues else "incomplete" if missing else
              "consistent_trace_labeled" if evidence == "trace_verified" else
              "consistent_unverified")
    return {"status": status, "missing": missing, "issues": issues}


def longer_effort_check(record, efforts, curve):
    """Compare a later fresh effort with the unchanged two-point fit."""
    if record is None:
        return {"status": "not_supplied"}
    record = obj(record, "longer effort")
    watts = number(record.get("mean_w"), "longer effort mean watts", 50, 1500)
    seconds = number(record.get("duration_seconds"), "longer effort duration", 720, 1200)
    when = day(record.get("date"), "longer effort date").isoformat()
    uid = token(record.get("activity_id"), "longer effort activity ID")
    context = token(record.get("context_id"), "longer effort context")
    if curve["status"] != "provisional_matched_pair":
        return {"status": "withheld", "reason": "need_a_matched_verified_short_pair"}
    if record.get("evidence") != "trace_verified_max":
        return {"status": "withheld", "reason": "longer_effort_not_verified_maximal"}
    a, b = efforts["p3"], efforts["p6"]
    short_ids = {a.get("activity_id"), b.get("activity_id")}
    if None in short_ids or len(short_ids) != 2 or uid in short_ids:
        return {"status": "withheld", "reason": "need_three_distinct_activity_ids"}
    if context != a["context_id"] or when <= max(a["date"], b["date"]):
        return {"status": "withheld", "reason": "longer_effort_not_later_and_context_matched"}
    predicted = curve["cp_w"] + curve["w_prime_j"] / seconds
    return {"status": "single_longer_effort_checked", "duration_seconds": seconds,
            "predicted_w": round(predicted, 2), "observed_w": watts,
            "observed_minus_predicted_w": round(watts - predicted, 2),
            "validated": False}


def test_profile(data):
    data = obj(data, "cycling test")
    if data.get("kind") == "kona_studio_session":
        data = analyzer_input(data)
    elif data.get("kind") != "kona_cycling_test_v1":
        raise ValueError("Expected analyzer schema 2 or kona_cycling_test_v1.")
    else:
        data = {**data, "source": "local_evidence"}
    source = data["source"]
    mass, ftp = data.get("mass_kg"), data.get("configured_ftp_w")
    if data.get("session_date") is not None:
        day(data["session_date"], "session date")
    for value, label, lo, hi in ((mass, "mass", 30, 250), (ftp, "FTP reference", 50, 700)):
        if value is not None:
            number(value, label, lo, hi)
    ramp_in = obj(data.get("ramp", {}), "ramp")
    ramp = {}
    for key, lo, hi in (
        ("attempted_w", 25, 1500), ("attempted_seconds", .1, 600),
        ("last_completed_w", 1, 1500), ("start_w", 1, 1500),
        ("step_w", 1, 500), ("step_seconds", 1, 600),
    ):
        if ramp_in.get(key) is not None:
            ramp[key] = number(ramp_in[key], key, lo, hi)
    ramp_status = "not_supplied"
    if ramp:
        ramp_status = ("entered_unverified" if source.startswith("analyzer")
                       else ramp_in.get("evidence", "reported"))
        if ramp_status not in ("entered_unverified", "reported", "trace_verified"):
            raise ValueError("Unrecognized ramp evidence.")
        if ramp_in.get("date") is not None:
            ramp["date"] = day(ramp_in["date"], "ramp date").isoformat()
        if ramp_in.get("protocol_id") is not None:
            ramp["protocol_id"] = token(ramp_in["protocol_id"], "ramp protocol")
        if (ramp.get("attempted_seconds", 0) >
                ramp.get("step_seconds", 30 if source.startswith("analyzer") else 600)):
            raise ValueError("Attempted ramp time exceeds the recorded stage length.")
        if ("attempted_w" in ramp and "last_completed_w" in ramp
                and ramp["last_completed_w"] > ramp["attempted_w"]):
            raise ValueError("Last completed stage exceeds attempted stage.")
    efforts = {}
    raw = obj(data.get("efforts", {}), "efforts")
    if set(raw) - {"p3", "p6"}:
        raise ValueError("Expected only p3 and p6 in efforts.")
    for k, record in raw.items():
        record = obj(record, k)
        label = record.get("evidence", "reported")
        if label not in ("reported", "entered_unverified", "ordinary", "trace_verified_max"):
            raise ValueError("Unrecognized short-effort evidence.")
        test_day = None if record.get("date") is None else day(record["date"], k).isoformat()
        context = (None if record.get("context_id") is None
                   else token(record["context_id"], "effort context"))
        efforts[k] = {"mean_w": number(record.get("mean_w"), k, 50, 1500),
                      "evidence": label, "date": test_day, "context_id": context}
        if record.get("activity_id") is not None:
            efforts[k]["activity_id"] = token(record["activity_id"], "short-effort activity ID")
    curve = {"status": "withheld", "reason": "need_both_short_efforts"}
    if len(efforts) == 2:
        a, b = efforts["p3"], efforts["p6"]
        p3, p6 = a["mean_w"], b["mean_w"]
        cp, w_prime = 2 * p6 - p3, 360 * (p3 - p6)
        if p3 <= p6 or cp <= 0:
            curve["reason"] = "invalid_two_point_shape"
        elif "ordinary" in (a["evidence"], b["evidence"]):
            curve["reason"] = "ordinary_effort_is_not_a_maximal_anchor"
        elif (a["date"] and b["date"] and a["date"] == b["date"]
              or a["context_id"] and b["context_id"] and a["context_id"] != b["context_id"]):
            curve["reason"] = "known_effort_context_mismatch"
        elif (all(x["evidence"] == "trace_verified_max" for x in (a, b))
              and a["context_id"] and a["context_id"] == b["context_id"]
              and a["date"] and b["date"]):
            curve = {"status": "provisional_matched_pair", "cp_w": cp, "w_prime_j": w_prime}
        else:
            curve = {"status": "illustrative_unverified_pair", "cp_w": cp, "w_prime_j": w_prime}
    return {"source": source, "mass_kg": mass, "session_date": data.get("session_date"),
            "ftp_reference_w": ftp, "ramp": ramp, "ramp_evidence": ramp_status,
            "ramp_stage_review": review_ramp_stages(ramp, ramp_status),
            "efforts": efforts, "short_curve": curve,
            "longer_effort_check": longer_effort_check(data.get("longer_effort"), efforts, curve),
            "vo2max": "not_estimated_here",
            "limiter": "not_identified_from_fresh_test_alone"}


def design_revision(design):
    raw = json.dumps(design, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(("cycling-block-design-v1:" + raw).encode()).hexdigest()


def review_blocks(design, blocks, *, expected_design_revision=None):
    design = obj(design, "design")
    if design.get("kind") != "time_matched_cycling_blocks_v1" or not isinstance(blocks, list):
        raise ValueError("Expected the time-matched cycling block design and a block list.")
    revision = design_revision(design)
    if expected_design_revision is not None and expected_design_revision != revision:
        raise ValueError("The comparison design does not match the frozen revision.")
    frozen = day(design.get("frozen_on"), "design freeze date")
    block_protocol = token(design.get("block_protocol_id"), "block protocol")
    protocol = token(design.get("benchmark_protocol_id"), "benchmark protocol")
    dose_context = token(design.get("dose_definition_id"), "dose definition")
    preload = number(design.get("preload_kj"), "preload kJ", 1, 5000)
    tolerance = number(design.get("preload_tolerance_kj"), "preload tolerance", 0, preload * .1)
    threshold = number(design.get("worthwhile_delta_w"), "worthwhile delta", 1, 100)
    time_budget = number(design.get("planned_minutes"), "planned minutes", 1, 10080)
    block_days = number(design.get("block_days"), "block days", 7, 56)
    if not float(block_days).is_integer():
        raise ValueError("Block days must be an integer.")
    planned_sub = obj(design.get("planned_subthreshold_minutes"), "planned subthreshold")
    if set(planned_sub) != set(ARMS):
        raise ValueError("Define both planned subthreshold doses.")
    for value in planned_sub.values():
        number(value, "planned subthreshold minutes", 0, time_budget)
    minimum_swap = number(design.get("min_swap_minutes"), "minimum swap minutes", 1, time_budget)
    if planned_sub[ARMS[0]] - planned_sub[ARMS[1]] < minimum_swap:
        raise ValueError("The arms must specify a genuine subthreshold/easy swap.")
    order = design.get("order")
    if not isinstance(order, list) or any(a not in ARMS for a in order):
        raise ValueError("Predeclare arm order.")
    if any(order.count(a) < 2 for a in ARMS):
        raise ValueError("Predeclare at least two blocks in each arm.")
    if len(blocks) > len(order):
        raise ValueError("Unexpected blocks beyond the frozen order.")
    rows, ids, last_end, context = [], set(), None, None
    for i, record in enumerate(blocks):
        b = obj(record, "block")
        start, end = day(b.get("start"), "block start"), day(b.get("end"), "block end")
        if (b.get("arm") != order[i] or frozen >= start or (end - start).days + 1 != block_days
                or (last_end is not None and start <= last_end)):
            raise ValueError("Block order, dates, or duration conflict with the design.")
        previous_end, last_end = last_end, end
        why = []
        if b.get("block_protocol_id") != block_protocol:
            why.append("completed_block_protocol_not_matched")
        if b.get("dose_definition_id") != dose_context or b.get("dose_verified") is not True:
            why.append("completed_dose_not_verified_against_frozen_zones")
        if any(b.get(key) is not True for key in CHECKS):
            why.append("recovery_fueling_or_other_load_not_comparable")
        actual = number(b.get("total_min"), "total minutes", 0, 10080)
        easy = number(b.get("easy_min"), "easy minutes", 0, actual)
        sub = number(b.get("subthreshold_min"), "subthreshold minutes", 0, actual)
        if easy + sub > actual:
            raise ValueError("Intensity minutes exceed completed time.")
        if abs(actual - time_budget) > .1 * time_budget:
            why.append("completed_time_outside_frozen_budget")
        expected_sub = planned_sub[b["arm"]]
        if abs(sub - expected_sub) > minimum_swap / 2:
            why.append("completed_subthreshold_dose_missed_planned_arm")
        points = []
        for side in ("before", "after"):
            item = b.get(side)
            if item is None:
                why.append(f"missing_{side}_benchmark")
                continue
            x = obj(item, side)
            uid = token(x.get("activity_id"), "benchmark activity ID")
            if uid in ids:
                raise ValueError("Reused benchmark activity ID.")
            ids.add(uid)
            when = day(x.get("date"), "benchmark date")
            gap = (start - when if side == "before" else when - end).days
            if (not 1 <= gap <= 7 or when <= frozen
                    or side == "before" and previous_end is not None and when <= previous_end):
                why.append(f"{side}_benchmark_outside_window")
            paired_context = (x.get("meter"), x.get("setup"), x.get("conditions"))
            if all(isinstance(key, str) and key.strip() for key in paired_context):
                context = context or paired_context
            if (x.get("verified") is not True or x.get("protocol_id") != protocol
                    or paired_context != context
                    or abs(number(x.get("preload_kj"), "benchmark preload", 0, 5500)
                           - preload) > tolerance):
                why.append(f"noncomparable_{side}_benchmark")
            points.append(number(x.get("mean_w"), "benchmark watts", 1, 1500))
            if side == "after":
                last_end = max(last_end, when)
        rows.append({"arm": b["arm"], "dose_min": [actual, easy, sub],
                     "change_w": points[1] - points[0] if not why else None, "flags": why})

    result = {"status": "insufficient", "direction": None, "blocks": rows,
              "contrast_w": None, "causal_effect_established": False,
              "design_revision": revision,
              "revision_matched": expected_design_revision is not None}
    if len(rows) != len(order) or any(row["flags"] for row in rows):
        return {**result, "reason": "frozen_cohort_incomplete_or_flagged"}
    arm_rows = {arm: [r for r in rows if r["arm"] == arm] for arm in ARMS}
    a, b = [arm_rows[arm] for arm in ARMS]
    av = lambda items, idx: mean(r["dose_min"][idx] for r in items)
    if (abs(av(a, 0) - av(b, 0)) > .1 * time_budget
            or av(a, 2) - av(b, 2) < minimum_swap
            or av(b, 1) - av(a, 1) < minimum_swap
            or abs((av(a, 0)-av(a, 1)-av(a, 2)) - (av(b, 0)-av(b, 1)-av(b, 2)))
            > minimum_swap / 2):
        return {**result, "reason": "completed_blocks_did_not_isolate_the_swap"}
    lo_a, hi_a = min(r["change_w"] for r in a), max(r["change_w"] for r in a)
    lo_b, hi_b = min(r["change_w"] for r in b), max(r["change_w"] for r in b)
    advantage = mean(r["change_w"] for r in a) - mean(r["change_w"] for r in b)
    direction = ARMS[0] if lo_a - hi_b >= threshold else ARMS[1] if lo_b - hi_a >= threshold else None
    # A single switch (AABB / BBAA) leaves the time trend indistinguishable
    # from an arm effect. Require both switch orders even to flag a signal.
    if expected_design_revision is None or not {(ARMS[0], ARMS[1]), (ARMS[1], ARMS[0])}.issubset(set(zip(order, order[1:]))):
        direction = None
    return {**result, "status": "directional_observation" if direction else "inconclusive",
            "direction": direction, "contrast_w": round(advantage, 3),
            "reason": "descriptive_only_carryover_and_period_effects_possible"}


def build_report(payload, *, expected_design_revision=None):
    payload = obj(payload, "report")
    if expected_design_revision is not None and payload.get("design") is None:
        raise ValueError("A recorded revision requires a comparison design.")
    profile = test_profile(payload["test"]) if payload.get("test") is not None else None
    comparison = (review_blocks(payload["design"], payload.get("blocks", []),
                                expected_design_revision=expected_design_revision)
                  if payload.get("design") is not None else None)
    if comparison is None and payload.get("blocks"):
        raise ValueError("Block data requires a frozen comparison design.")
    if profile is None and comparison is None:
        raise ValueError("Supply test evidence, a comparison design, or both.")
    if "longer_effort" in payload:
        raise ValueError("Supply longer effort inside the manual test profile.")
    if profile and profile["source"] == "analyzer_demo" and comparison:
        raise ValueError("Keep the analyzer demo separate from block evidence.")
    if comparison:
        next_check = ("Record the same late-effort benchmark before and after both "
                      "time-matched choices; verify actual dose and recovery.")
    elif profile["longer_effort_check"]["status"] == "single_longer_effort_checked":
        next_check = ("Keep the short-effort fit unchanged and check another independent, "
                      "comparable longer effort when available.")
    else:
        next_check = ("Verify the short-effort dates, activity IDs and test setup before "
                      "checking an existing comparable longer effort.")
    return {"cycling_test": profile, "block_review": comparison,
            "next_check": next_check + " No automatic plan changes."}


def coach_summary(report):
    profile, blocks = report["cycling_test"], report["block_review"]
    lines = ["Cycling coaching review", "======================="]
    if profile:
        ramp = profile["ramp"]
        if ramp:
            observed = "; ".join(f"{key}={value}" for key, value in ramp.items()
                                 if key in ("last_completed_w", "attempted_w", "attempted_seconds"))
            if observed:
                lines.append("Ramp (" + profile["ramp_evidence"] + "): " + observed + ".")
            review = profile["ramp_stage_review"]
            lines.append("Ramp stage record: " + review["status"].replace("_", " ") + ".")
            for label in ("issues", "missing"):
                if review[label]:
                    lines.append(f"Ramp {label}: " +
                                 ", ".join(x.replace("_", " ") for x in review[label]) + ".")
        short = profile["short_curve"]
        if "cp_w" in short:
            lines.append(f"Short-effort fit: {short['cp_w']:.1f} W CP and "
                         f"{short['w_prime_j']/1000:.1f} kJ W′ ({short['status']}). "
                         "This two-point estimate is not a measured threshold.")
        else:
            lines.append("Short-effort fit withheld: " + short["reason"].replace("_", " ") + ".")
        check = profile["longer_effort_check"]
        if check["status"] == "single_longer_effort_checked":
            lines.append(f"Independent {check['duration_seconds'] / 60:g}-min comparison: "
                         f"{check['observed_w']:g} W observed vs {check['predicted_w']:g} W fitted "
                         f"({check['observed_minus_predicted_w']:+g} W observed minus fitted). "
                         "One comparison does not validate the curve.")
        elif check["status"] == "withheld":
            lines.append("Longer check withheld: " + check["reason"].replace("_", " ") + ".")
        lines.append("A fresh test does not identify a durability limiter on its own.")
    if blocks:
        lines.append(f"Comparison: {blocks['status'].replace('_', ' ')}.")
        if blocks["direction"]:
            lines.append("Observed direction: " + blocks["direction"].replace("_", " ") +
                         f" ({abs(blocks['contrast_w']):.1f} W mean contrast). Not a causal result.")
        for i, b in enumerate(blocks["blocks"], 1):
            change = "withheld" if b["change_w"] is None else f"{b['change_w']:+.1f} W"
            flags = ", ".join(flag.replace("_", " ") for flag in b["flags"])
            lines.append(f"Block {i} ({b['arm'].replace('_',' ')}): {change}"
                         + (f" [{flags}]" if flags else "") + ".")
    lines.append(report["next_check"])
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="Local JSON; never commit athlete inputs.")
    parser.add_argument("--expect-design-revision",
                        help="Previously recorded digest of the predeclared design.")
    parser.add_argument("--coach-view", action="store_true", help="Print a readable text summary.")
    args = parser.parse_args()
    try:
        data = json.loads(args.input.read_text(encoding="utf-8-sig"))
        report = build_report(data, expected_design_revision=args.expect_design_revision)
    except (OSError, ValueError) as exc:
        parser.error("Unable to read input." if isinstance(exc, OSError) else str(exc))
    print(coach_summary(report) if args.coach_view else json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
