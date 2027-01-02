"""Small, fixed correctness trial. Run only with explicit live consent."""
import json
from math import isfinite
from secrets import SystemRandom, token_hex

from agent_council import developer
from agent_council.profiles import PROFILES, Plan, plan_run
from agent_council.providers import require_access
from agent_council.runtime import resolve_config

# Keep expected outcomes out of model prompts. Compare the same boundary on both patches.
CASES = {
    "A": ("return count > 10", 1),
    "B": ("return count >= 10", 0),
}
PATCH = '''diff --git a/shipping.py b/shipping.py
--- a/shipping.py
+++ b/shipping.py
@@ -1,3 +1,3 @@
 def free_shipping(count):
     """Orders of ten items or more qualify for free shipping."""
-    return 10 <= count
+    {replacement}
'''


def run(opts):
    from agent_council.benchmark import trial

    if opts.live != bool(opts.output):
        raise ValueError("Supply --live and --output together for model trials.")
    cfg, root, _ = resolve_config(opts.config)
    data = {"kind": "patch-trial", "offline": not opts.live, "cases": [],
            "max_calls": 0, "max_output_tokens": 0}
    jobs = []
    for label, (replacement, expected) in CASES.items():
        ev = developer.filter_source("review", label, PATCH.format(replacement=replacement))
        question = developer.prompt_for("review", ev)
        plans = [plan_run(cfg["agents"], question, name, "standard", opts.max_tokens)
                 for name in PROFILES]
        # One synthesis call, same maximum answer length as the lean leader.
        plans.insert(0, Plan("single", 0, 0, 0, 0, plans[0].synthesis, 0, ()))
        previews = [p.preview() for p in plans]
        case = {"case": label, "input": ev.numbered(), "expected": expected, "plans": previews}
        data["cases"].append(case)
        for p in previews:
            data["max_calls"] += p["max_calls"]
            data["max_output_tokens"] += p["max_output_tokens"]
        jobs.append((case, question, plans))
    if not opts.live:
        return data
    require_access(cfg)
    if cfg.get("local_models", {}).get("enabled"):
        raise ValueError("Pin model providers before comparing patch reviewers.")
    opts.output.mkdir(mode=0o700)
    cards = []
    for case, question, plans in jobs:
        case["runs"] = []
        SystemRandom().shuffle(plans)
        for plan in plans:
            row, answer = trial(cfg, root, plan, question, "standard", patch_review=True)
            case["runs"].append(row)
            if answer:
                row["id"] = token_hex(8)
                cards.append({"id": row["id"], "case": case["case"], "input": case["input"],
                              "answer": answer, "found": None, "false_positives": None,
                              "reading_seconds_to_finding": None})
    SystemRandom().shuffle(cards)
    for name, payload in (("results", data), ("scorecard", cards)):
        with (opts.output / f"{name}.json").open("x", encoding="utf-8") as stream:
            json.dump(payload, stream, ensure_ascii=False, indent=2)
    return data


def score(cases, cards):
    from statistics import median

    by_id = {card["id"]: card for card in cards}
    expected_ids = {r["id"] for case in cases for r in case["runs"] if "id" in r}
    if set(by_id) != expected_ids or len(by_id) != len(cards):
        raise ValueError("Scorecard IDs must match the results exactly.")
    summary = {}
    for profile in ("single", *PROFILES):
        rows = []
        found = missed = false = 0
        timings = []
        for case in cases:
            row = next(r for r in case["runs"] if r["profile"] == profile)
            rows.append(row)
            if "id" not in row:
                continue
            card = by_id[row["id"]]
            if (card["case"] != case["case"] or type(card["found"]) is not int
                    or not 0 <= card["found"] <= case["expected"]
                    or type(card["false_positives"]) is not int or card["false_positives"] < 0):
                raise ValueError("Score each case with a valid found count and nonnegative false_positives.")
            seconds = card.get("reading_seconds_to_finding")
            if seconds is not None:
                if (not card["found"] or type(seconds) not in (int, float)
                        or seconds <= 0 or not isfinite(seconds)):
                    raise ValueError("Only time confirmed findings using positive reading seconds.")
                timings.append(row["seconds"] + seconds)
            found += card["found"]
            missed += case["expected"] - card["found"]
            false += card["false_positives"]
        costs = [r.get("estimated_usd") for r in rows]
        cost = sum(costs) if None not in costs else None
        summary[profile] = {
            "found": found, "missed": missed, "false_positives": false,
            "rated": sum("id" in r for r in rows),
            "failed": sum(r["status"] == "failed" for r in rows),
            "partial": sum(r["status"] == "partial" for r in rows),
            "timed_findings": len(timings),
            "median_seconds_to_finding": median(timings) if timings else None,
            "median_seconds": median(r["seconds"] for r in rows),
            "estimated_usd": cost,
            "usd_per_confirmed_finding": cost / found if cost is not None and found else None,
        }
    return summary
