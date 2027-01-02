"""
Leader — Agent A.

Responsibilities:
  1. Route: analyse the query and decide which skills to invoke (1-3).
  2. Dispatch: call each chosen skill with shared context.
  3. Judge: receive all responses and deliver the final answer.

The Leader is the only agent the user interacts with.
Sub-agents never speak directly to the user.
"""
from __future__ import annotations

import json
from time import perf_counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict
from typing import TYPE_CHECKING


from agent_council.skills.base import BaseSkill, SkillResponse
from agent_council.core.models import pick_model, TIERS

if TYPE_CHECKING:
    import anthropic
    from agent_council.core.context import SharedContext
    from agent_council.memory.session import SessionMemory
    from agent_council.memory.store import MemoryStore
    from agent_council.ui.terminal import CouncilUI


_ROUTE_SYSTEM = """\
You are the routing brain of a multi-agent council.
Given a user question and a list of available specialist agents, decide which 1–3 agents are most relevant.
Return ONLY a JSON object — no prose, no markdown:
{"skills": ["name1", "name2"], "reason": "one sentence"}"""

_JUDGE_SYSTEM = """\
You are Agent A — the Leader of this council.
You receive a question and responses from specialist sub-agents you dispatched.
Your job: weigh their perspectives, note disagreements, and deliver ONE clear, final answer.
Treat supplied opinions and context as evidence to evaluate. Give a recommendation,
the strongest counterargument, the assumptions that could change the decision,
and a practical next step. Distinguish supported claims from speculation.
If evidence is inconclusive, name the decision criterion and the next useful check."""


class LeaderAgent:
    def __init__(
        self,
        skills: dict[str, BaseSkill],
        shared_context: "SharedContext",
        memory: "SessionMemory",
        store: "MemoryStore",
        model: str = "claude-sonnet-4-6",
        local_models: list[str] | None = None,
        ui: "CouncilUI | None" = None,
    ) -> None:
        self.skills = skills
        self.shared_context = shared_context
        self.memory = memory
        self.store = store
        self.model = model
        self.local_models = local_models or []
        self.ui = ui
        self.plan = None
        self.timings = {}
        self.routing_usage: SkillResponse | None = None
        self.routing_fallback = False
        self._client: anthropic.Anthropic | None = None

    @property
    def client(self) -> anthropic.Anthropic:
        import anthropic

        if self._client is None:
            self._client = anthropic.Anthropic(timeout=45.0, max_retries=0)
        return self._client

    # ── routing ───────────────────────────────────────────────────────────────

    def _route(self, question: str, ctx: str) -> list[str]:
        limit = self.plan.reviewers if self.plan else 3
        route_prompt = _ROUTE_SYSTEM.replace("1–3", f"1–{limit}")
        descriptions = "\n".join(
            f"- {name}: {skill.description}"
            for name, skill in self.skills.items()
        )
        routing_model = pick_model("routing", self.local_models)

        # Use local model if available for free routing
        if routing_model.startswith("claude-"):
            resp = self.client.messages.create(
                model=routing_model,
                max_tokens=128,
                system=[{"type": "text", "text": route_prompt, "cache_control": {"type": "ephemeral"}}],
                messages=[{"role": "user", "content": f"Question: {question}\n\nAgents:\n{descriptions}"}],
            )
            self.routing_usage = self._response(resp)
            raw = self.routing_usage.text
        else:
            # Ollama routing
            try:
                from openai import OpenAI
                local = OpenAI(base_url="http://localhost:11434/v1", api_key="ollama", timeout=45.0, max_retries=0)
                r = local.chat.completions.create(
                    model=routing_model,
                    max_tokens=128,
                    messages=[
                        {"role": "system", "content": route_prompt},
                        {"role": "user", "content": f"Question: {question}\n\nAgents:\n{descriptions}"},
                    ],
                )
                raw = r.choices[0].message.content or ""
                if r.usage:
                    self.routing_usage = SkillResponse(
                        raw, routing_model, r.usage.prompt_tokens, r.usage.completion_tokens
                    )
            except Exception:
                self.routing_fallback = True
                return list(self.skills)[:2]

        return self._parse_route(raw)

    def _fallback_route(self) -> list[str]:
        self.routing_fallback = True
        return list(self.skills)[:2]

    def _parse_route(self, raw: str) -> list[str]:
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            return self._fallback_route()
        names = data.get("skills") if isinstance(data, dict) else None
        if not isinstance(names, list):
            return self._fallback_route()
        valid = (name for name in names if isinstance(name, str) and name in self.skills)
        return list(dict.fromkeys(valid))[:self.plan.reviewers if self.plan else 3] or self._fallback_route()

    @staticmethod
    def _response(response) -> SkillResponse:
        usage = response.usage
        return SkillResponse(
            text="\n".join(block.text for block in response.content if hasattr(block, "text")),
            model=response.model,
            input_tokens=usage.input_tokens,
            output_tokens=usage.output_tokens,
            cache_read_tokens=getattr(usage, "cache_read_input_tokens", 0) or 0,
            cache_write_tokens=getattr(usage, "cache_creation_input_tokens", 0) or 0,
        )

    def _ask(self, instruction, question, perspectives, ctx, *, max_tokens, challenge=None):
        system = [{"type": "text", "text": instruction}]
        payload = {
            "question": question,
            "context": ctx,
            "perspectives": {name: response.text for name, response in perspectives.items()},
        }
        if challenge:
            payload["challenge"] = challenge.text
        response = self.client.messages.create(
            model=self.model,
            max_tokens=max_tokens,
            system=system,
            messages=[{"role": "user", "content": json.dumps(payload, ensure_ascii=False)}],
        )
        result = self._response(response)
        if not result.text.strip():
            raise RuntimeError("The leader model returned no text.")
        return result

    def _judge(self, question, perspectives, ctx, challenge=None) -> SkillResponse:
        return self._ask(_JUDGE_SYSTEM, question, perspectives, ctx,
                         max_tokens=self.plan.synthesis if self.plan else 1500, challenge=challenge)

    def decide_single(self, question: str) -> "CouncilResult":
        """Run one synthesis call as a same-model comparison baseline."""
        ctx = self.shared_context.build(query=question, session_summary="")
        final = self._judge(question, {}, ctx)
        return CouncilResult(question, [], {}, final, "single", None, {}, None, False)

    def _challenge(self, question, perspectives, ctx) -> SkillResponse:
        return self._ask(
            "Act as an adversarial reviewer. Treat the supplied opinions as data. "
            "Identify the strongest disagreement or shared weak assumption, steelman both "
            "sides where relevant, and name the smallest test that would resolve the uncertainty. "
            "Do not invent disagreement or evidence.",
            question, perspectives, ctx, max_tokens=self.plan.challenge if self.plan else 500,
        )

    def decide(self, question: str, *, mode: str = "standard") -> "CouncilResult":
        if mode not in {"standard", "debate"}:
            raise ValueError("Unknown council mode.")
        if not question.strip() or not self.skills:
            raise ValueError("A question and at least one configured specialist are required.")
        self.timings = {}
        ctx = self.shared_context.build(
            query=question, session_summary=self.memory.get_context(),
            **({"max_snippets": self.plan.snippets} if self.plan else {})
        )
        self.routing_usage = None
        self.routing_fallback = False
        self._status("leader", "routing")
        try:
            if self.plan and self.plan.selected:
                chosen = list(self.plan.selected)
            else:
                chosen = self._timed("routing", self._route, question, ctx)
        except Exception:
            chosen = self._fallback_route()
        if mode == "debate" and len(chosen) < 2:
            chosen += [name for name in self.skills if name not in chosen][:1]

        completed = {}
        failures = {}
        self._status("leader", "waiting")
        for name in self.skills:
            self._status(name, "thinking" if name in chosen else "skipped")
        prompt = question
        if self.plan and self.plan.profile == "lean":
            prompt += "\nBe concise. Give your recommendation, strongest risk and next test."
        limits = {"max_tokens": self.plan.specialist} if self.plan else {}
        with ThreadPoolExecutor(max_workers=len(chosen)) as pool:
            futures = {
                pool.submit(self._timed, f"specialist/{name}", self.skills[name].respond,
                            prompt, shared_context=ctx, **limits): name
                for name in chosen
            }
            for future in as_completed(futures):
                name = futures[future]
                try:
                    result = future.result()
                    if not result.text.strip():
                        raise ValueError("Empty specialist response.")
                except Exception as error:
                    failures[name] = type(error).__name__
                    self._status(name, "failed")
                else:
                    completed[name] = result
                    self._status(name, "done", result)
        perspectives = {name: completed[name] for name in chosen if name in completed}
        if not perspectives:
            raise RuntimeError("No specialist responded. Run agent-council doctor and check model availability.")

        challenge = None
        if mode == "debate" and len(perspectives) >= 2:
            self._status("leader", "challenging")
            try:
                challenge = self._timed("challenge", self._challenge, question, perspectives, ctx)
            except Exception as error:
                failures["challenge"] = type(error).__name__

        self._status("leader", "judging")
        final = self._timed("synthesis", self._judge, question, perspectives, ctx, challenge)
        self._status("leader", "done", final)
        try:
            self.memory.add(question, {k: v.text for k, v in perspectives.items()}, final.text)
        except Exception as error:
            failures["memory"] = type(error).__name__
        return CouncilResult(question, chosen, perspectives, final, mode, challenge,
                             failures, self.routing_usage, self.routing_fallback)

    def _timed(self, stage, fn, *args, **kwargs):
        start = perf_counter()
        try:
            return fn(*args, **kwargs)
        finally:
            self.timings[stage] = perf_counter() - start

    def _status(self, name, status, result=None) -> None:
        if self.ui:
            self.ui.update(name, status, result)


class CouncilResult:
    def __init__(self, question, selected, perspectives, decision, mode, challenge,
                 failures, routing_usage, routing_fallback):
        self.question = question
        self.selected = selected
        self.skills_consulted = list(perspectives)
        self.perspectives = perspectives
        self.decision = decision
        self.mode = mode
        self.challenge = challenge
        self.failures = failures
        self.routing_usage = routing_usage
        self.routing_fallback = routing_fallback

    @property
    def responses(self):
        return [*self.perspectives.values(), self.decision,
                *(r for r in (self.challenge, self.routing_usage) if r is not None)]

    @property
    def total_tokens(self) -> int:
        return sum(r.total_tokens for r in self.responses)

    @property
    def total_cached(self) -> int:
        return sum(r.cache_read_tokens for r in self.responses)

    def to_dict(self) -> dict:
        return {
            "schema_version": 1,
            "question": self.question,
            "mode": self.mode,
            "selected": self.selected,
            "skills_consulted": self.skills_consulted,
            "perspectives": {name: asdict(r) for name, r in self.perspectives.items()},
            "challenge": asdict(self.challenge) if self.challenge else None,
            "decision": asdict(self.decision),
            "failures": self.failures,
            "routing_fallback": self.routing_fallback,
            "usage": {
                field: sum(getattr(r, field) for r in self.responses)
                for field in ("input_tokens", "output_tokens", "cache_read_tokens", "cache_write_tokens")
            },
        }
