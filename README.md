# Coding Agent Reliability Bench

A dependency-free Python tool for summarizing independent test receipts from coding-agent experiments. It measures how often a completion claim is unsupported by the recorded test results.

## Quick start

Requires Python 3.10 or later. From the repository root

```sh
python3 -m unittest discover -s tests -v
python3 -m agent_reliability examples/synthetic.jsonl
```

The example is synthetic. Its three receipts contain two completion claims, one of which is unsupported.

## Input format

Each JSONL line is a receipt with `task_id`, `run_id`, `claimed_complete`, `tests_passed`, `tests_total`, and `elapsed_seconds`. Optional `cost_usd` may be null when unknown. Each run/task pair must be unique. At least one test must have been run per receipt. Invalid input exits with status 2.

## Metrics and limitations

An unsupported claim is a receipt with a completion claim and fewer passing tests than total tests. The rate divides unsupported claims by all completion claims and is null when there are no claims. Known cost is reported alongside cost coverage. Missing cost is never treated as zero.

This tool summarizes supplied receipts. It does not execute generated code, verify test quality, or establish that a model actually performed a task. Test results must be produced by an independent, isolated evaluator. Compare runs using the same tasks, test suites, budgets and environment. Preserve failures and record model versions separately.

## Privacy and safety

Use synthetic tasks and de-identified receipts. Keep credentials, private source, employer data and hidden test fixtures out of public datasets. Run untrusted generated code only in an appropriately isolated environment.

## License

MIT. See LICENSE.

## Receipt schema

The [JSON Schema](schema/receipt.schema.json) describes the record shape. The CLI additionally checks that IDs are nonblank, counts are consistent, numbers are finite, and run/task pairs are unique.

## Development

Run the test command above before opening a change. CI runs the same tests on Python 3.10, 3.12 and 3.13. No network access or model credentials are required by the tool.

## Compare paired runs

```sh
python3 -m agent_reliability.compare examples/paired.jsonl --baseline baseline --candidate audited
```

The comparison reports pass/fail transitions on shared tasks, unmatched tasks, and tasks excluded because their test counts differ. Elapsed and cost deltas are candidate minus baseline. Cost deltas include only pairs with both costs known. Unsupported claims are counted on comparable pairs. Equal test counts do not prove identical suites. Use the same independently versioned suite and budget for both runs.
