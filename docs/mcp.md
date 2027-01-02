# Connect Agent Council to an MCP client

For Codex and Claude Code, start with [project setup](integrations.md). The patch and plan tools use [token profiles](profiles.md) and default to lean. Decision and brief tools keep their existing defaults.

Agent Council can run as a local **stdio MCP server**. Your client launches the server as a subprocess. No HTTP server or hosted account is required.

Install the MCP extra from PyPI in a [virtual environment](../README.md#quick-start). For the patch and plan tools, check that the server reports version 2.4.0 or newer. Restart your client after upgrading.

```sh
python -m pip install --upgrade 'agent-council-cli[mcp]'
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
| `council_preview` | `kind` of `patch` or `plan` and `text` | Check supplied text and estimate limits offline. |
| `council_review_text` | Same as preview | With `--enable-live`, send filtered text to Council and match cited lines. |
| `council_demo` | Optional `mode` of `standard` or `debate` | Always available. Returns the same fictional payment retry review as the CLI without a model call. |
| `council_frame` | Structured brief | Always available. Validates a brief and suggests a follow-up without calling a model. |
| `council_brief_review` | Structured brief and optional `method` | With `--enable-live`, runs one Workbench review. |
| `council_review` | `question` and optional `mode` | Available with `--enable-live`. Starts a fresh decision review using your local configuration and provider credentials. |

Both text tools accept optional `profile`, `mode` and `max_tokens`. Submit text directly, with a maximum of 48,000 bytes and 2,000 filtered lines. They do not read a path or collect a Git diff. The preview omits the raw text. Live responses can include excerpts. [Review privacy and limits](developer-reviews.md)

Start by asking your client to call `council_demo` in debate mode and summarize the recommendation and objection. Responses use the same structured output as the CLI's JSON mode, including the decision, specialist perspectives, challenge, stage failures, and reported usage.

To enable live reviews, append `--enable-live` to the stdio launch command **after** the executable, or put it in the JSON `args` array. Set the [configured provider credentials](configuration.md) in the client process environment or your local Council `.env`. You can also pass `--config /absolute/path/to/config.yaml` for a specific project. Live reviews may incur provider charges and send the question and configured context to the models used. The server accepts one live review at a time and defaults to standard mode.

### Troubleshooting and support

- **The client cannot start the server.** Verify the absolute executable path and run `agent-council-mcp --version` in that environment. If the MCP dependency is missing, reinstall using the `.[mcp]` extra. A server launched directly in a terminal waits for MCP messages on stdin.
- **Live tools are missing.** Add `--enable-live` to the server arguments and reload the client.
- **The demo works, but live reviews fail.** Run `agent-council doctor` with the same virtual environment and config. Then test one live CLI call to verify that the provider accepts the key and model. A GUI client may need its own environment configuration if it was launched separately from your shell.
- **Something still fails.** [Open a GitHub issue](https://github.com/dskarthik96/agent-council-cli/issues/new) with your Council version, client name and version, launch arguments, and a minimal example. Redact API keys and private project context.
