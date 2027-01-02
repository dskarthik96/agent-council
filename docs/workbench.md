# Decision Workbench

Workbench methods compare review strategies. To set an output budget for a single question, use [CLI profiles](profiles.md).

The Workbench extends the decision brief into a record you can revisit. Try the offline steps first from the repository root, using the installed CLI or substituting `python run.py` for `agent-council`.

```sh
agent-council workbench frame examples/build-or-buy.json
agent-council workbench record examples/build-or-buy.json \
  --choice "Trial a hosted tool with one team" \
  --reason "A short trial leaves room to build if portability is poor." \
  --trigger "Any case cannot be reproduced from the export." \
  --output decision.json
agent-council workbench show decision.json --markdown
agent-council workbench revisit decision.json --evidence examples/hosted-trial-evidence.md --preview
```

Frame validates the brief and asks one follow-up if a constraint or a success criterion is missing. Update the brief yourself or proceed with the gap stated. The record stores your chosen option, rationale, and when to revisit it. You can include a review with `--review review.json`. Use another output path for a changed choice. Review and revisit leave the original decision file intact.

## Live comparison

With the provider key configured:

```sh
agent-council workbench review examples/build-or-buy.json --method debate > review.json
agent-council workbench compare examples/build-or-buy.json > comparison.json
agent-council workbench revisit decision.json --evidence examples/hosted-trial-evidence.md --method debate
```

Compare makes three live reviews on the same brief. The single-model baseline uses the same configured final model and synthesis prompt as Council, with no routing or specialists. Each result includes elapsed time, model output, and reported token counts. Use these counts and your provider pricing to calculate cost. Reported usage can omit failed calls. Compare can make up to 12 model calls, so try a single review first if you're establishing a budget.

Revisit sends the original brief, recorded choice, rationale, review trigger, and the text you explicitly supply. It asks what changed, whether it justifies a different choice, and what remains uncertain. It does not independently verify the new information.

## MCP pilot

The local server exposes `council_frame` to validate the same brief without a model. With `--enable-live`, `council_brief_review` reviews that brief through one chosen method and returns the same JSON shape as the CLI. Saving and revisiting private records are CLI workflows. See the [pilot criteria](decision-review-plan.md) before bringing an external distribution partner into live testing.

## What could go wrong during a database migration?

Consider a change that moves customer records to a new database. The plan says to roll back the application if errors rise. **What happens to records written after the switch?** An independent reviewer might spot that the old database will be missing those writes. Before launch, create a test record after cutover, rehearse the rollback, and check that the record survives.

## Work through a decision

Suppose your team is changing its support process. You want to reduce response times without leaving customers waiting during the transition. Save this as `brief.json` in any working directory.

```json
{
  "decision": "How should we introduce the new support queue?",
  "options": ["Pilot with one team", "Switch all teams on Monday"],
  "constraints": ["No extra staff", "Keep the old queue available for a week"],
  "success_criteria": ["Answer 90% of tickets within four hours"]
}
```

Run these commands offline to check the brief, record your own choice, and save the condition that would make you reconsider. Use a new output filename if you already have a decision record.

```sh
agent-council workbench frame brief.json
agent-council workbench record brief.json --choice "Pilot with one team" --reason "Keep the other teams on the existing queue during the trial." --trigger "Fewer than 90% of tickets get a reply within four hours." --output decision.json
agent-council workbench show decision.json --markdown
```

For model feedback, [configure a provider](configuration.md) and run `agent-council brief brief.json --mode debate --markdown`. Later, put the pilot results in `results.md` and inspect what would be sent with `agent-council workbench revisit decision.json --evidence results.md --preview`.

For example, if only 87 of 100 tickets received a reply within four hours, the pilot missed its 90% target. That meets the trigger you recorded. Before expanding, check where the 13 late tickets waited and whether the new queue caused the delay.

### Is another review worth it?

After [provider setup](configuration.md), use the same `brief.json` to compare a single model, standard Council, and debate. This optional command makes **three live reviews with up to 12 model calls**. It may incur charges.

```sh
agent-council workbench compare brief.json > comparison.json
```

In `comparison.json`, open `reviews.single`, `reviews.standard`, and `reviews.debate`. Each successful review includes `result.decision.text`, `result.usage`, `result.failures`, and `elapsed_seconds`. A failed review has an `error` field.

Read the recommendations before comparing the methods. Did an extra reviewer uncover a risk you could verify, change your choice, or suggest a better test? Compare that benefit with the elapsed time, token usage, and failed stages in the [Workbench results](https://github.com/dskarthik96/agent-council-cli/blob/main/docs/workbench.md#live-comparison). If the extra reviews repeat the first answer, use the simpler method next time.
