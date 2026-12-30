# Agent Council

Agent Council helps you stress-test a decision. It sends your question to relevant specialists in parallel, then produces one recommendation with the strongest objection, the assumptions that matter, and a next step.

Use it when you have a real trade-off: build or buy a tool, ship a feature now or run a pilot, or choose between two technical designs. Include the options, constraints, and what success looks like. The Council works from the information you provide and any knowledge files you configure.

[View the v2.0.0 release](https://github.com/dskarthik96/agent-council/releases/tag/v2.0.0)

## Try it without an API key

With Python 3.10 or newer:

```sh
git clone --branch v2.0.0 https://github.com/dskarthik96/agent-council.git
cd agent-council
python3 run.py demo --mode debate
```

The demo uses fixed responses and makes no network calls. It walks through whether a small team should build or buy an evaluation tool. The strategist suggests starting with a hosted trial, the critic raises portability, and the challenge asks whether the test cases can be exported intact.

## Install and run a live review

From the checkout, create a virtual environment:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
agent-council --version
```

On Windows PowerShell, activate the environment with `.\.venv\Scripts\Activate.ps1`. Set `ANTHROPIC_API_KEY` in your environment, then run:

```sh
agent-council doctor
agent-council run --mode debate "We have two engineers and four weeks. Should we build an internal evaluation tool or trial a hosted one? Portability matters more than customization."
```

`doctor` checks local configuration and whether a key is set. A live run verifies provider access. If you want a follow-up to retain prior decisions, use `agent-council interactive`. Each `run` command starts a fresh session.

## Choose how much scrutiny you need

| Mode | When to use it | Maximum calls per one-shot run |
| --- | --- | --- |
| Standard | You want an initial recommendation and independent perspectives. | 5 |
| Debate | The decision is hard to reverse, or you want the strongest objection and a way to test it. | 6 |

The router picks up to three specialists. The strategist looks at longer-term trade-offs, the critic challenges assumptions, the researcher identifies gaps in the evidence, and the executor turns the decision into next steps. Debate mode adds one challenge pass if at least two specialists respond. If a specialist fails, the Council can continue with the responses it received and reports the failed stage. If no specialist responds or the final synthesis fails, the command exits with an error.

## Use it from Claude Code or a script

The repository includes a [Claude Code skill](.claude/skills/council/SKILL.md). With the CLI installed and this skill available in your Claude Code project, invoke `/council` and give it a decision to review.

Integrations can start with the offline fixture:

```sh
agent-council demo --mode debate --json
agent-council run --mode debate --json "Should we pilot the hosted tool with one team?"
```

JSON mode writes one object to stdout. Read `decision.text` for the recommendation, `perspectives` for the specialist responses, `challenge` for the optional review, and `failures` and `usage` for diagnostics. A `null` challenge means no challenge response was available. Use `schema_version` when integrating and check the exit code before parsing.

## Configure roles and project knowledge

- The installed CLI uses `~/.agent-council/config.yaml` if it exists, or bundled defaults otherwise. Copy [the sample config](config.yaml) to customize specialists, model choices, or knowledge and memory paths.
- To use a project-specific config, place `--config path/to/config.yaml` before the subcommand. Relative knowledge and memory paths resolve against that config’s directory.
- Add Markdown notes to the configured knowledge folder to make relevant snippets available to specialists. The source-checkout launcher uses the repository configuration, and `bash council.sh --setup` opens its configuration wizard.

## Model access, cost, and data

Live runs use Anthropic for synthesis. Ollama can handle routing and eligible specialist calls when configured. Live provider charges depend on model choice and usage. Reported token totals cover the decision stages where usage is available and exclude interactive history compression. With live cloud models, your question and relevant configured context can be sent to the provider. Use the offline demo if you only want to explore the workflow.

## Develop

Run `python3 -m unittest discover -s tests -v`. Pull requests run these tests and verify the packaged CLI from an installed wheel outside the checkout. Start with the [CLI](agent_council/cli.py), [decision flow](agent_council/leader/agent.py), or [specialist roles](agent_council/skills/). [MIT license](LICENSE).
