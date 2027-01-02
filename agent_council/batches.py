"""Independent, bounded file reviews with one aggregate preview."""
from __future__ import annotations

import json
import sys

from agent_council import developer, git_review, peer
from agent_council.profiles import plan_run, stage_stats
from agent_council.providers import require_access
from agent_council.runtime import build_leader, resolve_config


def collect(opts):
    changes = git_review.inventory(opts.staged, opts.paths, opts.base, opts.commit, opts.include_generated)
    if len(changes.files) > 100:
        raise ValueError("More than 100 files. Narrow the paths before reviewing file by file.")
    skipped = [{"path": p, "reason": "generated"} for p in changes.omitted]
    items = []
    for name in changes.files:
        try:
            raw = changes.patch([name])
            ev = developer.filter_source("review", developer.scope_label(opts), raw)
        except ValueError as exc:
            if not str(exc).startswith(("Input exceeds", "No reviewable", "Binary input", "Supply UTF")):
                raise
            skipped.append({"path": name, "reason": "oversized or unsupported"})
            continue
        items.append((name, ev, developer.prompt_for("review", ev)))
    if not items:
        reason = ", ".join(f"{row['path']} ({row['reason']})" for row in skipped[:10])
        raise ValueError("No reviewable files. Check scope or --include-generated. " + reason)
    return items, skipped, changes.sensitive


def execute(opts):
    live = bool(opts.live or opts.local or opts.via) and not opts.dry_run
    if live and opts.show_input:
        raise ValueError("Use --show-input with an offline preview.")
    if opts.via:
        peer.validate(opts)
    items, skipped, sensitive = collect(opts)
    cfg, root = None, None
    if not opts.via:
        cfg, root, _ = resolve_config(opts.config)
        if opts.local:
            cfg = developer.local_config(cfg, not live)
    rows, jobs = [], []
    cap = None if opts.max_tokens is None else opts.max_tokens // len(items)
    for name, ev, question in items:
        row = {"path": name, "input": ev.summary()}
        plan = None
        if cfg is not None:
            try:
                plan = plan_run(cfg["agents"], question, opts.profile, opts.mode, cap,
                                content="\n".join(ev.lines), risk=opts.risk)
            except ValueError as error:
                if str(error).startswith("--max-tokens"):
                    raise ValueError(f"Aggregate budget split across {len(items)} files gives {cap} per file. {error}") from None
                raise
            row["plan"] = plan.preview()
            if live:
                require_access(cfg, selected=plan.selected)
        if opts.show_input:
            row["numbered"] = ev.numbered()
        rows.append(row)
        jobs.append((ev, question, plan))
    summary = {"offline": not live, "files": rows, "skipped": skipped,
               "sensitive_excluded": sensitive, "client": opts.via,
               "max_calls": None if opts.via else sum(r["plan"]["max_calls"] for r in rows),
               "max_output_tokens": None if opts.via else sum(r["plan"]["max_output_tokens"] for r in rows)}
    limits = (f"{len(rows)} external CLI reviews · client controls calls and usage" if opts.via else
              f"Up to {summary['max_calls']} calls and {summary['max_output_tokens']} output tokens in total")
    heading = f"{len(rows)} independent file reviews · {limits} · {sensitive} sensitive exclusions"
    if live:
        print(heading, file=sys.stderr, flush=True)
    # All input and budget checks finish before the first dispatch.
    if live:
        for row, (ev, question, plan) in zip(rows, jobs):
            try:
                if opts.via:
                    row["result"] = peer.review(opts.via, ev, question)
                else:
                    leader, _, _ = build_leader(cfg, root, review_only=True)
                    developer.configure_review(leader)
                    leader.plan = plan
                    review = leader.decide(question, mode=opts.mode)
                    row["result"] = developer.review_result(review, ev)
                    if opts.stats:
                        stages = stage_stats(review, leader.timings, cfg.get("pricing_usd_per_million") or {})
                        print(json.dumps({"path": row["path"], "stages": stages}), file=sys.stderr)
            except Exception as exc:
                row["error"] = str(exc) if opts.via and isinstance(exc, (ValueError, RuntimeError)) else type(exc).__name__
                # Avoid spending on further files after a provider failure.
                for pending in rows[rows.index(row)+1:]:
                    pending["error"] = "Not run after a previous failure."
                break
    if opts.json:
        print(developer.compact_json(summary) if opts.compact else json.dumps(summary, ensure_ascii=False))
    else:
        print(("Offline preview · " if not live else "") + heading)
        for item in skipped:
            print(f"Skipped {item['path']} ({item['reason']})")
        for row in rows:
            print(("\n## " if opts.markdown else "\n") + row["path"])
            if "result" in row:
                print(developer.render(row["result"], opts.markdown, opts.view or "full"))
            elif live:
                print(row.get("error", "Not run after a previous failure."))
            else:
                if "plan" in row:
                    plan = row["plan"]
                    print(f"{plan['profile']} · {plan['max_calls']} calls · {plan['max_output_tokens']} output tokens")
                    if plan.get("reason"):
                        print(plan["reason"])
                for check in row["input"]["checks"]:
                    print(check)
                if opts.show_input:
                    print(row["numbered"])
    return int(any("error" in r for r in rows) or any(s["reason"] != "generated" for s in skipped))
