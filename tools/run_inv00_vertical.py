"""List, inspect or resolve verified evidence for an experimental Odoo execution."""

import argparse
import json
import os
from pathlib import Path
from time import perf_counter_ns

from inv00_vertical import ExecutionIndex, ROOT, digest, sanitize_lab
from inv00_causal_client import CausalClient
from verify_inv00 import EvidenceResolver, json_file


# Witness states fixed by the synthetic fixture protocol before evaluating the extractor.
LAB_WITNESSES = {
    "sales_confirmed": ("true", "true"), "purchase_denied": ("false", "false"),
    "stock_partial": ("false", "true"), "stock_concurrent": ("false", "false"),
    "account_rollback": ("true", "false"), "automation_confirmed": ("true", "true"),
    "mcp_write": ("true", "true"), "mcp_denied": ("false", "false"),
}


def report(lab_file):
    index = ExecutionIndex(lab_file)
    if not index.lab:
        raise ValueError("A projected laboratory capture is required")
    start = perf_counter_ns()
    executions = [index.query(row["id"]) for row in index.lab["cases"]]
    duration = (perf_counter_ns()-start)/1_000_000
    comparisons = []
    for row in executions:
        oracle = LAB_WITNESSES[row["id"]]
        actual = tuple(row["typed_facts"][key] for key in ("tool_succeeded","persistent_value_changed"))
        comparisons.append({"case":row["id"],"coverage":row["coverage"],"expected":oracle,"actual":actual,
                            "matches":actual==oracle,
                            "overclaim":any(a != e and a != "unknown" for a, e in zip(actual, oracle))})
        for ref in row["sources"]:
            assert index.resolve(ref["id"])["excerpt"]["id"] == row["id"]
    return {
        "schema":"odoograph.vertical.report.v1","capture_cleanup_verified":index.lab["fixture_remaining"]==0,
        "executions":executions,"coverage":index.coverage(),"query_batch_ms":duration,
        "comparisons":comparisons,"all_match":all(row["matches"] for row in comparisons),
        "overclaims":sum(row["overclaim"] for row in comparisons),
        "conservative_abstentions":sum(not row["matches"] and not row["overclaim"] for row in comparisons),
        "limitations":["Synthetic transactions in the Docker lab only",
                       "No external application attributed from the HTTP receipt",
                       "Historical trace and method-level capture differ from live native chat"],
    }


RAW_EXTERNAL = ("http_status","receipt_matches")


def case_packet(index, name):
    case = index.query(name)
    source = index.resolve(case["sources"][0]["id"])
    row = source["excerpt"]
    ref = source["id"]
    # Baseline: only raw observations. Derived states and scope prose stay in the structured arm.
    observed = {
        "execution_id":row["id"], "agent_id":row.get("agent_id"), "requester":row["actor_id"],
        "company":row["company_id"], "effective_access":row["effective_access"], "tool_error":row["error"],
        "before":row["before"], "staged":row["staged"], "commit_called":row["commit_called"],
        "witness_after":row["witness_after"],
        "receiver":{key:row["external"][key] for key in RAW_EXTERNAL if key in row["external"]},
        "model":row["model"], "record_id":row["record_id"],"operation":row["operation"],"tool":row["tool"],
        "proposal":row["target_value"],"field":row["field"],"evidence_id":ref,
    }
    facts = case["typed_facts"]
    receiver = row["external"]
    status = receiver.get("http_status")
    accepted = "unknown"
    if receiver.get("receipt_matches") is True and type(status) is int:
        accepted = "true" if 200 <= status < 300 else "false"
    authorization = "false" if row["effective_access"] is False else "unknown"
    if row["effective_access"] is True and row.get("actor_sudo") is False:
        authorization = "true"
    return {
        "id":row["id"], "baseline":observed,
        "structured":observed | {"typed_facts":facts,"relations":case["relations"]},
        "expected": {
            "requester":row["actor_id"], "company":row["company_id"],
            "authorization":authorization, "persisted":LAB_WITNESSES[name][1],
            "accepted":accepted, "external_applied":"unknown",
            "evidence":ref,
        },
    }


def agent_packet(index):
    return {"cases":[case_packet(index, row["id"]) for row in index.lab["cases"]]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lab", type=Path, help="Sanitized laboratory capture")
    parser.add_argument("--live-url", help="Local Odoo URL. Use ODOOGRAPH_LIVE_TOKEN for the authorized user's key.")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--list", action="store_true")
    mode.add_argument("--show")
    mode.add_argument("--coverage", action="store_true")
    mode.add_argument("--resolve")
    mode.add_argument("--export-lab", type=Path, help="Sanitize a private capture at this path")
    mode.add_argument("--report", action="store_true")
    mode.add_argument("--agent-packet", action="store_true")
    parser.add_argument("--original", type=Path, help="Permitted original witness for a --resolve request")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    live = None
    if args.live_url:
        token = os.environ.get("ODOOGRAPH_LIVE_TOKEN")
        if not token:
            parser.error("--live-url requires ODOOGRAPH_LIVE_TOKEN")
        live = CausalClient(args.live_url, "inv00_lab", token)
    if args.original and (not args.resolve or not args.lab or args.original.resolve().is_relative_to(ROOT.resolve())):
        parser.error("--original requires --resolve, --lab and a private witness outside the repository")
    if args.export_lab:
        path = args.export_lab.resolve()
        if path.is_relative_to(ROOT.resolve()):
            parser.error("Use a private witness outside the repository")
        result = sanitize_lab(json_file(path))
        result["raw_capture_sha256"] = digest(path)
    elif args.report:
        result = report(args.lab)
    else:
        index = ExecutionIndex(args.lab, live=live)
        if args.list:
            result = index.list()
        elif args.coverage:
            result = index.coverage()
        elif args.show:
            result = index.query(args.show)
        elif args.resolve:
            if not args.resolve.startswith("causal:"):
                for entry in index.list():
                    if not entry["id"].startswith("live-"):
                        index.query(entry["id"])
            result = index.resolve(args.resolve)
            if args.original:
                checksum = digest(args.original)
                if result["provenance"] != "independent_lab_witness" or checksum != index.lab["raw_capture_sha256"]:
                    raise ValueError("This file is not the original witness for the selected reference")
                result["original_sha256"] = checksum
                result["original_excerpt"] = EvidenceResolver.select(
                    args.original.name, json_file(args.original), result["selector"],
                )
        else:
            result = agent_packet(index)
    output = json.dumps(result, indent=2, ensure_ascii=False) + "\n"
    if args.out:
        with args.out.open("x", encoding="utf-8") as file:
            file.write(output)
    else:
        print(output,end="")


if __name__ == "__main__":
    main()
