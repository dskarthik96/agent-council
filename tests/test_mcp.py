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
                self.assertEqual({tool.name for tool in tools.tools}, {"council_demo", "council_frame"})
                framed = await session.call_tool("council_frame", {"brief": {"decision": "Choose", "options": ["A", "B"]}})
                self.assertIn("constraint", framed.structuredContent["follow_up"])
                result = await session.call_tool("council_demo", {"mode": "debate"})
                self.assertFalse(result.isError)
                self.assertTrue(result.structuredContent["demo"])
                self.assertTrue(result.structuredContent["challenge"]["text"])

    async def test_live_opt_in_and_missing_key(self):
        with TemporaryDirectory() as home:
            async with stdio_client(self.server_params("--enable-live", home=home)) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    tools = await session.list_tools()
                    self.assertEqual({tool.name for tool in tools.tools},
                                     {"council_demo", "council_frame", "council_review", "council_brief_review"})
                    result = await session.call_tool("council_review", {"question": "What should we try?"})
                    self.assertTrue(result.isError)
                    self.assertIn("ANTHROPIC_API_KEY", result.content[0].text)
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
