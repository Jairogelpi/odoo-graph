"""Run the frozen synthetic A/B/C pilot with Anthropic Messages."""

import argparse
from collections import Counter
from decimal import Decimal
import hashlib
import json
import os
from pathlib import Path
from random import Random
import re
import time
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

from verify_inv00 import INV, ROOT, json_file, require


MODEL = "claude-haiku-4-5-20251001"
API = "https://api.anthropic.com/v1/messages"
INPUT_RATE = Decimal("1") / 1_000_000
OUTPUT_RATE = Decimal("5") / 1_000_000
MAX_OUTPUT = 384
MAX_ROUNDS = 5
MAX_TOOL_CALLS = 8
MAX_TOOL_BYTES = 1000
CORPUS_SHA = "520da6dad456958558bf593915edf43a8bd9bfceb8c1e5efa0302941c8b93031"
TASKS_SHA = "5b5c387e6c0aed14a0d42e0812b9504f5ce91fd19ae47ccb3a5f74d3f7555fdd"
ORDERS = ("ABC", "ACB", "BAC", "BCA", "CAB", "CBA")
ORDER_SEED = 184303
SYSTEM = (
    "Investigate the fictional ERP using the supplied tools. Report only claims supported by "
    "the corpus. Use null for insufficient evidence. Use snake_case identifiers as written. "
    "Return exactly one JSON object with the requested slots and a citations array of evidence IDs."
)


def canonical_sha(value):
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def schema(name, description, *arguments):
    return {"name": name, "description": description,
            "input_schema": {"type": "object", "properties": {key: {"type": "string"} for key in arguments},
                             "required": list(arguments), "additionalProperties": False}}


class Corpus:
    def __init__(self, value):
        self.documents = value["documents"]
        self.nodes = value["nodes"]
        self.relations = value["relations"]
        self.evidence = {row["id"]: (path, row["text"])
                         for path, rows in self.documents.items() for row in rows}

    @staticmethod
    def tools(arm):
        tools = [
            schema("list_documents", "List paths available in the synthetic corpus."),
            schema("search_text", "Find phrases or terms in synthetic evidence; returns source paths and IDs.", "query"),
            schema("read_document", "Read a complete named document with its evidence IDs.", "path"),
        ]
        if arm in {"B", "C"}:
            tools += [schema("graph_neighbors", "Find matching node IDs, incident edges and their evidence IDs.", "query")]
        if arm == "C":
            tools += [schema("retrieve_evidence", "Return up to three evidence passages linked to a node.", "node")]
        return tools

    def call(self, allowed, name, args):
        if name not in allowed or set(args) != allowed[name] or any(
            not isinstance(value, str) or not value.strip() or len(value) > 160 for value in args.values()
        ):
            raise ValueError("Tool not available or invalid arguments")
        if name == "list_documents":
            return sorted(self.documents)
        if name == "read_document":
            return self.documents[args["path"]]
        if name == "retrieve_evidence":
            return [{"id": key, "path": self.evidence[key][0], "text": self.evidence[key][1]}
                    for key in self.nodes[args["node"]][:3]]
        terms = set(re.findall(r"[\w]+", args["query"].lower().replace("_", " ")))
        if name == "search_text":
            matches = []
            for key, (path, text) in self.evidence.items():
                score = len(terms & set(re.findall(r"[\w]+", text.lower().replace("_", " "))))
                if score:
                    matches.append((-score, key, path))
            return [{"id": key, "path": path} for _, key, path in sorted(matches)[:5]]
        matches = [node for node in self.nodes if terms & set(node.lower().split("_"))][:4]
        return [{"node": node, "sources": self.nodes[node], "relations": [
            edge for edge in self.relations if node in (edge[0], edge[2])
        ]} for node in matches]


class ProviderFailure(Exception):
    pass


class BudgetReached(Exception):
    pass


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class Anthropic:
    def __init__(self, token, budget):
        self.token = token
        self.budget = budget
        self.spent = Decimal(0)
        self.count_calls = 0
        self.opener = build_opener(NoRedirect())

    def post(self, url, payload):
        request = Request(url, data=json.dumps(payload).encode("utf-8"), headers={
            "x-api-key": self.token, "anthropic-version": "2023-06-01", "content-type": "application/json",
        })
        try:
            with self.opener.open(request, timeout=30) as response:
                body = json.load(response)
                return body, response.headers.get("request-id")
        except HTTPError as error:
            raise ProviderFailure(f"HTTP {error.code}") from None
        except (URLError, TimeoutError, ValueError):
            raise ProviderFailure("Transport or response error; usage may be incomplete") from None

    def message(self, messages, tools):
        payload = {"model": MODEL, "system": SYSTEM, "messages": messages, "tools": tools}
        self.count_calls += 1
        estimate, _ = self.post(API + "/count_tokens", payload)
        # A buffered estimate is an admission rule; billing is taken from each response.
        upper_estimate = int(estimate["input_tokens"] * 1.25) + 128
        reserved = upper_estimate * INPUT_RATE + MAX_OUTPUT * OUTPUT_RATE
        if self.spent + reserved > self.budget:
            raise BudgetReached
        body, request_id = self.post(API, dict(payload, max_tokens=MAX_OUTPUT, temperature=0))
        require(body["model"] == MODEL, "Provider returned a different model version")
        usage = body["usage"]
        if usage.get("cache_creation_input_tokens", 0) or usage.get("cache_read_input_tokens", 0):
            raise ProviderFailure("Unexpected caching; stop before further spending")
        cost = usage["input_tokens"] * INPUT_RATE + usage["output_tokens"] * OUTPUT_RATE
        self.spent += cost
        return body, request_id, cost


def answer_trial(client, corpus, task, arm):
    start = time.perf_counter()
    tools = corpus.tools(arm)
    allowed = {tool["name"]: set(tool["input_schema"]["required"]) for tool in tools}
    messages = [{"role": "user", "content": task["question"] + "\nSlots: " + ", ".join(task["slots"])}]
    answer, rounds, calls, errors = None, [], Counter(), Counter()
    tool_bytes = 0
    status = "round_limit"
    for _ in range(MAX_ROUNDS):
        try:
            body, request_id, cost = client.message(messages, tools)
        except BudgetReached:
            status = "budget_limit"
            break
        except (ProviderFailure, KeyError, TypeError, ValueError) as error:
            status = "provider_error"
            errors[str(error) if isinstance(error, ProviderFailure) else type(error).__name__] += 1
            break
        stop = body["stop_reason"]
        rounds.append({"request_id": request_id, "model": body["model"], "usage": body["usage"],
                       "cost_usd": str(cost), "stop_reason": stop})
        if stop != "tool_use":
            status = stop
            answer = "".join(block["text"] for block in body["content"] if block["type"] == "text")
            break
        blocks = [block for block in body["content"] if block["type"] == "tool_use"]
        if not blocks or sum(calls.values()) + len(blocks) > MAX_TOOL_CALLS:
            status = "tool_limit"
            break
        results = []
        for block in blocks:
            name = block["name"]
            calls[name] += 1
            item = {"type": "tool_result", "tool_use_id": block["id"]}
            try:
                payload = corpus.call(allowed, name, block["input"])
                encoded = json.dumps(payload, ensure_ascii=False)
                if len(encoded.encode("utf-8")) > MAX_TOOL_BYTES:
                    raise ValueError("Tool result exceeded common limit")
                item["content"] = encoded
                tool_bytes += len(encoded.encode("utf-8"))
            except (TypeError, KeyError, ValueError, AttributeError) as error:
                errors[f"tool:{type(error).__name__}"] += 1
                item.update(content="Tool input, match or output invalid", is_error=True)
            results.append(item)
        messages.extend([{"role": "assistant", "content": body["content"]},
                         {"role": "user", "content": results}])
    return {"task": task["id"], "family": task["family"], "arm": arm, "status": status, "answer": answer,
            "model_rounds": rounds, "tool_calls": dict(calls), "tool_return_bytes": tool_bytes,
            "errors": dict(errors), "elapsed_seconds": time.perf_counter() - start}


def frozen_inputs():
    base = ROOT / INV / "pilot"
    corpus = json_file(base / "corpus.json")
    tasks = json_file(base / "tasks.json")
    require(canonical_sha(corpus) == CORPUS_SHA, "Corpus differs from reviewed synthetic corpus")
    require(canonical_sha(tasks) == TASKS_SHA, "Tasks differ from registered pilot tasks")
    return Corpus(corpus), tasks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="Verify inputs and print plan without network calls")
    parser.add_argument("--budget-usd", type=Decimal, help="Explicit authorized budget")
    parser.add_argument("--output", type=Path, help="New results JSONL path outside the repository")
    args = parser.parse_args()
    build_start = time.perf_counter()
    corpus, tasks = frozen_inputs()
    construction_seconds = time.perf_counter() - build_start
    orders = list(ORDERS)
    Random(ORDER_SEED).shuffle(orders)
    plan = [{"task": task, "order": order} for task, order in zip(tasks, orders, strict=True)]
    if args.dry_run:
        print(json.dumps({"model": MODEL, "tasks": len(plan), "trials": 3 * len(plan),
                          "max_rounds_per_trial": MAX_ROUNDS, "network_calls": 0,
                          "local_corpus_load_seconds": construction_seconds}))
        return 0
    if not args.budget_usd or not args.budget_usd.is_finite() or args.budget_usd <= 0 or not args.output:
        parser.error("Pass an approved positive --budget-usd and a fresh --output path")
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        parser.error("Configure a current ANTHROPIC_API_KEY outside the repository")
    path = args.output.resolve()
    require(not path.is_relative_to(ROOT.resolve()), "Write private results outside the repository")
    client = Anthropic(key, args.budget_usd)
    with path.open("x", encoding="utf-8") as file:
        file.write(json.dumps({"kind": "manifest", "model": MODEL, "task_count": len(plan),
                               "corpus_sha256": CORPUS_SHA, "tasks_sha256": TASKS_SHA,
                               "budget_usd": str(client.budget), "orders": orders, "order_seed": ORDER_SEED,
                               "local_corpus_load_seconds": construction_seconds,
                               "manual_graph_authoring_cost_usd": None,
                               "measured_graph_maintenance_cost_usd": None,
                               "input_rate_usd_per_token": str(INPUT_RATE),
                               "output_rate_usd_per_token": str(OUTPUT_RATE)}) + "\n")
        for row in plan:
            for index, arm in enumerate(row["order"], 1):
                result = answer_trial(client, corpus, row["task"], arm)
                result["order"] = index
                result["estimated_cost_to_date_usd"] = str(client.spent)
                result["count_requests_to_date"] = client.count_calls
                file.write(json.dumps(result, ensure_ascii=False) + "\n")
                file.flush()
                if result["status"] in {"provider_error", "budget_limit"} or client.spent > client.budget:
                    print(f"Stopped after {result['task']} {arm}: {result['status']}")
                    return 2
    print(f"Pilot finished: {len(plan) * 3} trials; provider usage cost USD {client.spent:.6f}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
