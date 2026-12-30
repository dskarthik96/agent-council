# Decision review pilot plan

## First slice

Support a structured decision brief and a Markdown record through the CLI. Start with the build-versus-buy and rollout examples. Use the existing Council engine so findings apply to the CLI and MCP review flow.

A brief names a decision, at least two options, constraints, and success criteria. An offline preview catches bad input before a provider call. The record captures the input, recommendation, challenge when present, and any failed stages.

## Next slice

1. Ask one focused follow-up when a missing fact could reverse the recommendation. Let the user answer or proceed with the assumption identified in the record.
2. Accept explicitly selected evidence files with size limits. Assign stable source labels to excerpts, make the model identify the evidence behind important claims, and verify that cited labels exist. Distinguish fact, inference, and unsupported claim.
3. Make the strongest objection, next experiment, and review trigger explicit fields after evaluating how reliably models return them. Offer the same brief inputs and record through MCP once their CLI shape is stable.

## Evaluation

Collect real decisions from testers with permission to reuse them. Compare a single model, standard Council, and debate Council on the same inputs. Record model settings, runtime, token usage, and any partial failures. Score blinded outputs for material risks found, evidence and assumptions distinguished, realistic alternatives, and usefulness of the next step. Keep examples with known outcomes separate from live decisions.

For an Agensi pilot, verify which model calls run on which account, who pays, what the approval screen shows, and what data the platform keeps. Start with three testers who can complete a first run unaided. At least one should bring a real decision. Track whether anyone returns with a second decision before investing in hosted infrastructure or more tools.
