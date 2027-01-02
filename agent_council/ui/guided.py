"""Offline planning and explicitly approved, single-use terminal reviews."""
from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import shlex
from threading import Event
from urllib.parse import urlsplit

from agent_council import demo, developer, peer
from agent_council.profiles import Plan, plan_run, stage_stats
from agent_council.providers import Target, targets
from agent_council.runtime import DEFAULT_CONFIG, build_leader, load_config, resolve_config

SAMPLE = demo.PAYMENT


@dataclass(frozen=True)
class Request:
    source: str = "sample"
    path: str = ""
    profile: str = "lean"
    mode: str = "standard"
    budget: int | None = None
    local_model: str = ""
    config: Path | None = None
    revision: str = ""
    risk: str | None = None
    include_generated: bool = False
    via: str = ""

    @property
    def command(self):
        return "plan" if self.source in ("plan", "sample") else "review"

    def preview_command(self):
        if self.source == "sample":
            return "Built-in sample only. No project files selected."
        args = ["agent-council"]
        if self.config:
            args += ["--config", str(self.config)]
        args += [self.command, "--dry-run", "--show-input", "--profile", self.profile,
                 "--mode", self.mode]
        if self.via:
            args += ["--via", self.via]
        if self.source in ("base", "commit"):
            args += ["--" + self.source, self.revision]
        if self.risk:
            args += ["--risk", self.risk]
        if self.include_generated:
            args.append("--include-generated")
        if self.source == "staged":
            args.append("--staged")
        if self.budget is not None:
            args += ["--max-tokens", str(self.budget)]
        if self.local_model:
            args.append("--local")
        if self.path:
            args += ["--", self.path]
        return shlex.join(args)


@dataclass(frozen=True)
class Snapshot:
    request: Request
    evidence: developer.Evidence
    cfg: dict
    root: Path
    plan: Plan | None
    destinations: tuple[tuple[str, Target], ...]
    endpoint: str

    def recipients(self):
        for stage, target in self.destinations:
            host = {"anthropic": self.endpoint, "ollama": "127.0.0.1:11434",
                    "openai": "api.openai.com"}.get(target.provider)
            if target.provider == "compatible":
                url = urlsplit(target.url)
                host = url.hostname + (f":{url.port}" if url.port else "")
            yield f"{stage} · {target.provider} / {target.model} · {host}"


def prepare(req: Request) -> Snapshot:
    """Never probe providers, load history or create state directories here."""
    if req.source == "sample":
        evidence = developer.filter_source("plan", "sample", SAMPLE)
        cfg, root = load_config(DEFAULT_CONFIG), DEFAULT_CONFIG.parent
    else:
        if req.source == "plan" and req.path in ("", "-"):
            raise ValueError("Enter a regular plan filename.")
        evidence = developer.collect(ReviewInput(req))
        if req.via:
            if req.local_model or req.risk or req.profile != "lean" or req.mode != "standard" or req.budget is not None:
                raise ValueError("Single-client opinions do not support Council settings.")
            return Snapshot(req, evidence, {}, Path.cwd(), None, (), req.via)
        cfg, root, _ = resolve_config(req.config)
    if req.local_model:
        cfg = developer.local_config({**cfg, "provider": "ollama", "model": req.local_model}, True)
    elif cfg.get("local_models", {}).get("enabled"):
        raise ValueError("Auto-discovery can change recipients. Select local Ollama or pin providers in config.")
    question = developer.prompt_for(req.command, evidence)
    plan = plan_run(cfg["agents"], question, req.profile, req.mode, req.budget,
                    content="\n".join(evidence.lines), risk=req.risk)
    leader, router, skills = targets(cfg)
    stages = [("Routing", router)] if plan.routing else []
    stages.extend((name, skills[name]) for name in plan.selected or skills)
    if plan.challenge:
        stages.append(("Challenge", leader))
    stages.append(("Synthesis", leader))
    endpoint = "api.anthropic.com"
    if req.source != "sample" and any(t.provider == "anthropic" for _, t in stages):
        override = os.getenv("ANTHROPIC_BASE_URL")
        if override:
            url = urlsplit(override)
            if url.scheme != "https" or not url.hostname or url.username or url.password or url.query or url.fragment:
                raise ValueError("Use an HTTPS Anthropic endpoint without credentials.")
            endpoint = url.hostname + (f":{url.port}" if url.port else "")
    snapshot = Snapshot(req, evidence, cfg, root, plan, tuple(stages), endpoint)
    # Validate ports during preparation, never in the terminal render loop.
    tuple(snapshot.recipients())
    return snapshot


class ReviewInput:
    """Adapter for the CLI's existing bounded input reader."""
    stdin = False

    def __init__(self, req):
        self.command = req.command
        self.file = req.path
        self.staged = req.source == "staged"
        self.base = req.revision if req.source == "base" else None
        self.commit = req.revision if req.source == "commit" else None
        self.include_generated = req.include_generated
        self.paths = [req.path] if req.path else []


class StalePreview(Exception):
    pass


class Cancelled(BaseException):
    """Bypass the engine's recoverable provider-error fallbacks."""


@dataclass
class Guard:
    target: Target
    stopped: Event

    def ask(self, *args, **kwargs):
        if self.stopped.is_set():
            raise Cancelled()
        return self.target.ask(*args, **kwargs)


def run_approved(snapshot, stopped, progress):
    req = snapshot.request
    if req.source == "sample":
        return demo.result(req.mode)
    if stopped.is_set():
        raise Cancelled()
    if prepare(req) != snapshot:
        raise StalePreview()
    for _, target in snapshot.destinations:
        target.require_key()
    if stopped.is_set():
        raise Cancelled()
    if req.via:
        if progress:
            progress.update(req.via, "reviewing")
        data = peer.review(req.via, snapshot.evidence, developer.prompt_for(req.command, snapshot.evidence))
        data["stages"] = []
        return data
    leader, _, _ = build_leader(snapshot.cfg, snapshot.root, review_only=True)
    developer.configure_review(leader)
    leader.plan, leader.ui = snapshot.plan, progress
    leader.target = Guard(leader.target, stopped)
    leader.router = Guard(leader.router, stopped)
    for skill in leader.skills.values():
        skill.target = Guard(skill.target, stopped)
    result = leader.decide(developer.prompt_for(req.command, snapshot.evidence), mode=req.mode)
    data = developer.review_result(result, snapshot.evidence)
    data["stages"] = stage_stats(result, leader.timings, snapshot.cfg.get("pricing_usd_per_million") or {})
    return data


def report(data, view="full", markdown=True):
    parts = [developer.render(data, markdown=markdown, view=view)]
    if view == "full" and data["stages"]:
        costs = [row["estimated_usd"] for row in data["stages"]]
        complete = None not in costs and not data["failures"] and not data.get("routing_fallback")
        cost = f"USD {sum(costs):.6f}" if complete else "unknown"
        parts += ["## Reported usage", f"Estimated cost {cost} · missing usage may exclude failed calls"]
        for row in data["stages"]:
            parts.append(f"{row['stage']} · {row['seconds']}s · {row.get('input_tokens', '?')} in "
                         f"· {row.get('output_tokens', '?')} out")
    return "\n\n".join(parts)


def export(path, data, view="full"):
    with Path(path).expanduser().open("x", encoding="utf-8") as stream:
        stream.write(report(data, view) + "\n")
