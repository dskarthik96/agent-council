# Agent Council v2.6 · Guided terminal reviews

**Product requirements · Proposal for validation · 2 January 2027**

**Recommendation** — Prototype an opt-in `agent-council tui` for plans and Git changes. Keep the command line as the default. Ship the guided path only if developers can inspect a change, explain who will receive it and act on a finding more reliably than with the existing CLI.

**The user promise** — “Before I send this patch, I can see exactly which lines are included, what a review might consume and how to back out. Afterwards I know which claim to check.”

## Implementation status

The [terminal guide](guide.md) covers the development implementation. The screenshots and script below are the original concept. The implemented UI uses prompt_toolkit as an optional extra for cross-platform focus, resize and keyboard input. Live requests require Shift+S. The usability pilot is pending.

- [#30 Offline preview](https://github.com/dskarthik96/agent-council-cli/issues/30)
- [#31 Approval](https://github.com/dskarthik96/agent-council-cli/issues/31)
- [#32 Findings](https://github.com/dskarthik96/agent-council-cli/issues/32)
- [#33 Validation](https://github.com/dskarthik96/agent-council-cli/issues/33)

## Decision output pilot

Use the [payment retry exercise](../payment-retries.md) to check whether people need a summary, a conditional decision or implementation guidance. The first screen prioritizes the recommendation. A one-check tree makes uncertainty explicit. The handoff turns the same review into acceptance criteria. Neither implies that a test has run.

Ask each tester to decide whether to roll out, explain which result would reverse that choice and prepare a task another developer could verify. Rotate the starting view. Record which views people use unaided, whether they distinguish assumptions from observed results, and whether the exported checklist is usable without rewriting. Compare with the full response before deciding whether to change the default. Treat this preference as an open question for #33.

## Try the concept

From the repository root, run `python3 docs/v2.6/terminal-preview.py` with Python 3.10+. Type a letter and press Enter. Try **p** for a different budget, **c** to inspect the proposed request, **b** to back out, then **c** and **r** to simulate approval. Use **s** for the staged patch and **q** to quit. This standalone script uses only fixtures. It reads no project files, starts no clients and incurs no charges. The proposed CLI command is not installed by v2.5.

![Preview a migration plan, the lean profile and its output ceiling](preview.png)

The plan contains both verification and rollback terms. A keyword check cannot establish whether orders survive the rollback. That gap is the reason to seek another opinion.

![Check the sample recipient, data and budget before simulating a review](confirm.png)

![A simulated reviewer questions write recovery and proposes a test order](findings.png)

The mockup abbreviates the recipient list and skips waiting. The shipping version must identify every potential destination, show progress and label partial results.

## Why this fits the roadmap

The [existing Rich panel](../../agent_council/ui/terminal.py) already tracks agent status and usage. [Interactive mode](../../agent_council/cli.py) supports questions, memory and knowledge commands. Neither provides an end-to-end path from selecting a patch through inspecting its evidence. A developer currently assembles that path from flags and separate commands.

| Evidence from the repository | Product decision |
| --- | --- |
| [Decision Workbench #7](https://github.com/dskarthik96/agent-council-cli/pull/7) and the [pilot plan](../decision-review-plan.md) emphasize practical next steps, objections and repeat use. | Lead with the most important concern and a way to test it. Measure whether users return with another decision. |
| [Profiles #9](https://github.com/dskarthik96/agent-council-cli/issues/9), [budgets #10](https://github.com/dskarthik96/agent-council-cli/issues/10) and [stats #11](https://github.com/dskarthik96/agent-council-cli/issues/11) shipped through [#15](https://github.com/dskarthik96/agent-council-cli/pull/15). | Recalculate limits on each edit. Keep planned output separate from observed usage and cost. |
| [Mixed providers #12](https://github.com/dskarthik96/agent-council-cli/issues/12) and [Git and plan reviews #20](https://github.com/dskarthik96/agent-council-cli/pull/20) | A single provider badge can mislead. List potential router, specialist and synthesis destinations, including custom hosts. |
| [Developer tools #13](https://github.com/dskarthik96/agent-council-cli/issues/13) and [Codex and Claude Code #21](https://github.com/dskarthik96/agent-council-cli/pull/21) | Keep integrations and scripts working. External CLI opinions have separate sign-in and usage rules. Defer them from this first screen. |
| [Adaptive evaluation #14](https://github.com/dskarthik96/agent-council-cli/issues/14) and [benchmarks #24](https://github.com/dskarthik96/agent-council-cli/pull/24) | Keep lean as the review default. Label adaptive experimental, show its selected profile and reason. TUI usability cannot establish routing quality. |
| [Credential false positives #26](https://github.com/dskarthik96/agent-council-cli/issues/26) | Reuse the scanner. Explain how to narrow a blocked review without echoing the value. Track the scanner fix separately. |
| [Visual guide #27](https://github.com/dskarthik96/agent-council-cli/pull/27) and [Python setup #29](https://github.com/dskarthik96/agent-council-cli/pull/29) | Keep first use possible without keys. An incompatible interpreter prevents installation before a TUI can help. Retain the README checks. |

These are implementation and support signals. None of the reviewed issues directly requests a TUI. Demand, time savings and repeat use remain hypotheses. The lowest-cost alternative is an improved text preview with a suggested next command. Compare against that path before committing to a larger interface.

## Audience and first session

**Primary** — A developer reviewing a staged patch before a pull request. They want to exclude unrelated work, inspect the exact patch and avoid unintended provider calls.

**Secondary** — A team lead reviewing a rollout plan. They want a challenge they can turn into a rehearsal or acceptance test.

**Keep existing paths** — CI users, MCP callers and experienced shell users need stable flags, exit codes and machine-readable output. No automatic launch on bare invocation. No changes to `interactive`, `--json`, `--markdown` or `--stats`.

## Release requirements

| Step | Required behavior | Acceptance test |
| --- | --- | --- |
| Start | Explicit `agent-council tui`. Offer staged changes, tracked changes against HEAD, a selected plan file or a clearly marked offline sample. Do not read a project until the user chooses a source. | Outside Git with no keys, the sample works. Empty Git input offers another source. No automatic staging. |
| Inspect | Show scrollable numbered evidence, scope, exclusions and offline checks. Allow path narrowing and refresh. Apply existing sensitive path rules, 48,000-byte and 2,000-line limits. | Evidence matches the equivalent CLI preview. A blocked secret on a removed line produces a safe error with no bypass, payload, logs or provider calls. |
| Configure | Default lean and standard. Allow fixed profiles, opt-in adaptive, debate and an output cap. Show potential reviewers, maximum calls, generated tokens and unknown input cost. | The bundled lean standard preview shows 3 calls and 1,100 tokens. A too-small cap blocks approval. Adaptive explains the effective profile. |
| Approve | Offer configured Council or local Ollama. Show exact filtered lines, instruction context, model destinations and sanitized endpoint hosts. Default focus on Back. Require a distinct explicit Send action. | Enter on the default, Escape, navigating and previewing make zero model requests. Any input, destination or budget change invalidates approval. Recheck the snapshot before dispatch. Local mode fails closed if unavailable. |
| Run | Reuse leader stage events. Show waiting, active, completed, failed and skipped stages. Allow cancellation and restore the terminal on exit. | Cancel stops scheduling new work. Explain that dispatched requests may finish and incur charges. No silent retries or cloud fallback. |
| Decide | Show the recommendation, challenge if available, line links, failed stages and observed usage. Jump to the exact reviewed snapshot. Show the original response if structure is missing. | Unknown citations are flagged. A matched line establishes location only. Missing pricing displays “unknown”. A failed specialist produces a visible partial result. |
| Leave | Offer an equivalent preview command with safe shell quoting and explicit Markdown export to a new file. No automatic history or upload. | Export refuses overwrite. Quitting without export writes no review record. Never put credentials or raw patch text into a command. |

### Keyboard and accessibility

Target 80×24 with a single scrolling column. At wider sizes show evidence beside findings. Use Tab and Shift+Tab for focus, arrows to navigate, Enter to select, Escape to go back, ? for help and Ctrl+C to cancel. Keep the safety state and active action visible. Use text labels with color, honor `NO_COLOR` and handle resize. In a non-TTY give a short plain-text alternative and exit without starting a review. Render untrusted paths, patches and model responses as inert text.

### Engineering approach

1. Extract a shared preview object from [developer.py](../../agent_council/developer.py) and [profiles.py](../../agent_council/profiles.py). Bind filtered evidence, mode, budgets, resolved destinations and relevant configuration to one in-memory snapshot. Share the CLI’s input filtering and validation.
2. Separate preview, confirmation, running and result states. Keep provider calls behind a single approved transition. Recheck scope and configuration for drift. Dispatch only the approved snapshot, never an unreviewed reread.
3. Start with the existing Rich dependency for a linear keyboard flow. Test long diffs, resize and cancellation on macOS, Linux and Windows. Consider an optional Textual extra only if scrolling and focus handling require it. Keep core installs unchanged during the pilot.
4. Feed leader status events through a queue to the UI thread. Reuse the existing review result, reference matching, stage statistics and Markdown rendering. Use fake clients in CI and test non-TTY commands for output parity.

**Out of scope** — Editing code, writing Git state, automatic fixes, a new chat system, stored credentials, a benchmark dashboard, model rankings, background telemetry and a new provider integration. Defer decision history and Workbench revisit flows until testers show repeat use.

## Delivery and decision gates

| Milestone | Deliverable | Gate |
| --- | --- | --- |
| A · Concept | This fixture walkthrough and a comparison with the documented CLI | Three developers can explain what gets sent and how to cancel. If the text preview solves the same problem, improve it first. |
| B · Offline alpha | Real Git and plan previews with filtering, navigation, budgets and equivalent commands | Golden tests match CLI evidence and plans. No network, credential prompts or writes during preview. |
| C · Opt-in beta | Confirmation, configured and local execution, cancellation, result navigation and explicit export | Fake-provider tests cover stale input, mixed destinations, missing keys, partial and total failure, invalid citations and interrupted runs. |
| D · v2.6 decision | Publish pilot findings and decide whether to ship, simplify or defer | Require the safety and usability thresholds below. Keep the feature opt-in. |

**Pilot protocol.** Start with three testers per the existing pilot plan, then expand to six for a directional comparison. Use two comparable fixtures, rotate which interface goes first and let participants use the README. Ask them to inspect a staged patch, identify the destination and ceiling, change the budget, back out, then locate a cited risk in a simulated result. Record time, mistakes, help requests and a concrete next action with consent. Invite one real sanitized plan and check for voluntary reuse within seven days. Collect no raw code or credentials.

**Proposed release thresholds.** All six identify whether data will leave the machine and cancel without sending. At least five finish unaided and locate the relevant line. Require zero unintended calls and zero blocked input disclosures. Aim for a 20% reduction in median time to a correct preview versus the CLI, with no loss of accuracy. Two voluntary repeat users justify exploring decision history. These are proposed gates, not observed results. If safety fails, block live execution. If usability is flat, ship the simpler CLI improvements and defer the full TUI.

**Roadmap sequencing.** Keep #26 independent and retest against whichever scanner ships. Continue #14’s blinded quality evaluation separately. Preserve the unresolved provider and integration work in #12 and #13. A later release can add brief framing and revisit reminders if the pilot shows people return to decisions.
