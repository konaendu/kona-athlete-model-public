"""Conservative, local power comparison. Fixtures are fictional, not validation."""

FIELDS = ("meter", "protocol", "preload", "fueling", "cooling", "recovery")
KINDS = ("fresh_to_late", "fresh_change", "execution_change")


def positive(value):
    return (type(value) in (int, float) and
            0 < value < float("inf"))


def known(value):
    return (isinstance(value, str) and bool(value.strip())
            and value.strip().lower() not in {"unknown", "missing", "n/a", "na"})


def evaluate_power(value):
    """Compare matched watts. The user must set meaningful error in watts before testing."""
    value = value if isinstance(value, dict) else {}
    threshold = value.get("worthwhile_w")
    valid_threshold = positive(threshold)
    pairs = value.get("pairs", [])
    rows, accepted, conflicted = [], {}, False
    used_ids = set()
    for pair in pairs if isinstance(pairs, list) else []:
        if not isinstance(pair, dict):
            continue
        kind = pair.get("kind")
        a, b = [pair.get(key) if isinstance(pair.get(key), dict) else {}
                for key in ("before", "after")]
        wa, wb = [item.get("w") if positive(item.get("w")) else None for item in (a, b)]
        row = {"label": pair.get("label") if known(pair.get("label")) else "Power comparison",
               "before_w": wa, "after_w": wb, "delta_w": None, "comparable": False}
        ids = (a.get("id"), b.get("id"))
        factor = pair.get("changed_factor")
        if kind not in KINDS:
            reason = "Test comparison type is not recognized."
        elif not all(known(i) for i in ids) or ids[0] == ids[1] or any(i in used_ids for i in ids):
            reason = "Two distinct, previously unused effort IDs are required."
        elif wa is None or wb is None or not positive(a.get("seconds")) or a.get("seconds") != b.get("seconds"):
            reason = "Both efforts need power over the same known duration."
        elif not all(known(item.get(k)) for item in (a, b) for k in FIELDS):
            reason = "Meter, protocol, preload, fueling, cooling or recovery is undocumented."
        else:
            differences = {k for k in FIELDS if a[k] != b[k]}
            if kind == "execution_change" and factor in ("fueling", "cooling") and differences == {factor}:
                reason = (None if a["preload"] == "fresh" or (
                    a["preload"] == "late" and known(pair.get("late_preload_id")))
                    else "Record the matched preload template before comparing.")
            elif kind == "fresh_to_late" and differences == {"preload"} and a["preload"] == "fresh" and b["preload"] == "late":
                if not known(pair.get("late_preload_id")):
                    reason = "Record the late-effort preload template before comparing."
                else:
                    reason = None
            elif kind == "fresh_change" and not differences and a["preload"] == "fresh":
                reason = None
            else:
                reason = "Test setup changed: " + (", ".join(sorted(differences)) or "preload/execution setup") + "."
            conflicted |= reason is not None
        if reason is None:
            delta = wb - wa
            row.update(comparable=True, delta_w=round(delta, 2),
                       reason="Matched fields; " + ("only " + factor + " intentionally changed."
                                                     if kind == "execution_change" else "no causal inference."))
            used_ids.update(ids)
            signature = tuple(a[k] for k in FIELDS) + tuple(b[k] for k in FIELDS) + (a["seconds"], pair.get("late_preload_id") if b["preload"] == "late" else None,
                                                       factor if kind == "execution_change" else None)
            accepted.setdefault(kind, []).append((signature, delta))
        else:
            row["reason"] = reason
        rows.append(row)

    def repeated(kind, direction):
        if not valid_threshold:
            return False
        entries = accepted.get(kind, [])
        return any(len(matched) >= 2 and all(direction * d >= threshold for d in matched)
                   for key, _ in entries if (matched := [d for other, d in entries if other == key]))

    if repeated("execution_change", 1):
        decision = ("execution_first", "Fix execution before adding intervals",
                    "Power improved in repeated comparisons after one documented execution change. This is an association, not proof.",
                    "Keep the execution change and verify it under race-like conditions before changing the training dose.")
    elif repeated("fresh_to_late", -1):
        decision = ("durability_candidate", "Repeatable late-power drop",
                    "Matched fresh-to-late comparisons repeatedly exceeded the preset watt margin. A late-power limiter is plausible.",
                    "Compare a time-matched aerobic/durability block with the current plan; repeat the same fresh and late tests. These watts do not choose the regimen.")
    elif repeated("fresh_change", -1):
        decision = ("fresh_power_candidate", "Repeatable fresh-power drop",
                    "Matched fresh tests repeatedly exceeded the preset watt margin in the negative direction. This does not diagnose VO₂max or VLamax.",
                    "Check whether the drop matters for the goal with the full power-duration profile and test record; compare training options separately.")
    elif not valid_threshold:
        decision = ("insufficient", "Set a meaningful watt margin",
                    "Raw matched differences can be shown, but classification requires a preset margin greater than normal test noise.",
                    "Set the margin before reviewing results, then collect matched repeats from separate tests.")
    elif conflicted:
        decision = ("execution_retest", "Standardize the test and repeat",
                    "Differences in setup can look like a training response. Unmatched differences are not scored.",
                    "Match the meter, protocol, preload, fueling, cooling and recovery before changing the training prescription.")
    elif not any(any(sum(other == key for other, _ in series) >= 2 for key, _ in series)
                 for series in accepted.values()):
        decision = ("insufficient", "Not enough matched power evidence",
                    "No repeatable power signal is established. Missing data is not evidence of no response.",
                    "Collect two separate comparisons with the same test setup; do not prescribe from watts alone.")
    else:
        decision = ("no_clear_gap", "No clear repeatable power gap",
                    "The available matched comparisons do not establish a repeatable signal beyond the preset watt margin.",
                    "Keep tracking comparable efforts. Use goal, execution and recovery evidence before changing the plan.")
    return dict(zip(("status", "headline", "explanation", "next_step", "rows"), (*decision, rows)))


def fictional_power(index):
    """Fictional examples only, in athlete_lab profile order."""
    def pair(n, label, kind, w1, w2, change=None, factor=None):
        a = {"id": f"demo-{n}-a", "w": w1, "seconds": 1200, "meter": "demo meter",
             "protocol": "20 min best sustainable", "preload": "fresh", "fueling": "plan A",
             "cooling": "fan", "recovery": "usual"}
        b = dict(a, id=f"demo-{n}-b", w=w2)
        if change:
            b.update(change)
        return {"label": label, "kind": kind, "before": a, "after": b,
                "changed_factor": factor, "late_preload_id": "fictional 2h steady preload"}
    scenarios = [
        [],
        [pair(1, "Fresh power, repeat 1", "fresh_change", 235, 223),
         pair(2, "Fresh power, repeat 2", "fresh_change", 236, 225)],
        [pair(1, "First attempt, cooling changed", "fresh_to_late", 308, 271, {"preload": "late", "cooling": "no fan"}),
         pair(2, "Controlled fresh vs late, repeat 1", "fresh_to_late", 307, 282, {"preload": "late"}),
         pair(3, "Controlled fresh vs late, repeat 2", "fresh_to_late", 306, 279, {"preload": "late"})],
        [pair(1, "Fresh power, recovery differed", "fresh_change", 251, 230, {"recovery": "short sleep"})],
        [pair(1, "Fueling comparison, repeat 1", "execution_change", 245, 260, {"preload": "late", "fueling": "plan B"}, "fueling"),
         pair(2, "Fueling comparison, repeat 2", "execution_change", 246, 262, {"preload": "late", "fueling": "plan B"}, "fueling")],
    ]
    chosen = scenarios[index] if type(index) is int and 0 <= index < len(scenarios) else []
    if index == 4:
        for row in chosen:
            row["before"]["preload"] = "late"
    return {"worthwhile_w": 8, "pairs": chosen}
