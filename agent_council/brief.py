"""Validate decision inputs and render a shareable review."""
from __future__ import annotations

import json
from agent_council import decision
from pathlib import Path

FIELDS = ("decision", "options", "constraints", "success_criteria")


def load_brief(path: Path) -> dict:
    return normalize_brief(json.loads(path.read_text(encoding="utf-8")))


def normalize_brief(brief: dict) -> dict:
    if not isinstance(brief, dict):
        raise ValueError("A decision brief must be a JSON object.")
    unknown = sorted(brief.keys() - set(FIELDS))
    if unknown:
        raise ValueError(f"Unknown brief fields: {', '.join(unknown)}.")

    decision = brief.get("decision")
    if not isinstance(decision, str) or not decision.strip():
        raise ValueError("Provide a non-empty decision.")
    normalized = {"decision": decision.strip()}
    for name in FIELDS[1:]:
        items = brief.get(name, [])
        if not isinstance(items, list) or any(
            not isinstance(item, str) or not item.strip() for item in items
        ):
            raise ValueError(f"{name} must be a list of non-empty strings.")
        normalized[name] = [item.strip() for item in items]
    if len(set(normalized["options"])) < 2:
        raise ValueError("Provide at least two distinct options.")
    return normalized


def review_prompt(brief: dict) -> str:
    return (
        "Review this decision brief. Compare the options against the supplied constraints "
        "and success criteria. State the highest-impact missing fact and any assumption "
        "needed to proceed. Give a practical next step and say what finding should trigger "
        "another review. Distinguish user-provided facts from your own inferences.\n\n"
        + json.dumps(brief, ensure_ascii=False, indent=2)
    )


def render_markdown(result: dict, *, brief: dict | None = None, view="full") -> str:
    lines = ["# Decision record", ""]
    if result.get("demo"):
        lines.extend(["*Offline example using fictional responses.*", ""])
    lines.extend(["## Decision to make", "", brief["decision"] if brief else result["question"], ""])
    if brief:
        for title, name in (("Options", "options"), ("Constraints", "constraints"),
                            ("Success criteria", "success_criteria")):
            if brief[name]:
                lines.extend([f"### {title}", "", *(f"- {item}" for item in brief[name]), ""])
    if result.get("routing_fallback"):
        lines.extend(["*Routing fallback used. Verify the selected reviewers.*", ""])
    lines.extend(["## Council recommendation", "", decision.render(result, view, markdown=True), ""])
    if view == "full" and result["challenge"]:
        lines.extend(["## Challenge", "", result["challenge"]["text"], ""])
    if result["failures"]:
        lines.extend(["## Unavailable stages", "",
                      *(f"- {name}: {reason}" for name, reason in result["failures"].items()), ""])
    lines.extend([f"_Mode: {result['mode']} · Specialists: {', '.join(result['skills_consulted'])}_", ""])
    return "\n".join(lines)
