"""One explicit second opinion from an installed client. No model API fallback."""
from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory


def ask(client, question):
    name = "codex" if client == "codex" else "claude"
    binary = shutil.which(name)
    if not binary:
        raise ValueError(f"Install {name} and sign in before using --via {client}.")
    prompt = ("Answer only from the text below. Do not call tools or read files. "
              "Return just your review with numbered line citations.\n" + question)
    with TemporaryDirectory(prefix="council-peer-") as folder:
        output = Path(folder) / "answer.txt"
        if name == "codex":
            argv = [binary, "exec", "--ephemeral", "--ignore-user-config", "--skip-git-repo-check",
                    "--sandbox", "read-only", "-c", 'approval_policy="never"',
                    "--output-last-message", str(output), "-"]
        else:
            argv = [binary, "-p", "--safe-mode", "--no-session-persistence",
                    "--tools", "", "--strict-mcp-config", "--output-format", "json"]
        try:
            run = subprocess.run(argv, cwd=folder, input=prompt, text=True, encoding="utf-8",
                                 stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                 timeout=180, check=True)
        except subprocess.TimeoutExpired:
            raise ValueError(f"{name} timed out after 180 seconds.") from None
        except (subprocess.CalledProcessError, OSError, UnicodeError):
            raise ValueError(f"{name} failed. Check the installed version and sign-in.") from None
        try:
            if name == "codex":
                answer = output.read_text(encoding="utf-8")
            else:
                response = json.loads(run.stdout)
                answer = None if response.get("is_error") else response.get("result")
        except (OSError, ValueError, AttributeError):
            answer = None
        if not isinstance(answer, str) or not answer.strip():
            raise ValueError(f"{name} returned no usable review.")
        return answer.strip()


def execute(opts):
    from agent_council import developer

    if opts.max_tokens is not None or opts.stats or opts.mode != "standard" or opts.profile != "lean":
        raise ValueError("--via is a single CLI opinion. Council budgets, stats, debate and non-lean profiles are unavailable.")
    if opts.show_input and not opts.dry_run:
        raise ValueError("Use --show-input with --dry-run.")
    evidence, question = developer.review_input(opts)
    data = {"kind": "single_cli_review", "client": opts.via, "offline": opts.dry_run,
            "input": evidence.summary()}
    if opts.dry_run:
        if opts.show_input:
            data["numbered"] = evidence.numbered()
        if not opts.json:
            print(f"Offline preview · {opts.via} · one external CLI review · no Council token cap")
            print(f"{evidence.source} · {len(evidence.lines)} lines · {evidence.excluded} excluded")
            for check in evidence.checks:
                print(check)
            if opts.show_input:
                print(evidence.numbered())
            return
    else:
        answer = ask(opts.via, question)
        data.update(decision={"text": answer}, references=evidence.references(answer), failures={})
    if opts.json:
        print(json.dumps(data, ensure_ascii=False))
    else:
        print(developer.render(data, opts.markdown))
