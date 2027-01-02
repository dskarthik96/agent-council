"""Command-line interface for the council."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from agent_council import __version__, benchmark, decision, workbench
from agent_council.brief import load_brief, render_markdown, review_prompt
from agent_council.profiles import PROFILES, RISK, plan_run, stage_stats
from agent_council.providers import KEYS, require_access, targets
from agent_council import developer, integrations, peer
from agent_council.setup_cli import initialize
from agent_council.runtime import build_leader, resolve_config


# ── single question ──────────────────────────────────────────────────────────

def run_once(question: str, leader, *, mode="standard"):
    from agent_council.ui.terminal import CouncilUI

    try:
        with CouncilUI(list(leader.skills.keys()), question) as ui:
            leader.ui = ui
            result = leader.decide(question, mode=mode)
    finally:
        leader.ui = None

    ui.print_result(result)
    return result


# ── interactive ──────────────────────────────────────────────────────────────

def run_interactive(leader, store, shared) -> None:
    from rich.console import Console
    console = Console()
    console.print("\n  [bold]Council[/bold] — interactive mode")
    console.print("  [dim]Commands: exit · memory save <key> · memory list · kb list[/dim]\n")

    while True:
        try:
            q = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not q or q.lower() in ("exit", "quit"):
            break

        if q.startswith("memory save "):
            key = q.split(" ", 2)[2]
            store.save(key, {"context": leader.memory.get_context()})
            print(f"  Saved to long-term memory as '{key}'\n")
            continue
        if q == "memory list":
            print(f"  {store.all_keys() or '(none)'}\n")
            continue
        if q == "kb list":
            print(f"  {shared.list_knowledge() or '(empty)'}\n")
            continue

        run_once(q, leader)


# ── CLI ───────────────────────────────────────────────────────────────────────

def main(argv=None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    aliases = {"--demo": "demo", "--interactive": "interactive", "--memory": "memory", "--kb": "kb"}
    commands = {"setup", "decision", "tui", "benchmark", "integrate", "init", "review", "plan", "run", "demo", "brief", "doctor", "interactive", "memory", "kb", "workbench"}
    if args and args[0] in aliases:
        args[0] = aliases[args[0]]
    elif args and not args[0].startswith("-") and args[0] not in commands:
        args = ["run", " ".join(args)]

    parser = argparse.ArgumentParser(prog="agent-council")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("--config", type=Path)
    subs = parser.add_subparsers(dest="command")
    saved = subs.add_parser("decision", help="Reopen a saved Council JSON response offline.")
    saved.add_argument("file", type=Path)
    saved.add_argument("--view", choices=decision.VIEWS, default="decision")
    saved.add_argument("--markdown", action="store_true")
    subs.add_parser("tui", help="Open the guided review terminal (optional tui extra).")
    integrations.register(subs)
    benchmark.register(subs)
    setup_parser = subs.add_parser("setup", help="Find a first review method without sending project content.")
    setup_parser.add_argument("--check", action="store_true", help="Show diagnostics without prompting.")
    setup = subs.add_parser("init", help="Create a config without storing credentials.")
    setup.add_argument("--provider", choices=KEYS)
    setup.add_argument("--model")
    setup.add_argument("--base-url")
    descriptions = {"review": "Check a Git diff or a patch from stdin (offline by default).",
                        "plan": "Check an implementation plan (offline by default).",
                        "run": "Ask the council a question.", "demo": "Try the payment retry review offline.",
                        "brief": "Review a structured decision brief."}
    for command in descriptions:
        sub = subs.add_parser(command, help=descriptions[command])
        output = sub.add_mutually_exclusive_group()
        output.add_argument("--json", action="store_true")
        output.add_argument("--markdown", action="store_true")
        sub.add_argument("--view", choices=decision.VIEWS,
                         help="Select output format. Normal live and offline rules still apply.")
        if command == "demo":
            sub.add_argument("--payment-retries", action="store_true", help=argparse.SUPPRESS)
        sub.add_argument("--mode", choices=("standard", "debate"), default="standard")
        if command in ("run", "review", "plan", "brief"):
            if command == "brief":
                sub.add_argument("file", type=Path)
                sub.add_argument("--preview", action="store_true", help="Validate the brief offline.")
            elif command == "run":
                sub.add_argument("question", nargs="+")
            else:
                sub.add_argument("--compact", action="store_true",
                                 help="Emit one reduced JSON record without raw evidence or specialist transcripts.")
                run_type = sub.add_mutually_exclusive_group()
                run_type.add_argument("--via", choices=integrations.CLIENTS,
                                      help="Send the input to one installed CLI using its sign-in.")
                run_type.add_argument("--live", action="store_true", help="Send reviewed input to configured models.")
                run_type.add_argument("--local", action="store_true", help="Review using only local Ollama.")
                sub.add_argument("--show-input", action="store_true", help="Include numbered input in preview.")
                if command == "plan":
                    sub.add_argument("file", help="Plan file or - for stdin.")
                else:
                    sub.add_argument("paths", nargs="*", help="Limit the diff to these files or directories.")
                    source = sub.add_mutually_exclusive_group()
                    source.add_argument("--base", metavar="REF", help="Committed changes from the merge base to HEAD.")
                    source.add_argument("--commit", metavar="REV", help="Compare a commit with its first parent.")
                    sub.add_argument("--include-generated", action="store_true", help="Include lockfiles and generated artifacts.")
                    sub.add_argument("--file-by-file", action="store_true", help="Plan or run independent bounded Git reviews.")
                    source.add_argument("--staged", action="store_true")
                    source.add_argument("--stdin", action="store_true", help="Read a UTF-8 patch from stdin.")
            sub.add_argument("--risk", choices=RISK, help="Override profile with a risk level or local estimate.")
            sub.add_argument("--profile", choices=(*PROFILES, "adaptive"), default={"run": "balanced", "brief": None}.get(command, "lean"))
            sub.add_argument("--max-tokens", type=int, help="Cap generated tokens across all review calls.")
            sub.add_argument("--dry-run", action="store_true", help="Preview output limits offline.")
            sub.add_argument("--stats", action="store_true", help="Write per-stage usage and timing to stderr.")
    workbench.register(subs.add_parser("workbench", help="Try the experimental decision lifecycle."))
    subs.add_parser("doctor")
    subs.add_parser("interactive")
    memory = subs.add_parser("memory").add_subparsers(dest="action", required=True)
    memory.add_parser("list")
    memory.add_parser("show").add_argument("key")
    kb = subs.add_parser("kb").add_subparsers(dest="action", required=True)
    kb.add_parser("list")
    add = kb.add_parser("add")
    add.add_argument("key")
    add.add_argument("file", type=Path)
    opts = parser.parse_args(args)

    if getattr(opts, "compact", False):
        if opts.markdown or opts.show_input or opts.view:
            parser.error("--compact cannot include --show-input, --markdown or --view.")
        opts.json = True
    if opts.command != "decision" and getattr(opts, "view", None):
        if opts.json or getattr(opts, "via", None):
            parser.error("--view is for Council text or Markdown. JSON includes the entire decision_card.")
    if opts.command == "demo":
        from agent_council.demo import result as demo_result

        result = demo_result(opts.mode)
        view = opts.view or ("full" if opts.mode == "debate" else "decision")
        print(json.dumps(result, ensure_ascii=False) if opts.json else
              developer.render(result, opts.markdown, view))
        return 0

    try:
        if opts.command == "decision":
            try:
                saved = json.loads(opts.file.read_text(encoding="utf-8"))
                if not isinstance(saved, dict) or not isinstance(saved["decision"]["text"], str):
                    raise ValueError
                # Re-derive the card from the original answer, even for older exports.
                saved["decision_card"] = decision.parse(saved["decision"]["text"])
                if "references" in saved:
                    output = developer.render(saved, opts.markdown, opts.view)
                else:
                    output = render_markdown(saved, brief=saved.get("brief"), view=opts.view)
            except (ValueError, KeyError, TypeError, AttributeError, IndexError):
                raise ValueError("Choose a saved Council review JSON file, not an offline preview.") from None
            print("".join(c if c.isprintable() or c in "\n\t" else repr(c)[1:-1] for c in output))
            return 0
        if opts.command == "tui":
            if not sys.stdin.isatty() or not sys.stdout.isatty():
                print("tui needs an interactive terminal. Try agent-council demo or review --dry-run.", file=sys.stderr)
                return 2
            try:
                from agent_council.ui.guided_terminal import launch
            except ModuleNotFoundError as exc:
                if exc.name != "prompt_toolkit":
                    raise
                print("Install with python -m pip install 'agent-council-cli[tui]'", file=sys.stderr)
                return 2
            return launch(opts.config)
        if opts.command == "benchmark":
            return benchmark.execute(opts)
        if opts.command == "integrate":
            integrations.install(opts)
            return 0
        if opts.command == "setup":
            from agent_council.setup_cli import wizard
            return wizard(opts)
        if opts.command == "review" and opts.stdin and (opts.file_by_file or opts.include_generated):
            raise ValueError("Generated-file and file-by-file options require a Git source.")
        if opts.command == "review" and opts.file_by_file:
            from agent_council.batches import execute
            return execute(opts)
        if opts.command in ("review", "plan") and opts.via:
            peer.execute(opts)
            return 0
        if opts.command == "init":
            initialize(opts)
            return 0
        if opts.command == "workbench":
            result = workbench.execute(opts)
            if isinstance(result, str):
                print(result, end="")
            else:
                print(json.dumps(result, ensure_ascii=False, indent=2))
            if opts.workbench_action == "compare" and all("error" in v for v in result["reviews"].values()):
                return 1
            return 0
        brief = load_brief(opts.file) if opts.command == "brief" else None
        if brief is not None and opts.preview:
            print(json.dumps(brief, ensure_ascii=False, indent=2))
            return 0
        cfg, root, config_path = resolve_config(opts.config)
        if opts.command == "doctor":
            from agent_council.skills import REGISTRY

            agents = cfg.get("agents", {})
            configured = bool(agents) and all(a.get("skill", n) in REGISTRY for n, a in agents.items())
            leader_target, _, _ = targets(cfg)
            print(f"Config: {config_path}")
            print(f"Specialists: {', '.join(agents) or 'none'}")
            print(f"Leader: {leader_target.provider} / {leader_target.model}")
            require_access(cfg)
            print("Configuration checked. Model availability has not been tested.")
            return 0 if configured else 1
        plan = evidence = None
        if opts.command in ("run", "review", "plan") or (
                brief and (opts.profile or opts.risk or opts.dry_run or opts.stats or opts.max_tokens is not None)):
            content = None
            if brief:
                question = review_prompt(brief)
                content = json.dumps(brief, ensure_ascii=False)
            elif opts.command == "run":
                question = " ".join(opts.question)
            else:
                evidence, question = developer.review_input(opts)
                if opts.local:
                    cfg = developer.local_config(cfg, opts.dry_run)
                if opts.show_input and (opts.live or opts.local) and not opts.dry_run:
                    raise ValueError("Use --show-input with an offline preview.")
                content = "\n".join(evidence.lines)
            plan = plan_run(cfg.get("agents", {}), question,
                            opts.profile or "balanced", opts.mode, opts.max_tokens, content=content, risk=opts.risk)
            if plan.reason and not opts.dry_run and (not evidence or opts.live or opts.local) and not opts.stats:
                print(f"Review profile: {plan.profile} ({plan.reason})", file=sys.stderr)
            if opts.dry_run or (evidence and not (opts.live or opts.local)):
                if evidence:
                    print(developer.preview_review(cfg, plan, evidence, opts))
                    return 0
                preview = plan.preview()
                if opts.json:
                    print(json.dumps(preview))
                else:
                    for key, value in preview.items():
                        if key == "selected":
                            value = ", ".join(value) or "chosen at runtime"
                        print(f"- {key}: {value}")
                return 0
        if opts.command in (None, "run", "review", "plan", "brief", "interactive"):
            require_access(cfg, selected=plan.selected if plan else ())

        leader, store, shared = build_leader(cfg, root)
        if opts.command in ("run", "brief", "review", "plan"):
            leader.plan = plan
            if brief is not None:
                question = review_prompt(brief)
            if evidence:
                developer.configure_review(leader)
            if opts.json or opts.markdown or opts.view or brief is not None or evidence:
                review = leader.decide(question, mode=opts.mode)
                result = developer.review_result(review, evidence) if evidence else review.to_dict()
                if brief is not None:
                    result["brief"] = brief
                if opts.json:
                    if evidence and opts.compact:
                        print(developer.compact_json(result))
                    else:
                        print(json.dumps(result, ensure_ascii=False))
                elif evidence:
                    print(developer.render(result, opts.markdown, opts.view or "full"))
                else:
                    print(render_markdown(result, brief=brief, view=opts.view or "full"), end="")
            else:
                review = run_once(question, leader, mode=opts.mode)
            if plan and opts.stats:
                rows = stage_stats(review, leader.timings, cfg.get("pricing_usd_per_million") or {})
                print(json.dumps({"profile": plan.profile, "reason": plan.reason, "stages": rows}), file=sys.stderr)
        elif opts.command == "memory":
            print(store.all_keys() if opts.action == "list" else
                  json.dumps(store.load(opts.key), indent=2))
        elif opts.command == "kb":
            if opts.action == "list":
                print(shared.list_knowledge())
            else:
                shared.add_knowledge(opts.key, opts.file.read_text(encoding="utf-8"))
                print(f"Added {opts.key}")
        else:
            run_interactive(leader, store, shared)
    except (ImportError, ValueError, OSError, KeyError, TypeError, AttributeError, RuntimeError) as error:
        if isinstance(error, ImportError):
            message = "Install dependencies first with python -m pip install -e ."
        elif type(error) in (ValueError, RuntimeError):
            message = str(error)
        else:
            message = f"Could not complete the command ({type(error).__name__}). Check config and model access."
        print(message, file=sys.stderr)
        return 1
    except Exception as error:
        print(f"Council run failed ({type(error).__name__}). Check provider access and model configuration.",
              file=sys.stderr)
        return 1
    return 0
