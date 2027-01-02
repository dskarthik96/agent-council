# Agent Council CLI

[![PyPI version](https://img.shields.io/pypi/v/agent-council-cli.svg)](https://pypi.org/project/agent-council-cli/)
[![CI](https://github.com/dskarthik96/agent-council-cli/actions/workflows/ci.yml/badge.svg)](https://github.com/dskarthik96/agent-council-cli/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](https://github.com/dskarthik96/agent-council-cli/blob/main/LICENSE)

**Get a second opinion on a decision, a plan, or a code change.** Agent Council is a Python command-line tool that asks specialists to review the same question independently. It brings their recommendations and objections together so you can decide what to try and what evidence would change your mind.

[Install](#install) · [Quick start](#quick-start) · [Choose a workflow](#choose-a-workflow) · [Codex and Claude Code](#codex-and-claude-code) · [Architecture](#architecture) · [Contribute](#contribute)

## Install

Use Python 3.10 or newer. In an active virtual environment, install or upgrade from [PyPI](https://pypi.org/project/agent-council-cli/).

```sh
python -m pip install --upgrade agent-council-cli
agent-council --version
```

The **package** is `agent-council-cli`. The **command** is `agent-council`. The similarly named PyPI package `agent-council` is a different project.

Need a virtual environment? Run `python3 -m venv .venv` and `source .venv/bin/activate` on macOS or Linux. In Windows PowerShell, run `py -m venv .venv` and `.\.venv\Scripts\Activate.ps1`. Then run the install commands above.

[Download the wheel or source archive](https://pypi.org/project/agent-council-cli/#files) · [Release notes](https://github.com/dskarthik96/agent-council-cli/releases) · [Build from source](#develop-from-source)

## Quick start

Try a complete debate with **no account, API key, or Git checkout**.

```sh
agent-council demo --mode debate --markdown
```

The demo uses fixed, fictional responses. Here is the substance of its output.

| | Demo result |
| --- | --- |
| Question | Should a small team build or buy its first LLM evaluation tool? |
| Recommendation | Trial a hosted tool with ten portable evaluation cases. |
| Challenge | Test whether evaluation cases can be exported intact. |

The challenge gives the team a concrete test to run before buying. Try the [full build-or-buy example](https://github.com/dskarthik96/agent-council-cli/blob/main/examples/replies/build-or-buy.md) or [a staged rollout](https://github.com/dskarthik96/agent-council-cli/blob/main/examples/replies/rollout-review.md).

## Choose a workflow

| What you have | Start here | What you get without a model call |
| --- | --- | --- |
| A question | `agent-council run --dry-run "Should we pilot with one team or three?"` | Proposed routing and token limits |
| Two or more options | `agent-council workbench frame brief.json` | A validated brief and a follow-up if information is missing |
| A written plan | `agent-council plan PLAN.md --show-input` | Numbered text and checks for validation and rollback terms |
| Changes in Git | `agent-council review --staged --show-input` | Filtered patch, exclusions, and basic checks |
| A coding assistant | `agent-council integrate codex --dry-run` | Project files that setup would change |

**Previews do not produce model advice.** Plain `plan` and `review` stay offline. Plain `run` and `brief` call configured models. Check a command with `--help` before running it on private material.

## Work through a decision

Suppose your team is changing its support process. You want to reduce response times without leaving customers waiting during the transition. Save this as `brief.json` in any working directory.

```json
{
  "decision": "How should we introduce the new support queue?",
  "options": ["Pilot with one team", "Switch all teams on Monday"],
  "constraints": ["No extra staff", "Keep the old queue available for a week"],
  "success_criteria": ["Answer 90% of tickets within four hours"]
}
```

Run these commands offline to check the brief, record your own choice, and save the condition that would make you reconsider. Use a new output filename if you already have a decision record.

```sh
agent-council workbench frame brief.json
agent-council workbench record brief.json --choice "Pilot with one team" --reason "Keep the other teams on the existing queue during the trial." --trigger "Fewer than 90% of tickets get a reply within four hours." --output decision.json
agent-council workbench show decision.json --markdown
```

For model feedback, [configure a provider](#multi-agent-reviews) and run `agent-council brief brief.json --mode debate --markdown`. Later, put the pilot results in `results.md` and inspect what would be sent with `agent-council workbench revisit decision.json --evidence results.md --preview`.

The experimental [Decision Workbench](https://github.com/dskarthik96/agent-council-cli/blob/main/docs/workbench.md) also compares single-model, standard, and debate reviews of the same brief.

## Review a plan or patch

From a Git checkout, inspect changes before sharing them. Choose the scope you need.

```sh
agent-council review --show-input
agent-council review --staged --json
agent-council review src/ tests/ --show-input
```

By default, Council compares tracked files with HEAD, including staged and unstaged changes. Stage new files to include them. Use `review --stdin` for a patch from another tool. For a plan, use `plan PLAN.md` or pipe text to `plan -`.

When you want feedback, choose **one** of these paths.

| Command | Who reviews it |
| --- | --- |
| `agent-council review --staged --local` | Council using an installed Ollama model |
| `agent-council plan PLAN.md --live --mode debate` | Council using configured providers |
| `agent-council review --staged --via codex` | One signed-in Codex CLI |
| `agent-council plan PLAN.md --via claude-code` | One signed-in Claude Code CLI |

Add `--dry-run --show-input` to preview the same selection first. Inputs are limited to 48,000 bytes and 2,000 filtered lines. Credential checks and file exclusions are best effort. External clients and providers may receive your input and charge for usage.

**Reading the result.** A citation like `[L12]` means line 12 of the numbered input, including patch headers. In `--json` output, look at `references.matched` for excerpts, `references.unknown` for missing lines, and `failures` for incomplete stages. A matching line confirms the excerpt exists. Check whether it supports the conclusion before acting. [Review limits and CI examples](https://github.com/dskarthik96/agent-council-cli/blob/main/docs/developer-reviews.md)

## Multi-agent reviews

Choose one setup command. `init` creates a configuration and refuses to overwrite an existing one. The default location is `~/.agent-council/config.yaml`.

| Provider | Setup | What you need |
| --- | --- | --- |
| Local Ollama | `agent-council init --provider ollama --model llama3.2` | Ollama running with that model installed |
| Anthropic | `agent-council init --provider anthropic` | `ANTHROPIC_API_KEY` |
| OpenAI | `agent-council init --provider openai --model gpt-4o-mini` | `OPENAI_API_KEY` |
| Compatible endpoint | [Configure a model and base URL](https://github.com/dskarthik96/agent-council-cli/blob/main/docs/configuration.md#choose-a-provider) | `COUNCIL_API_KEY` |

Supply credentials through your environment. Keep keys and private decision records out of Git. `agent-council doctor` checks configuration and credential presence. It does not test model availability.

Try a budget preview, then remove `--dry-run` for a live review.

```sh
agent-council run --dry-run --profile lean --mode debate --max-tokens 900 "How should we pilot the new support queue with one team?"
```

| Profile | Maximum reviewers | Standard output limit | Debate output limit |
| --- | ---: | ---: | ---: |
| Lean | 2 | 1,100 tokens | 1,300 tokens |
| Balanced | 3 | 4,700 tokens | 5,200 tokens |
| Deep | 4 | 8,128 tokens | 8,628 tokens |

`review` and `plan` default to lean. `run` defaults to balanced. The limits cover generated output across Council calls. Input tokens and charges are separate. Add `--stats` to a live Council command for stage usage on stderr, leaving stdout available for JSON or Markdown. [Token budgets](https://github.com/dskarthik96/agent-council-cli/blob/main/docs/profiles.md) · [Privacy and pricing](https://github.com/dskarthik96/agent-council-cli/blob/main/docs/configuration.md)

## Codex and Claude Code

**Inside your coding client**, install a project skill from the project root, reopen the project, and invoke the skill. Add `--dry-run` to inspect changes before installation.

| Client | Install | Ask in the client |
| --- | --- | --- |
| Codex | `agent-council integrate codex` | `$council review staged changes` |
| Claude Code | `agent-council integrate claude-code` | `/council preview the plan in PLAN.md` |

**From your terminal**, `--via` uses the installed client's sign-in for one opinion. No project skill or Council provider setup is needed. Council token limits do not apply. Codex skips its user configuration and Claude Code uses safe mode. Check [client limitations](https://github.com/dskarthik96/agent-council-cli/blob/main/docs/integrations.md#one-opinion-from-the-terminal) if you rely on custom endpoints.

**For MCP tools**, install the optional extra, then register the server with your chosen client.

```sh
python -m pip install --upgrade "agent-council-cli[mcp]"
agent-council integrate codex --mcp
```

Substitute `claude-code` for Claude Code. Ask the client to call `council_demo` to verify the connection. The server starts with offline tools. Provider-backed tools require explicit live setup. [Client setup and removal](https://github.com/dskarthik96/agent-council-cli/blob/main/docs/integrations.md) · [MCP reference](https://github.com/dskarthik96/agent-council-cli/blob/main/docs/mcp.md)

## Architecture

```text
Question or brief ────────────────────────────────┐
                                                  ▼
Patch or plan → Filter and number lines ──┬──→ Council
                                         │       ├─ Select specialists
                                         │       ├─ Review independently
                                         │       ├─ Challenge in debate mode
                                         │       └─ Synthesize a recommendation
                                         ├──→ One CLI opinion via --via
                                         └──→ Offline checks and budget preview
```

The strategist considers longer-term consequences, the critic challenges assumptions, the researcher identifies missing evidence, and the executor proposes practical tests. Selected specialists work in parallel. Debate adds a challenge when at least two reviewers respond. For patches and plans, Council checks final-answer citations against the numbered input.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| Command not found | Activate the environment used for installation. Run `python -m pip show agent-council-cli` to confirm its location. |
| No changes to review | Check `git status --short`. Stage new files or omit `--staged` to include unstaged tracked changes. |
| Preview shows checks but no advice | Choose `--local`, `--live` or `--via` after inspecting the input. |
| The client cannot start MCP | Run `agent-council-mcp --version` and ensure the client sees the same PATH. |
| A live review fails | Run `agent-council doctor` for Council providers. For `--via`, check the selected CLI's installation and sign-in. |

## Contribute

Found a confusing instruction, an incorrect finding, or a missing test? [Open an issue](https://github.com/dskarthik96/agent-council-cli/issues/new) with the CLI version, a minimal sanitized input, and what you expected versus what happened. A reproducible example is useful even if you cannot submit a fix.

| Where to start | A useful first contribution |
| --- | --- |
| [Examples](https://github.com/dskarthik96/agent-council-cli/tree/main/examples) | Write a fictional decision brief with a measurable outcome and a reason to reconsider. |
| [Review checks](https://github.com/dskarthik96/agent-council-cli/blob/main/tests/test_developer.py) | Add a small patch that reproduces a false positive or an overlooked file. |
| [Client setup](https://github.com/dskarthik96/agent-council-cli/blob/main/tests/test_integrations.py) | Test an existing project configuration that setup should preserve. |

### Develop from source

Fork the [repository](https://github.com/dskarthik96/agent-council-cli/fork), clone your fork, and run these commands from its root in a fresh virtual environment.

```sh
git switch -c improve-review-example
python -m pip install -e ".[mcp]"
python -m unittest discover -s tests -v
```

The tests use fixtures and temporary directories. No paid model account is required. Open a pull request against `main` with the problem, your change, and the checks you ran. See the [contributor guide](https://github.com/dskarthik96/agent-council-cli/blob/main/CONTRIBUTING.md) for the code map, focused tests, and review checklist.

[Open issues](https://github.com/dskarthik96/agent-council-cli/issues) · [Changelog](https://github.com/dskarthik96/agent-council-cli/blob/main/CHANGELOG.md) · [MIT license](https://github.com/dskarthik96/agent-council-cli/blob/main/LICENSE)
