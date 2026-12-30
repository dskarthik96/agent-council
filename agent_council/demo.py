"""Run the actual council orchestration with deterministic specialist responses."""
import json
from types import SimpleNamespace

from agent_council.brief import render_markdown
from agent_council.leader.agent import LeaderAgent
from agent_council.skills.base import BaseSkill, SkillResponse

QUESTION = "Should a small team build or buy its first LLM evaluation tool?"
ROUTE = '{"skills": ["strategist", "critic"]}'
PERSPECTIVES = {
    "strategist": "Start with a hosted trial to learn which evaluations matter.",
    "critic": "Keep test cases portable so switching vendors stays practical.",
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
        return SkillResponse("Test whether evaluation cases can be exported intact.", "fixture")

    def _judge(self, question, perspectives, ctx, challenge=None):
        return SkillResponse(
            text="Trial a hosted tool with ten portable evaluation cases.",
            model="fixture",
        )


def build_demo():
    return DemoCouncil(
        skills={name: FixtureSkill(name, answer) for name, answer in PERSPECTIVES.items()},
        shared_context=SimpleNamespace(build=lambda **kwargs: ""),
        memory=SimpleNamespace(get_context=lambda: "", add=lambda *args: None),
        store=None,
    )


def main(*, json_output=False, markdown=False, mode="standard"):
    result = build_demo().decide(QUESTION, mode=mode)
    if json_output or markdown:
        data = {"demo": True, **result.to_dict()}
        print(json.dumps(data, ensure_ascii=False) if json_output else render_markdown(data))
        return
    print("Offline demo (fixture responses)")
    print(result.question)
    for name, response in result.perspectives.items():
        print(f"{name}: {response.text}")
    if result.challenge:
        print(f"Challenge: {result.challenge.text}")
    print(f"Decision: {result.decision.text}")


if __name__ == "__main__":
    main()
