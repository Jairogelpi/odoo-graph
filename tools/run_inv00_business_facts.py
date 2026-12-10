"""Export an anonymized report from the local witness and frozen traces."""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

from inv00_business_facts import Trace, gold, interference, produce


def exact_digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def adjudication(path):
    lines = [json.loads(line) for line in path.read_bytes().splitlines()]
    final = lines[-1]["result"]
    cases = final["cases"]
    if sum(len(item["trials"]) for item in cases.values()) != 28:
        raise ValueError("Incomplete retrospective review")
    distribution = Counter()
    for row in cases.values():
        distribution[row["verdict"]] += len(row["trials"])
    return {
        "sha256": exact_digest(path), "model": final["model"], "independent_sessions": len(final["responses"]),
        "negative_controls_passed": final["controls_passed"], "case_groups": len(cases),
        "results_weighted_by_original_trials": dict(distribution), "cost_usd": final["cost_usd"],
        "cases": cases,
        "passes": [{"input_hash":row["input_hash"], "judgments":row["judgments"]} for row in final["responses"]],
    }


def report(receiver, reviewer, earlier):
    capture = Trace(receiver, "local-evidence/receiver-identity.json")
    cases, elapsed = produce(capture)
    oracles = gold(capture, cases)
    interference_result = interference(capture)
    verdicts = Counter(row["state"] for case in cases.values() for row in case["conclusions"])
    metrics = {
        "historical_case_records": len(cases) - 2, "fresh_case_records": 2,
        "facts_from_sources": sum(len(case["facts"]) for case in cases.values()),
        "all_derived_states": dict(verdicts),
        "oracles_compared": len(oracles), "oracle_agreements": sum(row["agrees"] for row in oracles),
        "decidable_oracles": sum(row["expected"] != "unknown" for row in oracles),
        "decidable_oracle_agreements": sum(row["agrees"] and row["expected"] != "unknown" for row in oracles),
        "unknown_oracle_agreements": sum(row["agrees"] and row["expected"] == "unknown" for row in oracles),
        "attribution_errors": sum(not row["attribution_matches"] for row in oracles),
        "false_verifications": sum(row["actual"] in {"true","false"} and not row["agrees"] for row in oracles),
        "extraction_ms": elapsed,
    }
    guard = {
        "precision_and_coverage": all(row["agrees"] and row["attribution_matches"] for row in oracles),
        "correct_unknown": metrics["unknown_oracle_agreements"] == 1,
        "physical_scope_and_cleanup": interference_result["fixture_remaining"] == 0 and
                                      interference_result["provider_calls"] == 0 and
                                      interference_result["external_egress"] == "loopback_only",
        "witness_latency": interference_result["witness_budget_pass"],
    }
    return {
        "reference": "8c9a06b61df3d4b737134238c03f4d6cb1f68f45",
        "raw_witness_sha256": exact_digest(receiver),
        "initial_instrumentation_sha256": exact_digest(earlier),
        "cases": cases, "oracle_comparisons": oracles, "metrics": metrics,
        "interference": interference_result, "guards": guard, "historical_review": adjudication(reviewer),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--receiver", required=True, type=Path)
    parser.add_argument("--earlier", required=True, type=Path)
    parser.add_argument("--review", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    result = report(args.receiver, args.review, args.earlier)
    with args.out.open("x", encoding="utf-8") as file:
        file.write(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps({key:result[key] for key in ("metrics","interference","guards")}, indent=2))


if __name__ == "__main__":
    main()
