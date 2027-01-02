# Guided terminal reviews

The v2.7.0rc2 prerelease includes a keyboard interface for the same Git and plan reviews as the CLI. Install from PyPI in an active Python 3.10+ virtual environment. The v2.5 package does not include this command.

```sh
python -m pip install "agent-council-cli[mcp,tui]==2.7.0rc2"
agent-council tui
```

The optional prompt_toolkit dependency handles input, resize and screen restoration. The ordinary CLI and MCP server do not load it. Use an interactive terminal, ideally at least 80×24. Set `NO_COLOR=1` to use monochrome. For scripts, use `agent-council review --dry-run --json` or `agent-council plan PLAN.md --json`.

## First run without keys

Press **1** for the fictional payment retry review. Look at L3. Retrying after a timeout could charge a customer twice. Use **p** to compare output limits, **c** to inspect the confirmation and **Shift+S** to simulate the result. Press **j**, type **3** and press Enter to see the original line. The answer is fixed regardless of your chosen profile. No files or models are needed for the sample. Exporting creates a file only when requested.

## Turn a decision into a task

Continue the [payment retry walkthrough](../payment-retries.md) from the simulated result. Read the decision, press **v** once for the test and its two possible outcomes, then again for an implementation checklist. Press **e** to save that checklist to a new Markdown file. Use **v** again for the full report with evidence and usage when available. Switching views makes no additional calls. If the model did not supply a complete decision card, the original full response remains available.

## Review a real change

Start in your project folder. Use `agent-council --config /path/to/config.yaml tui` for a specific configuration. Choose **2** for staged changes, **3** for tracked changes against HEAD, or **4** for a plan file. Choose **5** for committed changes from a merge base (Enter defaults to main), or **6** for one commit (Enter defaults to HEAD). Enter a plain path without shell quotes. Multiple files can be scoped to a directory. Use the standard CLI for multiple separate paths or stdin.

| Key | Action |
| --- | --- |
| ↑ / ↓, Tab / Shift+Tab | Select a source or scroll by line and page |
| Home / End, PgUp / PgDn | Navigate long reviews |
| b / g | Browse changed files, press Enter and type a file number / toggle generated Git files |
| a | Cycle Council, Codex and Claude Code. This resets local model and Council settings. External clients provide one opinion with their own account and limits |
| k | Cycle low, medium, high and estimated automatic risk, then reset. Changing profile clears risk |
| f / r | Change the file or Git path / refresh from disk |
| p / d / t | Cycle profile / toggle debate / set generated token cap, blank resets it |
| l | Enter an installed local Ollama model name. Leave blank to restore configured providers |
| c | Inspect the proposed request and recipients without sending |
| Enter or Esc on confirmation | Return to preview |
| Shift+S on confirmation | Send the real review or simulate the sample |
| Ctrl+C during a run | Stop future calls. Requests already dispatched can finish and may be billed |
| v / j / e in findings | Change view / inspect an original line / save the current view as Markdown |
| ? / Esc / q | Help / back / quit outside a text field |

Review [input exclusions and limits](../developer-reviews.md) before sharing code. Credential checks are best effort. A block applies even to removed lines. Narrow the path or redact the source and refresh. The UI does not bypass the scanner. No model requests happen during preview. Previewing a configured project loads its configuration and environment. Automatic model discovery is disabled to keep destinations predictable. If enabled in your configuration, select an explicit local model or use a configuration with discovery disabled.

For an oversized patch press **b** and choose a file even if the combined preview failed. This browser lists the whole Git scope. Review and approve each file separately. For a combined budget use the [CLI file-by-file option](../developer-reviews.md). With an external client, Shift+S starts the client and cancellation may leave an already started request running.

Check all potential recipients, including any router and compatible endpoint host. The model can pick a subset of reviewers. Output limits exclude input tokens and do not guarantee a price. Review instructions, role prompts and previous stage responses may accompany the displayed input. Project memory and knowledge are excluded. A changed input or configuration requires a fresh preview. Local mode targets loopback Ollama only and has no cloud fallback. Restart after changing environment variables.

Results show the original recommendation, failed stages, challenge when present and reported usage. Matching a line verifies its location only. Inspect the recommendation before acting. Exports can contain sensitive excerpts. No automatic history is saved. The pilot and release criteria remain open in [#33](https://github.com/dskarthik96/agent-council-cli/issues/33).
