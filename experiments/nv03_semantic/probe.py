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


def _read(source, world, ordering="preserve"):
    query_nodes = [node for node in source["nodes"] if node["primitive"] == "query.records"]
    rows_by_model = {}
    for node in query_nodes:
        model = node["parameters"]["model"]
        rows_by_model[model] = world.get(model, []) if isinstance(world, dict) else world
    adapter = SyntheticRead(rows_by_model)
    try:
        _, ir, diagnostic = compile_candidate(json.dumps(source))
        if ir is None:
            return None, {"kind": "compile_failed", "diagnostic": diagnostic}
        result = interpret(source, ir, adapter)["outputs"]
        values = []
        for output in result:
            value = output["value"]
            if value["kind"] == "table":
                normalized = {"kind": "table", "columns": [column["field"] for column in value["columns"]],
                              "rows": value["rows"]}
                if ordering == "unspecified":
                    normalized["rows"] = sorted(normalized["rows"], key=lambda row: json.dumps(row, sort_keys=True, default=str))
            else:
                normalized = {"kind": value["kind"], "value": value["value"], "unit": value["unit"]}
            values.append(normalized)
        return values[0] if len(values) == 1 else values, None
    except (CompilationError, KeyError, TypeError, ValueError) as error:
        return None, {"kind": "execution_failed", "error": type(error).__name__}


def find_counterexample(reference_source, candidate_source, states=None, ordering="preserve"):
    """Return a minimized synthetic witness, or equivalence only on supplied states."""
    if states is not None:
        states = list(states)
        if not states:
            return {"status": "inconclusive", "reason": "zero_states_evaluated", "states_explored": 0}
    default_model = next((node["parameters"].get("model") for node in reference_source.get("nodes", [])
                          if node.get("primitive") == "query.records"), "res.partner")
    explored = 0
    for state in states if states is not None else p08_states():
        if isinstance(state, dict) and state and all(isinstance(value, list) for value in state.values()):
            world = state
        elif isinstance(state, list):
            world = {default_model: state}
        else:
            world = {default_model: [state]}
        reference, reference_error = _read(reference_source, world, ordering)
        candidate, candidate_error = _read(candidate_source, world, ordering)
        explored += 1
        if reference_error or candidate_error:
            return {"status": "inconclusive", "states_explored": explored,
                    "reference_error": reference_error, "candidate_error": candidate_error}
        if reference != candidate:
            # Greedy delta debugging removes records while preserving the divergence.
            minimized = {model: list(rows) for model, rows in world.items()}
            changed = True
            while changed:
                changed = False
                for model in list(minimized):
                    for index in range(len(minimized[model])):
                        trial = {key: list(rows) for key, rows in minimized.items()}
                        del trial[model][index]
                        ref_value, ref_error = _read(reference_source, trial, ordering)
                        cand_value, cand_error = _read(candidate_source, trial, ordering)
                        if not ref_error and not cand_error and ref_value != cand_value:
                            minimized = trial
                            reference, candidate = ref_value, cand_value
                            changed = True
                            break
                    if changed:
                        break
            witness = minimized if any(len(rows) != 1 for rows in minimized.values()) else next(
                (rows[0] for rows in minimized.values() if rows), {})
            return {"status": "counterexample", "states_explored": explored,
                    "rows": minimized, "row": witness, "reference": reference, "candidate": candidate}
    return {"status": "equivalent_on_bounded_states", "states_explored": explored}
