# Agent Council CLI

[![PyPI version](https://img.shields.io/pypi/v/agent-council-cli.svg)](https://pypi.org/project/agent-council-cli/)

**Get a second opinion before you merge.** Give Council a Git diff or implementation plan. Ask Codex or Claude Code to review it, or compare independent specialist opinions. See which lines support a finding and what to test next.

[Quick start](#quick-start) · [Codex and Claude Code](#codex-and-claude-code) · [Multi-agent reviews](#multi-agent-reviews) · [Architecture](#architecture) · [Changelog](https://github.com/dskarthik96/agent-council-cli/blob/main/CHANGELOG.md)

## Quick start

Use Python 3.10 or newer in a virtual environment. The package is `agent-council-cli` and the command is `agent-council`.

```sh
python -m pip install --upgrade agent-council-cli
agent-council --version
printf 'Deploy on Friday. Verify error rates.\n' | agent-council plan - --show-input
```

The preview flags a missing rollback keyword. It shows the input, proposed reviewers and token budget without calling a model. To see a complete example with fictional responses, run `agent-council demo --mode debate --markdown`.

**New in [2.4.0](https://github.com/dskarthik96/agent-council-cli/releases/tag/v2.4.0)** — Install a project skill for Codex or Claude Code, request a single CLI review with `--via`, or pass patch and plan text through MCP. Existing Council configurations still work. Try the following preview without signing in or installing a coding client.

```sh
printf 'Deploy on Friday. Verify error rates.\n' | agent-council plan - --via codex --dry-run --show-input
```

## Choose a review

| I want to… | Command | What runs |
| --- | --- | --- |
| Inspect the patch first | `agent-council review --show-input` | Offline checks |
| Get a second opinion on staged work | `agent-council review --staged --via codex` | One Codex CLI review |
| Challenge a plan | `agent-council plan PLAN.md --via claude-code` | One Claude Code review |
| Keep model calls on my computer | `agent-council review --local` | Council with local Ollama |
| Compare perspectives and challenge assumptions | `agent-council plan PLAN.md --live --mode debate` | Council with configured providers |

`review` includes staged and unstaged tracked changes against HEAD. Stage new files to include them. Narrow the diff with `agent-council review src/ tests/` or pipe a patch to `agent-council review --stdin`. Plans accept a file or `-` for stdin.

**Check what you share.** Plain `review` and `plan` stay offline. Adding `--via` or `--live` can send input to an external service and incur charges. Preview the same scope with `--dry-run --show-input` first. Credential checks and file exclusions are best effort. [Input limits and privacy](https://github.com/dskarthik96/agent-council-cli/blob/main/docs/developer-reviews.md)

## Codex and Claude Code

### Use Council inside your client

Run the matching command from the project root. It installs a project skill without changing your global settings.

| Client | Install | Ask in the client |
| --- | --- | --- |
| Codex | `agent-council integrate codex` | `$council review staged changes` |
| Claude Code | `agent-council integrate claude-code` | `/council review PLAN.md` |

Reopen the project and make sure the client can find `agent-council` on its PATH. Add `--dry-run` to preview file changes. To register the optional MCP server too, install the extra and include `--mcp`.

```sh
python -m pip install --upgrade "agent-council-cli[mcp]"
agent-council integrate codex --mcp
```

The server offers an offline demo, brief framing and text previews by default. Provider-backed tools require explicit setup. [Client setup, verification and removal](https://github.com/dskarthik96/agent-council-cli/blob/main/docs/integrations.md) · [MCP reference](https://github.com/dskarthik96/agent-council-cli/blob/main/docs/mcp.md)

### Ask an installed client from the terminal

```sh
agent-council review --staged --via codex --dry-run --show-input
agent-council review --staged --via codex --json
agent-council plan PLAN.md --via claude-code
```

This path uses the installed CLI and its authentication. It needs neither Council provider setup nor an installed skill. Each command with `--via` requests **one opinion** unless you add `--dry-run`. Client settings and billing differ from Council profiles. Codex skips its user configuration and Claude Code uses safe mode. Check the [client limitations](https://github.com/dskarthik96/agent-council-cli/blob/main/docs/integrations.md#one-opinion-from-the-terminal) before using a custom endpoint.

## Multi-agent reviews

Run `agent-council init` once to create a configuration, or choose a [provider explicitly](https://github.com/dskarthik96/agent-council-cli/blob/main/docs/configuration.md). Council supports Anthropic, OpenAI, compatible endpoints and Ollama. Existing config files are preserved.

```sh
agent-council init
agent-council doctor
agent-council review --staged --live --mode debate --max-tokens 900 --stats --json
```

For example, on a deployment plan, the executor might suggest a phased rollout while the critic points out that rollback depends on an untested restore. A useful next step would be to restore a backup in staging and measure recovery time before expanding the rollout.

For patches and plans, `references.matched` maps final-answer citations such as `[L12]` to lines in the numbered input. `references.unknown` lists nonexistent line numbers. Verify the reasoning yourself, even when the line exists. Check `failures` for missing reviewers.

### Control output tokens

| Profile | Reviewers | Standard ceiling | Debate ceiling |
| --- | ---: | ---: | ---: |
| Lean | Up to 2 | 1,100 | 1,300 |
| Balanced | Up to 3 | 4,700 | 5,200 |
| Deep | Up to 4 | 8,128 | 8,628 |

`review` and `plan` default to lean. `run` defaults to balanced and calls providers unless you pass `--dry-run`. The ceilings cover generated output across the Council. Input tokens and charges are separate. Use `--stats` for per-stage usage on stderr. [Budget examples](https://github.com/dskarthik96/agent-council-cli/blob/main/docs/profiles.md)

## Architecture

```text
  Git patch or plan text
           |
    Filter and number lines
           |
           +-- Preview ------> Local checks and proposed budget
           |
           +-- Via CLI ------> Codex or Claude Code ----+
           |                                           |
           +-- Council -----> Select specialists       |
                                     |                 |
                             Independent reviews       |
                                     |                 |
                             Optional challenge        |
                                     |                 |
                             Leader synthesis ---------+
                                                       |
                                             Match cited lines
                                                       |
                                             Text, Markdown or JSON
```

The strategist considers longer-term consequences, the critic challenges assumptions, the researcher identifies evidence gaps and the executor proposes practical tests. Selected specialists work in parallel. Debate adds one challenge when at least two reviewers respond. MCP clients can submit text directly for a preview or an enabled Council review.

## Compare and revisit decisions

For a question without a patch, try `agent-council run --dry-run "Should we build or buy?"`. Remove `--dry-run` for live advice. For a longer decision, use the [Decision Workbench](https://github.com/dskarthik96/agent-council-cli/blob/main/docs/workbench.md) to compare options, record a choice and revisit it with new evidence.

From a source checkout, try `agent-council workbench frame examples/build-or-buy.json` offline. See the [build versus buy](https://github.com/dskarthik96/agent-council-cli/blob/main/examples/replies/build-or-buy.md) and [rollout](https://github.com/dskarthik96/agent-council-cli/blob/main/examples/replies/rollout-review.md) examples.

## Develop from source

```sh
git clone https://github.com/dskarthik96/agent-council-cli.git
cd agent-council-cli
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[mcp]"
python -m unittest discover -s tests -v
```

In Windows PowerShell, activate with `.\.venv\Scripts\Activate.ps1`. Report issues with a small example and private data removed.

[Issues](https://github.com/dskarthik96/agent-council-cli/issues) · [Publishing](https://github.com/dskarthik96/agent-council-cli/blob/main/docs/publishing.md) · [MIT license](https://github.com/dskarthik96/agent-council-cli/blob/main/LICENSE)
