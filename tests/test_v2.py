import json
import subprocess
import sys
import unittest
from threading import Barrier
from unittest.mock import Mock

from agent_council.demo import QUESTION, build_demo


class DebateTests(unittest.TestCase):
    def test_specialists_run_in_parallel_and_debate_reaches_synthesis(self):
        council = build_demo()
        barrier = Barrier(2)
        for skill in council.skills.values():
            respond = skill.respond

            def synchronized(*args, respond=respond, **kwargs):
                barrier.wait(timeout=3)
                return respond(*args, **kwargs)

            skill.respond = synchronized
        judge = Mock(wraps=council._judge)
        council._judge = judge
        result = council.decide(QUESTION, mode="debate")
        self.assertEqual(result.skills_consulted, ["strategist", "critic"])
        self.assertIn("two charges", result.challenge.text)
        self.assertIs(judge.call_args.args[-1], result.challenge)

    def test_failed_specialist_is_reported_and_single_opinion_skips_debate(self):
        council = build_demo()
        council.skills["critic"].respond = Mock(side_effect=TimeoutError)
        result = council.decide(QUESTION, mode="debate")
        self.assertEqual(result.skills_consulted, ["strategist"])
        self.assertEqual(result.failures, {"critic": "TimeoutError"})
        self.assertIsNone(result.challenge)

    def test_standard_mode_skips_challenge(self):
        council = build_demo()
        council._challenge = Mock()
        council.decide(QUESTION)
        council._challenge.assert_not_called()

    def test_demo_stdout_is_one_json_document(self):
        result = subprocess.run(
            [sys.executable, "run.py", "demo", "--mode", "debate", "--json"],
            check=True, capture_output=True, text=True,
        )
        data = json.loads(result.stdout)
        self.assertTrue(data["demo"])
        self.assertEqual(data["schema_version"], 1)
        self.assertEqual(data["usage"]["input_tokens"], 0)
        self.assertTrue(data["challenge"]["text"])
