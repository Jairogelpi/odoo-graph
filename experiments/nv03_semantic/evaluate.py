"""Reproducible, public, hand-adjudicated obligation evaluator."""

from copy import deepcopy
import json
from pathlib import Path
import statistics
import sys
from time import perf_counter

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from test_requirements import REQUEST, checked, contract, obligations, claim, matching_states  # noqa: E402


def scenarios():
    base = obligations()
    source = contract()
    rows = []
    rows.append(("valid", "consistent_on_bounded_states", base, source, matching_states()))

    case = deepcopy(source)
    case["nodes"][0]["parameters"]["domain"] = {"op": "eq", "field": "is_company", "value": {"type": "Bool", "value": False}}
    rows.append(("omitted_required_filter", "structural_mismatch", base, case, []))

    case = deepcopy(source)
    case["nodes"][0]["parameters"]["domain"] = {"op": "and", "args": [case["nodes"][0]["parameters"]["domain"],
        {"op": "eq", "field": "is_company", "value": {"type": "Bool", "value": False}}]}
    rows.append(("added_unjustified_filter", "structural_mismatch", base, case, []))

    case = deepcopy(source)
    case["nodes"][0]["parameters"].update(company_scope="active_company")
    case["nodes"][0]["parameters"].pop("company_ids")
    rows.append(("wrong_company_scope", "structural_mismatch", base, case, []))

    case = deepcopy(source)
    case["nodes"][0]["parameters"]["fields"] = ["name", "active"]
    case["nodes"][1]["parameters"]["columns"] = [{"field": "active", "label": "Active"}]
    rows.append(("wrong_output", "structural_mismatch", base, case, []))

    case = deepcopy(source)
    case["nodes"].insert(1, {"id": "count", "primitive": "aggregate.count", "primitive_version": "1.0",
        "bindings": {"records": {"node": "read", "port": "records"}}, "parameters": {}})
    case["nodes"][2]["primitive"] = "render.metric"
    case["nodes"][2]["bindings"] = {"value": {"node": "count", "port": "value"}}
    case["nodes"][2]["parameters"] = {"label": "Total", "unit": "items"}
    case["outputs"] = [{"node": "show", "port": "metric"}]
    rows.append(("wrong_grain_and_aggregation", "structural_mismatch", base, case, []))

    req = deepcopy(base)
    req["scope"] = claim("R-SCOPE", None, "ambiguous")
    rows.append(("ambiguous_scope", "inconclusive", req, source, []))

    req = deepcopy(base)
    req["entity"] = claim("R-ENTITY", None, "unknown")
    rows.append(("unknown_entity", "inconclusive", req, source, []))

    req = deepcopy(base)
    req["filters"][0]["evidence"][0]["excerpt"] = "la IA opina que debe filtrar"
    rows.append(("unverified_llm_rationale", "inconclusive", req, source, []))

    req = deepcopy(base)
    req["outputs"] = [claim("R-OUT", "bank_account")]
    case = deepcopy(source)
    case["nodes"][0]["parameters"]["fields"] = ["bank_account"]
    case["nodes"][1]["parameters"]["columns"] = [{"field": "bank_account", "label": "Private"}]
    rows.append(("permission_denied", "inconclusive", req, case,
                 [{"res.partner": [{"id": 1, "company_id": 2, "active": True, "bank_account": "x"}]}]))
    return rows


def evaluate():
    results = []
    durations = []
    for name, expected, spec, source, states in scenarios():
        start = perf_counter()
        actual = checked(spec, source, states).get("status")
        durations.append((perf_counter() - start) * 1000)
        results.append({"case": name, "expected": expected, "actual": actual, "correct": expected == actual})
    positives = [r for r in results if r["expected"] == "structural_mismatch"]
    predicted_positive = [r for r in results if r["actual"] == "structural_mismatch"]
    tp = sum(r["expected"] == r["actual"] == "structural_mismatch" for r in results)
    fp = sum(r["expected"] != "structural_mismatch" and r["actual"] == "structural_mismatch" for r in results)
    fn = sum(r["expected"] == "structural_mismatch" and r["actual"] != "structural_mismatch" for r in results)
    ordered = sorted(durations)
    report = {
        "evaluation": "NV-03.2.3 public structural controls",
        "evidence": "hand-authored obligations and adjudicated expected outcomes",
        "cases": len(results), "exact_status_accuracy": sum(r["correct"] for r in results) / len(results),
        "structural_positive_cases": len(positives), "structural_precision": tp / max(1, tp + fp),
        "structural_recall": tp / max(1, tp + fn), "false_positives": fp, "false_negatives": fn,
        "inconclusive_cases": sum(r["actual"] == "inconclusive" for r in results),
        "model_calls": 0, "estimated_model_cost_usd": 0,
        "latency_ms": {"median": statistics.median(durations), "p95": ordered[round(.95 * (len(ordered) - 1))],
                       "min": min(durations), "max": max(durations)},
        "results": results,
        "limitation": "Small, curated controls measure the structural checker, not general language extraction accuracy or Odoo-wide semantic correctness."
    }
    output = HERE / "evaluation_nv03_2_3.json"
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    result = evaluate()
    print(json.dumps({key: value for key, value in result.items() if key != "results"}, ensure_ascii=False, indent=2))
