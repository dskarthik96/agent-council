---
name: council
description: Compare specialist perspectives before making a decision. Use when the user asks for a council review, a counterargument, or a recommendation on a consequential trade-off.
argument-hint: "[decision to make]"
disable-model-invocation: true
---

Use the installed Agent Council v2 CLI. For a credential-free demonstration, run `agent-council demo --mode debate --json`.

For a live review, run `agent-council run --json --mode debate -- "<question>"`. Pass the question as one literal argument, using the client's safe argument-passing or shell quoting. Before a live call, confirm the user intends to send the question and any configured project context to the model provider. If the CLI is unavailable, show the installation instructions in the repository README.

Present the recommendation, the strongest objection, and what evidence would change the recommendation. Mention failed stages when the output reports them.

With CLI 2.2 or newer, use `agent-council run --profile lean --mode debate --dry-run --json -- "<question>"` for a requested low-token preview. Preserve the requested profile, mode and any `--max-tokens` limit when running live. A preview alone makes no model calls.
