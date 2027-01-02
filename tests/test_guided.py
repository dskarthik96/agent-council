import io
import os
from contextlib import redirect_stderr, redirect_stdout
from dataclasses import replace
from importlib.util import find_spec
from pathlib import Path
import shlex
from tempfile import TemporaryDirectory
from threading import Event
import unittest
from unittest.mock import patch

from agent_council import developer
from agent_council.cli import main
from agent_council.providers import Target
from agent_council.skills.base import SkillResponse
from agent_council.ui import guided as g


class ReviewTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.file = self.root / "Friday's rollout.md"
        self.file.write_text(g.SAMPLE)
        self.req = g.Request("plan", str(self.file))
        env = patch.dict(os.environ, {"AGENT_COUNCIL_HOME": tmp.name, "ANTHROPIC_API_KEY": "fixture"})
        env.start()
        self.addCleanup(env.stop)
        for key in ("AGENT_COUNCIL_CONFIG", "ANTHROPIC_BASE_URL"):
            os.environ.pop(key, None)

    def test_pipe_rejected(self):
        out, err = io.StringIO(), io.StringIO()
        with patch("sys.stdin", io.StringIO()), redirect_stderr(err), redirect_stdout(out):
            self.assertEqual(main(["tui"]), 2)
        self.assertIn("dry-run", err.getvalue())
        self.assertEqual(out.getvalue(), "")

    def test_preview_and_command_match(self):
        with patch("agent_council.core.models.detect_ollama") as probe, patch.object(Target, "ask") as ask:
            snap = g.prepare(self.req)
            self.assertEqual(snap.plan.preview()["max_calls"], 3)
            self.assertEqual(snap.plan.preview()["max_output_tokens"], 1100)
            out = io.StringIO()
            with redirect_stdout(out):
                self.assertEqual(main(shlex.split(self.req.preview_command())[1:]), 0)
            self.assertIn(snap.evidence.numbered(), out.getvalue())
            self.assertEqual(list(self.root.iterdir()), [self.file])
            with self.assertRaisesRegex(ValueError, "at least"):
                g.prepare(replace(self.req, budget=1))
            self.assertEqual(g.prepare(replace(self.req, profile="adaptive")).plan.profile, "deep")
            probe.assert_not_called()
            ask.assert_not_called()

    def test_git_scope_and_deleted_secret(self):
        with patch.object(developer, "git_diff", return_value="-password='literal-password'") as diff:
            with self.assertRaisesRegex(ValueError, "credential"):
                g.prepare(g.Request("staged", "src/"))
            diff.assert_called_once_with(True, ["src/"])
            diff.return_value = "+safe change"
            self.assertEqual(g.prepare(g.Request("tracked")).evidence.lines, ["+safe change"])
            diff.assert_called_with(False, [])

    def test_drift_and_key_errors_do_not_send(self):
        with patch.object(Target, "ask") as ask:
            snap = g.prepare(self.req)
            self.file.write_text("changed")
            with self.assertRaises(g.StalePreview):
                g.run_approved(snap, Event(), None)
            snap = g.prepare(self.req)
            os.environ["ANTHROPIC_BASE_URL"] = "https://proxy.example.org"
            with self.assertRaises(g.StalePreview):
                g.run_approved(snap, Event(), None)
            del os.environ["ANTHROPIC_API_KEY"]
            with self.assertRaisesRegex(ValueError, "ANTHROPIC_API_KEY"):
                g.run_approved(g.prepare(self.req), Event(), None)
            ask.assert_not_called()

    def test_mixed_hosts_and_local_override(self):
        cfg = g.load_config(g.DEFAULT_CONFIG)
        cfg["agents"]["critic"].update(provider="compatible", model="custom",
                                        base_url="https://models.example.org:8888/hidden/path")
        with patch.object(g, "resolve_config", return_value=(cfg, self.root, None)):
            rows = " ".join(g.prepare(self.req).recipients())
            self.assertIn("models.example.org:8888", rows)
            self.assertNotIn("hidden", rows)
            self.assertIn("api.anthropic.com", rows)
            snap = g.prepare(replace(self.req, local_model="llama3.2", profile="deep", mode="debate"))
            self.assertEqual({t.provider for _, t in snap.destinations}, {"ollama"})
            with patch.object(Target, "ask", autospec=True, side_effect=OSError) as ask:
                with self.assertRaisesRegex(RuntimeError, "No specialist"):
                    g.run_approved(snap, Event(), None)
                self.assertTrue(ask.called)
                self.assertTrue(all(c.args[0].provider == "ollama" for c in ask.call_args_list))

    def test_partial_and_export(self):
        snap = g.prepare(self.req)
        result = SkillResponse("Test [L2] and [L99]", "fake", 21, 7)
        with patch.object(Target, "ask", side_effect=[TimeoutError(), result, result]):
            data = g.run_approved(snap, Event(), None)
        self.assertEqual(len(data["failures"]), 1)
        self.assertEqual(data["references"]["unknown"], ["L99"])
        self.assertEqual(data["references"]["matched"]["L2"], g.SAMPLE.splitlines()[1])
        self.assertEqual(list(self.root.iterdir()), [self.file])
        output = self.root / "review.md"
        g.export(output, data)
        self.assertIn("PARTIAL REVIEW", output.read_text())
        self.assertIn("Estimated cost unknown", output.read_text())
        with self.assertRaises(FileExistsError):
            g.export(output, data)

    def test_debate_reports_usage_and_challenge(self):
        snap = g.prepare(replace(self.req, mode="debate", budget=900))
        result = SkillResponse("Try rollback [L3]", "fake", 12, 4)
        with patch.object(Target, "ask", return_value=result) as ask:
            data = g.run_approved(snap, Event(), None)
            self.assertEqual(ask.call_count, 4)
            self.assertLessEqual(sum(call.args[-1] for call in ask.call_args_list), 900)
        self.assertIn("## Challenge", g.report(data))
        self.assertIn("12 in · 4 out", g.report(data))
        self.assertEqual(len(data["stages"]), 4)

    def test_config_change_invalidates_approval(self):
        import yaml
        cfg = g.load_config(g.DEFAULT_CONFIG)
        config = self.root / "config.yaml"
        config.write_text(yaml.safe_dump(cfg))
        snapshot = g.prepare(self.req)
        cfg["agents"]["critic"]["extra_instructions"] = "Check for duplicate writes."
        config.write_text(yaml.safe_dump(cfg))
        with patch.object(Target, "ask") as ask, self.assertRaises(g.StalePreview):
            g.run_approved(snapshot, Event(), None)
        ask.assert_not_called()

    def test_cancel_after_routing_never_dispatches_reviewers(self):
        stop = Event()
        def route(*args, **kwargs):
            stop.set()
            return SkillResponse('{"skills":["critic"]}', "fixture")
        snap = g.prepare(replace(self.req, profile="balanced"))
        with patch.object(Target, "ask", side_effect=route) as ask:
            with self.assertRaises(g.Cancelled):
                g.run_approved(snap, stop, None)
            self.assertEqual(ask.call_count, 1)


@unittest.skipUnless(find_spec("prompt_toolkit"), "Install the tui extra for keyboard tests")
class KeyboardTests(unittest.TestCase):
    def test_consent_and_back(self):
        from agent_council.ui.guided_terminal import Session
        state = Session()
        with patch.object(state, "start") as start:
            for key in ["1", "p", "d", "S", "c", "enter", "c", "escape", "c", "s"]:
                state.key(key)
            start.assert_not_called()
            state.key("S")
            start.assert_called_once()
        self.assertEqual(state.req.mode, "debate")
        self.assertEqual(state.req.profile, "balanced")

    def test_offline_flow_and_escape(self):
        from agent_council.ui.guided_terminal import Session, worker, plain
        state = Session()
        with patch.object(Target, "ask") as ask, patch.object(g, "resolve_config") as cfg:
            state.key("1")
            state.key("c")
            state.goto("running")
            worker(state.snapshot, state.stopped, state.queue)
            state.drain()
            self.assertEqual(state.page, "findings")
            self.assertIn("fictional", g.report(state.data))
            for key in ["j", "3", "enter"]:
                state.key(key)
            self.assertEqual(state.jump, 3)
            state.key("escape")
            self.assertEqual(state.page, "findings")
            state.goto("running")
            state.key("ctrl-c")
            self.assertTrue(state.stopped.is_set())
            self.assertIsNone(state.snapshot)
            cfg.assert_not_called()
            ask.assert_not_called()
        self.assertNotIn("\x1b", plain("\x1b[31m"))
        self.assertNotIn("\u202e", plain("ab\u202e"))

    def test_real_keyboard_dispatch(self):
        from agent_council.ui.guided_terminal import launch
        from prompt_toolkit.input import create_pipe_input
        from prompt_toolkit.output import DummyOutput
        with create_pipe_input() as pipe, patch.dict(os.environ, {"NO_COLOR": "1"}):
            pipe.send_text("1pt900\rc\rq")
            self.assertEqual(launch(input=pipe, output=DummyOutput()), 0)

    def test_terminal_resize(self):
        from agent_council.ui.guided_terminal import launch
        from prompt_toolkit.input import create_pipe_input
        from prompt_toolkit.output import DummyOutput
        from prompt_toolkit.data_structures import Size

        sizes = set()

        class Screen(DummyOutput):
            def get_size(self):
                sizes.add(self.width)
                return Size(rows=12, columns=self.width)

            width = 100

            def flush(self):
                if self.width in sizes:
                    if self.width == 100:
                        self.width = 38
                        pipe.send_text("1")
                    else:
                        pipe.send_text("q")

        with create_pipe_input() as pipe, patch.dict(os.environ, {"NO_COLOR": "1"}):
            self.assertEqual(launch(input=pipe, output=Screen()), 0)
        self.assertEqual(sizes, {100, 38})
