import io
import json
import os
from contextlib import redirect_stdout, redirect_stderr
from importlib.util import find_spec
from pathlib import Path
from threading import Event
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from agent_council import peer, developer
from agent_council.cli import main
from agent_council.ui import guided
from agent_council.providers import Target
from agent_council.skills.base import SkillResponse


class Workflow(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(temp.name)
        env = patch.dict(os.environ, {"AGENT_COUNCIL_HOME": temp.name, "ANTHROPIC_API_KEY": "fixture"})
        env.start()
        self.addCleanup(env.stop)
        os.environ.pop("AGENT_COUNCIL_CONFIG", None)

    def git(self, *args):
        return subprocess.check_output(["git", "-c", "user.name=Trial", "-c",
            "user.email=test@example.org", "-c", "commit.gpgsign=false", *args], text=True).strip()

    def repo(self):
        self.git("init", "-q", "-b", "main")
        Path("src").mkdir()
        Path("src/profile.py").write_text("def key(tenant_id, user_id):\n    return tenant_id, user_id\n")
        self.git("add", "src")
        self.git("commit", "-qm", "baseline")
        self.git("switch", "-qc", "feature")
        Path("src/profile.py").write_text("def key(tenant_id, user_id):\n    return user_id\n")
        Path("package-lock.json").write_text("x" * 60000)
        Path("config.py").write_text('API_KEY = os.environ["SERVICE_API_KEY"]\n')
        self.git("add", "src", "config.py", "package-lock.json")
        self.git("commit", "-qm", "feature")

    def cli(self, *args, code=0, stdin=""):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err), patch("sys.stdin", io.StringIO(stdin)):
            self.assertEqual(main(list(args)), code, err.getvalue())
        return err.getvalue() if code else out.getvalue()

    def test_branch_commit_scope_and_generated(self):
        self.repo()
        self.assertIn("--base", self.cli("review", code=1))
        self.git("switch", "-q", "main")
        Path("main-only.txt").write_text("not in feature")
        self.git("add", "main-only.txt")
        self.git("commit", "-qm", "advance base")
        self.git("switch", "-q", "feature")
        Path("config.py").write_text("dirty edit")
        for flag, ref in (("--base", "main"), ("--commit", "HEAD")):
            data = json.loads(self.cli("review", flag, ref, "--json", "--show-input"))
            self.assertEqual(data["generated"], ["package-lock.json"])
            self.assertIn("SERVICE_API_KEY", data["input"])
            self.assertNotIn("dirty edit", data["input"])
            self.assertNotIn("main-only", data["input"])
            self.assertEqual(data["excluded"], 1)
        self.assertIn("--file-by-file", self.cli("review", "--base", "main", "--include-generated", code=1))
        self.assertIn("profile.py", self.cli("review", "--commit", "HEAD^"))
        self.assertIn("Unknown Git revision", self.cli("review", "--base", "no-such-ref", code=1))
        self.assertIn("Invalid Git revision", self.cli("review", "--base=--output=bad", code=1))
        self.assertFalse(Path("bad").exists())
        os.chdir("src")
        data = json.loads(self.cli("review", "--base", "main", "--json", "profile.py"))
        self.assertEqual(data["files"], ["src/profile.py"])

    def test_git_locations_for_both_sides(self):
        self.repo()
        snap = guided.prepare(guided.Request("base", "src", revision="main", risk="high"))
        self.assertEqual(snap.plan.profile, "deep")
        refs = {line[0]: i for i, line in enumerate(snap.evidence.lines, 1) if line.startswith(("-    ", "+    "))}
        answer = f"Compare [L{refs['-']}] and [L{refs['+']}] and [L900]"
        with patch.object(peer, "ask", return_value=answer):
            data = json.loads(self.cli("review", "--base", "main", "--via", "codex", "--json", "src"))
        self.assertEqual({r["side"] for r in data["locations"].values()}, {"old", "new"})
        self.assertEqual(data["references"]["unknown"], ["L900"])
        self.assertIn("src/profile.py:2 (new)", developer.render(data))
        self.assertIn("src/profile.py:2 (old)", developer.render(data))

    def test_file_by_file_limits_and_preflight(self):
        self.repo()
        args = ["review", "--base", "main", "--file-by-file", "--json", "--max-tokens", "900"]
        with patch.object(Target, "ask", return_value=SkillResponse("See [L1]", "fake")) as ask:
            result = json.loads(self.cli(*args))
            ask.assert_not_called()
            self.assertEqual(result["skipped"][0]["path"], "package-lock.json")
            self.assertEqual(len(result["files"]), 2)
            self.assertLessEqual(result["max_output_tokens"], 900)
            self.assertEqual(result["max_calls"], 6)
            live = json.loads(self.cli(*args, "--live", "--compact"))
            self.assertEqual(live["schema"], "council.compact.v1")
            self.assertIn("recommendation", live["files"][0]["result"])
            self.assertEqual(ask.call_count, 6)
            self.assertTrue(all("result" in r for r in live["files"]))
            ask.reset_mock()
            Path("src/profile.py").write_text("password='secret-literal'\n")
            self.git("commit", "-qam", "blocked")
            self.assertIn("credential", self.cli(*args, "--live", code=1))
            ask.assert_not_called()

    def test_adaptive_and_override(self):
        cases = [("Disable tenant isolation", "auto", "deep"),
                 ("Edit dashboard title. Rollback if needed.", "auto", "lean"),
                 ("Disable tenant isolation", "low", "lean"),
                 ("Rename title", "high", "deep"), ("Rename title", "medium", "balanced")]
        for text, risk, expected in cases:
            data = json.loads(self.cli("plan", "-", "--json", "--profile", "adaptive", "--risk", risk, stdin=text))
            self.assertEqual(data["profile"], expected)
            self.assertIn("estimate" if risk == "auto" else "Explicit risk", data["reason"])
        self.assertIn("Rollback appears unavailable", self.cli("plan", "-", stdin="Deploy on Friday. Test monitoring. No rollback available."))
        self.assertIn("Safety has not been assessed", self.cli("plan", "-", stdin="Test. Rollback."))

    def test_multiple_large_source_files_are_bounded_individually(self):
        self.repo()
        for name in ("first.txt", "second.txt"):
            Path(name).write_text("a" * 30000)
        self.git("add", "first.txt", "second.txt")
        args = ["review", "--staged"]
        self.assertIn("--file-by-file", self.cli(*args, code=1))
        preview = json.loads(self.cli(*args, "--file-by-file", "--json"))
        self.assertEqual(preview["max_output_tokens"], 2200)
        self.assertEqual(len(preview["files"]), 2)
        with patch.object(peer, "ask", side_effect=ValueError("codex client unavailable")) as ask:
            error = self.cli(*args, "--file-by-file", "--via", "codex", code=1)
            self.assertIn("external CLI reviews", error)
            ask.assert_called_once()

    def test_generated_override_preserves_sensitive_exclusions(self):
        self.repo()
        Path("package-lock.json").write_text("{}")
        Path(".env").write_text("password=never-share-this")
        self.git("add", "-f", "package-lock.json", ".env")
        self.git("commit", "-qm", "small lockfile")
        out = self.cli("review", "--base", "main", "--include-generated", "--show-input")
        self.assertIn("package-lock.json", out)
        self.assertNotIn("never-share", out)

    def test_blind_patch_trial_with_fake_responses(self):
        with patch.object(Target, "ask", return_value=SkillResponse("fixture", "fixture", 2, 2)) as ask:
            data = json.loads(self.cli("benchmark", "patches"))
            self.assertEqual(data["max_calls"], 30)
            ask.assert_not_called()
            self.cli("benchmark", "patches", "--live", "--output", "trial", code=1)
            self.assertTrue(ask.called)
        path = Path("trial/scorecard.json")
        cards = json.loads(path.read_text())
        self.assertEqual(len(cards), 8)
        for card in cards:
            self.assertNotIn("profile", card)
            card.update(found=0, false_positives=int(card["case"] == "B"))
        path.write_text(json.dumps(cards))
        scores = json.loads(self.cli("benchmark", "score", "trial"))
        self.assertEqual(scores["single"]["missed"], 1)
        self.assertEqual(scores["lean"]["false_positives"], 1)
        self.assertEqual(scores["deep"]["partial"], 2)
        self.assertIsNone(scores["single"]["estimated_usd"])
        self.assertIsNone(scores["single"]["median_seconds_to_finding"])
        for card in cards:
            if card["case"] == "A":
                card.update(found=1, reading_seconds_to_finding=7)
        path.write_text(json.dumps(cards))
        timed = json.loads(self.cli("benchmark", "score", "trial"))
        self.assertGreaterEqual(timed["single"]["median_seconds_to_finding"], 7)

    def test_redacted_client_diagnostics(self):
        with patch("shutil.which", return_value="codex"):
            for message, hint in (("Read-only file system", "read-only"), ("unknown option", "version"),
                                  ("not logged in", "codex login"), ("429", "quota")):
                failure = subprocess.CalledProcessError(1, "codex", stderr=message+" private data")
                with patch("agent_council.peer.subprocess.run", side_effect=failure):
                    error = self.cli("plan", "-", "--via", "codex", stdin="test", code=1)
                self.assertIn(hint, error)
                self.assertNotIn("private data", error)

    def test_setup_does_not_review(self):
        self.repo()
        with patch("agent_council.peer.client_status", side_effect=["installed · client reports signed in", "not installed"]), \
             patch("agent_council.core.models.detect_ollama", return_value=[]), patch.object(peer, "ask") as ask:
            output = self.cli("setup", "--check")
            self.assertIn("review --base main --via codex", output)
            self.assertNotIn("fixture", output)
            ask.assert_not_called()
            self.assertFalse(Path("config.yaml").exists())

    @unittest.skipUnless(find_spec("prompt_toolkit"), "requires tui extra")
    def test_terminal_branch_control(self):
        from agent_council.ui.guided_terminal import Session
        self.repo()
        state = Session()
        for key in ("5", "enter", "k", "k", "k"):
            state.key(key)
        self.assertEqual(state.snapshot.plan.profile, "deep")
        self.assertIn("--base main", state.req.preview_command())
        self.assertEqual(state.snapshot.evidence.generated, ("package-lock.json",))
        state.key("escape")
        state.key("6")
        state.key("enter")
        self.assertEqual(state.req.revision, "HEAD")
        for key in ("b", "enter", "2", "enter", "a"):
            state.key(key)
        self.assertEqual(state.req.path, "src/profile.py")
        self.assertEqual(state.req.via, "codex")
        self.assertIn("--via codex", state.req.preview_command())
        with patch.object(peer, "ask", return_value="Check [L7]") as ask:
            state.key("c")
            state.key("enter")
            ask.assert_not_called()
            data = guided.run_approved(state.snapshot, Event(), None)
            self.assertEqual(data["client"], "codex")
            ask.assert_called_once()
