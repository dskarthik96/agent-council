from contextlib import redirect_stderr, redirect_stdout
from importlib.util import find_spec
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from agent_council import decision, demo as samples
from agent_council.cli import main
from agent_council.demo import build_demo
from agent_council.leader.agent import LeaderAgent
from agent_council.skills.base import SkillResponse

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


class DecisionTests(TestCase):
    def invoke(self, *args, status=0):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            self.assertEqual(main(list(args)), status, err.getvalue())
        return err.getvalue() if status else out.getvalue()

    def test_demo_matches_documents_and_views(self):
        with patch("agent_council.cli.resolve_config") as config:
            self.assertEqual((EXAMPLES / "payment-retries.md").read_text().strip(), samples.PAYMENT)
            demo = ["demo"]
            self.assertEqual(self.invoke("demo"), self.invoke("demo", "--payment-retries"))
            self.assertIn("Hold the 5%", self.invoke(*demo))
            self.assertIn("FAIL / UNKNOWN", self.invoke(*demo, "--view", "tree"))
            md = self.invoke(*demo, "--view", "handoff", "--markdown")
            self.assertEqual((EXAMPLES / "replies/payment-handoff.md").read_text(), md)
            data = json.loads(self.invoke(*demo, "--json"))
            self.assertEqual(set(data["references"]["matched"]), {"L3", "L5"})
            self.assertEqual(set(data["decision_card"]), set(decision.FIELDS))
            config.assert_not_called()

    def test_parser_rejects_truncated_and_ambiguous_answers(self):
        for value in ("no verdict", samples.PAYMENT_RESULT.rsplit("\n", 1)[0],
                      samples.PAYMENT_RESULT.replace("Pass:", "Test:"),
                      samples.PAYMENT_RESULT + "\nAnother risk"):
            self.assertIsNone(decision.parse(value))
            self.assertIn(value, decision.render({"decision": {"text": value}}, "handoff"))

    def test_live_synthesis_is_single_call_and_raw_text_survives(self):
        leader = build_demo()
        leader._judge = LeaderAgent._judge.__get__(leader)
        with patch.object(leader, "_ask", return_value=SkillResponse(samples.PAYMENT_RESULT, "fake")) as ask:
            data = leader.decide("Question").to_dict()
        ask.assert_called_once()
        self.assertIn(decision.FORMAT, ask.call_args.args[0])
        self.assertEqual(data["decision"]["text"], samples.PAYMENT_RESULT)
        self.assertIn("one charge", data["decision_card"]["test"])

    def test_offline_reuse_and_warnings(self):
        with TemporaryDirectory() as tmp, patch("agent_council.cli.resolve_config") as config:
            path = Path(tmp) / "saved.json"
            data = samples.result()
            data["failures"] = {"critic": "TimeoutError"}
            data["references"]["unknown"] = ["L55"]
            data["decision_card"]["pass"] = "Forged"
            path.write_text(json.dumps(data))
            for view in decision.VIEWS:
                result = self.invoke("decision", str(path), "--view", view)
                self.assertIn("PARTIAL REVIEW", result)
                self.assertIn("Unmatched citations: L55", result)
                self.assertNotIn("Forged", result)
            path.write_text('{"offline":true}')
            self.assertIn("saved Council", self.invoke("decision", str(path), status=1))
            config.assert_not_called()

    def test_older_decision_and_control_codes(self):
        with TemporaryDirectory() as tmp:
            data = build_demo().decide("Which?").to_dict()
            data.pop("decision_card")
            data["decision"]["text"] = "Keep current design\x1b[2J"
            path = Path(tmp) / "legacy.json"
            path.write_text(json.dumps(data))
            result = self.invoke("decision", str(path), "--view", "tree")
            self.assertIn("Keep current design", result)
            self.assertNotIn("\x1b", result)
            self.assertNotIn("FAIL / UNKNOWN", result)

    def test_terminal_switch_and_export(self):
        if not find_spec("prompt_toolkit"):
            self.skipTest("Install the tui extra")
        from agent_council.ui.guided_terminal import Session, worker
        state = Session()
        state.key("1")
        self.assertEqual(state.snapshot.evidence.lines, samples.PAYMENT.splitlines())
        state.goto("running")
        worker(state.snapshot, state.stopped, state.queue)
        state.drain()
        for view in decision.VIEWS:
            self.assertEqual(state.view, view)
            self.assertIn("fictional", str(list(state.rows())))
            if view == "handoff":
                with TemporaryDirectory() as tmp:
                    path = Path(tmp) / "tasks.md"
                    state.key("e")
                    state.value = str(path)
                    state.key("enter")
                    self.assertIn("- [ ] **Test**", path.read_text())
            state.key("v")
        self.assertEqual(state.view, "decision")
