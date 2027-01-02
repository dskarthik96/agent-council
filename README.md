# Agent Council CLI

[![PyPI version](https://img.shields.io/pypi/v/agent-council-cli.svg)](https://pypi.org/project/agent-council-cli/)

**Get a second opinion before you merge.** Review a Git diff, challenge an implementation plan or compare technical decisions. See which lines support a finding, what reviewers disagree about and what to test next.

[Release notes](https://github.com/dskarthik96/agent-council-cli/blob/main/CHANGELOG.md) · [Quick start](#quick-start) · [Review a change](#review-your-own-work) · [Install](#install) · [Architecture](#architecture) · [Connect an MCP client](#use-council-in-another-tool)

## Quick start

Install [agent-council-cli from PyPI](https://pypi.org/project/agent-council-cli/) with Python 3.10 or newer, then try a debate without an API key.

```sh
python -m pip install --upgrade agent-council-cli
agent-council demo --mode debate --markdown
```

The demo uses fixed responses and makes no network calls. The installed command is `agent-council`. The PyPI package named `agent-council` belongs to another project.

## Review your own work

**New in 2.3.0** — Preview a plan without a Git checkout, configuration or API key. This example checks for validation and rollback steps.

```sh
printf 'Deploy on Friday. Verify error rates.\n' | agent-council plan - --show-input
```

The preview flags the missing rollback keyword and shows the proposed reviewers and output budget. In a checkout with tracked changes, inspect the exact patch lines before asking a model for feedback.

```sh
agent-council review --show-input
agent-council review --staged --json
agent-council plan PLAN.md
```

For model feedback, run `agent-council init` once to create a [provider configuration](https://github.com/dskarthik96/agent-council-cli/blob/main/docs/configuration.md#choose-a-provider). Existing configurations are preserved. Choose the command that fits your setup.

```sh
agent-council review --staged --local             # installed Ollama model
agent-council plan PLAN.md --live --mode debate   # configured providers
```

Only `review` and `plan` default to offline checks. Their `--live` option can send input to external providers. Inspect it first. The [developer review guide](https://github.com/dskarthik96/agent-council-cli/blob/main/docs/developer-reviews.md) covers input limits, line citations and CI.

## Install

Use a fresh virtual environment if you previously installed the 2.2.0 GitHub wheel. On macOS or Linux, run the following commands. On Windows PowerShell, replace the activation line with `./.venv/Scripts/Activate.ps1`.

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade agent-council-cli
agent-council --version
agent-council run --profile lean --dry-run "Should we migrate this quarter?"
```

To install or upgrade with the optional MCP server, run

```sh
python -m pip install --upgrade "agent-council-cli[mcp]"
agent-council-mcp --version
```

For the default Anthropic setup, set `ANTHROPIC_API_KEY`. See [provider setup](https://github.com/dskarthik96/agent-council-cli/blob/main/docs/configuration.md) for OpenAI, compatible endpoints and Ollama. Use `agent-council doctor` to check local setup. Then try:

```sh
agent-council run --mode debate "Should we build an evaluation tool or pilot a hosted one? We have two engineers and four weeks, and the cases need to be portable."
```

## Architecture

A live review starts with a question or decision brief. The CLI and MCP server use the same council engine. The leader chooses reviewers, collects their independent opinions and writes the recommendation.

```text
             CLI or MCP client
                     |
                     v
          Leader selects reviewers
                     |
                     v
           +--------------------+
Context -->| Selected reviewers |  Project notes and history
           | work in parallel   |  are shared when available.
           +--------------------+
                     |
               Perspectives
                /        \
         Standard        Debate
             |              |
             |       Challenge pass
             |              |
             +-------+------+
                     v
            Leader synthesizes
                     |
                     v
       Recommendation and next step
```

| Specialist | Question it answers |
| --- | --- |
| Strategist | What happens if we stick with this choice for a year? |
| Critic | Which assumption could overturn the recommendation? |
| Researcher | What does the available evidence support, and what is missing? |
| Executor | What can we try first, and what could block it? |

With the default balanced profile, the router selects up to three specialists. Each sees the same context without seeing the others’ answers. **Standard** sends their responses straight to synthesis. **Debate** adds one challenge pass when at least two specialists respond. That gives balanced reviews a maximum of five or six model calls respectively.

For example, `agent-council run --profile lean --mode debate "Should we migrate this quarter?"` selects the executor and critic with the default configuration. The executor can propose a rollout, the critic can question rollback readiness, and the challenge can identify a test that would settle the disagreement.

Use `agent-council interactive` to carry context across questions. For a code walkthrough, start with [runtime setup](https://github.com/dskarthik96/agent-council-cli/blob/main/agent_council/runtime.py), then follow the [leader](https://github.com/dskarthik96/agent-council-cli/blob/main/agent_council/leader/agent.py) and [specialist roles](https://github.com/dskarthik96/agent-council-cli/tree/main/agent_council/skills).

## Why I built Agent Council

I built Council because the first plausible answer to a hard decision often leaves me with the same question: what am I missing? On an AI platform project, I might be deciding whether to pilot shared GPU scheduling with one team or three. I want someone to ask whether onboarding problems will muddy the results and what we could measure before expanding.

Council gives me a repeatable way to get those perspectives. Specialists first form independent opinions, an optional challenge tests a weak assumption, and the Council turns those inputs into a recommendation I can question. I want to leave a review knowing what I would try next and what evidence would change my mind. I’m testing where this helps more than a single well-prompted model.

Use Council for build-versus-buy decisions, rollout planning, and technical trade-offs where you can name the options, constraints, and what success looks like.

## What changes when you use Council?

**Prompt:** Should two engineers with four weeks build an LLM evaluation tool or trial a hosted one? They need to export ten evaluation cases and reproduce their scores.

| Approach | Illustrative reply |
| --- | --- |
| One model | Trial a hosted tool first. Compare vendors on setup time and export support. |
| Agent Council | Trial one hosted tool for a week. Continue only if a second engineer can reproduce all ten scores from the export. If the cases export but their graders do not, build the smallest internal scoring layer needed. |

The Council reply turns a general concern about portability into a test. These are written examples, and comparative performance is still being evaluated. See the full replies and specialist perspectives for [build versus buy](https://github.com/dskarthik96/agent-council-cli/blob/main/examples/replies/build-or-buy.md) and [a GPU scheduling rollout](https://github.com/dskarthik96/agent-council-cli/blob/main/examples/replies/rollout-review.md).

## Control output tokens

Choose a profile for a one-shot `run`. Preview the plan offline without a key or a running model.

```sh
agent-council run --profile lean --dry-run "Should we migrate this quarter?"
agent-council run --profile lean --mode debate --max-tokens 900 --stats --json "Should we migrate this quarter?"
```

| Profile | Routing | Reviewers | Output per reviewer | Synthesis | Standard maximum | Debate maximum |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| lean | Rules | 2 | 300 | 500 | 1,100 | 1,300 |
| balanced (default) | Model | 3 | 1,024 | 1,500 | 4,700 | 5,200 |
| deep | Model | 4 | 1,500 | 2,000 | 8,128 | 8,628 |

Lean skips the routing call. Deep allows a fourth specialist. These are generated-token ceilings with enough configured reviewers. Actual usage and cost depend on the question, model and responses.

Use `--max-tokens` to lower the ceiling and `--stats` to write usage to stderr. See the [profile guide](https://github.com/dskarthik96/agent-council-cli/blob/main/docs/profiles.md) for a worked budget, script examples and minimum limits. These flags apply to `run`, `review` and `plan`.

## Work through a decision

Run these examples from a [source checkout](#develop-from-source).

```sh
agent-council workbench frame examples/build-or-buy.json
agent-council workbench review examples/build-or-buy.json --method debate
```

Frame validates a brief and asks one follow-up if an important field is empty. It runs offline. A live review can use a single-model baseline, standard Council, or debate. You can compare the three using the same brief, record the choice you actually made, and revisit it when evidence changes. See the [Workbench walkthrough](https://github.com/dskarthik96/agent-council-cli/blob/main/docs/workbench.md) for the offline record and revisit commands and the cost of a live comparison.

## Use Council in another tool

| Use case | Entry point |
| --- | --- |
| Call Council from a script | `agent-council run --json "Your question"`. The output contains the decision, perspectives, optional challenge, failures, and usage. |
| Share a readable result | `agent-council run --markdown "Your question"`. Export a saved human decision with `workbench show decision.json --markdown`. |
| Invoke Council in a Claude Code project | Install the CLI and make the bundled [Council skill](https://github.com/dskarthik96/agent-council-cli/blob/main/.claude/skills/council/SKILL.md) available to your project. Then use `/council`. |
| Make Council discoverable to Codex, Claude Code, or another MCP client | Follow the [local MCP setup guide](https://github.com/dskarthik96/agent-council-cli/blob/main/docs/mcp.md). The server exposes an offline demo and framing tool, plus opt-in live reviews. |

The leader and specialists can use different providers. Your question and configured project context may be sent to the providers used. Live calls can incur charges. The MCP server starts with live tools disabled. Review the [configuration and privacy guide](https://github.com/dskarthik96/agent-council-cli/blob/main/docs/configuration.md) before enabling live calls with private context.

## Develop from source

```sh
git clone https://github.com/dskarthik96/agent-council-cli.git
cd agent-council-cli
python -m pip install -e ".[mcp]"
python -m unittest discover -s tests -v
```

For an existing checkout of the upstream repository, update its remote with `git remote set-url origin https://github.com/dskarthik96/agent-council-cli.git`. If you use a fork, update the upstream remote instead.

## Repository map

| Path | Contents |
| --- | --- |
| [agent_council/](https://github.com/dskarthik96/agent-council-cli/tree/main/agent_council/) | CLI, decision engine, Workbench, specialist roles, and MCP server |
| [examples/](https://github.com/dskarthik96/agent-council-cli/tree/main/examples/) | Sample briefs, fictional evidence, and illustrative replies |
| [docs/](https://github.com/dskarthik96/agent-council-cli/tree/main/docs/) | Setup, Workbench walkthrough, and pilot evaluation plan |
| [tests/](https://github.com/dskarthik96/agent-council-cli/tree/main/tests/) | Decision flow, CLI, and MCP integration tests |

GitHub Actions runs the tests and exercises the installed wheel. Report bugs in [GitHub Issues](https://github.com/dskarthik96/agent-council-cli/issues), with a minimal example and credentials redacted. [MIT license](https://github.com/dskarthik96/agent-council-cli/blob/main/LICENSE).

Maintainers can follow the [PyPI release guide](https://github.com/dskarthik96/agent-council-cli/blob/main/docs/publishing.md).
