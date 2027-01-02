import io
from importlib.util import find_spec
import json
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch

from agent_council.cli import main
from agent_council.profiles import PROFILES, plan_run
from agent_council.skills import REGISTRY

AGENTS = {name: {} for name in REGISTRY}


class ProfileTests(unittest.TestCase):
    def test_limits_and_minimums(self):
        for profile, ceiling in (("lean", 1100), ("balanced", 4700), ("deep", 8128)):
            self.assertEqual(plan_run(AGENTS, "test", profile, "standard").preview()["max_output_tokens"], ceiling)
            for mode in ("standard", "debate"):
                for n in range(1, 5):
                    agents = dict(list(AGENTS.items())[:n])
                    for budget in (600, 800, 1100, 2900, 10000):
                        plan = plan_run(agents, "test", profile, mode, budget)
                        self.assertLessEqual(plan.preview()["max_output_tokens"], budget)
                        self.assertGreaterEqual(plan.synthesis, 128)
                        self.assertEqual(bool(plan.challenge), mode == "debate" and n > 1)
        with self.assertRaisesRegex(ValueError, "at least 256"):
            plan_run(AGENTS, "test", "lean", "standard", 255)

    def test_preview_never_constructs_clients(self):
        cfg = {"agents": {"ops": {"skill": "executor"}, "risk": {"skill": "critic"}}}
        output = io.StringIO()
        with patch("agent_council.cli.resolve_config", return_value=(cfg, None, None)), \
                patch("agent_council.cli.build_leader") as build, redirect_stdout(output):
            self.assertEqual(main(["run", "--dry-run", "--profile", "lean", "--json", "deploy"]), 0)
        build.assert_not_called()
        preview = json.loads(output.getvalue())
        self.assertEqual(preview["selected"], ["ops", "risk"])
        self.assertEqual(preview["max_calls"], 3)

    def test_failed_reviewer_leaves_challenge_unused(self):
        from agent_council.demo import build_demo
        from agent_council.skills.base import SkillResponse

        leader = build_demo()
        leader.plan = plan_run(AGENTS, "test", "lean", "debate", 500)
        with patch.object(leader.skills["critic"], "respond", side_effect=TimeoutError), \
                patch.object(leader.skills["strategist"], "respond",
                             return_value=SkillResponse("trial", "fixture")) as respond:
            result = leader.decide("test", mode="debate")
        self.assertEqual(respond.call_args.kwargs["max_tokens"], leader.plan.specialist)
        self.assertEqual(result.failures, {"critic": "TimeoutError"})
        self.assertNotIn("challenge", leader.timings)
        self.assertNotIn("routing", leader.timings)

    @unittest.skipUnless(find_spec("anthropic") and find_spec("openai"), "Install provider SDKs")
    def test_live_path_with_fake_providers(self):
        for profile in PROFILES:
            with self.subTest(profile=profile), tempfile.TemporaryDirectory() as tmp:
                self.check_review(Path(tmp), profile)

    def check_review(self, root, profile):
        limits = []
        cfg = {"agents": {**AGENTS, "critic": {"model": "local"}},
               "knowledge": {"path": "kb"},
               "memory": {"max_session_exchanges": 10, "long_term_path": "memory"},
               "pricing_usd_per_million": {"test": {"input_tokens": 1, "output_tokens": 2}}}

        def reply(**kwargs):
            limits.append(kwargs["max_tokens"])
            text = json.dumps({"skills": list(AGENTS)})
            return NS(content=[NS(text=text)], model="test", usage=NS(input_tokens=10, output_tokens=5))

        out, err = io.StringIO(), io.StringIO()
        with patch("agent_council.cli.resolve_config", return_value=(cfg, root, None)), \
                patch.dict(os.environ, ANTHROPIC_API_KEY="fixture"), \
                patch("anthropic.Anthropic") as cloud, patch("openai.OpenAI") as local, \
                redirect_stdout(out), redirect_stderr(err):
            cloud.return_value.messages.create.side_effect = reply
            chat = local.return_value.chat.completions.create
            chat.return_value = NS(choices=[NS(message=NS(content="risk"))], usage=None)
            code = main(["run", "--profile", profile, "--mode", "debate", "--stats",
                         "--json", "--max-tokens", "900", "test"])
        self.assertEqual(code, 0, err.getvalue())
        plan = plan_run(AGENTS, "test", profile, "debate", 900)
        self.assertEqual(chat.call_args.kwargs["max_tokens"], plan.specialist)
        self.assertEqual(sum(limits) + plan.specialist, plan.preview()["max_output_tokens"])
        self.assertEqual(len(json.loads(out.getvalue())["selected"]), plan.reviewers)
        rows = {r["stage"]: r for r in json.loads(err.getvalue())["stages"]}
        self.assertEqual("routing" in rows, profile != "lean")
        self.assertAlmostEqual(rows["synthesis"]["estimated_usd"], 0.00002)
        self.assertIsNone(rows["specialist/critic"]["estimated_usd"])
