"""One explicit second opinion from an installed client. No model API fallback."""
from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory


def diagnostic(name, error):
    """Classify stderr locally. Never echo client output, paths or credentials."""
    text = str(error or "").lower()
    if any(s in text for s in ("read-only file", "read only file", "erofs", "os error 30")):
        return f"{name} encountered a read-only filesystem. Check writable client state and temporary directories."
    if any(s in text for s in ("permission denied", "operation not permitted", "eacces")):
        return f"{name} lacks permission. Check client state and temporary directory access."
    if any(s in text for s in ("unauthorized", "not logged", "login required", "authentication", "401", "sign in")):
        login = "codex login" if name == "codex" else "claude auth login"
        return f"{name} authentication failed. Run {login} and retry."
    if any(s in text for s in ("unexpected argument", "unknown option", "unrecognized", "unknown flag")):
        return f"{name} rejected a required option. Check the CLI version and update the client."
    if "429" in text or "rate limit" in text or "quota" in text:
        return f"{name} reached a usage limit. Check quota before retrying."
    if any(s in text for s in ("connection", "network", "dns", "timed out")):
        return f"{name} could not reach its service. Check network connectivity."
    return f"{name} failed without a recognized diagnostic. Run agent-council setup --check."


def client_status(name):
    binary = shutil.which(name)
    if not binary:
        return "not installed"
    args = ["login", "status"] if name == "codex" else ["auth", "status", "--json"]
    try:
        result = subprocess.run([binary, *args], capture_output=True, text=True,
                                stdin=subprocess.DEVNULL, timeout=5, check=False)
    except subprocess.TimeoutExpired:
        return "installed · status check timed out"
    except (OSError, UnicodeError) as error:
        return "installed · " + diagnostic(name, error)
    if result.returncode:
        return "installed · " + diagnostic(name, result.stderr or result.stdout)
    if name == "claude":
        try:
            logged_in = json.loads(result.stdout).get("loggedIn")
        except (ValueError, AttributeError):
            logged_in = None
        if logged_in is not True:
            return "installed · sign-in not confirmed"
    return "installed · client reports signed in"


def ask(client, question):
    name = "codex" if client == "codex" else "claude"
    binary = shutil.which(name)
    if not binary:
        raise ValueError(f"Install {name} and sign in before using --via {client}.")
    prompt = ("Answer only from the text below. Do not call tools or read files. "
              "Return just your review with numbered line citations.\n" + question)
    try:
        temp = TemporaryDirectory(prefix="council-peer-")
    except OSError:
        raise ValueError(f"{name} could not create a temporary directory. Check writable temporary storage.") from None
    with temp as folder:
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
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                 timeout=180, check=True)
        except subprocess.TimeoutExpired:
            raise ValueError(f"{name} timed out after 180 seconds.") from None
        except subprocess.CalledProcessError as exc:
            raise ValueError(diagnostic(name, exc.stderr or exc.stdout)) from None
        except (OSError, UnicodeError) as exc:
            raise ValueError(diagnostic(name, exc)) from None
        try:
            if name == "codex":
                answer = output.read_text(encoding="utf-8")
            else:
                response = json.loads(run.stdout)
                if response.get("is_error"):
                    raise RuntimeError(diagnostic(name, response.get("result")))
                answer = response.get("result")
        except (OSError, ValueError, AttributeError):
            answer = None
        if not isinstance(answer, str) or not answer.strip():
            raise ValueError(f"{name} returned no usable review.")
        return answer.strip()


def validate(opts):
    if opts.risk or opts.max_tokens is not None or opts.stats or opts.mode != "standard" or opts.profile != "lean":
        raise ValueError("--via is a single CLI opinion. Council risk, budgets, stats, debate and non-lean profiles are unavailable.")
    if opts.show_input and not opts.dry_run:
        raise ValueError("Use --show-input with --dry-run.")


def review(client, evidence, question):
    from agent_council import git_review
    answer = ask(client, question)
    refs = evidence.references(answer)
    return {"kind": "single_cli_review", "client": client, "offline": False,
            "input": evidence.summary(), "decision": {"text": answer}, "references": refs,
            "locations": git_review.coordinates(evidence.lines, refs["matched"]) if evidence.patch else {},
            "failures": {}}


def execute(opts):
    from agent_council import developer

    validate(opts)
    evidence, question = developer.review_input(opts)
    data = {"kind": "single_cli_review", "client": opts.via, "offline": opts.dry_run,
            "input": evidence.summary()}
    if opts.dry_run:
        if opts.show_input:
            data["numbered"] = evidence.numbered()
        if not opts.json:
            print(f"Offline preview · {opts.via} · one external CLI review · no Council token cap")
            print(f"{evidence.source} · {len(evidence.lines)} lines · {evidence.excluded} excluded")
            if evidence.generated:
                print("Generated files excluded: " + ", ".join(evidence.generated))
            for check in evidence.checks:
                print(check)
            if opts.show_input:
                print(evidence.numbered())
            return
    else:
        data = review(opts.via, evidence, question)
    if opts.json:
        print(developer.compact_json(data) if opts.compact else json.dumps(data, ensure_ascii=False))
    else:
        print(developer.render(data, opts.markdown))
