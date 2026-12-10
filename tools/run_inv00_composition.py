"""Run the three-stage evidence experiment on public and fictional corpora."""

import argparse
from collections import Counter
from decimal import Decimal
import hashlib
import json
import os
from pathlib import Path
from random import Random
from time import perf_counter

from compare_public_graphs import TASKS as ERP_TASKS
from inv00_adoption import answer_schema, grade, request
from inv00_composition import (
    ARMS, TOKEN_BUDGETS, Query, Retrieval, backlog, costs, independent, joint, render,
)
from inv00_retrieval import load_source
from run_inv00_pilot import MODEL, Anthropic, BudgetReached, ProviderFailure, canonical_sha
from verify_inv00 import INV, ROOT, json_file


FIXTURES = ROOT / INV / "composition"
SEED = 16023


def has(items, anchor):
    path, line = anchor
    return any(item.path == path and item.start <= line <= item.stop for item in items)


def metrics(items, oracle, count):
    facts = oracle["facts"]
    anchors = {tuple(anchor) for rule in facts.values() for group in rule["proof"] for anchor in group}
    lines = {(item.path, line) for item in items for line in range(item.start, item.stop + 1)}
    token_count, size = costs(items, count)
    return {
        "facts": len(facts),
        "covered": {name: any(all(has(items, anchor) for anchor in group) for group in rule["proof"])
                    for name, rule in facts.items()},
        "anchors": len(anchors), "anchors_found": sum(has(items, anchor) for anchor in anchors),
        "windows": len(items), "relevant_windows": sum(any(has([item], anchor) for anchor in anchors)
                                                       for item in items),
        "redundant_lines": sum(item.stop - item.start + 1 for item in items) - len(lines),
        "competing": sum(has(items, anchor) for anchor in oracle["competing"]),
        "tokens": token_count, "bytes": size,
    }


def prepare(corpus, erp):
    if erp:
        fixture = json_file(ERP_TASKS)
        tasks = [{key: value for key, value in task.items() if key != "facts"}
                 | {"fields": dict.fromkeys(task["facts"], "symbol")} for task in fixture["tasks"]]
        return load_source(corpus), fixture["revision"], tasks
    offered = json_file(FIXTURES / "sources.json")["modules"]
    actual = {path.relative_to(corpus).as_posix(): path.read_text(encoding="utf-8-sig").splitlines()
              for path in sorted((corpus / "fixture").rglob("*.py"))}
    if offered != actual:
        raise ValueError("The synthetic Graphify corpus differs from the frozen source manifest")
    return actual, canonical_sha(actual), json_file(FIXTURES / "tasks.json")


def load_oracle(erp):
    if not erp:
        return json_file(FIXTURES / "oracle.json")
    return {task["id"]: {"facts": {name: {"expected": answer, "proof": [refs]}
                                  for name, (answer, refs) in task["facts"].items()}, "competing": []}
            for task in json_file(ERP_TASKS)["tasks"]}


def stages(retrieval, tasks, count):
    # Explicitly build all candidate lists and selections before loading the oracle.
    output = []
    ordered = tasks.copy()
    rng = Random(SEED)
    rng.shuffle(ordered)
    for task in ordered:
        query = Query(task["query"], task["focus"])
        pools, times, work = retrieval.stages(query, count)
        for budget in TOKEN_BUDGETS:
            for arm, pool in pools.items():
                start = perf_counter()
                selected = independent(pool, budget, count)
                pack_seconds = perf_counter() - start
                output.append((task["id"], "common", arm, budget, pool, selected,
                               times[arm], pack_seconds, work[arm], backlog(query, selected)))
                if arm in "EFG":
                    start = perf_counter()
                    alternate = joint(pool, query, retrieval.links, budget, count)
                    phase = "packing" if arm == "E" else "integrated"
                    output.append((task["id"], phase, arm, budget, pool, alternate, times[arm],
                                   perf_counter() - start, work[arm], backlog(query, alternate)))
    return output


def serialized(row, oracle, count):
    task, phase, arm, budget, pool, selected, retrieve, pack, work, missing = row
    return {
        "task": task, "phase": phase, "arm": arm, "budget": budget,
        "candidates_digest": canonical_sha([item.ref for item in pool]),
        "before": metrics(pool, oracle[task], count), "after": metrics(selected, oracle[task], count),
        "retrieve_seconds": round(retrieve, 6), "pack_seconds": round(pack, 6), "work": work,
        "selected": [item.locator() for item in selected], "unfilled_facets": missing,
    }


def live_trial(client, retrieval, task, arm, items, oracle):
    start = perf_counter()
    known = {item.ref for item in items}
    rules = {key: oracle[key] | {"kind": kind, "proof": [[]]} for key, kind in task["fields"].items()}
    schema = answer_schema(rules, known)
    query = task["question"] + "\nFields: " + ", ".join(task["fields"]) + "\n\n" + render(items)
    tools = [{
        "name": "resolve_evidence", "description": "Check the original path and lines for a supplied evidence ID.",
        "input_schema": {"type": "object", "properties": {"ref": {"type": "string", "enum": sorted(known)}},
                         "required": ["ref"], "additionalProperties": False},
    }]
    guidance = (
        " The evidence blocks are the only basis for your answer. If useful, verify a supplied evidence ID "
        "with resolve_evidence. Prefer the active revision and the relevant company. Give null when a "
        "fact is unresolved. The tool checks the original location without adding evidence text."
    )
    messages = [{"role": "user", "content": query}]
    rounds, calls, errors, scores = [], [], Counter(), {}
    status = "round_limit"
    for turn in range(2):
        try:
            body, telemetry = request(client, messages, tools, schema, guidance, turn == 1)
        except BudgetReached:
            status = "budget_limit"
            break
        except (ProviderFailure, KeyError, TypeError, ValueError, OSError) as exc:
            errors[str(exc) if isinstance(exc, ProviderFailure) else type(exc).__name__] += 1
            status = "provider_error"
            break
        rounds.append(telemetry)
        status = telemetry["stop_reason"]
        if status != "tool_use":
            if status == "end_turn":
                try:
                    answer = json.loads("".join(item["text"] for item in body["content"] if item["type"] == "text"))
                    results = grade(answer, rules, known, known)
                    for field, scored in results.items():
                        cited = [item for item in items if item.ref in answer[field]["evidence"]]
                        proof = oracle[field]["proof"]
                        supported = scored["correct"] and not scored["invalid_citations"] and any(
                            all(has(cited, anchor) for anchor in group) for group in proof
                        )
                        scores[field] = {
                            "correct": scored["correct"], "supported": supported,
                            "unsupported_claim": answer[field]["answer"] is not None and not supported,
                            "abstained": scored["abstained"], "citations": answer[field]["evidence"],
                        }
                except (KeyError, TypeError, ValueError):
                    errors["contract"] += 1
                    status = "contract_error"
            break
        pending = [item for item in body["content"] if item["type"] == "tool_use"]
        if turn or len(pending) != 1:
            status = "tool_limit"
            break
        tool = pending[0]
        args = tool["input"]
        location, invalid = None, False
        try:
            if tool["name"] != "resolve_evidence" or set(args) != {"ref"}:
                raise ValueError("Unexpected tool arguments")
            location = retrieval.sources.resolve(args["ref"], known)
        except (KeyError, ValueError, TypeError):
            errors["invalid_locator"] += 1
            invalid = True
        calls.append({"name": tool["name"], "arguments": args, "resolved": location, "error": invalid})
        messages.extend([{"role": "assistant", "content": body["content"]},
                         {"role": "user", "content": [{"type": "tool_result", "tool_use_id": tool["id"],
                                                        "content": json.dumps(location) if location else "Unknown ID",
                                                        "is_error": invalid}]}])
    return {"task": task["id"], "arm": arm, "status": status, "rounds": rounds, "calls": calls,
            "errors": dict(errors), "scores": scores, "seconds": round(perf_counter()-start, 4),
            "cost_to_date_usd": str(client.spent)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--erpnext", action="store_true")
    parser.add_argument("--live-output", type=Path)
    parser.add_argument("--budget", type=Decimal, default=Decimal("0.24"))
    args = parser.parse_args()
    if args.erpnext and args.live_output:
        parser.error("Live reader is restricted to the fictional fixture")
    paths = [path.resolve() for path in (args.output, args.live_output) if path]
    if any(path.is_relative_to(ROOT.resolve()) for path in paths):
        parser.error("Use new output paths outside the repository")
    from tiktoken import get_encoding

    tokenizer = get_encoding("o200k_base")

    def count(value):
        return len(tokenizer.encode_ordinary(value))

    start = perf_counter()
    source, revision, tasks = prepare(args.corpus, args.erpnext)
    retrieval = Retrieval(source, revision, args.corpus)
    until_built = perf_counter() - start
    prepared = stages(retrieval, tasks, count)
    oracle = load_oracle(args.erpnext)
    metadata = {
        "revision": revision, "tasks_sha256": canonical_sha(tasks), "oracle_sha256": canonical_sha(oracle),
        "files": len(source), "mode": "erpnext" if args.erpnext else "fictional",
        "tokenizer": tokenizer.name, "budgets": TOKEN_BUDGETS, "setup_seconds": retrieval.setup,
        "instantiate_all_seconds": until_built,
    }
    data = metadata | {"rows": [serialized(row, oracle, count) for row in prepared]}
    with args.output.open("x", encoding="utf-8") as file:
        file.write(json.dumps(data, indent=2) + "\n")
    print(f"Completed {len(data['rows'])} offline rows", flush=True)
    if args.live_output:
        seed = Random(SEED)
        key = os.environ.pop("ANTHROPIC_API_KEY")
        client = Anthropic(key, args.budget)
        maps = {(row[0], row[2]): row[5] for row in prepared if row[3] == TOKEN_BUDGETS[-1]
                and ((row[2] in "FG" and row[1] == "integrated") or
                     (row[2] not in "FG" and row[1] == "common"))}
        with args.live_output.open("x", encoding="utf-8") as file:
            file.write(json.dumps(metadata | {"model": MODEL, "trial_count": len(maps),
                                              "offline_digest": hashlib.sha256(args.output.read_bytes()).hexdigest()}) + "\n")
            for task in tasks:
                order = list(ARMS)
                seed.shuffle(order)
                for arm in order:
                    selected = maps[task["id"], arm]
                    row = live_trial(client, retrieval, task, arm, selected, oracle[task["id"]]["facts"])
                    file.write(json.dumps(row) + "\n")
                    file.flush()
                    print(task["id"], arm, row["status"],
                          sum(item["supported"] for item in row["scores"].values()), row["cost_to_date_usd"], flush=True)
                    if row["status"] in {"provider_error", "budget_limit"}:
                        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
