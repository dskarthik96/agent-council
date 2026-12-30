from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from agent_council.brief import load_brief
from agent_council.cli import main
from agent_council.demo import build_demo


class DecisionBriefTests(unittest.TestCase):
    def test_rejects_repeated_options(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "brief.json"
            path.write_text(json.dumps({"decision": "Which?", "options": ["A", " A "]}))
            with self.assertRaisesRegex(ValueError, "two distinct options"):
                load_brief(path)

    def test_preview_works_without_loading_credentials(self):
        output = io.StringIO()
        with patch("agent_council.cli.resolve_config") as resolve, redirect_stdout(output):
            result = main(["brief", "examples/build-or-buy.json", "--preview"])
        resolve.assert_not_called()
        self.assertEqual(result, 0)
        self.assertEqual(len(json.loads(output.getvalue())["options"]), 2)

    def test_live_brief_exports_record(self):
        output = io.StringIO()
        with (
            patch.dict(os.environ, {"ANTHROPIC_API_KEY": "test"}),
            patch("agent_council.cli.resolve_config", return_value=({}, Path("."), Path("config.yaml"))),
            patch("agent_council.cli.build_leader", return_value=(build_demo(), None, None)),
            redirect_stdout(output),
        ):
            result = main(["brief", "examples/build-or-buy.json", "--mode", "debate"])
        self.assertEqual(result, 0)
        self.assertIn("## Council recommendation", output.getvalue())
        self.assertIn("## Challenge", output.getvalue())
        self.assertIn("Evaluation cases must be exportable", output.getvalue())
