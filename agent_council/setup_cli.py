"""Create an explicit, credential-free configuration without overwriting user files."""
import os
from pathlib import Path

from agent_council.providers import KEYS, targets
from agent_council.runtime import DEFAULT_CONFIG, load_config


def initialize(opts):
    import yaml
    from dotenv import load_dotenv
    from agent_council.core.models import detect_ollama

    home = Path(os.getenv("AGENT_COUNCIL_HOME", Path.home() / ".agent-council"))
    path = Path(opts.config or os.getenv("AGENT_COUNCIL_CONFIG") or home / "config.yaml")
    if path.exists() or path.is_symlink():
        raise ValueError(f"Config already exists at {path}. Use --config with a new filename.")
    load_dotenv(path.parent / ".env")
    provider = opts.provider
    models = []
    if not provider or (provider == "ollama" and not opts.model):
        models = detect_ollama()
    if not provider:
        if models:
            provider = "ollama"
        elif os.getenv("OPENAI_API_KEY") and not os.getenv("ANTHROPIC_API_KEY"):
            provider = "openai"
        else:
            provider = "anthropic"
    if opts.base_url and provider != "compatible":
        raise ValueError("--base-url requires --provider compatible.")
    model = opts.model or {"ollama": models[0] if models else None,
                           "openai": os.getenv("COUNCIL_OPENAI_MODEL", "gpt-4o-mini")}.get(provider)
    if provider != "anthropic" and not model:
        raise ValueError("Choose an installed or supported model with --model.")
    cfg = load_config(DEFAULT_CONFIG)
    cfg["provider"] = provider
    cfg["leader"] = {}
    if model:
        cfg["model"] = model
    if opts.base_url:
        cfg["base_url"] = opts.base_url
    leader, _, _ = targets(cfg)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as stream:
        yaml.safe_dump(cfg, stream, sort_keys=False)
    print(f"Created {path} ({provider}, leader {leader.model}).")
    key = KEYS[provider]
    if key and not os.getenv(key):
        print(f"Set {key} before running live reviews.")
    print("Try agent-council review --dry-run in a Git checkout.")
