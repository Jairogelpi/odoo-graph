"""Reconcile historical pilot evidence loss without changing its oracles or scores."""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

from verify_inv00 import INV, ROOT, json_file


BASE = ROOT / INV


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def covers(excerpts, anchor):
    path, line = anchor
    return any(item["path"] == path and item["start"] <= line <= item["stop"] for item in excerpts)


def assess_field(event, selected, oracle, alternatives, field, score):
    refs = set(score["citations"])
    context = {item["ref"]: item for item in selected["selected"]}
    cited = [item for ref, item in context.items() if ref in refs]
    required = oracle["facts"][field]["proof"]
    missing = [[anchor for anchor in group if not covers(cited, anchor)] for group in required]
    original = score["correct"] and not any(not group for group in missing)
    if original != (score["correct"] and not score["supported"]):
        raise ValueError(f"Unable to reconcile original citation score for {event['task']}/{field}")
    candidate = selected["before"]["covered"][field]
    delivered = selected["after"]["covered"][field]
    alternate = alternatives.get(field)
    possible = bool(alternate and all(covers(cited, anchor) for anchor in alternate["anchors"]))
    rubric = score["correct"] and not score["supported"] and possible

    if score["supported"]:
        observation = "complete"
    elif rubric:
        observation = "possible_rubric_limitation"
    elif not candidate:
        observation = "required_evidence_missing_in_candidates"
    elif not delivered:
        observation = "required_evidence_lost_in_packing"
    elif not score["correct"]:
        observation = "incorrect_value_with_evidence_cause_unknown"
    elif not refs:
        observation = "citation_omitted"
    else:
        observation = "incomplete_citation_with_evidence"

    return {
        "task": event["task"], "arm": event["arm"], "field": field, "correct_value": score["correct"],
        "strictly_supported": score["supported"], "candidate_proof": candidate, "delivered_proof": delivered,
        "citation_ids": sorted(refs), "valid_citation_ids": sorted(refs & context.keys()),
        "invalid_citations": sorted(refs - context.keys()), "citation_omitted": not refs,
        "missing_from_citations": missing, "causal_evidence_use": "unknown",
        "competing_context_anchors": [anchor for anchor in oracle["competing"] if covers(context.values(), anchor)],
        "competing_cited_anchors": [anchor for anchor in oracle["competing"] if covers(cited, anchor)],
        "possible_alternative": alternate if possible else None, "strict_rubric_possible_limitation": rubric,
        "detectable_retrieval_gap": not candidate, "detectable_packing_gap": candidate and not delivered,
        "detectable_support_gap": score["correct"] and not score["supported"],
        "representation_cause": "unknown", "observation": observation,
    }


def audit(evidence):
    publication = json_file(BASE / "composition/summary.json")
    runs_path, offline_path = evidence / "live-final.jsonl", evidence / "synthetic-final.json"
    if sha(runs_path) != publication["reader"]["raw_sha256"] or sha(offline_path) != publication["synthetic"]["raw_sha256"]:
        raise ValueError("Historical raw input disagrees with commit 0cc3b44")
    manifest, *rows = [json.loads(line) for line in runs_path.read_bytes().splitlines()]
    if manifest["offline_digest"] != sha(offline_path):
        raise ValueError("Live trial did not use this frozen selection")
    offline = json.loads(offline_path.read_bytes())
    selection = {(row["task"], row["arm"]): row for row in offline["rows"]
                 if row["budget"] == 720 and ((row["phase"] == "common" and row["arm"] in "ABCDE") or
                                             (row["phase"] == "integrated" and row["arm"] in "FG"))}
    oracle = json_file(BASE / "composition/oracle.json")
    alternatives = json_file(BASE / "proof/historical-alternatives.json")
    observations = []
    for event in rows:
        task, arm = event["task"], event["arm"]
        for field, score in event["scores"].items():
            observations.append(assess_field(event, selection[task, arm], oracle[task],
                                             alternatives.get(task, {}), field, score))
    expected = (112, 108, 31)
    actual = (len(observations), sum(row["correct_value"] for row in observations),
              sum(row["strictly_supported"] for row in observations))
    if actual != expected:
        raise ValueError(f"Historical count drift: {actual}")
    return {
        "inputs_sha256": {"reader": sha(runs_path), "selection": sha(offline_path)},
        "historical_facts": actual[0], "correct": actual[1], "strictly_supported": actual[2],
        "possible_additional_with_reviewed_alternatives": sum(row["strict_rubric_possible_limitation"]
                                                              for row in observations),
        "classifications": dict(Counter(row["observation"] for row in observations)),
        "facts": observations,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = audit(args.evidence_dir)
    with args.output.open("x", encoding="utf-8") as file:
        file.write(json.dumps(result, indent=2) + "\n")
    print(json.dumps({key: value for key, value in result.items() if key != "facts"}, indent=2))


if __name__ == "__main__":
    main()
