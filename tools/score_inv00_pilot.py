"""Score the synthetic pilot from results using a separate exact-match oracle."""

import argparse
from collections import Counter
from decimal import Decimal
import json
from pathlib import Path
import re
from statistics import median

from run_inv00_pilot import canonical_sha
from verify_inv00 import INV, ROOT, json_file, require


ORACLE_SHA = "db3bc4b39dede17924f1963f4cdd20a3a4e98003ace8c7baff4bad79d45cea87"


def grade(answer, expected):
    slots = set(expected) - {"citations"}
    try:
        actual = json.loads(answer or "")
    except (ValueError, TypeError):
        return {"correct": False, "covered": 0, "required": len(slots), "format": "invalid_json"}
    if not isinstance(actual, dict) or set(actual) != set(expected) or not isinstance(actual["citations"], list):
        return {"correct": False, "covered": 0, "required": len(slots), "format": "invalid_fields"}
    citations = actual["citations"]
    valid_citations = all(isinstance(item, str) for item in citations) and set(citations) == set(expected["citations"])
    covered = sum(type(actual[key]) is type(expected[key]) and (
        actual[key].strip().casefold() == expected[key].casefold() if isinstance(expected[key], str)
        else actual[key] == expected[key]
    ) for key in slots)
    return {"correct": covered == len(slots) and valid_citations, "covered": covered,
            "required": len(slots), "citations_match": valid_citations, "format": "valid_fields"}


def unwrap_for_diagnostics(answer):
    if not isinstance(answer, str):
        return answer
    blocks = re.findall(r"^\x60{3}json[ \t]*\r?\n(.*?)^\x60{3}[ \t]*$", answer, flags=re.M | re.S)
    if len(blocks) == 1 and len(re.findall(r"^\x60{3}", answer, flags=re.M)) == 2:
        return blocks[0]
    return answer


def evaluate(rows, oracle, diagnostic_wrapper=False):
    attempts = set()
    scored = []
    for row in rows:
        key = (row["task"], row["arm"])
        require(key not in attempts and row["task"] in oracle and row["arm"] in {"A", "B", "C"},
                "Unknown or repeated trial")
        attempts.add(key)
        # Arm is attached after grading; it does not participate in the oracle.
        answer = row["answer"] if row["status"] == "end_turn" else None
        if diagnostic_wrapper:
            answer = unwrap_for_diagnostics(answer)
        score = grade(answer, oracle[row["task"]])
        scored.append({**row, **score})
    result = {}
    for arm in "ABC":
        trials = [row for row in scored if row["arm"] == arm]
        correct = sum(row["correct"] for row in trials)
        rounds = [event for row in trials for event in row["model_rounds"]]
        cost = sum((Decimal(event["cost_usd"]) for event in rounds), Decimal(0))
        statuses = Counter(row["status"] for row in trials)
        answer_formats = Counter(row["format"] for row in trials)
        errors = Counter()
        tool_types = Counter()
        times = sorted(row["elapsed_seconds"] for row in trials)
        for row in trials:
            errors.update(row["errors"])
            tool_types.update(row["tool_calls"])
        result[arm] = {
            "attempts": len(trials), "correct": correct, "coverage_facts": sum(row["covered"] for row in trials),
            "required_facts": sum(row["required"] for row in trials), "status_counts": dict(statuses),
            "answer_formats": dict(answer_formats),
            "input_tokens_reported": sum(event["usage"]["input_tokens"] for event in rounds),
            "output_tokens_reported": sum(event["usage"]["output_tokens"] for event in rounds),
            "inference_calls_reported": len(rounds),
            "tool_calls": sum(sum(row["tool_calls"].values()) for row in trials),
            "tools_by_name": dict(tool_types),
            "tool_return_bytes": sum(row["tool_return_bytes"] for row in trials),
            "elapsed_median_seconds": median(times) if times else None,
            "cost_usd_reported": str(cost), "cost_per_correct_usd": str(cost / correct) if correct else None,
            "errors": dict(errors),
        }
    return {"scoring_mode": "posthoc_single_json_wrapper" if diagnostic_wrapper else "preregistered_strict",
        "complete": len(scored) == len(oracle) * 3 and all(
        row["status"] not in {"provider_error", "budget_limit"} for row in scored
    ), "by_arm": result, "scores": [{
        key: row.get(key) for key in ("task", "arm", "status", "correct", "covered", "required", "citations_match")
    } for row in scored]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", type=Path)
    parser.add_argument("--diagnostic-wrapper", action="store_true",
                        help="Separately score a single fenced JSON block, ignoring its prose wrapper")
    args = parser.parse_args()
    oracle = json_file(ROOT / INV / "pilot/oracle.json")
    require(canonical_sha(oracle) == ORACLE_SHA, "Scoring oracle differs from the frozen rubric")
    with args.results.open(encoding="utf-8-sig") as file:
        manifest, *rows = [json.loads(line) for line in file]
    require(manifest.get("kind") == "manifest", "Missing run manifest")
    print(json.dumps(evaluate(rows, oracle, args.diagnostic_wrapper), indent=2))


if __name__ == "__main__":
    main()
