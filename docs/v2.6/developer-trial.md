# v2.6 developer trial

The v2.5 report described a committed change, an oversized lockfile, an environment-variable lookup and a client failure. The reported developer independently reproduced a cache-key regression. No live model result was available from that trial.

## Repeat the input checks

From a development checkout with the TUI extra, run `python -m unittest tests.test_workflow -v`. The tests create temporary Git repositories and exercise these cases.

| Observation | Verified locally on the v2.6 branch |
| --- | --- |
| Clean worktree after commit | Branch and commit previews include committed source and exclude later edits |
| Main advances independently | Merge-base comparison omits unrelated main changes |
| Generated lockfile larger than 48 KB | Excluded before loading the patch. Explicit inclusion keeps the limit |
| Two 30 KB sources | Two separate previews with a combined token ceiling |
| Python environment lookup | Accepted. A literal credential blocks the batch before any model request |
| Tenant isolation plan / dashboard title mentioning rollback | Automatic estimates select deep / lean. Explicit risk overrides |
| No rollback available | Warning displayed |
| Read-only client error | Injected error classified without echoing private output |

## What remains unverified

The local status probe detected a signed-in Codex CLI, no Claude Code, no local Ollama models and no configured provider keys. The trial used fake client responses for dispatch and grading tests. There are no measured model catches, misses, latency or costs to publish yet. No model-backed comparison or two-minute usability claim follows from the offline tests.

For [#39](https://github.com/dskarthik96/agent-council-cli/issues/39), time an unaided developer from clean installation to a useful cited finding with an already working client. Record setup failures and timeouts. Repeat with a clean change. Run the [paired patch benchmark](../benchmark.md) using authorized model access and blinded human grading. Record model names, date, sample size, cost coverage, latency, partial failures, false positives and misses before making performance claims.
