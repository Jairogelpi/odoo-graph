"""Reconcile recorded proof trials and apply preregistered decision guards."""

import argparse
from collections import Counter
from decimal import Decimal
import hashlib
import json
from pathlib import Path
from statistics import median

from inv00_proof import ARMS, evaluate, inspect, verify_claim
from run_inv00_pilot import canonical_sha
from run_inv00_proof import FIXTURES, add_control, build
from verify_inv00 import json_file


def summary(path, historical):
    raw = path.read_bytes()
    manifest, *rows = [json.loads(line) for line in raw.splitlines()]
    dataset, contexts = build()
    oracle = json_file(FIXTURES / "oracle.json")
    if manifest["fixture_sha256"] != canonical_sha(dataset) or manifest["oracle_sha256"] != canonical_sha(oracle):
        raise ValueError("The study inputs differ from the recorded fixture or oracle")
    add_control(dataset, contexts, oracle)
    tasks = {item["id"]: item for item in dataset["scenarios"]}
    if len({(row["task"], row["arm"]) for row in rows}) != len(rows):
        raise ValueError("Duplicate gold evaluation row")
    trials = []
    for row in rows:
        task, arm = row["task"], row["arm"]
        scenario = tasks[task]
        records, arms = contexts[task]
        text, offered, _ = arms[arm]
        if sorted(offered) != row["offered"] or canonical_sha(text) != row["context_sha256"]:
            raise ValueError("Unexpected changes in available information")
        observed = [records[ref] for ref in sorted(offered)]
        scores = row.get("scores", {})
        checks = {}
        if scores:
            answer = row["answer"]
            if evaluate(scenario, oracle[task], answer, records, offered) != scores:
                raise ValueError("Drift in initial scoring")
            for claim, roles in scenario["claims"].items():
                verdict = answer[claim]
                available_state = inspect(roles, observed, scenario)["state"]
                guarded = verify_claim(scenario, roles, verdict["state"], verdict["citations"], records, offered)
                checks[claim] = {
                    "state_from_visible_records": available_state,
                    "response_matches_visible_state": verdict["state"] == available_state,
                    "guarded_verification": guarded,
                    "false_guarded_verification": guarded == "verified" and not scores[claim]["fully_supported"],
                }
        trials.append({key: value for key, value in row.items() if key != "request_id"}
                      | {"deterministic": checks})
    categories = {}
    outcomes = ("value_correct", "state_correct", "fully_supported", "correct_abstention", "incorrect_assertion",
                "unsupported_assertion", "citations", "valid_citations", "relevant_citations", "premises_covered",
                "premises_required", "conflict_detected", "structurally_verified", "false_verification")
    for arm in ARMS + "S":
        group = [row for row in trials if row["arm"] == arm]
        facts = [fact for row in group for fact in row.get("scores", {}).values()]
        checks = [check for row in group for check in row["deterministic"].values()]
        totals = {key: sum(item[key] for item in facts) for key in outcomes}
        categories[arm] = totals | {
            "trials": len(group), "facts_expected": sum(len(tasks[row["task"]]["claims"]) for row in group),
            "statuses": dict(Counter(row["status"] for row in group)),
            "tasks_complete": sum(len(row.get("scores", {})) == len(tasks[row["task"]]["claims"])
                                  and all(fact["fully_supported"] for fact in row["scores"].values()) for row in group),
            "consistent_with_visible_scope": sum(check["response_matches_visible_state"] for check in checks),
            "verified_after_conflict_guard": sum(check["guarded_verification"] == "verified" for check in checks),
            "false_after_conflict_guard": sum(check["false_guarded_verification"] for check in checks),
            "input_tokens": sum(row.get("usage", {}).get("input_tokens", 0) for row in group),
            "output_tokens": sum(row.get("usage", {}).get("output_tokens", 0) for row in group),
            "median_seconds": median(row["elapsed_seconds"] for row in group) if group else None,
            "median_representation_ms": 1000*median(row["build_seconds"] for row in group) if group else None,
            "usd": str(sum(Decimal(row.get("cost_usd", "0")) for row in group)),
        }
    baseline = categories["A"]
    comparisons = {}
    for arm in "BCDE":
        candidate = categories[arm]
        checks = {
            "paired_and_complete": candidate["statuses"] == baseline["statuses"] == {"end_turn": len(tasks)},
            "two_more_supported": candidate["fully_supported"] >= baseline["fully_supported"] + 2,
            "no_value_regression": candidate["value_correct"] >= baseline["value_correct"],
            "no_more_unsupported": candidate["unsupported_assertion"] <= baseline["unsupported_assertion"],
            "no_wrong_material_assertion": candidate["incorrect_assertion"] == 0,
            "within_input_token_guard": 5*candidate["input_tokens"] <= 6*baseline["input_tokens"],
        }
        comparisons[arm] = checks | {"passes": all(checks.values())}
    checks = []
    for scenario in tasks.values():
        records = contexts[scenario["id"]][0]
        for claim, roles in scenario["claims"].items():
            predicted = inspect(roles, list(records.values()), scenario)["state"]
            checks.append({"task":scenario["id"], "claim":claim, "state":predicted,
                           "matches_oracle": predicted == oracle[scenario["id"]][claim]["state"]})
    return {
        "baseline": "0cc3b4414f404a55e0bd56df3b6fc391da6d8328",
        "historical_sha256": hashlib.sha256(historical.read_bytes()).hexdigest(),
        "live_sha256": hashlib.sha256(raw).hexdigest(), "manifest": manifest, "per_arm": categories,
        "decision_guards": comparisons, "deterministic_full_fixture": checks, "trials": trials,
        "observed_usd": str(sum(Decimal(row.get("cost_usd", "0")) for row in rows)),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reader", type=Path, required=True)
    parser.add_argument("--historical", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = summary(args.reader, args.historical)
    with args.output.open("x", encoding="utf-8") as file:
        file.write(json.dumps(result, indent=2) + "\n")
    print(json.dumps({key: result[key] for key in ("per_arm","decision_guards","observed_usd")}, indent=2))


if __name__ == "__main__":
    main()
