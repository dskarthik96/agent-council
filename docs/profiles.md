# Plan a review before spending tokens

## Preview adaptive routing

Run `agent-council run --profile adaptive --dry-run "How should we migrate production orders?"` to see the selected profile, reason and token ceiling. This example selects deep. Selection runs locally before the budget check. If the selected profile needs more tokens than your cap permits, the command stops before calling a model.

Adaptive routing is experimental and opt-in for `run`, `brief`, `review` and `plan`. [Compare it against fixed profiles](benchmark.md) on decisions representative of your work.

## Choose risk explicitly in v2.7.0rc1

Use `--risk low` for lean, `--risk medium` for balanced, `--risk high` for deep or `--risk auto` for an estimate. Risk takes precedence over `--profile` on Council questions, briefs, plans and Git reviews. Single-client opinions reject Council budgets and risk flags. A standalone rollback keyword no longer forces deep. Tenant isolation changes are treated as high impact. These heuristics can miss context. Check the preview and override as needed.

## Fixed profiles

Use `agent-council run` to combine a review mode with an output budget. Standard collects independent opinions and synthesizes them. Debate adds a challenge if at least two reviewers respond. The [review and plan commands](developer-reviews.md) default to lean. MCP retains its existing limits.

## Try a 900-token debate offline

```sh
agent-council run --profile lean --mode debate --max-tokens 900 --dry-run --json "Should we migrate this quarter?"
```

With the bundled configuration, the word “migrate” selects the executor and critic. The planner reserves 203 tokens per reviewer, 144 for the challenge and 350 for synthesis. That totals 900 generated tokens across four calls. The preview makes no provider requests and needs no API key.

| Profile | Routing | Reviewers | Matching knowledge excerpts | Challenge ceiling |
| --- | --- | ---: | ---: | ---: |
| lean | Rules | 2 | 1 | 200 |
| balanced | Model | Up to 3 | 3 | 500 |
| deep | Model | Up to 4 | 5 | 500 |

Lean pairs a critic with an executor for deployment questions, a researcher for evidence questions or a strategist otherwise. It falls back to available roles and can run with one reviewer. Model routing reserves 128 tokens. A preview cannot predict which names a model will select. All profiles preserve project context.

## Choose a lower limit

The minimum is 64 tokens per planned reviewer, 64 for a planned challenge, 128 for synthesis and 128 if routing uses a model. With two reviewers, lean requires 256 in standard mode or 320 in debate. The CLI rejects smaller budgets before calling a provider.

Allocations are fixed before dispatch. A skipped challenge or failed review leaves its allocation unused. Tight limits can truncate replies. Input tokens, cache usage and provider charges are separate.

## Capture a live decision and usage

Set up [credentials and optional pricing](configuration.md) first. This command sends the question and relevant context to the configured providers and can incur charges.

```sh
agent-council run --profile lean --mode debate --max-tokens 900 --stats --json "Should we migrate this quarter?" > review.json 2> review-stats.json
```

On success, read the decision from stdout and the stage report from stderr. Check the exit code before parsing either file. Errors can also appear on stderr. Each timed stage reports elapsed seconds. Concurrent reviewer times overlap. A missing response can leave only timing and a null cost. Missing rates or unavailable usage also produce a null estimate. Keep review files private.

## Output limits by profile

| Profile | Maximum reviewers | Standard output limit | Debate output limit |
| --- | ---: | ---: | ---: |
| Lean | 2 | 1,100 tokens | 1,300 tokens |
| Balanced | 3 | 4,700 tokens | 5,200 tokens |
| Deep | 4 | 8,128 tokens | 8,628 tokens |
| Adaptive (opt-in) | Depends on selected profile | Uses selected limit | Uses selected limit |

`review` and `plan` default to lean. `run` defaults to balanced. The limits cover generated output across Council calls. Input tokens and charges are separate. Add `--stats` to a live Council command for stage usage on stderr, leaving stdout available for JSON or Markdown. [Privacy and pricing](https://github.com/dskarthik96/agent-council-cli/blob/main/docs/configuration.md)
