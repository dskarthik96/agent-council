import io
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from contextlib import redirect_stdout, redirect_stderr
from unittest import TestCase
from unittest.mock import patch

from agent_council.cli import main
from agent_council.integrations import CLIENTS, skill


class IntegrationTests(TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()

    def invoke(self, *args, error=False, text="Deploy on Friday"):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err), patch("sys.stdin", io.StringIO(text)):
            code = main(list(args))
        self.assertEqual(code, int(error), err.getvalue())
        return err.getvalue() if error else out.getvalue()

    def install(self, client, *args, **kwargs):
        return self.invoke("integrate", client, "--project", str(self.root), *args, **kwargs)

    def test_skills_match_repo_and_need_no_mcp(self):
        for client, folder in zip(CLIENTS, (".agents", ".claude")):
            rel = Path(folder) / "skills/council/SKILL.md"
            self.install(client, "--dry-run")
            self.assertFalse((self.root / rel).exists())
            self.install(client)
            self.assertEqual((self.root / rel).read_text(), skill(client))
            self.assertEqual(rel.read_text(), skill(client))
            self.assertIn("Already configured", self.install(client))
        self.assertFalse((self.root / ".mcp.json").exists())
        self.assertFalse((self.root / ".codex").exists())

    def test_codex_keeps_existing_toml_and_does_not_upgrade_access(self):
        config = self.root / ".codex/config.toml"
        config.parent.mkdir()
        original = '# retained\n[mcp_servers.other]\ncommand = "other"\n'
        config.write_text(original)
        self.install("codex", "--mcp")
        data = config.read_text()
        self.assertTrue(data.startswith(original))
        self.assertIn("[mcp_servers.agent-council]", data)
        self.assertNotIn("--enable-live", data)
        self.assertIn("Already configured", self.install("codex", "--mcp"))
        self.install("codex", "--mcp", "--enable-live", error=True)
        self.assertEqual(config.read_text(), data)

    def test_claude_preserves_other_servers_and_uses_explicit_live(self):
        config = self.root / ".mcp.json"
        config.write_text('{"mcpServers":{"other":{"command":"example"}}}')
        self.install("claude-code", "--mcp", "--enable-live")
        servers = json.loads(config.read_text())["mcpServers"]
        self.assertEqual(servers["other"], {"command": "example"})
        self.assertEqual(servers["agent-council"], {
            "type": "stdio", "command": "agent-council-mcp", "args": ["--enable-live"]})
        self.assertIn("Already configured", self.install("claude-code", "--mcp", "--enable-live"))

    def test_conflict_preflight_and_symlinks(self):
        config = self.root / ".mcp.json"
        config.write_text('{"mcpServers":{"agent-council":{"command":"custom"}}}')
        self.install("claude-code", "--mcp", error=True)
        self.assertFalse((self.root / ".claude").exists())
        self.install("codex", "--enable-live", error=True)
        (self.root / ".agents").symlink_to(self.root, target_is_directory=True)
        self.install("codex", error=True)
        self.assertFalse((self.root / "skills").exists())

    def test_via_preview_and_input_checks_do_not_launch(self):
        with patch("agent_council.peer.ask") as ask:
            for client in CLIENTS:
                preview = self.invoke("plan", "-", "--via", client, "--dry-run", "--json")
                self.assertTrue(json.loads(preview)["offline"])
                self.assertNotIn("Friday", preview)
                self.invoke("review", "--stdin", "--via", client, text="+password=private-value", error=True)
                self.invoke("plan", "-", "--via", client, "--max-tokens", "900", error=True)
            ask.assert_not_called()

    @patch("agent_council.peer.shutil.which", return_value="/bin/example")
    def test_peer_clients_receive_filtered_text_via_stdin(self, which):
        def run(argv, **kw):
            self.assertNotIn("Friday", str(argv))
            self.assertIn("[L1] Deploy on Friday", kw["input"])
            self.assertFalse(kw.get("shell"))
            self.assertEqual(list(Path(kw["cwd"]).iterdir()), [])
            if argv[1] == "exec":
                self.assertIn("read-only", argv)
                self.assertIn("--ephemeral", argv)
                Path(argv[argv.index("--output-last-message")+1]).write_text("Test [L1] [L5]")
                return subprocess.CompletedProcess(argv, 0)
            self.assertEqual(argv[argv.index("--tools")+1], "")
            self.assertIn("--strict-mcp-config", argv)
            return subprocess.CompletedProcess(argv, 0, '{"result":"Test [L1] [L5]"}')

        with patch("agent_council.peer.subprocess.run", side_effect=run):
            for client in CLIENTS:
                data = json.loads(self.invoke("plan", "-", "--via", client, "--json"))
                self.assertEqual(data["kind"], "single_cli_review")
                self.assertEqual(data["references"]["matched"], {"L1": "Deploy on Friday"})
                self.assertEqual(data["references"]["unknown"], ["L5"])
                self.assertNotIn("question", data)

    def test_no_fallback_on_failure(self):
        with patch("agent_council.peer.shutil.which", return_value=None):
            self.assertIn("Install claude", self.invoke("plan", "-", "--via", "claude-code", error=True))
        with patch("agent_council.peer.shutil.which", return_value="codex"), \
                patch("agent_council.peer.subprocess.run", side_effect=subprocess.TimeoutExpired("cmd", 180)):
            self.assertIn("timed out", self.invoke("plan", "-", "--via", "codex", error=True))
