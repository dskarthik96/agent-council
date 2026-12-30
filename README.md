# Agent Council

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

The Council reply turns a general concern about portability into a test. These are written examples, and comparative performance is still being evaluated. See the full replies and specialist perspectives for [build versus buy](examples/replies/build-or-buy.md) and [a GPU scheduling rollout](examples/replies/rollout-review.md).

## Try it without an API key

With Python 3.10 or newer, clone this development branch and run the offline demo:

```sh
git clone --branch feature/decision-workbench https://github.com/dskarthik96/agent-council.git
cd agent-council
python3 run.py demo --mode debate --markdown
```

The demo uses fixed example responses and makes no network calls.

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

## Decision briefs and Markdown records

```sh
agent-council brief examples/build-or-buy.json --preview
agent-council demo --mode debate --markdown
agent-council brief examples/rollout-review.json --mode debate > decision.md
```

Preview validates the input without calling a model. The last command uses live models and writes a Markdown record with the options, constraints, recommendation, and challenge if one ran. Use `--json` for automation or `agent-council run --markdown "Your decision"` for an unstructured question.

See the [decision review plan](docs/decision-review-plan.md) for the pilot, evidence handling, and comparison with a single-model baseline.

## Experimental Decision Workbench

This branch adds `workbench frame`, `review`, `record`, and `revisit`. It also adds `compare` to run the same brief through one model, standard Council, and debate Council. Start with the [offline walkthrough](docs/workbench.md) to frame a decision, save your own choice, and preview what new evidence would go into a revisit.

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

## Connect an MCP client

Agent Council v2.1 can run as a local **stdio MCP server**. Your client launches the server as a subprocess. No HTTP server or hosted account is required.

Install the optional MCP dependencies from the checkout:

```sh
python -m pip install '.[mcp]'
agent-council-mcp --version
```

Use the absolute path to the installed `agent-council-mcp` executable in your client config. On macOS or Linux, use `command -v agent-council-mcp` with the virtual environment active. On Windows, use `(Get-Command agent-council-mcp).Source` in PowerShell.

### Configure your client

**Codex CLI**

```sh
codex mcp add agent-council -- /absolute/path/to/.venv/bin/agent-council-mcp
codex mcp list
```

**Claude Code**

```sh
claude mcp add --transport stdio agent-council -- /absolute/path/to/.venv/bin/agent-council-mcp
claude mcp list
```

For clients that accept an `mcpServers` JSON config, use this entry:

```json
{
  "mcpServers": {
    "agent-council": {
      "command": "/absolute/path/to/.venv/bin/agent-council-mcp",
      "args": []
    }
  }
}
```

See the [Codex MCP guide](https://developers.openai.com/codex/mcp) and [Claude Code MCP guide](https://code.claude.com/docs/en/mcp) for client-specific configuration.

### Try the tools

| Tool | Input | Behavior |
| --- | --- | --- |
| `council_demo` | Optional `mode` of `standard` or `debate` | Always available. Returns a fictional example without a model call. |
| `council_frame` | Structured brief | Always available. Validates a brief and suggests a follow-up without calling a model. |
| `council_brief_review` | Structured brief and optional `method` | With `--enable-live`, runs one Workbench review. |
| `council_review` | `question` and optional `mode` | Available with `--enable-live`. Starts a fresh decision review using your local configuration and provider credentials. |

Start by asking your client to call `council_demo` in debate mode and summarize the recommendation and objection. Responses use the same structured output as the CLI's JSON mode, including the decision, specialist perspectives, challenge, stage failures, and reported usage.

To enable live reviews, append `--enable-live` to the stdio launch command **after** the executable, or put it in the JSON `args` array. Set `ANTHROPIC_API_KEY` in the client process environment or your local Council `.env`. You can also pass `--config /absolute/path/to/config.yaml` for a specific project. Live reviews may incur provider charges and send the question and configured context to the models used. The server accepts one live review at a time and defaults to standard mode.

### Troubleshooting and support

- **The client cannot start the server.** Verify the absolute executable path and run `agent-council-mcp --version` in that environment. If the MCP dependency is missing, reinstall using the `.[mcp]` extra. A server launched directly in a terminal waits for MCP messages on stdin.
- **Only the demo appears.** Add `--enable-live` to the server arguments and reload the client.
- **The demo works, but live reviews fail.** Run `agent-council doctor` with the same virtual environment and config. Then test one live CLI call to verify that the provider accepts the key and model. A GUI client may need its own environment configuration if it was launched separately from your shell.
- **Something still fails.** [Open a GitHub issue](https://github.com/dskarthik96/agent-council/issues/new) with your Council version, client name and version, launch arguments, and a minimal example. Redact API keys and private project context.

### Which integration should I use?

| Workflow | Use |
| --- | --- |
| Ask a decision question directly or keep asking follow-ups | Terminal CLI or interactive mode |
| Invoke Council on demand from a Claude Code project | The bundled `/council` skill |
| Give an agent a discoverable Council tool | The local MCP server |
| Consume the result in a script | CLI with `--json` |
| Share a decision in a PR, document, or Slack thread | Markdown export from the development branch |

The researcher role identifies gaps from the question and configured knowledge snippets. MCP exposes the same Council review to a different client and uses the same local model configuration.

## Configure roles and project knowledge

- The installed CLI uses `~/.agent-council/config.yaml` if it exists, or bundled defaults otherwise. Copy [the bundled defaults](agent_council/default-config.yaml) to `config.yaml` to customize specialists, model choices, or knowledge and memory paths.
- To use a project-specific config, place `--config path/to/config.yaml` before the subcommand. Relative knowledge and memory paths resolve against that config’s directory.
- Add Markdown notes to the configured knowledge folder to make relevant snippets available to specialists. The source-checkout launcher uses a local `config.yaml` when present, and `bash council.sh --setup` opens its configuration wizard.

## Model access, cost, and data

Live runs use Anthropic for synthesis. Ollama can handle routing and eligible specialist calls when configured. Live provider charges depend on model choice and usage. Reported token totals cover the decision stages where usage is available and exclude interactive history compression. With live cloud models, your question and relevant configured context can be sent to the provider. Use the offline demo if you only want to explore the workflow.

## Repository layout

| Folder | Contents |
| --- | --- |
| `agent_council/` | CLI, decision engine, specialist roles, and MCP server |
| `examples/` | Runnable decision briefs and side-by-side replies |
| `docs/` | Pilot and evaluation plan |
| `tests/` | CLI, decision flow, and MCP tests |
| `.claude/skills/council/` | Claude Code skill |

## Develop

Run `python3 -m unittest discover -s tests -v`. Pull requests run these tests and verify the packaged CLI from an installed wheel outside the checkout. Start with the [CLI](agent_council/cli.py), [decision flow](agent_council/leader/agent.py), or [specialist roles](agent_council/skills/). [MIT license](LICENSE).
