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
