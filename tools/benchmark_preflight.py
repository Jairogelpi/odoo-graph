"""Dry-run the three evidence paths on public fixtures, without an agent or model."""

import json
from pathlib import Path
from time import perf_counter_ns


ROOT = Path(__file__).resolve().parents[1]
DYNAMIC = ROOT / "specs/001-mapa-agentes-odoo/dynamic"
FIXTURES = {
    "chat/confirmed": "INV00 dynamic verified",
    "chat/permission_revoked": "INV00 dynamic original",
    "iap/native_confirmed_write": "INV00 IAP b7d2e86e verified",
}


def load(name, telemetry):
    raw = (DYNAMIC / name).read_bytes()
    telemetry["tool_calls"] += 1
    telemetry["file_bytes_read"] += len(raw)
    return json.loads(raw.decode("utf-8-sig"))


def read_trace(reference, telemetry):
    name, _, selector = reference.partition("#")
    trace = load(name, telemetry)
    if name == "iap-confirmed-turn.json":
        return trace["verification"]["after_confirmation_committed_sql"]
    case = selector.removeprefix("cases/")
    return next(row["database_value_after"] for row in trace["cases"] if row["case"] == case)


def conventional(case_id, telemetry):
    family, case = case_id.split("/", 1)
    if family == "chat":
        return read_trace(f"native-turn.json#cases/{case}", telemetry)
    return read_trace("iap-confirmed-turn.json", telemetry)


def graph_node(case_id, telemetry):
    graph = load("execution-graph.json", telemetry)
    return next(node for node in graph["nodes"] if node["case"] == case_id and
                node["type"] in {"database_verification", "write_verification"})


def graph_only(case_id, telemetry):
    result = graph_node(case_id, telemetry)["observed"]
    return result.get("after", result.get("committed_value"))


def graph_and_evidence(case_id, telemetry):
    return read_trace(graph_node(case_id, telemetry)["evidence"], telemetry)


def main():
    rows = []
    for case_id, expected in FIXTURES.items():
        for label, method in (("A", conventional), ("B", graph_only), ("C", graph_and_evidence)):
            row = {"fixture_id": case_id, "path": label, "tool_calls": 0, "file_bytes_read": 0}
            start = perf_counter_ns()
            try:
                row["passed"] = method(case_id, row) == expected
            except (KeyError, OSError, StopIteration, ValueError) as error:
                row.update(passed=False, error=type(error).__name__)
            row["local_elapsed_ns"] = perf_counter_ns() - start
            rows.append(row)
    print(json.dumps({"mode": "fixture_transport_smoke_only", "model_calls": 0,
                      "provider_tokens": None, "provider_cost": None, "rows": rows}, indent=2))
    return 0 if all(row["passed"] for row in rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())
