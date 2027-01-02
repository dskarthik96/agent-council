import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from types import SimpleNamespace as NS
from unittest.mock import patch

from agent_council.cli import main
from agent_council.providers import targets
from agent_council.runtime import build_leader, load_config


class DeveloperTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.config = self.root / "config.yaml"
        env = patch.dict(os.environ, {"AGENT_COUNCIL_HOME": tmp.name}, clear=False)
        env.start()
        self.addCleanup(env.stop)
        for key in ("ANTHROPIC_API_KEY", "OPENAI_API_KEY", "COUNCIL_API_KEY", "AGENT_COUNCIL_CONFIG"):
            os.environ.pop(key, None)

    def invoke(self, *args, stdin="", error=False):
        out, err = io.StringIO(), io.StringIO()
        with patch("sys.stdin", io.StringIO(stdin)), redirect_stdout(out), redirect_stderr(err):
            status = main(list(args))
        self.assertEqual(status, int(error), err.getvalue() + out.getvalue()[:180])
        return err.getvalue() if error else out.getvalue()

    def test_init_preserves_config_and_keeps_secrets_out(self):
        os.environ["OPENAI_API_KEY"] = "fixture-secret"
        with patch("agent_council.core.models.detect_ollama", return_value=[]):
            self.invoke("init")
        before = self.config.read_text()
        self.assertNotIn("fixture-secret", before)
        self.assertEqual(load_config(self.config)["provider"], "openai")
        self.assertIn("already exists", self.invoke("init", error=True))
        self.assertEqual(before, self.config.read_text())
        self.assertIn("openai", self.invoke("doctor"))

    def test_git_scopes_and_secret_exclusions(self):
        def git(*args):
            subprocess.run(["git", *args], cwd=self.root, check=True, capture_output=True)
        git("init", "-q")
        file = self.root / "sample.txt"
        file.write_text("base\n")
        git("add", "sample.txt")
        git("-c", "user.name=Test", "-c", "user.email=test@example.org", "commit", "-qm", "base")
        file.write_text("index-version\n")
        (self.root / ".env.local").write_text("sensitive-content")
        git("add", "-f", "sample.txt", ".env.local")
        file.write_text("worktree-version\n<<<<<<< ours\n")
        (self.root / "ignored.txt").write_text("untracked-content")
        previous = Path.cwd()
        try:
            os.chdir(self.root)
            with patch("agent_council.cli.build_leader") as build:
                staged = json.loads(self.invoke("review", "--staged", "--json", "--show-input"))
                current = json.loads(self.invoke("review", "--json", "--show-input"))
                narrow = json.loads(self.invoke("review", "sample.txt", "--json"))
                self.assertEqual(narrow["files"], ["sample.txt"])
                self.assertEqual(narrow["excluded"], 0)
                build.assert_not_called()
        finally:
            os.chdir(previous)
        self.assertIn("index-version", staged["input"])
        self.assertNotIn("worktree-version", staged["input"])
        self.assertIn("worktree-version", current["input"])
        self.assertTrue(current["checks"])
        for data in (staged, current):
            self.assertEqual(data["excluded"], 1)
            self.assertNotIn("sensitive-content", data["input"])
            self.assertNotIn("untracked-content", data["input"])

    def test_offline_input_and_validation(self):
        plan = self.root / "PLAN.md"
        plan.write_text("Deploy immediately")
        preview = json.loads(self.invoke("plan", str(plan), "--json"))
        self.assertTrue(preview["offline"])
        self.assertEqual(len(preview["checks"]), 2)
        self.assertNotIn("Deploy immediately", json.dumps(preview))
        self.assertIn("No input", self.invoke("plan", "-", error=True))
        self.assertIn("credential", self.invoke("review", "--stdin", "--live",
                                              stdin="+password=never-print-this", error=True))
        self.assertIn("48000", self.invoke("plan", "-", stdin="a"*48001, error=True))
        self.assertIn("Binary", self.invoke("plan", "-", stdin="x\0", error=True))
        self.assertIn("No reviewable", self.invoke("review", "--stdin", error=True,
                              stdin="diff --git a/server.pem b/server.pem\n+private"))
        self.assertIn("ANTHROPIC_API_KEY", self.invoke("plan", "-", "--live",
                                                      stdin="deploy", error=True))

    def test_password_references_preserve_evidence(self):
        for prefix in ("+", "-", " "):
            for value in ('os.environ["DB_PASSWORD"]', "os.getenv('DB_PASSWORD')",
                          'os.environ.get("DB_PASSWORD")', 'getpass()', 'getpass.getpass("Password: ")'):
                line = f"{prefix}password = {value}"
                with self.subTest(line=line):
                    data = self.invoke("review", "--stdin", "--show-input", "--json", stdin=line)
                    self.assertEqual(json.loads(data)["input"], "[L1] " + line)

    def test_references_do_not_hide_credentials(self):
        for line in ('-password = "literal-password"', '+password = "getpass()"',
                     '+password = os.getenv("DB_PASSWORD", "literal-password")',
                     '+password = os.environ["DB_PASSWORD"] or "literal-password"',
                     '+password = getpass()  # secret=literal-password',
                     '+password = getpass(); password = "literal-password"',
                     '+password = os.environ["sk-abcdefghijklmnop"]',
                     '+password = getpass()\n-password = "literal-password"'):
            with self.subTest(line=line):
                error = self.invoke("review", "--stdin", "--live", stdin=line, error=True)
                self.assertIn("credential", error)
                self.assertNotIn("literal-password", error)

    def test_placeholder_and_real_credentials(self):
        self.invoke("review", "--stdin", stdin='+client(api_key="ollama")')
        self.assertIn("credential", self.invoke("review", "--stdin", error=True,
                                               stdin='+client(api_key="ollama-secret")'))
        self.assertIn("separately", self.invoke("review", "src", "--stdin", error=True))
        self.assertIn("local", self.invoke("init", "--provider", "ollama",
                                          "--model", "example:cloud", error=True))

    def test_local_forces_all_stages_and_matches_evidence(self):
        self.invoke("init", "--provider", "openai")
        with patch("agent_council.core.models.detect_ollama", return_value=["local-model"]), \
                patch("openai.OpenAI") as client, patch("anthropic.Anthropic") as cloud:
            create = client.return_value.chat.completions.create
            create.return_value = NS(choices=[NS(message=NS(content="Check [L1] and [L999]"))], usage=None)
            result = json.loads(self.invoke("plan", "-", "--local", "--mode", "debate",
                                            "--profile", "balanced", "--json", stdin="Deploy"))
            self.assertEqual(create.call_count, 5)
            self.assertTrue(all(c.kwargs["base_url"] == "http://127.0.0.1:11434/v1"
                                for c in client.call_args_list))
            cloud.assert_not_called()
            self.assertTrue(result["routing_fallback"])
            self.assertEqual(result["references"], {"matched": {"L1": "Deploy"}, "unknown": ["L999"]})
            self.assertNotIn("question", result)

    def test_openai_live_and_mixed_config(self):
        self.invoke("init", "--provider", "openai", "--model", "test-model")
        os.environ["OPENAI_API_KEY"] = "fake"
        with patch("openai.OpenAI") as client:
            create = client.return_value.chat.completions.create
            create.return_value = NS(choices=[NS(message=NS(content="Test [L1]"))], usage=None)
            output = self.invoke("review", "--stdin", "--live", "--max-tokens", "800",
                                 stdin="+change")
            self.assertIn("[L1] +change", output)
            self.assertEqual(sum(c.kwargs["max_completion_tokens"] for c in create.call_args_list), 800)
        cfg = load_config(self.config)
        cfg["agents"]["critic"].update(provider="ollama", model="local")
        cfg["routing"] = {"provider": "anthropic"}
        leader, router, skills = targets(cfg)
        self.assertEqual((leader.provider, router.provider, skills["critic"].provider),
                         ("openai", "anthropic", "ollama"))

    def test_compatible_endpoint_and_memory(self):
        self.assertIn("HTTPS", self.invoke("init", "--provider", "compatible", "--model", "model",
                                         "--base-url", "http://remote.example/v1", error=True))
        self.invoke("init", "--provider", "compatible", "--model", "model",
                    "--base-url", "https://example.org/v1")
        self.assertIn("COUNCIL_API_KEY", self.invoke("doctor", error=True))
        cfg = load_config(self.config)
        os.environ["COUNCIL_API_KEY"] = "private"
        with patch("openai.OpenAI") as client:
            create = client.return_value.chat.completions.create
            create.return_value = NS(choices=[NS(message=NS(content="summary"))], usage=None)
            leader, _, _ = build_leader(cfg, self.root)
            leader.memory._compress()
            self.assertEqual(client.call_args.kwargs["base_url"], "https://example.org/v1")
            self.assertEqual(leader.memory.summary, "summary")
