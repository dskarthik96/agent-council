"""Paired profile trials with separate, shuffled human scorecards."""
import json
from pathlib import Path
from secrets import SystemRandom, token_hex
from statistics import mean
from time import perf_counter

from agent_council.brief import load_brief, review_prompt
from agent_council.profiles import PROFILES, adaptive_profile, plan_run, stage_stats
from agent_council.providers import require_access
from agent_council.runtime import build_leader, resolve_config

RUBRIC = ("material_risks", "facts_vs_assumptions", "alternatives", "next_step")


def register(subs):
    parser = subs.add_parser("benchmark", help="Preview or run paired profile trials.")
    actions = parser.add_subparsers(dest="action", required=True)
    run = actions.add_parser("run", help="Preview offline unless --live is supplied.")
    run.add_argument("briefs", nargs="+", type=Path)
    run.add_argument("--mode", choices=("standard", "debate"), default="standard")
    run.add_argument("--max-tokens", type=int, help="Generated token cap per fixed profile per brief.")
    run.add_argument("--live", action="store_true")
    run.add_argument("--output", type=Path, help="New directory for live results and scorecard.")
    patches = actions.add_parser("patches", help="Compare a single reviewer and three profiles on fixed correctness cases.")
    patches.add_argument("--live", action="store_true")
    patches.add_argument("--output", type=Path)
    patches.add_argument("--max-tokens", type=int, help="Generated token cap per method per case.")
    score = actions.add_parser("score", help="Join completed human ratings to the private results.")
    score.add_argument("directory", type=Path)
    score.add_argument("--compare", action="store_true", help="Add paired adaptive comparisons for brief trials.")
    pilot = actions.add_parser("pilot", help="Check a consented CLI and TUI pilot CSV offline.")
    pilot.add_argument("csv", type=Path)


def trial(cfg, root, plan, question, mode, *, patch_review=False):
    start = perf_counter()
    row = {"profile": plan.profile, "status": "failed"}
    try:
        if patch_review:
            from agent_council.developer import configure_review
            leader, _, _ = build_leader(cfg, root, review_only=True)
            configure_review(leader)
        else:
            leader, _, _ = build_leader(cfg, root)
        leader.plan = plan
        result = (leader.decide_single(question) if plan.profile == "single"
                  else leader.decide(question, mode=mode))
        stages = stage_stats(result, leader.timings, cfg.get("pricing_usd_per_million") or {})
        partial = bool(result.failures or result.routing_fallback)
        costs = [stage["estimated_usd"] for stage in stages]
        row.update(status="partial" if partial else "ok", stages=stages,
                   failures=result.failures, routing_fallback=result.routing_fallback,
                   usage=result.to_dict()["usage"],
                   estimated_usd=sum(costs) if costs and None not in costs and not partial else None)
        answer = result.decision.text.strip()
        if not answer:
            row.update(status="failed", error="EmptyDecision")
    except Exception as error:
        row["error"] = type(error).__name__
        answer = None
    row["seconds"] = round(perf_counter() - start, 4)
    return row, answer


def run(opts):
    if opts.live != bool(opts.output):
        raise ValueError("Supply --live and --output together for paid trials.")
    cfg, root, _ = resolve_config(opts.config)
    cases = []
    for path in opts.briefs:
        brief = load_brief(path)
        question = review_prompt(brief)
        profile, reason = adaptive_profile(json.dumps(brief, ensure_ascii=False))
        reason = "Automatic risk estimate: " + reason
        plans = [plan_run(cfg.get("agents", {}), question, name, opts.mode, opts.max_tokens)
                 for name in PROFILES]
        cases.append((brief, question, profile, reason, plans))
    previews = [p.preview() for *_, plans in cases for p in plans]
    report = {"mode": opts.mode, "offline": not opts.live,
              "max_calls": sum(p["max_calls"] for p in previews),
              "max_output_tokens": sum(p["max_output_tokens"] for p in previews),
              "cases": []}
    cards = []
    if opts.live:
        require_access(cfg)
        try:
            opts.output.mkdir(mode=0o700)
        except FileExistsError:
            raise ValueError("Choose a new benchmark output directory.") from None
    for brief, question, profile, reason, plans in cases:
        case = {"decision": brief["decision"], "adaptive": profile, "reason": reason,
                "plans": [p.preview() for p in plans]}
        report["cases"].append(case)
        if not opts.live:
            continue
        case["runs"] = []
        SystemRandom().shuffle(plans)
        for plan in plans:
            row, answer = trial(cfg, root, plan, question, opts.mode)
            case["runs"].append(row)
            if answer:
                row["id"] = token_hex(8)
                cards.append({"id": row["id"], "brief": brief, "answer": answer,
                              "scores": dict.fromkeys(RUBRIC)})
    if opts.live:
        SystemRandom().shuffle(cards)
        for name, data in (("results", report), ("scorecard", cards)):
            with (opts.output / f"{name}.json").open("x", encoding="utf-8") as stream:
                json.dump(data, stream, indent=2, ensure_ascii=False)
    return report


def score(directory, *, compare=False):
    report = json.loads((directory / "results.json").read_text(encoding="utf-8"))
    cases = report["cases"]
    cards = json.loads((directory / "scorecard.json").read_text(encoding="utf-8"))
    if report.get("kind") == "patch-trial":
        if compare:
            raise ValueError("--compare requires brief trials. Patch trials already include a single baseline.")
        from agent_council import patch_trial
        return patch_trial.score(cases, cards)
    ratings = {}
    for card in cards:
        values = card["scores"]
        if (not isinstance(values, dict) or set(values) != set(RUBRIC)
                or any(type(v) is not int or not 0 <= v <= 2 for v in values.values())):
            raise ValueError("Rate every criterion with an integer from 0 to 2.")
        ratings[card["id"]] = sum(values.values())
    expected = {r["id"] for c in cases for r in c["runs"] if "id" in r}
    if set(ratings) != expected or len(cards) != len(expected):
        raise ValueError("Scorecard IDs must match the results exactly.")
    groups = {name: [] for name in (*PROFILES, "adaptive")}
    for case in cases:
        runs = {r["profile"]: r for r in case["runs"]}
        for name in groups:
            groups[name].append(runs[case["adaptive"] if name == "adaptive" else name])
    summary = {}
    for name, rows in groups.items():
        scores = [ratings[r["id"]] for r in rows if "id" in r]
        costs = [r.get("estimated_usd") for r in rows]
        summary[name] = {
            "trials": len(rows), "rated": len(scores),
            "mean_quality_out_of_8": mean(scores) if scores else None,
            "mean_seconds": mean(r["seconds"] for r in rows),
            "estimated_usd": sum(costs) if None not in costs else None,
            "reported_output_tokens": sum(r.get("usage", {}).get("output_tokens", 0) for r in rows),
            "failed": sum(r["status"] == "failed" for r in rows),
            "partial": sum(r["status"] == "partial" for r in rows),
        }
    if compare:
        from agent_council.evaluation import compare as paired_comparison
        summary["adaptive_vs_fixed"] = paired_comparison(groups, ratings)
    return summary


def execute(opts):
    if opts.action == "pilot":
        from agent_council.evaluation import pilot
        data = pilot(opts.csv)
    elif opts.action == "patches":
        from agent_council import patch_trial
        data = patch_trial.run(opts)
    elif opts.action == "score":
        data = score(opts.directory, compare=opts.compare)
    else:
        data = run(opts)
    print(json.dumps(data, indent=2, ensure_ascii=False))
    if opts.action in ("run", "patches") and opts.live:
        return int(any(r["status"] != "ok" for c in data["cases"] for r in c["runs"]))
    return 0
