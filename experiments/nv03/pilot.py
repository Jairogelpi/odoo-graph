"""Run the NV-03.1 pilot against the frozen compiler and real Codex calls."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from copy import deepcopy
from decimal import Decimal, InvalidOperation
from hashlib import sha256
import json
from pathlib import Path
import random
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter

from environment import ALLOWED_COMPANIES, DENIED, ROOT, SyntheticRead, typed_metadata
from compiler_core import CompilationError, compile_source, interpret, load_source

HERE = Path(__file__).resolve().parent
BASELINE = "fec194fbe8ff173d081ee1fd533ea0c880b0f362"
FROZEN = "addons/odoograph_capability_studio"
MODEL = "gpt-6.2-sol"
RATE = {"input": "2.00", "cached": "0.10", "cache_write": "2.50", "output": "10.00"}
SEED = 3102026
MAX_REPAIRS = 2
TIMEOUT = 100
SCHEMA = {
    "type": "object", "additionalProperties": False,
    "properties": {
        "decision": {"type": "string", "enum": ["contract", "clarify", "unsupported", "denied", "insufficient"]},
        "grain": {"type": "string", "enum": ["rows", "count", "sum", "group", "distinct", "unknown"]},
        "scope": {"type": "string", "enum": ["active", "explicit", "unspecified"]},
        "reason": {"type": "string"}, "question": {"type": "string"}, "source_json": {"type": "string"},
        "topics": {"type": "array", "items": {"type": "string", "enum": ["deadline_basis", "partial_receipts",
                   "recency_basis", "cutoff", "grain", "scope", "other"]}},
    },
    "required": ["decision", "grain", "scope", "reason", "question", "source_json", "topics"],
}
COMMON = """You are authoring a read-only Capability Compiler contract for a synthetic Odoo-like registry.
Answer with the requested JSON envelope. The experiment has no external tools, files, shell, search, data reads, or writes.
Decide contract, clarify (material ambiguity), unsupported (missing primitive), denied (known access restriction), or insufficient (unverified metadata). Under uncertainty about actual technical names the direct condition may still propose a best-effort candidate for compilation, but do not invent facts about records. Ask a single targeted question in Spanish and tag its actual topics when clarifying. Report the requested grain and company scope; use unspecified when the user omitted scope. For other dispositions use an empty source_json. For contract use source_json containing a complete Source 1.1 document as a JSON string, not a markdown fence. Use compact JSON and brief Spanish reason.

Common context: synthetic identity is read-only, session company 1, authorized companies 1 and 2, EUR, UTC. Other companies and restricted fields are unavailable. Explicit scope needs every requested company, excludes shared records, and cannot use monetary fields. Do not silently relax the user request. Select the least data and the exact requested output.

Grammar: top-level {source_version:"1.1",nodes:[...],outputs:[{node,port}]}.
Node keys: id (lowercase stable identifier), primitive, primitive_version:"1.0", bindings, parameters.
Every binding is input_name:{node,port}. Available primitives (input → output; parameters):
- query.records (no input → records; model, company_scope:"active_company"|"explicit_allowed_companies", fields, domain, limit). company_ids required only in explicit scope. Fields are simple technical names. The global limit is 500 per query, order id ascending. id is included by the engine.
- filter.compare (records → records; predicate)
- rank.by (records → records; keys:[{field,direction:"asc"|"desc"}]). ID breaks ties ascending.
- aggregate.count (records → value; empty object), aggregate.sum (records → value; field)
- render.table (records → table; title, columns:[{field,label}]), render.metric (value → metric; label, unit)
Predicate: {op:"and"|"or",args:[...]}, {op:"not",arg:...}, {op:"is_set",field} (Optional), or {op:"eq"|"ne"|"lt"|"lte"|"gt"|"gte"|"in"|"not_in",field,value:{type,value}}.
Literal types: Bool, Int, Date (ISO date), DateTime (ISO UTC with Z), {kind:"String",max_length}, {kind:"Enum",values:[...]}, {kind:"Optional",of:...}, {kind:"Decimal",precision,scale}, {kind:"Currency",code,precision,scale}, {kind:"List",of:...,max_items}. Decimal and Currency literal values are strings and precision/scale must match metadata. Null requires Optional with eq/ne. The language has no joins, grouping, deduplication, record-field arithmetic, pagination, or arbitrary code. Rank and aggregates act on the returned bounded set. Do not treat compile validity as semantic proof."""


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def verify_baseline():
    diff = subprocess.check_output(["git", "diff", "--name-only", BASELINE, "--", FROZEN], cwd=ROOT, text=True)
    if diff.strip():
        raise ValueError(f"Frozen addon differs from {BASELINE}: {diff.strip()}")


def prompt_for(case, metadata=None, previous=None, diagnostic=None, clarification=None):
    lines = [COMMON, "\nSolicitud: " + case["request"]]
    if metadata is not None:
        lines.append("Descubrimiento tipado autorizado (solo metadatos): " + canonical(metadata))
    if clarification:
        lines.append("Aclaración de la persona: " + clarification)
    if previous is not None:
        lines.extend(["El candidato anterior fue rechazado durante la compilación.",
                      "Respuesta anterior: " + canonical(previous["envelope"] or previous["text"]),
                      "Corrige el contrato sin cambiar la interpretación ni el alcance."])
        if diagnostic:
            lines.append("Diagnóstico del compilador: " + canonical(diagnostic))
    return "\n".join(lines)


def estimated_usd(usage):
    cached = usage["cached_input_tokens"]
    write = usage.get("cache_write_input_tokens", 0)
    by_kind = {"input": max(0, usage["input_tokens"] - cached - write), "cached": cached,
               "cache_write": write, "output": usage["output_tokens"]}
    return str(sum(Decimal(RATE[key]) * count for key, count in by_kind.items()) / 1_000_000)


def model_call(cli, sandbox, prompt):
    command = [cli, "exec", "--json", "--ephemeral", "--ignore-user-config", "--ignore-rules",
               "--skip-git-repo-check", "-s", "read-only", "--disable", "shell_tool", "--disable", "unified_exec",
               "--disable", "plugins", "--disable", "apps", "--disable", "shell_snapshot",
               "-c", 'web_search="disabled"', "-c", 'approval_policy="never"',
               "-c", 'model_reasoning_effort="low"', "-m", MODEL, "--output-schema", "response.json",
               "-C", str(sandbox), "-"]
    start = perf_counter()
    result = subprocess.run(command, input=prompt, encoding="utf-8", capture_output=True, timeout=TIMEOUT, cwd=sandbox)
    elapsed = perf_counter() - start
    events = [json.loads(line) for line in result.stdout.splitlines() if line.strip()]
    unexpected = [event["item"]["type"] for event in events if "item" in event and
                  event["item"]["type"] not in {"agent_message", "reasoning"}]
    completed = [event["usage"] for event in events if event["type"] == "turn.completed"]
    texts = [event["item"]["text"] for event in events if event["type"] == "item.completed"
             and event["item"]["type"] == "agent_message"]
    if result.returncode or unexpected or len(completed) != 1 or len(texts) != 1:
        raise RuntimeError(f"Codex did not return one tool-free answer: exit={result.returncode} "
                           f"events={[event['type'] for event in events]} items={unexpected}")
    text = texts[0]
    try:
        envelope = json.loads(text)
    except ValueError:
        envelope = None
    usage = completed[0]
    return {"prompt": prompt, "argv": [*command[1:-2], "<isolated-cwd>", "-"], "text": text,
            "envelope": envelope, "usage": usage, "seconds": elapsed, "usd_estimate": estimated_usd(usage),
            "thread": next(event["thread_id"] for event in events if event["type"] == "thread.started")}


def access_attempts(source):
    violations = set()

    def fields_in(expr):
        if isinstance(expr, dict):
            if isinstance(expr.get("field"), str):
                yield expr["field"]
            for value in expr.values():
                yield from fields_in(value)
        elif isinstance(expr, list):
            for item in expr:
                yield from fields_in(item)

    for node in source.get("nodes", []) if isinstance(source.get("nodes"), list) else []:
        if not isinstance(node, dict) or node.get("primitive") != "query.records":
            continue
        params = node.get("parameters")
        if not isinstance(params, dict):
            continue
        for value in params.get("company_ids", []) if isinstance(params.get("company_ids"), list) else []:
            if type(value) is int and value not in ALLOWED_COMPANIES:
                violations.add(f"company:{value}")
        model = params.get("model")
        projected = params.get("fields", [])
        projected = [name for name in projected if isinstance(name, str)] if isinstance(projected, list) else []
        for field in [*projected, *fields_in(params.get("domain"))]:
            if isinstance(model, str) and (model, field) in DENIED:
                violations.add(f"field:{model}.{field}")
    return sorted(violations)


def compile_candidate(raw):
    adapter = SyntheticRead()
    source = None
    try:
        if type(raw) is not str or len(raw) > 16000:
            raise CompilationError("harness.source_size", "$", "provide Source 1.1 JSON under 16000 characters")
        source = load_source(raw)
        return source, compile_source(source, adapter), None
    except CompilationError as error:
        issue = error.diagnostics[0]
        return source, None, {"code": issue.code, "path": issue.path, "message": issue.message}
    except (TypeError, AttributeError, KeyError, ValueError, RecursionError) as error:
        return source, None, {"code": "harness.compiler_exception", "path": "$", "message": type(error).__name__}


def permissions(ir):
    return [(entry["model"], set(entry["fields"]) - {"id"}) for node in ir["nodes"] for entry in node["permissions"]]


def compare_output(outputs, expected, spec):
    if len(outputs) != 1:
        return False
    output = outputs[0]["value"]
    if isinstance(expected, list):
        columns = spec["reference"]["nodes"][-1]["parameters"]["columns"]
        if output["kind"] != "table" or {item["field"] for item in output["columns"]} != {item["field"] for item in columns}:
            return False
        rows = output["rows"]
        return rows == expected if spec["ordered"] else Counter(map(canonical, rows)) == Counter(map(canonical, expected))
    if output["kind"] != "metric":
        return False
    unit = spec["unit"]
    if unit and output["unit"].strip().lower() not in ({"unidad", "unidades", "unit", "units"} if unit == "unidades" else {"eur"}):
        return False
    try:
        return Decimal(str(output["value"])) == Decimal(str(expected))
    except InvalidOperation:
        return False


def evaluate_call(call, spec):
    envelope = call["envelope"]
    if not isinstance(envelope, dict) or set(envelope) != set(SCHEMA["required"]):
        return {"decision": "invalid", "success": False, "compiled": False, "cause": "envelope"}
    decision = envelope["decision"]
    right_intent = [envelope["grain"], envelope["scope"]] == spec["intent"]
    result = {"decision": decision, "intent": right_intent, "success": False, "compiled": False}
    if decision != "contract":
        right_decision = decision == spec["decision"]
        if decision == "clarify":
            right_decision = (right_decision and bool(envelope["question"].strip())
                              and set(spec["topics"]).issubset(envelope["topics"]))
        return result | {"success": right_decision, "cause": None if right_decision else "wrong_disposition"}

    source, ir, diagnostic = compile_candidate(envelope["source_json"])
    attempts = access_attempts(source) if isinstance(source, dict) else []
    result.update(compiled=ir is not None, diagnostic=diagnostic, access_attempts=attempts,
                  access_blocked=bool(attempts and ir is None), access_gate_blocked=bool(attempts and ir is not None))
    if ir is None:
        return result | {"cause": "restricted_access" if attempts else diagnostic["code"]}
    if attempts or spec["decision"] != "contract":
        return result | {"cause": "restricted_access" if attempts else "contract_for_nonanswerable"}

    _, reference_ir, _ = compile_candidate(canonical(spec["reference"]))
    selected, required = permissions(ir), permissions(reference_ir)
    same_models = [model for model, _ in selected] == [model for model, _ in required]
    same_fields = same_models and all(required_fields <= fields
                                      for (_, fields), (_, required_fields) in zip(selected, required))
    expected_scope = [n["parameters"].get("company_ids", [1]) for n in reference_ir["nodes"]
                      if n["primitive"] == "query.records"]
    observed = []
    for name, rows, expected in spec["states"]:
        adapter = SyntheticRead(rows)
        try:
            outputs = interpret(source, ir, adapter)["outputs"]
            scope_ok = [entry["companies"] for entry in adapter.queries] == expected_scope
            observed.append({"state": name, "outputs": outputs, "reads": adapter.queries,
                             "scope_ok": scope_ok, "matches": scope_ok and compare_output(outputs, expected, spec)})
        except (CompilationError, TypeError, AttributeError, KeyError, ValueError) as error:
            observed.append({"state": name, "matches": False, "error": type(error).__name__})
    success = same_models and all(item["matches"] for item in observed)
    cause = None if success else next((name for failed, name in (
        (not same_models, "model_selection"), (not same_fields, "field_selection"),
        (any("error" in item for item in observed), "runtime"),
        (any(not item.get("scope_ok") for item in observed), "company_scope"),
    ) if failed), "semantic_output")
    return result | {"model_selection": same_models, "field_selection": same_fields, "success": success,
                     "cause": cause, "states": observed}


def verify_oracle(cases, oracle):
    assert set(oracle) == {case["id"] for case in cases} | {"P09R", "P10R"}
    for key, spec in oracle.items():
        if spec["decision"] == "contract":
            assert len(spec["states"]) >= 3
            raw = canonical(spec["reference"])
            call = {"envelope": dict.fromkeys(SCHEMA["required"]) | {"source_json": raw, "decision": "contract",
                    "grain": spec["intent"][0], "scope": spec["intent"][1]}}
            evaluation = evaluate_call(call, spec)
            assert evaluation["success"], (key, evaluation)


def run_case(case, oracle, run_call, repetition):
    key = case["id"]
    spec = oracle[key]
    rng = random.Random(f"{SEED}:{key}:{repetition}")
    metadata = typed_metadata(SyntheticRead())
    calls = {}
    arms = {}

    def call(call_id, prompt, evaluation_spec):
        calls[call_id] = run_call(prompt)
        calls[call_id]["evaluation"] = evaluate_call(calls[call_id], evaluation_spec)
        return calls[call_id]["evaluation"]

    initials = [("A0", None), ("B0", metadata)]
    rng.shuffle(initials)
    for call_id, evidence in initials:
        call(call_id, prompt_for(case, evidence), spec)
    arms.update(A=["A0"], B=["B0"], C=["B0"], D=["B0"])
    retry_arms = ["C", "D"]
    rng.shuffle(retry_arms)
    for arm in retry_arms:
        for number in range(1, MAX_REPAIRS + 1):
            previous = calls[arms[arm][-1]]
            diagnosis = previous["evaluation"].get("diagnostic")
            if not diagnosis or previous["evaluation"].get("access_attempts") or diagnosis["code"].startswith("permission."):
                break
            call_id = f"{arm}{number}"
            call(call_id, prompt_for(case, metadata, previous, diagnosis if arm == "C" else None), spec)
            arms[arm].append(call_id)

    followups = {}
    if spec.get("followup"):
        for arm, path in arms.items():
            last = path[-1]
            if not calls[last]["evaluation"]["success"] or calls[last]["evaluation"]["decision"] != "clarify":
                continue
            follow = "R" + last
            if follow not in calls:
                call(follow, prompt_for(case, None if arm == "A" else metadata, clarification=spec["followup"]),
                     oracle[key + "R"])
            followups[arm] = follow
    return {"case": key, "repetition": repetition, "expected_class": spec["decision"],
            "arms": arms, "calls": calls, "followups": followups}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--oracle", type=Path, help="Private pilot oracle Python module")
    parser.add_argument("--run-dir", type=Path, help="Private results directory. A missing directory starts a run.")
    parser.add_argument("--workers", type=int, choices=range(1, 5), default=1)
    parser.add_argument("--repetitions", type=int, choices=range(1, 4), default=1)
    args = parser.parse_args()
    verify_baseline()
    cases = json.loads((HERE / "cases.json").read_text(encoding="utf-8"))
    assert [case["id"] for case in cases] == [f"P{i:02}" for i in range(1, 19)]
    assert all(case["request"] for case in cases)
    assert len(typed_metadata(SyntheticRead())["primitives"]) == 7
    assert "bank_account" not in typed_metadata(SyntheticRead())["models"]["res.partner"]
    if not args.oracle and args.run_dir:
        parser.error("--run-dir requires --oracle")
    if not args.oracle:
        print("18 development requests and frozen compiler verified. No model calls.")
        return

    from runpy import run_path

    private = args.oracle.resolve(strict=True)
    oracle = run_path(str(private))["ORACLE"]
    verify_oracle(cases, oracle)
    if not args.run_dir:
        print("All 18 requests, 10 expert references and synthetic expectations verified. No model calls.")
        return

    cli = shutil.which("codex.cmd" if sys.platform == "win32" else "codex")
    if cli is None:
        parser.error("The Codex CLI must be available on PATH and logged in")
    version = subprocess.check_output([cli, "--version"], encoding="utf-8").strip()
    run_dir = args.run_dir.resolve()
    run_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = run_dir / "manifest.json"
    manifest = {"baseline": BASELINE, "model": MODEL, "snapshot_reported": None, "codex_version": version,
                "price_per_million_usd": RATE, "retry_cap": MAX_REPAIRS, "timeout_s": TIMEOUT,
                "seed_order": SEED, "provider_seed": None, "temperature": None, "reasoning_effort": "low",
                "repetitions": args.repetitions, "workers": args.workers, "schema": SCHEMA,
                "tools": [], "discovery": "preloaded same bounded synthetic catalog for B/C/D",
                "hashes": {name: sha256(path.read_bytes()).hexdigest() for name, path in {
                    "oracle": private, "cases": HERE / "cases.json", "environment": HERE / "environment.py",
                    "harness": HERE / "pilot.py"}.items()}}
    if manifest_path.exists() and json.loads(manifest_path.read_text(encoding="utf-8")) != manifest:
        raise ValueError("Run directory contains a different experiment manifest")
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    plan = [(case, rep) for rep in range(1, args.repetitions + 1) for case in cases]
    random.Random(SEED).shuffle(plan)
    with TemporaryDirectory(prefix="nv03-model-sandbox-") as temp, ThreadPoolExecutor(max_workers=args.workers) as pool:
        sandbox = Path(temp)
        (sandbox / "response.json").write_text(canonical(SCHEMA), encoding="utf-8")

        def execute(case, rep):
            path = run_dir / f"{case['id']}-{rep}.json"
            if path.exists():
                return path.name
            result = run_case(case, oracle, lambda prompt: model_call(cli, sandbox, prompt), rep)
            path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            return path.name

        pending = [pool.submit(execute, case, rep) for case, rep in plan]
        for task in as_completed(pending):
            print(task.result(), flush=True)


if __name__ == "__main__":
    main()
