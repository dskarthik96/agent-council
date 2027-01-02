"""Provider boundaries for routing, reviewers, synthesis and memory."""
from __future__ import annotations

from dataclasses import dataclass
import os
from urllib.parse import urlsplit

from agent_council.skills.base import SkillResponse

KEYS = {"anthropic": "ANTHROPIC_API_KEY", "openai": "OPENAI_API_KEY",
        "compatible": "COUNCIL_API_KEY", "ollama": None,
        "gemini": "GEMINI_API_KEY", "openrouter": "OPENROUTER_API_KEY"}

# Keep hosted credentials bound to the respective service, even in mixed configs.
ENDPOINTS = {
    "gemini": "https://generativelanguage.googleapis.com/v1beta/openai/",
    "openrouter": "https://openrouter.ai/api/v1",
}


@dataclass(frozen=True)
class Target:
    provider: str
    model: str
    url: str = ""

    def __post_init__(self):
        if self.provider not in KEYS or not isinstance(self.model, str) or not self.model.strip():
            raise ValueError("Configure a supported provider and a nonempty model.")
        if self.provider == "ollama" and "cloud" in self.model.lower():
            raise ValueError("Choose a locally installed Ollama model without a cloud tag.")
        if self.provider in ENDPOINTS:
            if self.url and self.url != ENDPOINTS[self.provider]:
                raise ValueError("Named providers have fixed endpoints. Use compatible for custom URLs.")
            object.__setattr__(self, "url", ENDPOINTS[self.provider])
        if self.provider == "compatible":
            parsed = urlsplit(self.url)
            if (not parsed.hostname or parsed.username or parsed.password or parsed.query
                    or parsed.fragment or not (parsed.scheme == "https" or
                    (parsed.scheme == "http" and parsed.hostname in ("localhost", "127.0.0.1", "::1")))):
                raise ValueError("Set base_url to an HTTPS endpoint or local HTTP server without credentials.")

    def require_key(self):
        key = KEYS[self.provider]
        if key and not os.getenv(key):
            raise ValueError(f"Set {key} for live {self.provider} reviews.")

    def ask(self, system, messages, limit):
        self.require_key()
        if self.provider == "anthropic":
            from anthropic import Anthropic
            client = Anthropic(timeout=45, max_retries=0)
            try:
                r = client.messages.create(model=self.model, system=system,
                                           messages=messages, max_tokens=limit)
            finally:
                client.close()
            u = r.usage
            return SkillResponse("\n".join(b.text for b in r.content if hasattr(b, "text")),
                                 r.model, u.input_tokens, u.output_tokens,
                                 getattr(u, "cache_read_input_tokens", 0) or 0,
                                 getattr(u, "cache_creation_input_tokens", 0) or 0)

        import httpx
        from openai import OpenAI
        if isinstance(system, list):
            system = "\n\n".join(block["text"] for block in system)
        local = self.provider == "ollama"
        url = "http://127.0.0.1:11434/v1" if local else self.url or "https://api.openai.com/v1"
        key = "ollama" if local else os.environ[KEYS[self.provider]]
        limits = {"max_completion_tokens" if self.provider == "openai" else "max_tokens": limit}
        with httpx.Client(trust_env=not local, follow_redirects=False) as http:
            client = OpenAI(api_key=key, base_url=url, http_client=http, timeout=45, max_retries=0)
            r = client.chat.completions.create(
                model=self.model, messages=[{"role": "system", "content": system}, *messages],
                **limits)
        return SkillResponse(r.choices[0].message.content or "", self.model,
                             getattr(r.usage, "prompt_tokens", 0) or 0,
                             getattr(r.usage, "completion_tokens", 0) or 0)


def targets(cfg, local_models=()):
    """Resolve the shared provider and optional per-stage overrides."""
    from agent_council.skills import REGISTRY
    from agent_council.core.models import pick_model

    def resolve(section, default, legacy_local=False):
        provider = section.get("provider", cfg.get("provider", "ollama" if legacy_local else "anthropic"))
        model = section.get("model") or (cfg.get("model") if provider == cfg.get("provider") else None)
        if not model and provider == "anthropic":
            model = default
        if not model and provider == "ollama" and local_models:
            model = local_models[0]
        url = section.get("base_url", cfg.get("base_url", "")) if provider == "compatible" else ""
        return Target(provider, model, url)

    leader = resolve(cfg.get("leader", {}), "claude-sonnet-4-6")
    router = resolve(cfg.get("routing", {}), pick_model("routing", []), bool(local_models))
    skills = {}
    for name, item in cfg.get("agents", {}).items():
        cls = REGISTRY.get(item.get("skill", name))
        if not cls:
            raise ValueError(f"Unknown specialist skill for {name}.")
        model = item.get("model")
        local = (not model.startswith("claude-") if model else
                 bool(local_models) and cls.default_model.startswith("claude-haiku"))
        skills[name] = resolve(item, cls.default_model, local)
    return leader, router, skills


def require_access(cfg, *, selected=(), single=False):
    leader, router, skills = targets(cfg, cfg.get("local_models", {}).get("available", []))
    leader.require_key()
    if not single:
        if not selected:
            router.require_key()
        for name in selected or skills:
            skills[name].require_key()
