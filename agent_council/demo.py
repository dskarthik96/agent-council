"""Run the actual council orchestration with deterministic specialist responses."""
from types import SimpleNamespace

from agent_council import developer
from agent_council.leader.agent import LeaderAgent
from agent_council.skills.base import BaseSkill, SkillResponse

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


QUESTION = PAYMENT
ROUTE = '{"skills": ["strategist", "critic"]}'
PERSPECTIVES = {
    "strategist": "Limit exposure to the proposed 5% pilot and monitor duplicate charges.",
    "critic": "A timeout can hide a successful charge. Verify gateway deduplication.",
}


class FixtureSkill(BaseSkill):
    def __init__(self, name, answer):
        self.name = name
        self.answer = answer

    def respond(self, question, shared_context=""):
        return SkillResponse(text=self.answer, model="fixture")


class DemoCouncil(LeaderAgent):
    def _route(self, question, ctx):
        return self._parse_route(ROUTE)

    def _challenge(self, question, perspectives, ctx):
        return SkillResponse("Can a lost response cause two charges for the same payment attempt?", "fixture")

    def _judge(self, question, perspectives, ctx, challenge=None):
        return SkillResponse(
            text=PAYMENT_RESULT,
            model="fixture",
        )


def build_demo():
    return DemoCouncil(
        skills={name: FixtureSkill(name, answer) for name, answer in PERSPECTIVES.items()},
        shared_context=SimpleNamespace(build=lambda **kwargs: ""),
        memory=SimpleNamespace(get_context=lambda: "", add=lambda *args: None),
        store=None,
    )


def result(mode="standard"):
    """One offline payment review for the CLI, TUI and MCP."""
    evidence = developer.filter_source("plan", "sample", PAYMENT)
    review = build_demo().decide(QUESTION, mode=mode)
    return {**developer.review_result(review, evidence), "question": QUESTION,
            "demo": True, "sample": True, "stages": []}
