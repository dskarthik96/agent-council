# Agent Council releases

## 2.7.0rc2 — Release candidate

- Publish the shorter README on PyPI with a single pinned install command, the fictional payment retry demo and a Markdown handoff.
- Make installation and architecture links work outside GitHub. CLI behavior is unchanged from rc1.

## 2.7.0rc1 — Release candidate

Includes the unreleased v2.6 changes. [Validation checklist](docs/v2.7-candidate.md)

- Configure Gemini and OpenRouter with dedicated keys and fixed endpoints. Install project skills and optional MCP settings for Cursor and Gemini CLI.
- Preview changes with compact JSON and a read-only GitHub Actions example.
- Compare adaptive routing with each fixed profile on complete pairs. Check anonymous pilot records offline. Human and live evaluation remains pending.

- Guide first reviews with `setup`, separate sign-in from runtime errors and allow explicit CLI clients in the TUI.
- Review committed branches and commits, exclude generated files, split large reviews by file and resolve citations to source coordinates.
- Accept common Python environment and getpass references while scanning removed secrets. Label risk estimates and offline checks. Add a controlled patch comparison with a single-reviewer baseline.

- Explore the [payment retry example](docs/payment-retries.md) offline. Read the recommendation, inspect a conditional decision tree or export a checklist for implementation. Reopen saved JSON with `agent-council decision` without another model call.

- Try guided Git and plan reviews with the optional `tui` extra. Inspect filtered input, model destinations and budgets before explicitly approving a run.
- Inspect payment retries offline, inspect citations, cancel pending requests and export Markdown to a new file. See the [terminal guide](docs/v2.6/guide.md).

## 2.5.0 — 2027-01-02

- Preview or run matched lean, balanced and deep reviews, then score shuffled recommendations offline.
- Try experimental `--profile adaptive` on questions, briefs, plans and patches. Existing defaults remain unchanged.

## 2.4.1 — 2027-01-02

- Explain why Council exists with a database rollback example and a support queue pilot that readers can record and revisit.
- Show how to compare the value of a second opinion against time and token usage. Add troubleshooting and a [contributor guide](CONTRIBUTING.md).
- Refresh the PyPI project description. CLI behavior and configuration are unchanged.

## 2.4.0 — 2027-01-02

- Install Codex and Claude Code project skills with `integrate`. Optional MCP registration keeps live tools disabled by default.
- Request one independent CLI opinion on a patch or plan with `--via codex` or `--via claude-code`.
- Preview supplied patch and plan text through MCP and request a line-cited Council review when live tools are enabled.

[Client setup](docs/integrations.md) · [MCP tools](docs/mcp.md) · [Changes since 2.3.0](https://github.com/dskarthik96/agent-council-cli/compare/v2.3.0...v2.4.0)

## 2.3.0 — 2027-01-02

- Create a provider configuration with `init`. Use Anthropic, OpenAI, compatible endpoints or Ollama for all stages, including session compression.
- Preview Git patches and implementation plans offline. Opt into model review with `--live` or `--local` and check cited lines against the supplied input.
- Filter changes by path or staging status, read patches and plans from stdin, and inspect the numbered input before sharing it.
- Keep existing configuration files and CLI entry points. The new commands default to the lean profile. Existing `run` calls still default to balanced.

[Review guide](docs/developer-reviews.md) · [Provider setup](docs/configuration.md#choose-a-provider) · [Changes since 2.2.2](https://github.com/dskarthik96/agent-council-cli/compare/v2.2.2...v2.3.0)

## 2.2.2

- Align the GitHub repository, package links and trusted publisher with `agent-council-cli`. Existing CLI commands and configuration paths are unchanged.
- Add a PyPI version badge and installation instructions for the CLI and MCP server.
- Move CI and publishing actions to Node.js 24.

## 2.2.1

- Rename the Python distribution to `agent-council-cli` for PyPI. Keep the `agent-council` and `agent-council-mcp` commands and the `agent_council` import.
- Build and verify the wheel and source archive for stable GitHub releases. Publish through GitHub Actions using PyPI Trusted Publishing.

## 2.2.0

- Choose lean, balanced or deep reviews with `run --profile`. Lean skips the routing call and lowers the standard output ceiling from 4,700 to 1,100 tokens.
- Preview limits offline with `--dry-run`, set a combined output budget with `--max-tokens`, and inspect per-stage usage, latency and optional cost estimates with `--stats`.
- Validate structured decision briefs and use the experimental Decision Workbench to compare reviews, record choices and revisit them with evidence. MCP clients can frame briefs offline and review them when live tools are enabled.

Existing configurations and scripts keep balanced defaults. Profile flags apply only to `run`. Output limits do not cap input tokens or charges.

[Install or upgrade](README.md#install-and-try) · [Profile guide](docs/profiles.md) · [Workbench](docs/workbench.md) · [Compare with 2.1.0](https://github.com/dskarthik96/agent-council-cli/compare/v2.1.0...v2.2.0)

## 2.1.0

[Local MCP server](https://github.com/dskarthik96/agent-council-cli/releases/tag/v2.1.0) with an offline demo and opt-in live reviews.

## 2.0.0

[Installable CLI](https://github.com/dskarthik96/agent-council-cli/releases/tag/v2.0.0) with parallel specialist reviews and an optional challenge.
