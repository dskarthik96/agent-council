from importlib.util import find_spec
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

if find_spec('mcp') is not None:
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
else:
    ClientSession = None


@unittest.skipIf(ClientSession is None, "Install the MCP extra to run transport tests")
class MCPTransportTests(unittest.IsolatedAsyncioTestCase):
    async def test_demo_only_server(self):
        async with stdio_client(self.server_params()) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                tools = await session.list_tools()
                self.assertEqual({tool.name for tool in tools.tools}, {"council_demo", "council_frame", "council_preview"})
                preview = await session.call_tool("council_preview", {
                    "kind": "plan", "text": "Deploy on Friday", "max_tokens": 800})
                self.assertTrue(preview.structuredContent["offline"])
                self.assertEqual(preview.structuredContent["max_output_tokens"], 800)
                self.assertNotIn("Deploy on Friday", str(preview.structuredContent))
                rejected = await session.call_tool("council_preview", {
                    "kind": "patch", "text": "+password=private-example"})
                self.assertTrue(rejected.isError)
                self.assertNotIn("private-example", str(rejected.content))
                framed = await session.call_tool("council_frame", {"brief": {"decision": "Choose", "options": ["A", "B"]}})
                self.assertIn("constraint", framed.structuredContent["follow_up"])
                result = await session.call_tool("council_demo", {"mode": "debate"})
                self.assertFalse(result.isError)
                self.assertTrue(result.structuredContent["demo"])
                self.assertIn("duplicate charges", result.structuredContent["decision"]["text"])
                self.assertTrue(result.structuredContent["challenge"]["text"])

    async def test_live_opt_in_and_missing_key(self):
        with TemporaryDirectory() as home:
            async with stdio_client(self.server_params("--enable-live", home=home)) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    tools = await session.list_tools()
                    self.assertEqual({tool.name for tool in tools.tools},
                                     {"council_demo", "council_frame", "council_review", "council_brief_review",
                                      "council_preview", "council_review_text"})
                    result = await session.call_tool("council_review", {"question": "What should we try?"})
                    self.assertTrue(result.isError)
                    self.assertIn("ANTHROPIC_API_KEY", result.content[0].text)
                    live = await session.call_tool("council_review_text", {
                        "kind": "patch", "text": "+change"})
                    self.assertTrue(live.isError)
                    self.assertIn("ANTHROPIC_API_KEY", live.content[0].text)
                    empty = await session.call_tool("council_review", {"question": " "})
                    self.assertTrue(empty.isError)
                    self.assertIn("12,000", empty.content[0].text)

    @staticmethod
    def server_params(*args, home=""):
        return StdioServerParameters(
            command=sys.executable,
            args=["-m", "agent_council.mcp_server", *args],
            env={"AGENT_COUNCIL_HOME": str(Path(home).resolve()),
                 "ANTHROPIC_API_KEY": "", "AGENT_COUNCIL_CONFIG": ""},
        )

    async def test_live_artifact_citations_and_budget(self):
        from unittest.mock import patch
        from agent_council.mcp_server import create_server
        from agent_council.skills.base import SkillResponse

        limits = []

        def reply(system, messages, limit):
            limits.append(limit)
            return SkillResponse("Verify rollback [L1] and check [L99]", "fixture")

        with TemporaryDirectory() as home, patch.dict("os.environ", {
            "AGENT_COUNCIL_HOME": home, "ANTHROPIC_API_KEY": "fixture"
        }), patch("agent_council.providers.Target.ask", side_effect=reply):
            config = Path(home) / "config.yaml"
            from agent_council.runtime import DEFAULT_CONFIG
            config.write_bytes(DEFAULT_CONFIG.read_bytes())
            server = create_server(enable_live=True, config=config)
            _, data = await server.call_tool("council_review_text", {
                "kind": "plan", "text": "Deploy on Friday", "mode": "debate", "max_tokens": 900})
            self.assertEqual(sum(limits), 900)
            self.assertEqual(len(limits), 4)
            self.assertNotIn("question", data)
            self.assertEqual(data["references"]["matched"], {"L1": "Deploy on Friday"})
            self.assertEqual(data["references"]["unknown"], ["L99"])
