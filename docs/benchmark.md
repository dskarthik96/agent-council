# Does a deeper review change your decision?

Use the same real decisions across profiles. Choose a mix of routine and high-impact cases before seeing results. Keep examples with known outcomes separate from open decisions. Use only material you have permission to share.

## Preview the experiment

Install with `python -m pip install "agent-council-cli[mcp,tui]==2.7.0rc2"`. If you have your own [decision brief](workbench.md#work-through-a-decision), run `agent-council benchmark run brief.json --max-tokens 1200` in its directory. For the four sample briefs below, run from the [candidate checkout](https://github.com/dskarthik96/agent-council-cli/tree/v2.7.0rc2).

```sh
agent-council benchmark run examples/*.json --max-tokens 1200
agent-council brief examples/meeting.json --profile adaptive --dry-run
agent-council plan - --profile adaptive < examples/hosted-trial-evidence.md
```

The preview validates every brief and shows the selected profile, reason and worst-case calls and output tokens. The cap applies to each profile on each brief. With the bundled configuration, four briefs at this cap allow up to 56 calls and 14,000 generated tokens in standard mode. Lean already caps output at 1,100 tokens. Inputs and retries may cost extra. Use the same mode and cap when going live.

## Run and score

Configure [providers and pricing](configuration.md) first. This sends briefs and configured context to models and can incur charges. Choose a new private directory outside the repository.

```sh
agent-council benchmark run examples/*.json --max-tokens 1200 --live --output ../trial-01
# Edit only the scores in ../trial-01/scorecard.json before continuing.
agent-council benchmark score ../trial-01
```

Each brief gets three independent sessions in random profile order. Add `--mode debate` to both preview and live commands to request challenges. Keep stdout and `results.json` away from graders. Give them only `scorecard.json`. It contains shuffled recommendations and briefs with random IDs. Style or model self-identification may still give clues.

Replace every null score with **0** for absent or wrong, **1** for relevant but vague, or **2** for specific and useful.

| Criterion | What earns 2 points |
| --- | --- |
| material_risks | Identifies a plausible failure and its consequence |
| facts_vs_assumptions | Distinguishes supplied evidence from an assumption you can check |
| alternatives | Compares feasible options against an actual constraint |
| next_step | Proposes a test with a result that would change the decision |

Check failures and rated counts before comparing mean scores out of eight. Partial answers count if graded. Optionally time how long a grader takes from opening an answer to identifying the confirmed issue. Enter positive `reading_seconds_to_finding` only for confirmed findings. Leave it null otherwise. The per-method median adds measured model latency to reading time and excludes setup. Report the timed count alongside it. Failed trials without answers have no score. Live runs exit 1 on partial or failed reviews and retain available results. Inspect stage models, timings, usage and failure types in `results.json`. Unknown prices and incomplete costs stay null. Reported usage may exclude failed calls. Total latency includes setup. Repeated calls may benefit from caching.

The adaptive row reuses the chosen fixed answer and its measurements for each brief. It adds no calls. Compare it with the cheapest fixed profile that meets your quality needs. Look for specific missed risks before accepting any savings. Repeat with held-out briefs before drawing conclusions.

## Compare one reviewer with Council on code changes (v2.7.0rc2)

Run `agent-council benchmark patches` offline first. Inspect the two built-in patches and the maximum budget. No repository files are used. Both cases implement the same free-shipping rule. A changes the outcome for exactly ten items, B is an equivalent rewrite. The known answers are withheld from the model prompts.

For a live comparison, configure pinned providers, disable auto-discovery and choose a fresh private output directory. This example can use **30 model calls** with the bundled roles and can incur charges. A cap applies per method per case. The single reviewer uses the synthesis model with the lean answer ceiling. All Council profiles run in standard mode.

```sh
agent-council benchmark patches --live --max-tokens 1200 --output ../patch-trial
# Grade the shuffled scorecard.json before reading results.json or stdout.
agent-council benchmark score ../patch-trial
```

Give graders only the scorecard and this rubric. Set `found` to 1 only for an answer that correctly identifies the ten-item regression in A. Otherwise set it to 0, including for B. Count unsupported findings in `false_positives` for both cases. Optionally time how long a grader takes from opening an answer to identifying the confirmed issue. Enter positive `reading_seconds_to_finding` only for confirmed findings. Leave it null otherwise. The per-method median adds measured model latency to reading time and excludes setup. Report the timed count alongside it. Failed trials without answers are counted separately from missed findings. Partial answers remain gradable. Report coverage, median latency, misses, false positives and estimated dollars per confirmed finding together. Missing pricing yields null. Inspect individual stages and usage in results.json.

This is a reproducible smoke test with one defect and one control. It cannot establish a general quality advantage. See [the developer trial](v2.6/developer-trial.md) for evidence collected so far.

## How the experimental selector works

`run`, `brief`, `plan` and `review` accept `--profile adaptive`. The local selector checks the question, normalized JSON brief or filtered artifact text. English risk terms such as migration, credentials or tenant isolation, or more than 4,000 characters, select deep. Comparison terms or more than 240 characters select balanced. Remaining inputs select lean. See [the rules](../agent_council/profiles.py). The chosen profile then uses its normal specialist routing and token limits. A cap below the minimum fails before dispatch.

This heuristic can miss risks or overreact to keywords. It does not learn from ratings. Override it with an explicit fixed profile when needed. No quality or savings advantage has been established.

## Paired comparisons in 2.7.0rc2

After completing the blinded brief scorecard, run `agent-council benchmark score DIRECTORY --compare`. Under `adaptive_vs_fixed`, each comparison reuses the chosen profile on the same brief. Wins and losses refer to quality. Deltas subtract the fixed profile from adaptive, so negative seconds indicate less time. Partial or failed pairs count as excluded. Missing prices produce null cost. Review failure counts alongside quality. For patch trials use ordinary `benchmark score DIRECTORY`. See the [pilot protocol](v2.7-candidate.md) for timing real developer sessions.

### How much review does this need?

You can preview which profile Council would choose and compare the cost of reviewing the same decision three ways. Try the [support queue brief](workbench.md#work-through-a-decision). Both commands run offline.

```sh
agent-council brief brief.json --profile adaptive --dry-run
agent-council benchmark run brief.json --max-tokens 1200
```

The first command selects **balanced** for this brief and explains why. The second previews lean, balanced and deep. With the bundled configuration, the three reviews together allow up to **14 calls and 3,500 generated tokens**. Input tokens are separate.

To find out whether extra reviewers catch a risk you missed, [run a blinded benchmark](#preview-the-experiment). Live trials require `--live` and a new `--output` directory and may incur charges. Grade the shuffled answers before opening the results. Council reuses the chosen profile’s answer to evaluate adaptive routing without a fourth review.
