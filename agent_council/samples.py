"""Fictional reviews shared by the installed CLI and the terminal UI."""
from agent_council import decision, developer

MIGRATION = """Migrate orders to the new database on Friday.
Verify error rates after switching writes.
Roll back the application if errors rise."""
MIGRATION_RESULT = """Decision: Rehearse rollback before moving live orders.
Evidence: Reverting the application [L3] may strand orders written after cutover [L2].
Objection: Replication might already preserve those writes. The plan does not say.
Change: Add a reconciliation step to the rollback procedure.
Test: Create a test order after cutover, roll back and verify exactly one readable copy.
Pass: Try a small rollout with reconciliation enabled.
Fail: Pause cutover and repair write recovery before repeating the drill."""

PAYMENT = """Goal: recover checkout orders when the payment gateway times out.
Deploy the change to 5% of checkout traffic on Monday.
If a charge times out, retry it twice with a new request ID each time.
Mark the order paid when any request succeeds.
Verify that checkout completion improves after one hour.
Roll back if the checkout error rate increases."""
PAYMENT_RESULT = """Decision: Hold the 5% rollout until retries are safe against duplicate charges.
Evidence: A timeout [L3] can hide a successful charge. Completion rate [L5] would miss duplicates.
Objection: A new request ID is fine if the gateway deduplicates by a separate stable key. Verify that contract.
Change: Persist one idempotency key per payment attempt, reuse it for retries and reconcile unknown outcomes.
Test: In a sandbox, drop the response after a successful charge and retry twice. Expect one charge and one paid order.
Pass: Pilot at 5% with duplicate-charge monitoring and a stop condition.
Fail: Keep automatic retries disabled and reconcile ambiguous payments before retrying."""


def result(payment=False):
    text = PAYMENT_RESULT if payment else MIGRATION_RESULT
    evidence = developer.filter_source("plan", "sample", PAYMENT if payment else MIGRATION)
    return {"decision": {"text": text}, "decision_card": decision.parse(text),
            "input": evidence.summary(), "references": evidence.references(text),
            "failures": {}, "challenge": None, "stages": [], "sample": True}
