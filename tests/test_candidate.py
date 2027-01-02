import io
import json
import os
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from agent_council.cli import main
from agent_council.evaluation import FIELDS, pilot
from agent_council.providers import ENDPOINTS, KEYS, Target, targets


class CandidateTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        env = patch.dict(os.environ, {"AGENT_COUNCIL_HOME": tmp.name})
        env.start()
        self.addCleanup(env.stop)
        os.environ.pop("AGENT_COUNCIL_CONFIG", None)

    def invoke(self, *args):
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(main(list(args)), 0)
        return out.getvalue()

    def test_hosted_presets(self):
        leader, router, _ = targets(dict(provider="gemini", model="one",
                                         routing=dict(provider="openrouter", model="two")))
        for target in (leader, router):
            name = target.provider
            config = self.root / name
            with patch.dict(os.environ, {KEYS[name]: "fixture-secret"}), patch("openai.OpenAI") as sdk:
                self.invoke("--config", str(config), "init", "--provider", name, "--model", target.model)
                self.assertNotIn("fixture-secret", config.read_text())
                target.ask("role", [], 100)
                self.assertEqual(sdk.call_args.kwargs["base_url"], ENDPOINTS[name])
                self.assertEqual(sdk.call_args.kwargs["api_key"], "fixture-secret")
                self.assertFalse(sdk.call_args.kwargs["http_client"].follow_redirects)
            with self.assertRaises(ValueError):
                Target(name, "model", "https://other.invalid")

    def test_project_clients(self):
        for name, directory, settings in (("cursor", ".cursor", "mcp.json"),
                                           ("gemini-cli", ".gemini", "settings.json")):
            path = self.root / directory / settings
            path.parent.mkdir()
            path.write_text('{"other": 42}')
            args = ("integrate", name, "--project", str(self.root), "--mcp")
            self.invoke(*args, "--dry-run")
            self.assertFalse((path.parent / "skills").exists())
            self.invoke(*args)
            self.invoke(*args)
            data = json.loads(path.read_text())
            self.assertEqual(data["other"], 42)
            self.assertEqual(data["mcpServers"]["agent-council"]["args"], [])
            self.assertTrue((path.parent / "skills/council/SKILL.md").is_file())

    def test_compact(self):
        for flags in ([], ["--via", "codex", "--dry-run"]):
            with patch("sys.stdin", io.StringIO("+private_content\n")):
                text = self.invoke("review", "--stdin", "--compact", *flags)
                self.assertNotIn("private_content", text)
                self.assertTrue(json.loads(text)["offline"])
        with patch("agent_council.peer.ask", return_value="Check [L1]"), patch(
                "sys.stdin", io.StringIO("+private_content\n")):
            text = self.invoke("review", "--stdin", "--compact", "--via", "codex")
            self.assertEqual(json.loads(text)["recommendation"], "Check [L1]")
            self.assertNotIn("private_content", text)

    def test_gate(self):
        file = self.root / "pilot.csv"
        def measure(n, seconds="8", disclosure=0):
            file.write_text(",".join(FIELDS) + "\n" + "".join(
                f"p{i},10,{seconds},1,1,1,1,0,{disclosure},\n" for i in range(n)))
            return pilot(file)
        self.assertIsNone(measure(0)["safety_met"])
        self.assertEqual(measure(3)["gate"], "insufficient")
        self.assertEqual(measure(3, disclosure=1)["gate"], "blocked")
        self.assertEqual(measure(6)["gate"], "met")
        self.assertEqual(measure(6, "")["gate"], "defer")
        self.assertEqual(measure(6, "9")["gate"], "defer")
        with self.assertRaises(ValueError):
            measure(6, "nan")
