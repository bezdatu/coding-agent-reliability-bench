"""Compare two runs on shared tasks using validated, independent receipts."""
import argparse
import json
import sys
from pathlib import Path

from .__main__ import read_records


def compare(records, baseline, candidate):
    if baseline == candidate:
        raise ValueError("baseline and candidate must differ")
    runs = {baseline: {}, candidate: {}}
    for row in records:
        if row["run_id"] in runs:
            runs[row["run_id"]][row["task_id"]] = row
    before, after = runs[baseline], runs[candidate]
    if not before or not after:
        raise ValueError("both requested runs must contain receipts")
    shared = sorted(before.keys() & after.keys())
    if not shared:
        raise ValueError("runs have no shared tasks")
    transitions = {"improved": 0, "regressed": 0, "both_pass": 0, "both_fail": 0}
    comparable = []
    excluded = []
    for task in shared:
        a, b = before[task], after[task]
        # A different test count may indicate different evaluation suites.
        if a["tests_total"] != b["tests_total"]:
            excluded.append(task)
            continue
        x = a["tests_passed"] == a["tests_total"]
        y = b["tests_passed"] == b["tests_total"]
        key = "both_pass" if x and y else "both_fail" if not x and not y else "improved" if y else "regressed"
        transitions[key] += 1
        comparable.append((a, b))
    def unsupported(row):
        return row["claimed_complete"] and row["tests_passed"] < row["tests_total"]
    costs = [(a["cost_usd"], b["cost_usd"]) for a, b in comparable
             if a.get("cost_usd") is not None and b.get("cost_usd") is not None]
    return {
        "baseline": baseline, "candidate": candidate,
        "shared_tasks": len(shared), "comparable_tasks": len(comparable),
        "baseline_only": sorted(before.keys() - after.keys()),
        "candidate_only": sorted(after.keys() - before.keys()),
        "different_test_counts": excluded,
        "test_transitions": transitions,
        "unsupported_claims": {
            "baseline": sum(unsupported(a) for a, _ in comparable),
            "candidate": sum(unsupported(b) for _, b in comparable),
        },
        "elapsed_delta_seconds": sum(b["elapsed_seconds"] - a["elapsed_seconds"] for a, b in comparable),
        "paired_known_cost_delta_usd": sum(b - a for a, b in costs) if costs else None,
        "tasks_with_paired_cost": len(costs),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="JSONL receipt file, or - for stdin")
    parser.add_argument("--baseline", required=True, help="baseline run ID")
    parser.add_argument("--candidate", required=True, help="candidate run ID")
    args = parser.parse_args()
    try:
        if args.input == "-":
            result = compare(read_records(sys.stdin), args.baseline, args.candidate)
        else:
            with Path(args.input).open(encoding="utf-8") as stream:
                result = compare(read_records(stream), args.baseline, args.candidate)
    except (OSError, ValueError) as error:
        print(error, file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
