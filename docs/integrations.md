# Coding client integrations

Choose the direction first. Install a skill when you work inside a coding client. Use `--via` when you work at the terminal and want a second opinion from a signed-in CLI. MCP is optional.

## Diagnose the first review in v2.7.0rc2

Run `agent-council setup` to choose a single client, a local Council or provider configuration. `setup --check` skips prompts. It checks installed clients using their login status commands, lists local Ollama availability and checks for API key presence without printing credentials. Client status checks can access client state. No project text is submitted for review. A new provider configuration uses the same no-overwrite behavior as `init`.

The recommended preview includes `--dry-run`. For a single real review, use the printed command only after checking the input. For a read-only filesystem error, check whether the client can write its own state and temporary directory under the current policy. Keep the reviewed workspace read-only. Sign-in alone does not demonstrate review permissions. Errors are classified locally without printing raw client output. No automatic fallback sends data elsewhere.

## Install or upgrade

Use Python 3.10 or newer. Install the [PyPI package](https://pypi.org/project/agent-council-cli/) in the environment your client uses and check for version 2.7.0rc2.

```sh
python -m pip install "agent-council-cli[mcp,tui]==2.7.0rc2"
agent-council --version
agent-council integrate codex --dry-run
```

The last command lists the project files that would change. It does not install Codex or write files. Substitute `claude-code` for Claude Code. Upgrading the Python package leaves existing project skills and MCP settings untouched. If you customized a skill, compare it with the new version before replacing it.

## Project skills

Run from the project root or supply `--project PATH`. The directory must already exist. Choose the client you use.

```sh
agent-council integrate codex --dry-run
agent-council integrate codex
agent-council integrate claude-code
```

| Client | Project file | Example request |
| --- | --- | --- |
| [Codex skills](https://developers.openai.com/codex/skills/) | `.agents/skills/council/SKILL.md` | `$council review my staged changes` |
| [Claude Code skills](https://code.claude.com/docs/en/skills) | `.claude/skills/council/SKILL.md` | `/council preview the plan in PLAN.md` |

Reopen the project. The client must have access to the installed `agent-council` command. Start with a preview and ask for a live Council review only when you want to share the selected input. An offline Council check makes no Council provider calls. Your host client still processes your request and any returned output according to its own settings.

## Optional project MCP server

Install the MCP extra and choose an integration.

```sh
python -m pip install "agent-council-cli[mcp,tui]==2.7.0rc2"
agent-council integrate codex --mcp
codex mcp get agent-council
```

```sh
agent-council integrate claude-code --mcp
claude mcp get agent-council
```

[Codex](https://developers.openai.com/codex/mcp/) reads `.codex/config.toml` in trusted projects. [Claude Code](https://code.claude.com/docs/en/mcp) reads `.mcp.json` and may prompt for approval. Review the generated files before trusting a project. Both clients launch `agent-council-mcp` from PATH. If your GUI cannot find it, set the command in the generated config to the absolute executable path. Avoid committing machine-specific paths.

Ask the client to call `council_preview` with kind `plan` and text `Deploy on Friday`. Expect offline checks and a budget. The server accepts supplied text, not file paths. See [MCP tools](mcp.md) for the full list.

To expose provider-backed tools on first setup, add `--mcp --enable-live`. For an existing offline registration, review the configuration and change only the agent-council server's args to `["--enable-live"]`. Restart the client. Your provider credentials belong in the server environment or private Council configuration directory. Do not store them in shared project files.

### Existing files and removal

Identical installations are a no-op. Setup refuses conflicting skills and existing server entries with different settings. It appends a Codex table or merges Claude Code JSON, preserving unrelated keys. JSON indentation can change. Use `--dry-run` to inspect the paths first.

To remove the integration, delete the corresponding Council skill file and remove only the `mcp_servers.agent-council` table or `mcpServers["agent-council"]` entry. Preserve other clients and servers. Restart the client.

## One opinion from the terminal

Use a recent `codex` or `claude` executable on PATH with its normal sign-in. The Claude desktop app alone may not install the Claude Code CLI. No project integration is required.

```sh
agent-council review --staged --via codex --dry-run --show-input
agent-council review --staged --via codex --json
agent-council plan PLAN.md --via claude-code --markdown
```

The first command contacts neither client. The next two send filtered, numbered text through stdin to the selected CLI. The child runs in a temporary directory with a 180-second timeout. Failure does not trigger a retry through a different provider. Client authentication, quotas and fees apply.

- [Codex exec](https://developers.openai.com/codex/noninteractive/) uses an ephemeral session, a read-only sandbox and `--ignore-user-config`. User config settings such as custom model endpoints may not apply. Read-only limits writes but does not guarantee that other files cannot be read.
- [Claude Code print mode](https://code.claude.com/docs/en/cli-reference) uses safe mode, an empty tool list, strict MCP configuration and no session persistence. Managed client policies may still apply.
- If a specific endpoint or privacy boundary is required, use a verified [Council provider configuration](configuration.md) or local Ollama instead. Avoid sending confidential material until you understand the client setup.

JSON output identifies `kind` as `single_cli_review` and names the client. Check `references.matched` and `references.unknown`. The line match verifies that an excerpt exists. It cannot validate the reviewer's conclusion. The client controls generation, so Council debate, non-lean profiles, `--max-tokens` and `--stats` are rejected on this path.

## Cursor and Gemini CLI in 2.7.0rc2

Install from PyPI with `python -m pip install "agent-council-cli[mcp,tui]==2.7.0rc2"`. In your target project, preview the client you use, then repeat without `--dry-run` to install.

```sh
agent-council integrate cursor --mcp --dry-run
agent-council integrate gemini-cli --mcp --dry-run
```

[Cursor](https://cursor.com/docs/context/mcp) uses .cursor/skills/council/SKILL.md and .cursor/mcp.json. [Gemini CLI](https://geminicli.com/docs/cli/skills/) uses .gemini/skills/council/SKILL.md and [.gemini/settings.json](https://geminicli.com/docs/tools/mcp-server/). Omit `--mcp` for the skill alone. Restart your client, confirm project trust and ask it to use the council skill to preview staged changes. MCP defaults to offline tools. Review existing server settings before explicitly enabling live access. Direct `--via` reviews remain limited to Codex and Claude Code.

## Compact output in pipelines

Pipe a patch into `agent-council review --stdin --compact` or run `agent-council review --base main --file-by-file --compact`. Both preview offline. The single JSON document uses schema `council.compact.v1`. Inspect `offline`, budgets, skipped files and exit status. Live results can contain a recommendation, locations and errors. Treat filenames and model text as private. Use full `--json` for saved decision views.

The [GitHub Actions example](../examples/github-actions/council.yml) targets the future stable package. It summarizes counts without provider keys, model calls or PR comments. Wait for 2.7.0 on PyPI before enabling that pin.
