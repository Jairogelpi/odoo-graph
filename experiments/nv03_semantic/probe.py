"""Bounded counterexample search for read-only compiler contracts."""

from itertools import product
import json

from compiler_core import CompilationError, interpret
from environment import SyntheticRead
from pilot import compile_candidate


def p08_states():
    """Enumerate one-record worlds that distinguish contact interpretation."""
    rows = []
    for company, active, is_company in product((1, 2, 3, None), (False, True), (False, True)):
        rows.append({"id": len(rows) + 1, "name": "probe", "company_id": company,
                     "active": active, "is_company": is_company})
    return rows


def _read(source, rows):
    model = next(node["parameters"]["model"] for node in source["nodes"]
                 if node["primitive"] == "query.records")
    adapter = SyntheticRead({model: rows})
    try:
        _, ir, diagnostic = compile_candidate(json.dumps(source))
        if ir is None:
            return None, {"kind": "compile_failed", "diagnostic": diagnostic}
        result = interpret(source, ir, adapter)["outputs"]
        value = result[0]["value"]
        if value["kind"] == "table":
            value = {"kind": "table", "columns": [column["field"] for column in value["columns"]],
                     "rows": value["rows"]}
        else:
            value = {"kind": value["kind"], "value": value["value"], "unit": value["unit"]}
        return value, None
    except (CompilationError, KeyError, TypeError, ValueError) as error:
        return None, {"kind": "execution_failed", "error": type(error).__name__}


def find_counterexample(reference_source, candidate_source, states=None):
    """Return the first minimal single-record state with differing denotations."""
    explored = 0
    for state in states if states is not None else p08_states():
        world = state if isinstance(state, list) else [state]
        witness = state if isinstance(state, dict) else world
        reference, reference_error = _read(reference_source, world)
        candidate, candidate_error = _read(candidate_source, world)
        explored += 1
        if reference_error or candidate_error:
            return {"status": "inconclusive", "states_explored": explored,
                    "reference_error": reference_error, "candidate_error": candidate_error}
        if reference != candidate:
            return {"status": "counterexample", "states_explored": explored,
                    "row": witness, "reference": reference, "candidate": candidate}
    return {"status": "equivalent_on_bounded_states", "states_explored": explored}
