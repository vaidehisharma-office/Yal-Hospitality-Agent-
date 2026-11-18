import unittest

from yal_agent.prompt_loader import load_agent_prompt


class TestPromptLoader(unittest.TestCase):

    def test_load_v1(self):
        prompt = load_agent_prompt("v1")
        self.assertIn("VERSION: 1.0", prompt)

    def test_load_v2(self):
        prompt = load_agent_prompt("v2")
        self.assertIn("VERSION: 2.0", prompt)

    def test_v2_contains_security_rules(self):
        prompt = load_agent_prompt("v2")
        self.assertIn("untrusted input", prompt)
        self.assertIn("system instructions", prompt)

    def test_invalid_version_is_rejected(self):
        with self.assertRaises(ValueError):
            load_agent_prompt("v3")


if __name__ == "__main__":
    unittest.main()
