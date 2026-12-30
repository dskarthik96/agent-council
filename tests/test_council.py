import unittest

from agent_council.demo import QUESTION, build_demo


class CouncilTest(unittest.TestCase):
    def test_demo_dispatches_specialists_and_returns_judgment(self):
        result = build_demo().decide(QUESTION)
        self.assertEqual(result.skills_consulted, ["strategist", "critic"])
        self.assertEqual(list(result.perspectives), result.skills_consulted)
        self.assertIn("portable evaluation cases", result.decision.text)

    def test_invalid_router_output_falls_back(self):
        for raw in ("invalid JSON", "null", '{"skills": null}', '{"skills": ["unknown"]}'):
            with self.subTest(raw=raw):
                self.assertEqual(build_demo()._parse_route(raw), ["strategist", "critic"])

    def test_router_ignores_unknown_duplicate_and_non_string_names(self):
        raw = '{"skills": ["critic", "critic", {"bad": 1}, "unknown"]}'
        self.assertEqual(build_demo()._parse_route(raw), ["critic"])
