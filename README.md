# Agent Council CLI

**Agent Council helps you catch overlooked risks before merging code or committing to a technical plan.**

Give it a Git diff or implementation plan. It brings independent AI reviewers together to challenge assumptions, cite specific lines and suggest tests that help you decide what to do next.

Try the offline demo without an API key, or connect your existing coding assistant or preferred model provider.

## See it in action

**Could a retry charge a customer twice?**

You're adding two retries when a payment gateway times out. What if the gateway charged the customer and only the response got lost?

The [six-line checkout plan](https://github.com/dskarthik96/agent-council-cli/blob/main/examples/payment-retries.md) tracks how many customers finish checkout. That number could improve even as duplicate charges go up.

![Fictional terminal demo recommending a rollout hold and a sandbox test for duplicate charges](https://raw.githubusercontent.com/dskarthik96/agent-council-cli/v2.7.0rc2/docs/images/demo.png)

This is a **fictional, scripted demo**. It makes no model calls and never contacts a payment gateway.

## Install and try

Use Python 3.10 or newer in a virtual environment. This guide covers the [2.7.0rc2 prerelease](https://pypi.org/project/agent-council-cli/2.7.0rc2/).

```sh
python -m pip install "agent-council-cli[mcp,tui]==2.7.0rc2"
agent-council --version
agent-council demo
```

You should see `agent-council 2.7.0rc2` and the payment review above.
If you see a build-versus-buy example, you're running the older demo from v2.5.0.

[Set up Python on macOS, Linux or Windows and troubleshoot installation](https://github.com/dskarthik96/agent-council-cli/blob/main/docs/installation.md)

## Review your own project

### 1. Preview the change

Open a feature branch with commits ahead of `main` and run this from your Git repository.

```sh
agent-council review --base main --show-input
```

Replace `main` with your base branch if needed. For uncommitted work, use `agent-council review --show-input`. Stage new files first.

The preview runs offline. Check the numbered lines, excluded files and token budget. Look for private data before sharing anything.

### 2. Choose a reviewer

```sh
agent-council setup
```

Setup checks which clients and models are available and suggests a review command. It doesn't send your patch for review.

- **One opinion** — Use your signed-in Codex or Claude Code CLI for a quick second look.
- **Multiple opinions** — Use Council when you want specialists to review the change independently and weigh conflicting advice. Choose a [configured provider](https://github.com/dskarthik96/agent-council-cli/blob/main/docs/configuration.md) or run locally with Ollama.

### 3. Run the review

If you chose Codex, preview exactly what it will receive.

```sh
agent-council review --base main --via codex --dry-run --show-input
```

When you're ready to send the patch, remove `--dry-run --show-input`. External reviews use your account and may incur charges.

```sh
agent-council review --base main --via codex
```

For Claude Code, replace `codex` with `claude-code`. For Council, replace `--via codex` with `--live` for configured providers or `--local` for Ollama.

[Review a plan, a single commit or a large diff](https://github.com/dskarthik96/agent-council-cli/blob/main/docs/developer-reviews.md)

## What you get

A Council review gives you a recommendation, the evidence behind it and a test you can run. Check each cited line against the input before acting.

In the payment example, the next step is to reuse one idempotency key for each payment attempt. Simulate a lost response after a successful charge, then retry twice. **Expect one charge and one paid order.**

Turn the demo into a Markdown checklist for a teammate or coding assistant. Use new filenames to avoid overwriting existing work.

```sh
agent-council demo --json > payment-review.json
agent-council decision payment-review.json --view handoff --markdown > payment-tasks.md
```

For your own review, save a Council run with `--json` and pass that file to `agent-council decision`. Reopening it makes no additional model calls.

[Walk through the payment decision, test and handoff](https://github.com/dskarthik96/agent-council-cli/blob/main/docs/payment-retries.md)

## More workflows

- [Terminal UI](https://github.com/dskarthik96/agent-council-cli/blob/main/docs/v2.6/guide.md) — Preview changes and inspect evidence with the keyboard.
- [Coding assistants](https://github.com/dskarthik96/agent-council-cli/blob/main/docs/integrations.md) · [MCP](https://github.com/dskarthik96/agent-council-cli/blob/main/docs/mcp.md) — Use Council inside your editor.
- [Providers](https://github.com/dskarthik96/agent-council-cli/blob/main/docs/configuration.md) · [Token budgets](https://github.com/dskarthik96/agent-council-cli/blob/main/docs/profiles.md) — Choose models and limit output.
- [Benchmarks](https://github.com/dskarthik96/agent-council-cli/blob/main/docs/benchmark.md) — Compare quality, latency and cost.
- [Decision Workbench](https://github.com/dskarthik96/agent-council-cli/blob/main/docs/workbench.md) — Record a decision and revisit it when evidence changes.
- [Architecture](https://github.com/dskarthik96/agent-council-cli/blob/main/docs/developer-reviews.md#architecture) — Follow a patch through the review process.
- [Contribute](https://github.com/dskarthik96/agent-council-cli/blob/main/CONTRIBUTING.md) · [Report an issue](https://github.com/dskarthik96/agent-council-cli/issues/new) · [Changelog](https://github.com/dskarthik96/agent-council-cli/blob/main/CHANGELOG.md) · [MIT license](https://github.com/dskarthik96/agent-council-cli/blob/main/LICENSE)
