"""
BaseSkill — the interface every Council skill implements.

A skill is a self-contained agent module: one role, one system prompt,
one respond() method. Skills can be used standalone or wired into a Council.

To create a custom skill:
    from agent_council.skills.base import BaseSkill, SkillResponse

    class MySkill(BaseSkill):
        name = "my-skill"
        description = "What this skill does"
        default_model = "claude-haiku-4-5-20251001"
        system_prompt = "You are..."

        # respond() is inherited — no extra code needed
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass
class SkillResponse:
    text: str
    model: str
    input_tokens: int = 0
    output_tokens: int = 0
    cache_read_tokens: int = 0
    cache_write_tokens: int = 0

    @property
    def total_tokens(self) -> int:
        return self.input_tokens + self.output_tokens

    @property
    def cost_note(self) -> str:
        saved = self.cache_read_tokens
        return f"{self.total_tokens} tok" + (f" ({saved} cached)" if saved else "")


class BaseSkill:
    name: str = "base"
    description: str = ""
    default_model: str = "claude-haiku-4-5-20251001"
    system_prompt: str = "You are a helpful assistant."

    def __init__(
        self,
        model: Optional[str] = None,
        extra_instructions: str = "",
    ) -> None:
        self.model = model or self.default_model
        self.extra_instructions = extra_instructions
        self.target = None

    def _build_system(self, shared_context: str = "") -> list[dict]:
        """
        Construct the system message array.

        shared_context is written once and cached across all agent calls in a session —
        every skill reads it from cache rather than paying full input token price.
        """
        blocks: list[dict] = []

        if shared_context:
            blocks.append({
                "type": "text",
                "text": f"## Shared Project Context\n{shared_context}",
                "cache_control": {"type": "ephemeral"},
            })

        role = self.system_prompt
        if self.extra_instructions:
            role += f"\n\n## Additional Instructions\n{self.extra_instructions}"

        blocks.append({
            "type": "text",
            "text": role,
            "cache_control": {"type": "ephemeral"},
        })

        return blocks

    def respond(
        self,
        question: str,
        shared_context: str = "",
        conversation: Optional[list[dict]] = None,
        *, max_tokens: int = 1024,
    ) -> SkillResponse:
        from agent_council.providers import Target

        target = self.target or Target(
            "anthropic" if self.model.startswith("claude-") else "ollama", self.model)
        messages = [*(conversation or []), {"role": "user", "content": question}]
        return target.ask(self._build_system(shared_context), messages, max_tokens)
