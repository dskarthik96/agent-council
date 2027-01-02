"""Shared configuration and council construction for CLI and MCP."""
from __future__ import annotations

import os
from pathlib import Path

DEFAULT_CONFIG = Path(__file__).with_name("default-config.yaml")


def load_config(path: Path) -> dict:
    import yaml

    cfg = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(cfg, dict):
        raise ValueError("Config must contain a YAML mapping.")
    return cfg


def build_leader(cfg: dict, root: Path, *, review_only=False):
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

    from agent_council.providers import targets
    leader_target, router, reviewers = targets(cfg, local_models)
    skills = {}
    for name, agent_cfg in cfg.get("agents", {}).items():
        skill_key = agent_cfg.get("skill", name)
        cls = REGISTRY.get(skill_key)
        if cls is None:
            raise ValueError(f"Unknown specialist skill: {skill_key}")
        skills[name] = cls(
            model=reviewers[name].model,
            extra_instructions=agent_cfg.get("extra_instructions", ""),
        )
        skills[name].target = reviewers[name]

    project_ctx = cfg.get("project", {}).get("context", "")
    shared = None if review_only else SharedContext(root / cfg["knowledge"]["path"], project_context=project_ctx)
    memory = SessionMemory(max_exchanges=cfg["memory"]["max_session_exchanges"])
    if memory.max_exchanges < 1 or not skills:
        raise ValueError("Enable at least one specialist and set a positive session limit.")
    store = None if review_only else MemoryStore(root / cfg["memory"]["long_term_path"])

    memory.target = router
    leader = LeaderAgent(
        skills=skills,
        shared_context=shared,
        memory=memory,
        store=store,
        model=leader_target.model,
        local_models=local_models,
    )
    leader.target, leader.router = leader_target, router
    return leader, store, shared


def resolve_config(requested: Path | None = None):
    state = Path(os.environ.get("AGENT_COUNCIL_HOME", Path.home() / ".agent-council"))
    override = requested or os.getenv("AGENT_COUNCIL_CONFIG")
    config_path = Path(override) if override else state / "config.yaml"
    use_defaults = not config_path.exists() and not override
    root = state if use_defaults else config_path.resolve().parent
    from dotenv import load_dotenv

    load_dotenv(root / ".env")
    config_path = DEFAULT_CONFIG if use_defaults else config_path
    return load_config(config_path), root, config_path
