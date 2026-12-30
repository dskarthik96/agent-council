"""Command-line interface for the council."""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

DEFAULT_CONFIG = Path(__file__).with_name("default-config.yaml")


def load_config(path: Path) -> dict:
    import yaml

    cfg = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(cfg, dict):
        raise ValueError("Config must contain a YAML mapping.")
    return cfg


def build_leader(cfg: dict, root: Path):
    from agent_council.skills import REGISTRY
    from agent_council.leader.agent import LeaderAgent
    from agent_council.core.context import SharedContext
    from agent_council.core.models import detect_ollama
    from agent_council.memory.session import SessionMemory
    from agent_council.memory.store import MemoryStore

    # Detect local models at startup
    local_cfg = cfg.get("local_models", {})
    local_models: list[str] = []
    if local_cfg.get("enabled"):
        local_models = detect_ollama() or local_cfg.get("available", [])

    # Build skills from config
    skills = {}
    for name, agent_cfg in cfg.get("agents", {}).items():
        skill_key = agent_cfg.get("skill", name)
        cls = REGISTRY.get(skill_key)
        if cls is None:
            raise ValueError(f"Unknown specialist skill: {skill_key}")
        skills[name] = cls(
            model=agent_cfg.get("model") or (
                local_models[0]
                if local_models and cls.default_model.startswith("claude-haiku")
                else None
            ),
            extra_instructions=agent_cfg.get("extra_instructions", ""),
        )

    project_ctx = cfg.get("project", {}).get("context", "")
    shared = SharedContext(root / cfg["knowledge"]["path"], project_context=project_ctx)
    memory = SessionMemory(max_exchanges=cfg["memory"]["max_session_exchanges"])
    if memory.max_exchanges < 1 or not skills:
        raise ValueError("Enable at least one specialist and set a positive session limit.")
    store = MemoryStore(root / cfg["memory"]["long_term_path"])

    return LeaderAgent(
        skills=skills,
        shared_context=shared,
        memory=memory,
        store=store,
        model=cfg.get("leader", {}).get("model", "claude-sonnet-4-6"),
        local_models=local_models,
    ), store, shared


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
    commands = {"run", "demo", "doctor", "interactive", "memory", "kb"}
    if args and args[0] in aliases:
        args[0] = aliases[args[0]]
    elif args and not args[0].startswith("-") and args[0] not in commands:
        args = ["run", " ".join(args)]

    parser = argparse.ArgumentParser(prog="agent-council")
    parser.add_argument("--version", action="version", version="%(prog)s 2.0.0")
    parser.add_argument("--config", type=Path)
    subs = parser.add_subparsers(dest="command")
    for command in ("run", "demo"):
        sub = subs.add_parser(command)
        sub.add_argument("--json", action="store_true")
        sub.add_argument("--mode", choices=("standard", "debate"), default="standard")
        if command == "run":
            sub.add_argument("question", nargs="+")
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

        demo_main(json_output=opts.json, mode=opts.mode)
        return 0

    state = Path(os.environ.get("AGENT_COUNCIL_HOME", Path.home() / ".agent-council"))
    config_path = opts.config or Path(os.environ.get("AGENT_COUNCIL_CONFIG", state / "config.yaml"))
    use_defaults = not config_path.exists() and not (opts.config or os.getenv("AGENT_COUNCIL_CONFIG"))
    root = state if use_defaults else config_path.resolve().parent
    try:
        from dotenv import load_dotenv

        load_dotenv(root / ".env")
        cfg = load_config(DEFAULT_CONFIG if use_defaults else config_path)
        if opts.command == "doctor":
            from agent_council.skills import REGISTRY

            agents = cfg.get("agents", {})
            configured = bool(agents) and all(a.get("skill", n) in REGISTRY for n, a in agents.items())
            credentials = bool(os.getenv("ANTHROPIC_API_KEY"))
            print(f"Config: {DEFAULT_CONFIG if use_defaults else config_path}")
            print(f"Specialists: {', '.join(agents) or 'none'}")
            leader_model = cfg.get("leader", {}).get("model", "claude-sonnet-4-6")
            valid_leader = leader_model.startswith("claude-")
            print(f"Anthropic key: {'set' if credentials else 'missing'}")
            print("Doctor checks local configuration. Try a live run to verify provider access.")
            return 0 if configured and credentials and valid_leader else 1
        needs_live = opts.command in (None, "run", "interactive")
        if needs_live and not os.getenv("ANTHROPIC_API_KEY"):
            raise ValueError("Set ANTHROPIC_API_KEY for live runs. Try agent-council demo without credentials.")

        leader, store, shared = build_leader(cfg, root)
        if opts.command == "run":
            question = " ".join(opts.question)
            if opts.json:
                print(json.dumps(leader.decide(question, mode=opts.mode).to_dict(), ensure_ascii=False))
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
