# Agent Council releases

## 2.2.1

- Rename the Python distribution to `agent-council-cli` for PyPI. Keep the `agent-council` and `agent-council-mcp` commands and the `agent_council` import.
- Build and verify the wheel and source archive for stable GitHub releases. Publish through GitHub Actions using PyPI Trusted Publishing.

## 2.2.0

- Choose lean, balanced or deep reviews with `run --profile`. Lean skips the routing call and lowers the standard output ceiling from 4,700 to 1,100 tokens.
- Preview limits offline with `--dry-run`, set a combined output budget with `--max-tokens`, and inspect per-stage usage, latency and optional cost estimates with `--stats`.
- Validate structured decision briefs and use the experimental Decision Workbench to compare reviews, record choices and revisit them with evidence. MCP clients can frame briefs offline and review them when live tools are enabled.

Existing configurations and scripts keep balanced defaults. Profile flags apply only to `run`. Output limits do not cap input tokens or charges.

[Install or upgrade](README.md#install) · [Profile guide](docs/profiles.md) · [Workbench](docs/workbench.md) · [Compare with 2.1.0](https://github.com/dskarthik96/agent-council/compare/v2.1.0...v2.2.0)

## 2.1.0

[Local MCP server](https://github.com/dskarthik96/agent-council/releases/tag/v2.1.0) with an offline demo and opt-in live reviews.

## 2.0.0

[Installable CLI](https://github.com/dskarthik96/agent-council/releases/tag/v2.0.0) with parallel specialist reviews and an optional challenge.
