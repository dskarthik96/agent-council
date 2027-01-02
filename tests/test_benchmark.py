import io
import json
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from agent_council.cli import main
from agent_council.demo import build_demo, FixtureSkill
from agent_council.profiles import adaptive_profile
from agent_council.skills.base import SkillResponse

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
FILES = [str(EXAMPLES / f"{name}.json") for name in ("meeting", "build-or-buy", "migration")]


class BenchmarkTests(TestCase):
    def invoke(self, *args, expected=0):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            self.assertEqual(main(list(args)), expected, err.getvalue())
        return json.loads(out.getvalue()) if out.getvalue() else err.getvalue()

    def test_preview_matches_briefs(self):
        with patch("agent_council.benchmark.build_leader") as build:
            data = self.invoke("benchmark", "run", *FILES, "--max-tokens", "900")
            self.assertLessEqual(data["max_output_tokens"], 8100)
            for case, path, profile in zip(data["cases"], FILES, ("lean", "balanced", "deep")):
                preview = self.invoke("brief", path, "--profile", "adaptive", "--dry-run", "--json")
                self.assertEqual(case["adaptive"], profile)
                self.assertEqual(preview["profile"], profile)
                self.assertEqual(preview["reason"], case["reason"])
            build.assert_not_called()

    def test_rules_and_bounds(self):
        self.assertEqual(adaptive_profile("compare options")[0], "balanced")
        self.assertEqual(adaptive_profile("x" * 4001)[0], "deep")
        self.assertEqual(adaptive_profile("compare SECURITY controls")[0], "deep")
        self.assertIn("at least", self.invoke("benchmark", "run", FILES[0], "--max-tokens", "1", expected=1))
        self.assertIn("--output", self.invoke("benchmark", "run", FILES[0], "--live", expected=1))

    @patch("agent_council.benchmark.require_access")
    @patch("agent_council.benchmark.build_leader")
    def test_blinded_paired_scores(self, build, access):
        build.side_effect = lambda *_: (build_demo(), None, None)
        with TemporaryDirectory() as tmp, patch.object(
                FixtureSkill, "respond", return_value=SkillResponse("test", "fixture", 10, 20)):
            path = Path(tmp) / "trials"
            args = ("benchmark", "run", FILES[0], "--live", "--output", str(path))
            data = self.invoke(*args)
            self.assertEqual(build.call_count, 3)
            rows = data["cases"][0]["runs"]
            lean = next(r for r in rows if r["profile"] == "lean")
            self.assertEqual(lean["usage"]["output_tokens"], 40)
            self.assertIsNone(lean["estimated_usd"])
            file = path / "scorecard.json"
            cards = json.loads(file.read_text())
            self.assertEqual(len(cards), 3)
            self.assertIn("Rate every", self.invoke("benchmark", "score", str(path), expected=1))
            for card in cards:
                self.assertEqual(set(card), {"id", "answer", "brief", "scores"})
                card["scores"] = dict.fromkeys(card["scores"], 2 if card["id"] == lean["id"] else 1)
            file.write_text(json.dumps(cards))
            summary = self.invoke("benchmark", "score", str(path))
            pairs = self.invoke("benchmark", "score", str(path), "--compare")["adaptive_vs_fixed"]
            self.assertEqual(pairs["lean"]["ties"], 1)
            self.assertEqual(pairs["deep"]["wins"], 1)
            self.assertIsNone(pairs["deep"]["estimated_usd_delta"])
            self.assertEqual(summary["adaptive"], summary["lean"])
            self.assertEqual(summary["adaptive"]["mean_quality_out_of_8"], 8)
            self.assertIn("new benchmark", self.invoke(*args, expected=1))
            self.assertEqual(build.call_count, 3)

    @patch("agent_council.benchmark.require_access")
    @patch("agent_council.benchmark.build_leader", side_effect=TimeoutError("private"))
    def test_errors_are_redacted_and_counted(self, build, access):
        with TemporaryDirectory() as tmp:
            path = str(Path(tmp) / "results")
            data = self.invoke("benchmark", "run", FILES[0], "--live", "--output", path, expected=1)
            self.assertNotIn("private", str(data))
            self.assertEqual(build.call_count, 3)
            summary = self.invoke("benchmark", "score", path)
            pairs = self.invoke("benchmark", "score", path, "--compare")["adaptive_vs_fixed"]
            self.assertEqual(pairs["lean"]["excluded"], 1)
            self.assertEqual(summary["adaptive"]["failed"], 1)
            self.assertIsNone(summary["lean"]["mean_quality_out_of_8"])
