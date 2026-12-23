import io
import unittest

from agent_reliability.__main__ import read_records
from agent_reliability.compare import compare


def row(run, task, passed, total=3, claim=True, seconds=2, cost=None):
    return dict(run_id=run, task_id=task, tests_passed=passed, tests_total=total,
                claimed_complete=claim, elapsed_seconds=seconds, cost_usd=cost)


class CompareTests(unittest.TestCase):
    def test_paired_transitions_and_coverage(self):
        rows = [row("a", "1", 1, cost=.2), row("b", "1", 3, seconds=4, cost=.3),
                row("a", "2", 3), row("b", "2", 2),
                row("a", "3", 3), row("b", "3", 3),
                row("a", "4", 1), row("b", "4", 2),
                row("a", "5", 1), row("b", "5", 1, total=4),
                row("a", "6", 3), row("b", "7", 3)]
        result = compare(rows, "a", "b")
        self.assertEqual(result["test_transitions"], dict(improved=1, regressed=1, both_pass=1, both_fail=1))
        self.assertEqual(result["different_test_counts"], ["5"])
        self.assertEqual(result["baseline_only"], ["6"])
        self.assertEqual(result["candidate_only"], ["7"])
        self.assertEqual(result["unsupported_claims"], dict(baseline=2, candidate=2))
        self.assertEqual(result["elapsed_delta_seconds"], 2)
        self.assertAlmostEqual(result["paired_known_cost_delta_usd"], .1)
        self.assertEqual(result["tasks_with_paired_cost"], 1)

    def test_no_cost_is_unknown(self):
        result = compare([row("a", "1", 3), row("b", "1", 3)], "a", "b")
        self.assertIsNone(result["paired_known_cost_delta_usd"])

    def test_invalid_run_selection(self):
        rows = [row("a", "1", 3), row("b", "2", 3)]
        for a, b in [("a", "a"), ("a", "missing"), ("a", "b")]:
            with self.subTest(a=a, b=b), self.assertRaises(ValueError):
                compare(rows, a, b)

    def test_duplicate_input_rejected(self):
        line = '{"run_id":"a","task_id":"1","claimed_complete":true,"tests_passed":1,"tests_total":1,"elapsed_seconds":0}'
        with self.assertRaisesRegex(ValueError, "duplicate"):
            compare(read_records(io.StringIO(line + "\n" + line)), "a", "b")


if __name__ == "__main__":
    unittest.main()
