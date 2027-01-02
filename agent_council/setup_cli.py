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
    if not getattr(opts, "guided", False):
        print("Try agent-council review --dry-run in a Git checkout.")


def first_scope():
    """Recommend a read-only scope for the current checkout."""
    from agent_council.git_review import git
    try:
        if git("rev-parse", "--show-toplevel").returncode:
            return "plan PLAN.md"
        for args, label in ((["--cached"], "review --staged"), (["HEAD"], "review")):
            if git("diff", "--quiet", "--no-ext-diff", "--no-textconv", *args, "--").returncode == 1:
                return label
        for base in ("main", "origin/main", "master", "origin/master"):
            if git("diff", "--quiet", "--no-ext-diff", "--no-textconv", f"{base}...HEAD", "--").returncode == 1:
                return f"review --base {base}"
        return "review --commit HEAD"
    except ValueError:
        return "plan PLAN.md"


def wizard(opts):
    """Probe status only. Never launch a review or persist credentials."""
    import shlex
    import sys
    from argparse import Namespace
    from agent_council.core.models import detect_ollama
    from agent_council.peer import client_status
    from agent_council.runtime import resolve_config
    from agent_council.providers import require_access

    cfg, _, _ = resolve_config(opts.config)
    print("Review setup · status checks only. No project text is sent to models.")
    statuses = {client: client_status(binary) for client, binary in
                (("codex", "codex"), ("claude-code", "claude"))}
    for client, status in statuses.items():
        print(f"{client} · {status}")
    models = detect_ollama()
    print(f"Ollama · {len(models)} local models detected")
    for provider, key in KEYS.items():
        if key:
            print(f"{provider} · {key} {'present' if os.getenv(key) else 'missing'}")
    try:
        require_access(cfg)
        leader, router, skills = targets(cfg, models)
        configured = all(t.provider != "ollama" or bool(models) for t in (leader, router, *skills.values()))
    except ValueError:
        configured = False
    print("Model permissions and filesystem access during review are untested.")
    method = next((c for c, status in statuses.items() if status.endswith("reports signed in")), None)
    method = method or ("local" if models else "configured" if configured else None)
    if not opts.check and sys.stdin.isatty() and sys.stdout.isatty():
        print("Single reviewer: codex / claude-code")
        print("Council: local / configured    Create a new configuration: anthropic / openai / gemini / openrouter / compatible / ollama")
        try:
            choice = input(f"Review method [{method or 'quit'}]: ").strip().lower() or method
        except (EOFError, KeyboardInterrupt):
            return 0
        if choice in (None, "quit", "q"):
            return 0
        if choice in KEYS:
            url = input("Compatible base URL: ").strip() if choice == "compatible" else None
            model = input("Model ID: " if choice in ("gemini", "openrouter", "compatible")
                          else "Model name (blank for provider default): ").strip()
            initialize(Namespace(provider=choice, base_url=url, model=model, config=opts.config, guided=True))
            method = "configured"
        elif choice in (*statuses, "local", "configured"):
            method = choice
        else:
            raise ValueError("Choose one of the listed review methods.")
    if not method:
        print("No ready method detected. Sign in with codex login or run agent-council init --provider openai.")
        return 0
    flag = {"local": "--local", "configured": "--live"}.get(method, f"--via {method}")
    prefix = "agent-council" + (" --config " + shlex.quote(str(opts.config)) if opts.config else "")
    scope = first_scope()
    if scope.startswith("plan"):
        print("Outside Git, replace PLAN.md with your own plan path.")
    print("Preview first: " + prefix + " " + scope + " " + flag + " --dry-run --show-input")
    print("First real review (may incur charges): " + prefix + " " + scope + " " + flag)
    return 0
