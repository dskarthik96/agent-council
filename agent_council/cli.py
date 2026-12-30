"""Command-line interface for the council."""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from agent_council import __version__, workbench
from agent_council.brief import load_brief, render_markdown, review_prompt
from agent_council.runtime import build_leader, resolve_config


# ── single question ──────────────────────────────────────────────────────────

def run_once(question: str, leader, *, mode="standard") -> None:
    from agent_council.ui.terminal import CouncilUI

    try:
        with CouncilUI(list(leader.skills.keys()), question) as ui:
            leader.ui = ui
            result = leader.decide(question, mode=mode)
    finally:
        leader.ui = None

    ui.print_result(result)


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
    commands = {"run", "demo", "brief", "doctor", "interactive", "memory", "kb", "workbench"}
    if args and args[0] in aliases:
        args[0] = aliases[args[0]]
    elif args and not args[0].startswith("-") and args[0] not in commands:
        args = ["run", " ".join(args)]

    parser = argparse.ArgumentParser(prog="agent-council")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("--config", type=Path)
    subs = parser.add_subparsers(dest="command")
    for command in ("run", "demo", "brief"):
        sub = subs.add_parser(command)
        output = sub.add_mutually_exclusive_group()
        output.add_argument("--json", action="store_true")
        output.add_argument("--markdown", action="store_true")
        sub.add_argument("--mode", choices=("standard", "debate"), default="standard")
        if command == "run":
            sub.add_argument("question", nargs="+")
        elif command == "brief":
            sub.add_argument("file", type=Path)
            sub.add_argument("--preview", action="store_true", help="Validate and show the brief without calling a model.")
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

    if opts.command == "demo":
        from agent_council.demo import main as demo_main

        demo_main(json_output=opts.json, markdown=opts.markdown, mode=opts.mode)
        return 0

    try:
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
            credentials = bool(os.getenv("ANTHROPIC_API_KEY"))
            print(f"Config: {config_path}")
            print(f"Specialists: {', '.join(agents) or 'none'}")
            leader_model = cfg.get("leader", {}).get("model", "claude-sonnet-4-6")
            valid_leader = leader_model.startswith("claude-")
            print(f"Anthropic key: {'set' if credentials else 'missing'}")
            print("Doctor checks local configuration. Try a live run to verify provider access.")
            return 0 if configured and credentials and valid_leader else 1
        needs_live = opts.command in (None, "run", "brief", "interactive")
        if needs_live and not os.getenv("ANTHROPIC_API_KEY"):
            raise ValueError("Set ANTHROPIC_API_KEY for live runs. Try agent-council demo without credentials.")

        leader, store, shared = build_leader(cfg, root)
        if opts.command in ("run", "brief"):
            question = review_prompt(brief) if brief is not None else " ".join(opts.question)
            if opts.json or opts.markdown or brief is not None:
                result = leader.decide(question, mode=opts.mode).to_dict()
                if brief is not None:
                    result["brief"] = brief
                if opts.json:
                    print(json.dumps(result, ensure_ascii=False))
                else:
                    print(render_markdown(result, brief=brief), end="")
            else:
                run_once(question, leader, mode=opts.mode)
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
