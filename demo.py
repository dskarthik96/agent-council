"""Run the actual council orchestration with deterministic specialist responses."""
from types import SimpleNamespace

from leader.agent import LeaderAgent
from skills.base import BaseSkill, SkillResponse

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

    def _judge(self, question, perspectives, ctx):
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


def main():
    result = build_demo().decide(QUESTION)
    print("Offline demo (fixture responses)")
    print(result.question)
    for name, response in result.perspectives.items():
        print(f"{name}: {response.text}")
    print(f"Decision: {result.decision.text}")


if __name__ == "__main__":
    main()
