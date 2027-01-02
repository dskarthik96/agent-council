"""Local MCP server for Agent Council."""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
from pathlib import Path
from typing import Any, Literal

from agent_council import __version__, workbench
from agent_council.brief import normalize_brief
from agent_council.demo import QUESTION, build_demo
from agent_council.runtime import build_leader, resolve_config

Mode = Literal["standard", "debate"]
MAX_QUESTION_LENGTH = 12_000


def review(question: str, mode: Mode, config: Path | None) -> dict[str, Any]:
    """Run a fresh council session using the same configuration as the CLI."""
    question = question.strip()
    if not question or len(question) > MAX_QUESTION_LENGTH:
        raise ValueError("Provide a question between 1 and 12,000 characters.")

    cfg, root, _ = resolve_config(config)
    if not os.getenv("ANTHROPIC_API_KEY"):
        raise ValueError("Set ANTHROPIC_API_KEY for live reviews, or call council_demo.")

    leader, _, _ = build_leader(cfg, root)
    return leader.decide(question, mode=mode).to_dict()


def review_brief(brief, method, config):
    cfg, root, _ = resolve_config(config)
    if not os.getenv("ANTHROPIC_API_KEY"):
        raise ValueError("Set ANTHROPIC_API_KEY for live reviews, or call council_demo.")
    return workbench.review(brief, method, build_leader(cfg, root)[0])


def create_server(*, enable_live: bool = False, config: Path | None = None):
    from mcp.server.fastmcp import FastMCP
    from mcp.server.fastmcp.exceptions import ToolError

    server = FastMCP(
        "Agent Council",
        instructions="Use council_demo to try a decision review without model calls. "
        "Live review tools send the question and configured context "
        "to the models selected by the operator. Confirm the user wants a live review.",
    )
    live_slot = asyncio.Lock()

    @server.tool(structured_output=True)
    def council_demo(mode: Mode = "standard") -> dict[str, Any]:
        """Return a fixed example decision without credentials or provider calls."""
        return {"demo": True, **build_demo().decide(QUESTION, mode=mode).to_dict()}

    @server.tool(structured_output=True)
    def council_frame(brief: dict[str, Any]) -> dict[str, Any]:
        """Validate a brief and suggest one follow-up. Does not call a model."""
        if len(json.dumps(brief, ensure_ascii=False)) > MAX_QUESTION_LENGTH:
            raise ToolError("Keep the decision brief under 12,000 characters.")
        return workbench.frame(normalize_brief(brief))

    async def run_live(operation, *args):
        if live_slot.locked():
            raise ToolError("A live review is already running. Try again when it finishes.")

        async with live_slot:
            task = asyncio.create_task(asyncio.to_thread(operation, *args, config))
            try:
                return await asyncio.shield(task)
            except asyncio.CancelledError:
                # The provider call still runs in its thread. Keep its slot until it finishes.
                await asyncio.gather(task, return_exceptions=True)
                raise
            except ValueError as exc:
                message = str(exc)
                if not message.startswith(("Set ANTHROPIC_API_KEY", "Provide a question")):
                    message = "Invalid Council configuration. Run agent-council doctor."
                raise ToolError(message) from None
            except Exception as exc:
                raise ToolError(
                    f"Council review failed ({type(exc).__name__}). "
                    "Check model access with agent-council doctor and a CLI live run."
                ) from None

    if enable_live:

        @server.tool(structured_output=True)
        async def council_review(question: str, mode: Mode = "standard") -> dict[str, Any]:
            """Review a real decision. This may send context externally and incur model costs."""
            return await run_live(review, question, mode)

        @server.tool(structured_output=True)
        async def council_brief_review(
            brief: dict[str, Any], method: Literal["single", "standard", "debate"] = "standard",
        ) -> dict[str, Any]:
            """Review a structured brief. This sends context to a provider and may incur charges."""
            normalized = council_frame(brief)["brief"]
            return await run_live(review_brief, normalized, method)

    return server


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="agent-council-mcp")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("--config", type=Path, help="Use this Council YAML config for live reviews.")
    parser.add_argument("--enable-live", action="store_true", help="Expose provider-backed reviews.")
    args = parser.parse_args(argv)
    try:
        server = create_server(enable_live=args.enable_live, config=args.config)
    except ImportError:
        print("Install MCP support with python -m pip install 'agent-council-cli[mcp]'.", file=sys.stderr)
        return 1
    server.run(transport="stdio")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
