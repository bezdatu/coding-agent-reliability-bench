import io
import unittest

from agent_reliability.__main__ import read_records, summarize, validate


def receipt(**changes):
    result = dict(task_id="task-1", run_id="run-1", claimed_complete=True,
                  tests_passed=2, tests_total=3, elapsed_seconds=1.5, cost_usd=None)
    result.update(changes)
    return result


class EvaluationTests(unittest.TestCase):
    def test_unsupported_claim(self):
        result = summarize([receipt()])
        self.assertEqual(result["unsupported_claims"], 1)
        self.assertEqual(result["unsupported_claim_rate"], 1)

    def test_no_claims(self):
        self.assertIsNone(summarize([receipt(claimed_complete=False)])["unsupported_claim_rate"])

    def test_passing_claim(self):
        result = summarize([receipt(tests_passed=3)])
        self.assertEqual(result["test_complete_passes"], 1)
        self.assertEqual(result["unsupported_claims"], 0)

    def test_cost_coverage(self):
        result = summarize([receipt(cost_usd=0.25), receipt(task_id="task-2")])
        self.assertEqual(result["known_cost_usd"], 0.25)
        self.assertEqual(result["receipts_with_cost"], 1)

    def test_invalid_counts(self):
        for changes in (dict(tests_passed=4), dict(tests_total=0), dict(tests_passed=True)):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                validate(receipt(**changes))

    def test_nonfinite_values(self):
        for value in (float("inf"), float("nan"), -1):
            with self.subTest(value=value), self.assertRaises(ValueError):
                validate(receipt(elapsed_seconds=value))

    def test_duplicate_receipts(self):
        line = '{"task_id":"a","run_id":"b","claimed_complete":true,"tests_passed":1,"tests_total":1,"elapsed_seconds":0}'
        with self.assertRaisesRegex(ValueError, "line 2: duplicate"):
            list(read_records(io.StringIO(line + "\n" + line)))

    def test_malformed_json(self):
        with self.assertRaisesRegex(ValueError, "line 1"):
            list(read_records(io.StringIO("{")))

    def test_empty_input(self):
        result = summarize(read_records(io.StringIO("\n")))
        self.assertEqual(result["receipts"], 0)
        self.assertIsNone(result["known_cost_usd"])


if __name__ == "__main__":
    unittest.main()
