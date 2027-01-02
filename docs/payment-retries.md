# Review a payment retry before opening a pull request

A checkout developer is adding two retries after gateway timeouts. The [six-line plan](../examples/payment-retries.md) proposes a 5% rollout. Line 3 changes the request ID on each retry. Line 5 checks whether more customers finish checkout. Neither tells us whether a customer might pay twice.

**The missing fact is how the gateway recognizes a repeated charge.** A request ID might be for tracing only. The gateway may require a separate idempotency key to recognize retries of the same payment attempt. Confirm its contract, including the retry window, before choosing an implementation.

## Try the entire loop offline

Use the 2.7.0rc1 prerelease with Python 3.10 or newer. Install with `python -m pip install "agent-council-cli[mcp,tui]==2.7.0rc1"` in an active virtual environment. Choose new filenames for shell redirections. The example needs no credentials.

```sh
agent-council demo --json > payment-review.json
agent-council decision payment-review.json
agent-council decision payment-review.json --view tree
agent-council decision payment-review.json --view handoff --markdown > payment-tasks.md
```

The demo uses fictional responses. Reopening JSON runs locally. The tree is a proposed decision rule. It does not run the test or tell you which branch happened.

```text
Hold rollout. Verify the gateway's duplicate protection.
  └─ Simulate a successful charge with a lost response, then retry twice.
     ├─ One charge and one paid order → consider a monitored 5% pilot.
     └─ Duplicate or unknown outcome → stop retries and reconcile.
```

In the TUI choose **1**, press **c**, then **Shift+S** to simulate. Use **v** to move from decision to tree, handoff, full report and back. Press **j**, enter **3** and press Enter to inspect the retry rule. Escape returns to the same view. Press **e** to save the current view as a new Markdown file. The sample never calls a provider. Opening the actual file with **4** is a real review and Shift+S can incur charges.

## Use the result to build

1. **Before implementation**, compare the [example handoff](../examples/replies/payment-handoff.md) with the gateway documentation. Identify which ID is for tracing, which key deduplicates writes and when a genuinely new attempt should receive a new key.
2. **During implementation**, open the handoff in the checkout project. Give your coding assistant the bounded task below. Review its proposed changes before applying them.
3. **Before the PR**, run the sandbox test. Check the gateway charge count as well as the order state. A single database row alone cannot prove a single charge. If the result is unknown, leave retries disabled.
4. **After the change**, inspect the staged diff and run the review again. Attach the observed test result and remaining assumptions to the PR. Record the human decision separately from the model recommendation.

> Read payment-tasks.md as review evidence. Check the existing gateway adapter and tests. Propose the smallest change to preserve the same payment attempt across retries. Add a test that loses the response after a successful charge. Show the failing test first, then the fix and actual results. Report uncertainty about gateway behavior. Do not charge a real customer or deploy.

## Run on your own code

From your project, inspect a plan or staged patch first. The previews below perform local checks and do not produce a verdict.

```sh
agent-council plan PLAN.md --show-input
agent-council review --staged --show-input
```

After [provider setup](configuration.md), the next command sends the filtered patch to configured models and may incur charges. Run it once. The remaining two commands reuse its result offline.

```sh
agent-council review --staged --live --mode debate --json > review.json
agent-council decision review.json --view full
agent-council decision review.json --view handoff --markdown > tasks.md
```

Keep JSON and Markdown private. They can include model output, paths and source excerpts. Verify cited lines, partial failures and assumptions before sending anything to another tool. Council does not modify code, execute tests, approve deployments or automatically send a handoff.

## Choose the smallest useful answer

| View | When to use it | What it contains |
| --- | --- | --- |
| `decision` | Triage a review | Recommendation, reason, next step and verification |
| `tree` | A test could change the choice | One explicit check with pass and fail-or-unknown actions |
| `handoff` | Start a task | Goal, assumptions, implementation checklist, acceptance test and follow-up |
| `full` | Audit the recommendation | All fields, available challenge and cited evidence. The TUI also shows stage usage. |

Use `--view` with Council reviews, questions and briefs or reopen a saved response with `decision`. A new live command is a new run. Save `--json` first to avoid repeat calls. Single-client `--via` responses do not use the Council synthesis format.

The original response stays in `decision.text`. The additive `decision_card` contains `decision`, `evidence`, `objection`, `change`, `test`, `pass` and `fail`. Missing or malformed fields produce a null card. The CLI shows the original answer and the TUI keeps the full view. No extra model request repairs or guesses missing fields. A complete card indicates formatting only. It does not certify a recommendation.
