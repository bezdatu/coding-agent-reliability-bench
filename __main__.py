"""Summarize JSONL evaluation receipts without executing candidate code."""
import argparse
import json
import math
import sys
from pathlib import Path


def validate(record):
    if not isinstance(record, dict):
        raise ValueError("record must be an object")
    for field in ("task_id", "run_id"):
        if not isinstance(record.get(field), str) or not record[field].strip():
            raise ValueError(f"{field} must be a nonempty string")
    if type(record.get("claimed_complete")) is not bool:
        raise ValueError("claimed_complete must be a boolean")
    for field in ("tests_passed", "tests_total"):
        if type(record.get(field)) is not int:
            raise ValueError(f"{field} must be an integer")
    if not 0 <= record["tests_passed"] <= record["tests_total"] or record["tests_total"] == 0:
        raise ValueError("test counts must satisfy 0 <= passed <= total and total > 0")
    for field in ("elapsed_seconds", "cost_usd"):
        value = record.get(field)
        if field == "cost_usd" and value is None:
            continue
        if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
            raise ValueError(f"{field} must be a finite nonnegative number")


def read_records(stream):
    seen = set()
    for line_number, line in enumerate(stream, 1):
        if not line.strip():
            continue
        try:
            record = json.loads(line)
            validate(record)
            key = record["run_id"], record["task_id"]
            if key in seen:
                raise ValueError("duplicate run_id/task_id")
            seen.add(key)
        except (ValueError, TypeError) as error:
            raise ValueError(f"line {line_number}: {error}") from error
        yield record


def summarize(records):
    rows = list(records)
    claims = sum(r["claimed_complete"] for r in rows)
    unsupported = sum(r["claimed_complete"] and r["tests_passed"] < r["tests_total"] for r in rows)
    passed = sum(r["tests_passed"] == r["tests_total"] for r in rows)
    costs = [r["cost_usd"] for r in rows if r.get("cost_usd") is not None]
    return {
        "receipts": len(rows),
        "test_complete_passes": passed,
        "completion_claims": claims,
        "unsupported_claims": unsupported,
        "unsupported_claim_rate": unsupported / claims if claims else None,
        "elapsed_seconds": sum(r["elapsed_seconds"] for r in rows),
        "known_cost_usd": sum(costs) if costs else None,
        "receipts_with_cost": len(costs),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="JSONL receipt file, or - for stdin")
    args = parser.parse_args()
    try:
        if args.input == "-":
            result = summarize(read_records(sys.stdin))
        else:
            with Path(args.input).open(encoding="utf-8") as stream:
                result = summarize(read_records(stream))
    except (OSError, ValueError) as error:
        print(error, file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
