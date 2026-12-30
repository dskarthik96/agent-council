# Agent Council 2.0

A Python CLI for decisions worth a second opinion. A router selects specialist agents, the specialists answer independently in parallel, and a leader synthesizes a recommendation.

## Install and try

Python 3.10 or newer. Install into a virtual environment:

```sh
git clone https://github.com/dskarthik96/agent-council.git
cd agent-council
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
agent-council demo --mode debate
```

The demo uses fictional responses and makes no network calls. To try it directly from a checkout without installing dependencies, run `python3 run.py --demo`.

## Make a real decision

Set `ANTHROPIC_API_KEY` in your environment, then run:

```sh
agent-council doctor
agent-council run "Should our team build or buy its first evaluation tool?"
agent-council run --mode debate --json "What would change that recommendation?"
agent-council interactive
```

Each one-shot run starts a new session. Use interactive mode for follow-up questions that need prior context. The installed command reads `~/.agent-council/config.yaml` if present and otherwise uses the bundled defaults. For custom roles, copy the sample `config.yaml` and pass `--config path/to/config.yaml` before the subcommand. Relative knowledge and memory paths resolve against that config's directory. The checkout command `python run.py` uses the repository configuration, and `bash council.sh --setup` opens the checkout's configuration wizard.

## Standard and debate modes

| Mode | Decision process | Maximum model calls per one-shot run |
| --- | --- | --- |
| Standard | Route → up to three independent opinions → decision | 5 |
| Debate | Route → up to three independent opinions → one challenge → decision | 6 |

Debate looks for the strongest disagreement or shared weak assumption, then asks what evidence could settle it. It adds only one challenge call, and only when at least two specialists respond. The final answer gives a recommendation, the strongest objection, assumptions, and a next step. If some stages fail, the result records failures and uses the opinions that arrived. If all specialists fail or synthesis fails, the CLI exits with an error.

Live calls use Anthropic by default. Configured Ollama models can handle routing and selected specialist calls. Final synthesis and interactive history compression use Anthropic. Usage reports sum tokens returned by the decision stages and exclude interactive memory compression and failed calls with unavailable usage.

## Use from an agent

The bundled [Claude Code skill](.claude/skills/council/SKILL.md) invokes the same installed CLI. With the skill visible in your Claude Code project, use `/council` and give it a decision to review.

For other integrations, `run --json` emits a single versioned JSON object on stdout. It includes the selected and successful specialists, their opinions, the challenge if available, the final decision, stage failures, and reported usage. `demo --json` returns the same shape with a demo marker. Integrations can test against the offline fixture before making live calls.

## Develop

- [CLI and setup](agent_council/cli.py)
- [Routing, challenge, and synthesis](agent_council/leader/agent.py)
- [Specialist roles](agent_council/skills/)
- [Tests](tests/)

Run `python3 -m unittest discover -s tests -v`. Pull requests run those tests and exercise an installed wheel. MIT licensed.
