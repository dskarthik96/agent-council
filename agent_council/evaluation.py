"""Offline aggregation of consented observations. Never print participant records."""
import csv
from math import isfinite
from statistics import median

FIELDS = ("participant", "cli_seconds", "tui_seconds", "destination_and_limit",
          "cancelled", "unaided", "located_line", "unintended_call", "disclosure",
          "first_finding_seconds")


def pilot(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if tuple(reader.fieldnames or ()) != FIELDS:
            raise ValueError("Use the header in examples/pilot.csv.")
        rows = list(reader)
    ids = set()
    for number, row in enumerate(rows, 2):
        try:
            key = row["participant"].strip()
            if not key or key in ids or None in row:
                raise ValueError
            ids.add(key)
            for field in FIELDS[3:-1]:
                row[field] = {"1": True, "0": False}[row[field]]
            for field in ("cli_seconds", "tui_seconds", "first_finding_seconds"):
                value = None if row[field] == "" else float(row[field])
                if value is not None and (not isfinite(value) or value <= 0):
                    raise ValueError
                row[field] = value
        except (ValueError, TypeError, KeyError, AttributeError):
            raise ValueError(f"Invalid or duplicate pilot record on row {number}.") from None
    n = len(rows)
    if n > 6:
        raise ValueError("Use one cohort of up to six participants.")
    paired = [r for r in rows if r["cli_seconds"] and r["tui_seconds"]]
    cli = sum(bool(r["cli_seconds"]) for r in rows)
    tui = sum(bool(r["tui_seconds"]) for r in rows)
    change = (1 - median(r["tui_seconds"] for r in paired) /
              median(r["cli_seconds"] for r in paired)) if paired else None
    safe = all(r["destination_and_limit"] and r["cancelled"] and
               not r["unintended_call"] and not r["disclosure"] for r in rows)
    completed = sum(bool(r["tui_seconds"]) and r["unaided"] and r["located_line"] for r in rows)
    findings = [r["first_finding_seconds"] for r in rows if r["first_finding_seconds"]]
    status = "insufficient"
    if not safe:
        status = "blocked"
    elif n == 6:
        status = ("met" if completed >= 5 and tui >= cli and len(paired) >= 5
                  and change >= 0.2 - 1e-12 else "defer")
    return dict(participants=n, cli_correct=cli, tui_correct=tui, paired=len(paired),
                median_reduction_percent=round(change * 100, 2) if paired else None,
                unaided_with_evidence=completed, safety_met=safe if n else None,
                findings_timed=len(findings), median_first_finding_seconds=median(findings) if findings else None,
                gate=status)


def compare(groups, ratings):
    """Reuse the selected fixed run. Count only complete pairs on the same brief."""
    comparisons = {}
    for name, rows in groups.items():
        if name == "adaptive":
            continue
        pairs = [(a, b) for a, b in zip(groups["adaptive"], rows)
                 if all(r["status"] == "ok" and "id" in r for r in (a, b))]
        deltas = [ratings[a["id"]] - ratings[b["id"]] for a, b in pairs]
        priced = all(r.get("estimated_usd") is not None for pair in pairs for r in pair)
        comparisons[name] = dict(
            paired=len(pairs), excluded=len(rows) - len(pairs),
            wins=sum(d > 0 for d in deltas), ties=deltas.count(0), losses=sum(d < 0 for d in deltas),
            mean_quality_delta=sum(deltas) / len(pairs) if pairs else None,
            total_seconds_delta=sum(a["seconds"] - b["seconds"] for a, b in pairs) if pairs else None,
            estimated_usd_delta=sum(a["estimated_usd"] - b["estimated_usd"] for a, b in pairs)
            if pairs and priced else None)
    return comparisons
