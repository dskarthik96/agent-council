from argparse import Namespace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock, patch

from agent_council import workbench
from agent_council.demo import build_demo


EXAMPLE = Path("examples/build-or-buy.json")


class WorkbenchTests(TestCase):
    def test_frame_asks_only_one_question_offline(self):
        result = workbench.frame({"constraints": [], "success_criteria": []})
        self.assertIn("constraint", result["follow_up"])

    def test_record_preview_and_revisit_keep_original_choice(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "record.json"
            args = Namespace(brief=EXAMPLE, review=None, output=path,
                             choice="Trial a hosted tool with one team",
                             reason="Test portability", trigger="An export cannot be reproduced")
            workbench.write_record(args)
            with self.assertRaisesRegex(ValueError, "already exists"):
                workbench.write_record(args)
            original = path.read_bytes()
            revisit = Namespace(workbench_action="revisit", record=path, config=None,
                                evidence=Path("examples/hosted-trial-evidence.md"),
                                method="single", preview=True)
            with patch.object(workbench, "resolve_config") as configure:
                self.assertIn("evaluator settings", workbench.execute(revisit)["new_evidence"])
                configure.assert_not_called()
            revisit.preview = False
            council = build_demo()
            council._judge = Mock(wraps=council._judge)
            with (
                patch.object(workbench, "resolve_config", return_value=({}, Path("."), Path("."))),
                patch.object(workbench, "build_leader", return_value=(council, None, None)),
                patch.dict("os.environ", {"ANTHROPIC_API_KEY": "fake"}),
            ):
                result = workbench.execute(revisit)
            self.assertEqual(result["method"], "single")
            self.assertIn("recorded_choice", council._judge.call_args.args[0])
            self.assertEqual(path.read_bytes(), original)
            self.assertIn("## Revisit when", workbench.format_record(workbench.load_record(path)))

    def test_comparison_runs_each_method_with_fresh_council(self):
        councils = [build_demo() for _ in range(3)]
        councils[0]._route = Mock(side_effect=AssertionError("Single must not route"))
        args = Namespace(workbench_action="compare", brief=EXAMPLE, config=None)
        with (
            patch.object(workbench, "resolve_config", return_value=({}, Path("."), Path("."))),
            patch.object(workbench, "build_leader", side_effect=[(c, None, None) for c in councils]),
            patch.dict("os.environ", {"ANTHROPIC_API_KEY": "fake"}),
        ):
            reviews = workbench.execute(args)["reviews"]
        self.assertEqual(list(reviews), ["single", "standard", "debate"])
        self.assertEqual(reviews["single"]["result"]["skills_consulted"], [])
        self.assertIsNone(reviews["standard"]["result"]["challenge"])
        self.assertTrue(reviews["debate"]["result"]["challenge"])
