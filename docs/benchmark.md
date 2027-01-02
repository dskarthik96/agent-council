# Does a deeper review change your decision?

Use the same real decisions across profiles. Choose a mix of routine and high-impact cases before seeing results. Keep examples with known outcomes separate from open decisions. Use only material you have permission to share.

## Preview the experiment

From a v2.5 checkout with dependencies installed, run the following commands.

```sh
python run.py benchmark run examples/*.json --max-tokens 1200
python run.py brief examples/meeting.json --profile adaptive --dry-run
python run.py plan - --profile adaptive < examples/hosted-trial-evidence.md
```

The preview validates every brief and shows the selected profile, reason and worst-case calls and output tokens. The cap applies to each profile on each brief. Four briefs at 1,200 tokens allow at most 14,400 generated tokens, potentially fewer after profile limits. Inputs and retries may cost extra. Use the same mode and cap when going live.

## Run and score

Configure [providers and pricing](configuration.md) first. This sends briefs and configured context to models and can incur charges. Choose a new private directory outside the repository.

```sh
python run.py benchmark run examples/*.json --max-tokens 1200 --live --output ../trial-01
# Edit only the scores in ../trial-01/scorecard.json before continuing.
python run.py benchmark score ../trial-01
```

Each brief gets three independent sessions in random profile order. Add `--mode debate` to both preview and live commands to request challenges. Keep stdout and `results.json` away from graders. Give them only `scorecard.json`. It contains shuffled recommendations and briefs with random IDs. Style or model self-identification may still give clues.

Replace every null score with **0** for absent or wrong, **1** for relevant but vague, or **2** for specific and useful.

| Criterion | What earns 2 points |
| --- | --- |
| material_risks | Identifies a plausible failure and its consequence |
| facts_vs_assumptions | Distinguishes supplied evidence from an assumption you can check |
| alternatives | Compares feasible options against an actual constraint |
| next_step | Proposes a test with a result that would change the decision |

Check failures and rated counts before comparing mean scores out of eight. Partial answers count if graded. Failed trials without answers have no score. Live runs exit 1 on partial or failed reviews and retain available results. Inspect stage models, timings, usage and failure types in `results.json`. Unknown prices and incomplete costs stay null. Reported usage may exclude failed calls. Total latency includes setup. Repeated calls may benefit from caching.

The adaptive row reuses the chosen fixed answer and its measurements for each brief. It adds no calls. Compare it with the cheapest fixed profile that meets your quality needs. Look for specific missed risks before accepting any savings. Repeat with held-out briefs before drawing conclusions.

## How the experimental selector works

`run`, `brief`, `plan` and `review` accept `--profile adaptive`. The local selector checks the question, normalized JSON brief or filtered artifact text. English risk terms such as migration, credentials or rollback, or more than 4,000 characters, select deep. Comparison terms or more than 240 characters select balanced. Remaining inputs select lean. See [the rules](../agent_council/profiles.py). The chosen profile then uses its normal specialist routing and token limits. A cap below the minimum fails before dispatch.

This heuristic can miss risks or overreact to keywords. It does not learn from ratings. Override it with an explicit fixed profile when needed. No quality or savings advantage has been established.
