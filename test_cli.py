import json
import subprocess
import sys
import unittest


class CliTests(unittest.TestCase):
    def run_cli(self, text):
        return subprocess.run(
            [sys.executable, "-m", "agent_reliability", "-"],
            input=text, capture_output=True, text=True, check=False,
        )

    def test_valid_stdin(self):
        result = self.run_cli(
            '{"task_id":"a","run_id":"r","claimed_complete":true,'
            '"tests_passed":1,"tests_total":2,"elapsed_seconds":0.2}\n'
        )
        self.assertEqual(result.returncode, 0)
        self.assertEqual(json.loads(result.stdout)["unsupported_claims"], 1)

    def test_invalid_stdin(self):
        result = self.run_cli("{bad")
        self.assertEqual(result.returncode, 2)
        self.assertIn("line 1", result.stderr)
        self.assertEqual(result.stdout, "")


if __name__ == "__main__":
    unittest.main()
