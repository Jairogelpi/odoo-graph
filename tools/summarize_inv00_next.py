"""Export an auditable summary without responses, source text or provider IDs."""

import argparse
from collections import Counter, defaultdict
from decimal import Decimal
import hashlib
import json
from pathlib import Path
from statistics import median

from inv00_adoption import GRAPH_TOOLS, experiment
from run_inv00_pilot import MAX_TOOL_BYTES
from inv00_retrieval import identity_experiment


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def summarize_retrieval(data):
    rows_by_arm = defaultdict(list)
    for row in data["trials"]:
        rows_by_arm[row["arm"]].append(row)
    result = {}
    for arm, all_rows in sorted(rows_by_arm.items()):
        by_task = defaultdict(list)
        for row in all_rows:
            by_task[row["task"]].append(row)
        first = [rows[0] for _, rows in sorted(by_task.items())]
        for rows in by_task.values():
            comparable = {"before", "after", "query", "excerpts", "context_bytes"}
            assert all(all(row[key] == rows[0][key] for key in comparable) for row in rows)
        summary = {
            "tasks": len(first),
            "resident_ms_median": round(1000 * median(row["resident_seconds"] for row in all_rows), 3),
            "per_task": [{key: value for key, value in row.items()
                          if key not in {"repeat", "resident_seconds", "arm"}} for row in first],
        }
        for stage in ("before", "after"):
            totals = {key: sum(row[stage][key] for row in first)
                      for key in ("windows", "relevant_windows", "anchors", "anchors_found")}
            totals["full_facts"] = sum(sum(row[stage]["facts_found"].values()) for row in first)
            totals["required_facts"] = sum(len(row[stage]["facts_found"]) for row in first)
            summary[stage] = totals
        setup = data["initialization_seconds"]
        build = (setup["graphify_extract"] + setup["graphify_resident_load_and_import"] if arm == "graphify"
                 else setup["lexical"] if arm == "lexical" else setup["typed"])
        summary["cold_first_query_estimate_seconds"] = round(build + summary["resident_ms_median"]/1000, 4)
        result[arm] = summary
    return {key: value for key, value in data.items() if key != "trials"} | {"arms": result}


def summarize_adoption(path):
    manifest, *rows = [json.loads(line) for line in path.read_bytes().splitlines()]
    groups = {}
    for mode in ("V", "G", "A"):
        trials = [row for row in rows if row["mode"] == mode]
        output = []
        for row in trials:
            tools = row["tool_trace"]
            model_tools = [item["tool"] for item in tools if item["actor"] == "model"]
            model_graph = any(name in GRAPH_TOOLS for name in model_tools)
            first = model_tools[0] if model_tools else None
            scores = row["scores"]
            output.append({
                "task": row["task"], "family": row["family"], "status": row["status"],
                "facts": row["facts"], "correct": sum(item["correct"] for item in scores.values()),
                "supported": sum(item["supported"] for item in scores.values()),
                "received": sum(item["evidence_received"] for item in scores.values()),
                "unsupported_claims": sum(item["unsupported_claim"] for item in scores.values()),
                "invalid_citations": sum(item["invalid_citations"] for item in scores.values()),
                "first_model_tool": first, "first_model_tool_graph": first in GRAPH_TOOLS,
                "model_graph": model_graph, "runner_graph_calls": sum(
                    item["actor"] == "runner" and item["tool"] in GRAPH_TOOLS for item in tools
                ),
                "graph_call_errors": sum(item["error"] and item["tool"] in GRAPH_TOOLS for item in tools),
                "tool_calls": len(tools), "tool_errors": sum(item["error"] for item in tools),
                "model_calls": len(row["rounds"]),
                "input_tokens": sum(item["usage"]["input_tokens"] for item in row["rounds"]),
                "output_tokens": sum(item["usage"]["output_tokens"] for item in row["rounds"]),
                "cost_usd": str(sum(Decimal(item["cost_usd"]) for item in row["rounds"])),
                "elapsed_seconds": row["elapsed_seconds"],
                "known_errors": row["errors"],
            })
        totals = {key: sum(item[key] for item in output) for key in (
            "facts", "correct", "received", "supported", "unsupported_claims", "invalid_citations", "model_graph",
            "runner_graph_calls", "graph_call_errors", "first_model_tool_graph", "tool_calls", "tool_errors",
            "model_calls", "input_tokens", "output_tokens",
        )}
        groups[mode] = totals | {
            "attempts": len(output), "status_counts": dict(Counter(item["status"] for item in output)),
            "first_model_tools": dict(Counter(item["first_model_tool"] or "none" for item in output)),
            "fully_supported": sum(item["supported"] == item["facts"] for item in output),
            "cost_usd": str(sum(Decimal(item["cost_usd"]) for item in output)),
            "median_seconds": round(median(item["elapsed_seconds"] for item in output), 3) if output else None,
            "per_task": output,
        }
    return {"raw_sha256": digest(path), "manifest": manifest, "completed_rows": len(rows),
            "known_cost_usd": rows[-1]["cost_to_date_usd"] if rows else None, "policies": groups}


def tool_affordance():
    rows = []
    for corpus, task in experiment()[0]:
        proof = [[set(group) for group in rule["proof"]] for rule in task["facts"].values()]
        documents = [{passage["id"] for passage in doc} for doc in corpus.documents.values()]
        one_doc = any(all(any(group <= doc for group in options) for options in proof) for doc in documents)
        question = {"query": task["question"][:160]}
        matches = corpus.call({"graph_neighbors": {"query"}}, "graph_neighbors", question)
        too_large = len(json.dumps(matches, ensure_ascii=False).encode("utf-8")) > MAX_TOOL_BYTES
        initial = set()
        if matches and not too_large:
            passages = corpus.call({"retrieve_evidence": {"node"}}, "retrieve_evidence",
                                   {"node": matches[0]["node"]})
            if len(json.dumps(passages, ensure_ascii=False).encode("utf-8")) <= MAX_TOOL_BYTES:
                initial.update(row["id"] for row in passages)
        rows.append({"task": task["id"], "proof_in_single_document": one_doc,
                     "automatic_seed_matches": len(matches), "graph_rejected_for_size": too_large,
                     "first_node_passages": sorted(initial),
                     "facts_sufficient_in_initial_passages": sum(any(group <= initial for group in options)
                                                                 for options in proof)})
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--retrieval", type=Path, required=True)
    parser.add_argument("--adoption", type=Path, required=True)
    parser.add_argument("--diagnostic", type=Path, action="append", default=[])
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    retrieval = summarize_retrieval(json.loads(args.retrieval.read_bytes())["retrieval"])
    adoption = summarize_adoption(args.adoption)
    diagnostics = []
    for path in args.diagnostic:
        attempt = summarize_adoption(path)
        diagnostics.append({key: value for key, value in attempt.items() if key != "manifest"})
    result = {"baseline": "c1504d15ae82cb4e57d3c44d8d1c0c9fbb81b853",
              "retrieval_raw_sha256": digest(args.retrieval), "retrieval": retrieval, "identity": identity_experiment(),
              "adoption": adoption, "earlier_attempts": diagnostics, "tool_affordance": tool_affordance()}
    with args.output.open("x", encoding="utf-8") as file:
        file.write(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
