# Agent Council CLI

[![PyPI version](https://img.shields.io/pypi/v/agent-council-cli.svg)](https://pypi.org/project/agent-council-cli/)
[![CI](https://github.com/dskarthik96/agent-council-cli/actions/workflows/ci.yml/badge.svg)](https://github.com/dskarthik96/agent-council-cli/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](https://github.com/dskarthik96/agent-council-cli/blob/main/LICENSE)

**Get a second opinion before you commit to a plan, a code change, or a decision.** Agent Council is a Python CLI that lets you inspect the input, compare independent reviews, and record what would make you change course.

[Install](#install) · [Quick start](#quick-start) · [Payment retry example](#could-a-retry-charge-a-customer-twice) · [Choose a workflow](#choose-a-workflow) · [Codex and Claude Code](#codex-and-claude-code) · [Architecture](#architecture) · [Contribute](#contribute)

## Try the 2.7.0rc1 candidate

The stable PyPI install below provides v2.5.0. To try the combined release in a separate virtual environment, run these commands from the candidate checkout.

```sh
python -m pip install '.[mcp,tui]'
agent-council --version
agent-council review --base main --file-by-file --compact
```

Run the last command on a branch with commits ahead of main. It previews the review offline. New to Council? Start with [payment retries](#could-a-retry-charge-a-customer-twice). You can also [set up Cursor or Gemini CLI](docs/integrations.md), [configure Gemini or OpenRouter](docs/configuration.md), or [help validate the candidate](docs/v2.7-candidate.md). Live review quality and developer pilot results are still pending.

## Why Agent Council exists

A plan can sound convincing and still leave out the one thing that matters when it fails. If an AI assistant wrote your rollout plan, asking it to polish the plan again may leave the same assumption unchallenged.

Consider a change that moves customer records to a new database. The plan says to roll back the application if errors rise. **What happens to records written after the switch?** An independent reviewer might spot that the old database will be missing those writes. Before launch, create a test record after cutover, rehearse the rollback, and check that the record survives.

Use Council when a missed assumption could change what you do next. For a small edit, an offline check or one opinion may be enough. For a hard-to-reverse change, ask specialists to review it independently, challenge their conclusions, and name a test that would settle the disagreement. You can save the decision and revisit it when evidence arrives.

## Install

You'll need **Python 3.10 or newer**. You can install from [PyPI](https://pypi.org/project/agent-council-cli/) without cloning this repository.

### 1. Check Python before creating a virtual environment

Run `python3 --version` on macOS or Linux, or `py -3 --version` in Windows PowerShell. If you already have an active virtual environment, run `python --version` inside it instead.

**If the version is below 3.10, stop here.** On macOS, `python3` can point to Apple’s Python 3.9 even when a newer version is installed. Follow [Fix an incompatible Python version](#fix-an-incompatible-python-version) below.

If your active environment already uses Python 3.10 or newer, skip to step 2. Otherwise, create a new environment in a folder without an existing `.venv`.

**macOS or Linux**

```sh
python3 -m venv .venv
source .venv/bin/activate
```

**Windows PowerShell**

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 2. Install and check the version

In the same terminal, run `python --version` again after activation. Confirm it reports **3.10 or newer** before installing. Install **`agent-council-cli`** and run **`agent-council`**. The PyPI package named `agent-council` belongs to a different project.

```sh
python -m pip install --upgrade agent-council-cli
agent-council --version
```

![Terminal showing pip installation followed by a successful version check reporting agent-council 2.5.0](https://raw.githubusercontent.com/dskarthik96/agent-council-cli/main/docs/images/install.png)

If you see `agent-council` followed by a version number, you're ready. Your version may be newer than the example. If the command is missing, reactivate the environment from step 1 in your current terminal.

[Download the wheel or source archive](https://pypi.org/project/agent-council-cli/#files) · [Release notes](https://github.com/dskarthik96/agent-council-cli/releases) · [Build from source](#develop-from-source)

## Quick start

**Could a retry charge a customer twice?** Run the offline payment demo to see how Council turns a risky rollout into a testable decision. It uses a fixed fictional result and needs no account, API key or payment gateway.

```sh
agent-council demo
```

![Payment retry demo showing a rollout hold, the risk of duplicate charges and a sandbox test](https://raw.githubusercontent.com/dskarthik96/agent-council-cli/f33c685f8ab2ca9d93aff35fbfa7ed2d06a9b979/docs/images/demo.png)

Use `agent-council demo --mode debate` to see the challenge, or [turn this review into an implementation checklist](#could-a-retry-charge-a-customer-twice).

## Get your first real review · 2.7.0rc1

Install from the v2.7.0rc1 checkout with `python -m pip install '.[tui]'` in a Python 3.10+ environment. Then open the project you want to review and run **`agent-council setup`**. It checks client sign-in, local Ollama models and provider key presence, then recommends a preview and one real review command for your Git state. Use `setup --check` to skip the prompts. Neither command sends a patch to a model.

For a committed feature branch with a signed-in Codex CLI, start here. Replace `main` with your actual base, such as `origin/main`.

```sh
agent-council review --base main --via codex --dry-run --show-input
```

Check the filtered lines first. The following command sends them to Codex as **one external opinion** using its account and may incur charges.

```sh
agent-council review --base main --via codex
```

Use `--via claude-code` for Claude Code. For a multi-reviewer Council use `--local` with Ollama or `--live` with configured providers instead. Check [Git scope and budget controls](https://github.com/dskarthik96/agent-council-cli/blob/main/docs/developer-reviews.md) before sharing private changes.

## Guided terminal review · 2.7.0rc1

From the v2.7.0rc1 source checkout in an active Python 3.10+ environment, run

```sh
python -m pip install '.[tui]'
agent-council tui
```

Press **1** to explore the offline payment retry sample. Press **c** to check the proposed review, then **Shift+S** to simulate it. Press **j** and enter **3** to inspect the cited retry rule. The sample needs no account and sends nothing.

Choose **5** for a committed branch or **6** for a commit. Press **b** to pick a file, **a** to switch between Council, Codex and Claude Code, or **k** to set Council risk. Check recipients and output limits before **Shift+S**, which sends real input and may incur charges. **Enter** on the confirmation screen backs out. [Keyboard guide and safety limits](https://github.com/dskarthik96/agent-council-cli/blob/main/docs/v2.6/guide.md)

### Could a retry charge a customer twice?

Imagine your coding assistant has added automatic retries to checkout. Before you open a pull request, review the [rollout plan](https://github.com/dskarthik96/agent-council-cli/blob/main/examples/payment-retries.md). If the gateway charged the card but its response got lost, retrying could charge the customer again. A higher checkout completion rate would hide that problem.

Try the **v2.7.0rc1 offline example** from the development install above. No keys or payment gateway required.

```sh
agent-council demo --json > payment-review.json
agent-council decision payment-review.json
agent-council decision payment-review.json --view tree
agent-council decision payment-review.json --view handoff --markdown > payment-tasks.md
```

**Decision** — Hold the rollout until a sandbox test proves that retries preserve one charge per payment attempt. Verify which key the gateway uses to identify retries.

```text
Drop the response after a successful charge. Retry twice.
├─ One charge and one paid order → Consider a monitored 5% pilot.
└─ Duplicate or uncertain result → Disable retries and reconcile.
```

Open `payment-tasks.md` with your coding assistant to turn the finding into an implementation task and regression test. Review the resulting patch with `agent-council review --staged --show-input`. The demo proposes a test. Your team runs it and verifies the outcome.

Prefer the terminal UI? Choose **1**, press **c**, then **Shift+S** to simulate. Press **v** to cycle through decision, tree, handoff and full report. Press **e** to export the current view. [Follow the complete walkthrough](https://github.com/dskarthik96/agent-council-cli/blob/main/docs/payment-retries.md) · [See the generated handoff](https://github.com/dskarthik96/agent-council-cli/blob/main/examples/replies/payment-handoff.md)

## Choose a workflow

| What you have | Start here | What you get without a model call |
| --- | --- | --- |
| A question | `agent-council run --dry-run "Should we pilot with one team or three?"` | Proposed routing and token limits |
| Two or more options | `agent-council workbench frame brief.json` | A validated brief and a follow-up if information is missing |
| A written plan | `agent-council plan PLAN.md --show-input` | Numbered text and checks for validation and rollback terms |
| A committed feature branch | `agent-council review --base main` | Changes since the merge base, excluding working edits |
| A large branch | `agent-council review --base main --file-by-file` | Separate previews and combined call and token ceilings |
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

For example, if only 87 of 100 tickets received a reply within four hours, the pilot missed its 90% target. That meets the trigger you recorded. Before expanding, check where the 13 late tickets waited and whether the new queue caused the delay.

### Is another review worth it?

After [provider setup](#multi-agent-reviews), use the same `brief.json` to compare a single model, standard Council, and debate. This optional command makes **three live reviews with up to 12 model calls**. It may incur charges.

```sh
agent-council workbench compare brief.json > comparison.json
```

In `comparison.json`, open `reviews.single`, `reviews.standard`, and `reviews.debate`. Each successful review includes `result.decision.text`, `result.usage`, `result.failures`, and `elapsed_seconds`. A failed review has an `error` field.

Read the recommendations before comparing the methods. Did an extra reviewer uncover a risk you could verify, change your choice, or suggest a better test? Compare that benefit with the elapsed time, token usage, and failed stages in the [Workbench results](https://github.com/dskarthik96/agent-council-cli/blob/main/docs/workbench.md#live-comparison). If the extra reviews repeat the first answer, use the simpler method next time.

### How much review does this need?

With **v2.5.0**, you can preview which profile Council would choose and compare the cost of reviewing the same decision three ways. Try the support queue brief above. Both commands run offline.

```sh
agent-council brief brief.json --profile adaptive --dry-run
agent-council benchmark run brief.json --max-tokens 1200
```

The first command selects **balanced** for this brief and explains why. The second previews lean, balanced and deep. With the bundled configuration, the three reviews together allow up to **14 calls and 3,500 generated tokens**. Input tokens are separate.

To find out whether extra reviewers catch a risk you missed, [run a blinded benchmark](https://github.com/dskarthik96/agent-council-cli/blob/main/docs/benchmark.md). Live trials require `--live` and a new `--output` directory and may incur charges. Grade the shuffled answers before opening the results. Council reuses the chosen profile’s answer to evaluate adaptive routing without a fourth review.

## Review a plan or patch

From a Git checkout, inspect changes before sharing them. Choose the scope you need.

```sh
agent-council review --show-input
agent-council review --staged --json
agent-council review --commit HEAD
agent-council review --base origin/main --risk high src/
agent-council review src/ tests/ --show-input
```

Generated artifacts and common lockfiles are listed separately. Use `--include-generated` to inspect them. For large changes, `--file-by-file` previews each file independently. A single oversized file still needs a smaller patch. Review locations such as `src/profile.py:12 (new)` are mapped from cited diff lines. Verify the finding yourself.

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
| Adaptive (opt-in) | Depends on selected profile | Uses selected limit | Uses selected limit |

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
| No input after committing | Use `review --base main` for a branch or `review --commit HEAD` for one commit. |
| A live review fails | Run `agent-council doctor` for Council providers. For `--via`, run `agent-council setup --check`. Sign-in may succeed even if the client cannot write temporary state. |

### Fix an incompatible Python version

If pip reports either error below, check the interpreter in the terminal where installation failed.

```text
ERROR: Could not find a version that satisfies the requirement agent-council-cli (from versions: none)
ERROR: No matching distribution found for agent-council-cli
```

```sh
python --version
python -m pip --version
```

**Python 3.9 or older** cannot install this package. Upgrading pip alone won’t change the interpreter in an existing environment. If installation failed, `zsh: command not found: agent-council` is an expected follow-up.

**On macOS**, run `deactivate` if a virtual environment is active. Check for another interpreter with `which -a python3 python3.14`. If needed, [install Python for macOS](https://www.python.org/downloads/macos/) and open a new terminal.

The example below uses Python 3.14. Replace `python3.14` with your installed Python 3.10+ command or its full path, such as `/opt/homebrew/bin/python3.14` on Apple silicon. Choose a fresh directory name so your existing `.venv` stays intact.

```sh
python3.14 --version
python3.14 -m venv .venv-agent-council
source .venv-agent-council/bin/activate
python --version
python -m pip install --upgrade agent-council-cli
agent-council --version
agent-council demo --mode debate
```

In a new terminal, return to the same folder and run `source .venv-agent-council/bin/activate` again.

**Already on Python 3.10 or newer?** Check the package spelling and whether your configured package index carries [agent-council-cli](https://pypi.org/project/agent-council-cli/). If installation succeeded but the command is missing, run `python -m pip show agent-council-cli` in the active environment to confirm where it was installed.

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
