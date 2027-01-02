"""Offline planning for one-shot CLI reviews."""
from dataclasses import asdict, dataclass
import math
import re

# Maximum reviewers, output per reviewer, synthesis, knowledge excerpts.
PROFILES = {"lean": (2, 300, 500, 1), "balanced": (3, 1024, 1500, 3),
            "deep": (4, 1500, 2000, 5)}


@dataclass(frozen=True)
class Plan:
    profile: str
    reviewers: int
    routing: int
    specialist: int
    challenge: int
    synthesis: int
    snippets: int
    selected: tuple[str, ...]
    reason: str = ""

    def preview(self):
        return {
            **{k: v for k, v in asdict(self).items() if k != "reason" or v},
            "routing_method": "rules" if self.selected else "model",
            "max_calls": self.reviewers + bool(self.routing) + bool(self.challenge) + 1,
            "max_output_tokens": self.routing + self.reviewers * self.specialist
                                 + self.challenge + self.synthesis,
        }


RISK = {"low": "lean", "medium": "balanced", "high": "deep", "auto": "adaptive"}


def adaptive_profile(text):
    """Classify the supplied content before any provider calls."""
    if re.search(r"\b(production|migration|migrate|security|credentials?|authorization|permissions?|"
                 r"tenant[ _-]?(?:id|isolation)|cross[ -]tenant|access control|"
                 r"payments?|irreversible|data loss|pii|breach|delete|drop table)\b", text, re.I):
        return "deep", "high-impact change or sensitive data"
    if len(text) > 4000:
        return "deep", "more than 4000 characters"
    if len(text) > 240 or re.search(r"\b(compare|versus|vs|tradeoffs?|alternatives)\b", text, re.I):
        return "balanced", "comparison or more than 240 characters"
    return "lean", "short input without a detected risk signal"


def plan_run(agents, question, profile, mode, budget=None, *, content=None, risk=None):
    from agent_council.skills import REGISTRY

    if not agents or not question.strip():
        raise ValueError("Provide a question and at least one specialist.")
    roles = {name: cfg.get("skill", name) for name, cfg in agents.items()}
    if any(role not in REGISTRY for role in roles.values()):
        raise ValueError("Unknown specialist skill in config.")
    reason = ""
    if risk:
        profile = RISK[risk]
        reason = f"Explicit risk: {risk}"
    if profile == "adaptive":
        profile, reason = adaptive_profile(question if content is None else content)
        reason = "Automatic risk estimate: " + reason
    count, specialist, synthesis, snippets = PROFILES[profile]
    count = min(count, len(agents))
    selected = ()
    if profile == "lean":
        words = set(re.findall(r"[a-z]+", question.lower()))
        primary = "strategist"
        if words & {"implement", "deploy", "rollout", "migrate", "execute"}:
            primary = "executor"
        elif words & {"research", "evidence", "study", "sources"}:
            primary = "researcher"
        names = []
        for role in (primary, "critic", "strategist"):
            match = next((n for n in roles if roles[n] == role and n not in names), None)
            if match:
                names.append(match)
        selected = tuple((names + [n for n in roles if n not in names])[:count])
    routing = 0 if selected else 128
    challenge = (200 if selected else 500) if mode == "debate" and count >= 2 else 0
    # Allocate before dispatch. A failed call may still consume its entire reservation.
    available = count * specialist + challenge + synthesis
    if budget is not None:
        minimum = routing + 64 * (count + bool(challenge)) + 128
        if budget < minimum:
            raise ValueError(f"--max-tokens must be at least {minimum} for this review.")
        if budget < routing + available:
            extra = budget - minimum
            room = available - (minimum - routing)
            specialist = 64 + extra * (specialist - 64) // room
            if challenge:
                challenge = 64 + extra * (challenge - 64) // room
            synthesis = min(synthesis, budget - routing - count * specialist - challenge)
    return Plan(profile, count, routing, specialist, challenge, synthesis, snippets, selected, reason)


FIELDS = ("input_tokens", "output_tokens", "cache_read_tokens", "cache_write_tokens")


def stage_stats(result, timings, prices):
    rows = []
    responses = {"routing": result.routing_usage, "challenge": result.challenge,
                 "synthesis": result.decision}
    responses.update({f"specialist/{k}": v for k, v in result.perspectives.items()})
    for stage, elapsed in timings.items():
        row = {"stage": stage, "seconds": round(elapsed, 4), "estimated_usd": None}
        response = responses.get(stage)
        if response:
            usage = {key: getattr(response, key) for key in FIELDS}
            row.update(model=response.model, **usage)
            rates = prices.get(response.model, {})
            if isinstance(rates, dict) and any(usage.values()) and all(
                type(rates.get(k)) in (float, int) and math.isfinite(rates[k]) and rates[k] >= 0
                for k, value in usage.items() if value
            ):
                row["estimated_usd"] = sum(v * rates[k] for k, v in usage.items() if v) / 1e6
        rows.append(row)
    return rows
