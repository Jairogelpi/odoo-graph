"""Evidence-gated obligation checks and bounded synthetic state generation.

This experiment consumes annotated obligations. It deliberately does not assert
that a model's explanation is evidence for the claim it generated.
"""

from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from hashlib import sha256
from itertools import product
import json
import re

from environment import SyntheticRead
from compiler_core import CompilationError, interpret
from pilot import compile_candidate
from entailment import approval_binding_digest, canonical as canonical_semantics, claim_entailment

SCHEMA_VERSION = "1.0.0"
CLAIM_STATUSES = {"mandatory", "preference", "ambiguous", "unknown"}
EVIDENCE_TYPES = {"user_request", "clarification", "approved_definition", "security_policy"}
DIMENSIONS = ("entity", "grain", "scope", "filters", "outputs", "aggregation", "ordering", "completeness")


def _canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def validate_obligations(spec, evidence_sources=None):
    """Return structural errors; provenance is checked, never inferred from prose."""
    errors = []
    if not isinstance(spec, dict) or spec.get("schema_version") != SCHEMA_VERSION:
        return ["schema_version_or_object_invalid"]
    expected_top = {"schema_version", "case_id", *DIMENSIONS, "obligations"}
    if set(spec) != expected_top or not isinstance(spec.get("case_id"), str) or not spec["case_id"]:
        errors.append("top_level_shape_invalid")
    ids = set()
    claims = []
    for dimension in DIMENSIONS:
        value = spec.get(dimension)
        if dimension in {"filters", "outputs"}:
            if not isinstance(value, list):
                errors.append(f"{dimension}_must_be_list")
                continue
            claims.extend((dimension, item) for item in value)
        elif isinstance(value, dict):
            claims.append((dimension, value))
        else:
            errors.append(f"{dimension}_claim_required")
    extra = spec.get("obligations", [])
    if not isinstance(extra, list):
        errors.append("obligations_must_be_list")
    else:
        claims.extend(("obligations", item) for item in extra)
    for dimension, claim in claims:
        if not isinstance(claim, dict):
            errors.append(f"{dimension}_claim_invalid")
            continue
        claim_id, status = claim.get("id"), claim.get("status")
        if (set(claim) - {"id", "status", "dimension", "value", "evidence", "question"} or
                not {"id", "status", "value", "evidence"}.issubset(claim)):
            errors.append(f"{dimension}_claim_shape_invalid")
        if dimension == "obligations" and claim.get("dimension") not in DIMENSIONS:
            errors.append(f"{claim_id}_dimension_required")
        if dimension != "obligations" and "dimension" in claim:
            errors.append(f"{claim_id}_dimension_not_allowed_here")
        if not isinstance(claim_id, str) or not re.fullmatch(r"[A-Z][A-Z0-9_-]{1,31}", claim_id) or claim_id in ids:
            errors.append("claim_id_missing_or_duplicate")
        else:
            ids.add(claim_id)
        if not isinstance(status, str) or status not in CLAIM_STATUSES:
            errors.append(f"{claim_id}_status_invalid")
            continue
        evidence = claim.get("evidence")
        if not isinstance(evidence, list):
            errors.append(f"{claim_id}_evidence_invalid")
            continue
        if status in {"mandatory", "preference"} and not evidence:
            errors.append(f"{claim_id}_evidence_required")
        if status in {"ambiguous", "unknown"} and not claim.get("question"):
            errors.append(f"{claim_id}_question_required")
        for item in evidence:
            if (not isinstance(item, dict) or set(item) - {"source_type", "source_id", "excerpt", "approved_by", "approval_id", "authority_id", "content_sha256", "binding_sha256"} or
                    not isinstance(item.get("source_type"), str) or item.get("source_type") not in EVIDENCE_TYPES or
                    not all(isinstance(item.get(k), str) and item.get(k) for k in ("source_id", "excerpt"))):
                errors.append(f"{claim_id}_evidence_invalid")
                continue
            if evidence_sources is not None:
                source_record = evidence_sources.get(item["source_id"]) if isinstance(evidence_sources, dict) else None
                source_text = source_record if isinstance(source_record, str) else (
                    source_record.get("text") if isinstance(source_record, dict) else None)
                if not isinstance(source_text, str) or item["excerpt"] not in source_text:
                    errors.append(f"{claim_id}_evidence_not_found_in_source")
                if item["source_type"] in {"approved_definition", "security_policy"} and isinstance(source_text, str):
                    expected_hash = sha256(source_text.encode("utf-8")).hexdigest()
                    if not isinstance(source_record, dict) or source_record.get("source_type") != item["source_type"]:
                        errors.append(f"{claim_id}_source_not_in_trusted_registry")
                    trusted = source_record if isinstance(source_record, dict) else {}
                    if (trusted.get("approved_by") != item.get("approved_by") or
                            trusted.get("approval_id") != item.get("approval_id") or
                            trusted.get("authority_id") != item.get("authority_id") or
                            trusted.get("content_sha256") != expected_hash or item.get("content_sha256") != expected_hash):
                        errors.append(f"{claim_id}_source_digest_mismatch")
                    meaning = trusted.get("approved_meaning")
                    if (not isinstance(meaning, dict) or
                            trusted.get("meaning_sha256") != sha256(canonical_semantics(meaning).encode("utf-8")).hexdigest()):
                        errors.append(f"{claim_id}_approved_meaning_not_bound_to_content")
                    elif all(isinstance(trusted.get(key), str) for key in ("approved_by", "approval_id", "authority_id")):
                        binding_hash = approval_binding_digest(source_text, meaning, trusted["approved_by"],
                                                               trusted["approval_id"], trusted["authority_id"])
                        if trusted.get("binding_sha256") != binding_hash or item.get("binding_sha256") != binding_hash:
                            errors.append(f"{claim_id}_approved_meaning_binding_mismatch")
            if item["source_type"] in {"approved_definition", "security_policy"}:
                if (not item.get("approved_by") or not item.get("approval_id") or not item.get("authority_id") or
                        not _is_sha256(item.get("content_sha256")) or not _is_sha256(item.get("binding_sha256"))):
                    errors.append(f"{claim_id}_approval_provenance_required")
        if status in {"mandatory", "preference"} and evidence_sources is not None:
            semantic_dimension = claim.get("dimension", dimension)
            if not claim_entailment(semantic_dimension, claim, evidence_sources):
                errors.append(f"{claim_id}_evidence_does_not_entail_claim")
    return sorted(set(errors))


def _is_sha256(value):
    return isinstance(value, str) and len(value) == 64 and all(char in "0123456789abcdef" for char in value)


def _flatten_predicate(expr):
    if not isinstance(expr, dict):
        return []
    if expr.get("op") == "and":
        return [part for arg in expr.get("args", []) for part in _flatten_predicate(arg)]
    return [expr]


def _is_valid_record_id_tautology(expression):
    if not isinstance(expression, dict) or expression.get("op") != "ne" or expression.get("field") != "id":
        return False
    literal = expression.get("value", {})
    return isinstance(literal, dict) and literal.get("value") == 0


def _compile_and_interpret(source, world):
    query_nodes = [n for n in source.get("nodes", []) if n.get("primitive") == "query.records"]
    model_rows = {}
    for node in query_nodes:
        model = node.get("parameters", {}).get("model")
        if not model:
            return None, "model_unknown"
        model_rows[model] = world.get(model, [])
    adapter = SyntheticRead(model_rows)
    try:
        _, ir, diagnostic = compile_candidate(json.dumps(source))
        if ir is None:
            return None, f"compile_failed:{diagnostic.get('code', 'unknown')}"
        return interpret(source, ir, adapter), None
    except (CompilationError, KeyError, TypeError, ValueError, IndexError) as error:
        return None, f"execution_failed:{type(error).__name__}"


def _candidate_shape(source):
    _, ir, diagnostic = compile_candidate(json.dumps(source))
    if ir is None:
        return None, f"compile_failed:{diagnostic.get('code', 'unknown')}"
    nodes = {node["id"]: node for node in ir["nodes"]}
    execution_order = ir["execution_order"]
    output_paths = []
    reachable_all = set()
    for output in ir["outputs"]:
        reachable = set()
        pending = [output["node"]]
        while pending:
            node_id = pending.pop()
            if node_id in reachable:
                continue
            reachable.add(node_id)
            pending.extend(binding["node"] for binding in nodes[node_id]["bindings"].values())
        reachable_all.update(reachable)
        path = [nodes[node_id] for node_id in execution_order if node_id in reachable]
        query_nodes = [node for node in path if node["primitive"] == "query.records"]
        if not query_nodes:
            return None, "output_without_query"
        predicates = []
        outputs = []
        aggregation = "none"
        ordering = []
        for node in path:
            prim, params = node["primitive"], node["parameters"]
            if prim == "query.records":
                predicates.extend(predicate for predicate in _flatten_predicate(params.get("domain"))
                                  if not _is_valid_record_id_tautology(predicate))
            elif prim == "filter.compare":
                predicates.extend(_flatten_predicate(params.get("predicate")))
            elif prim == "aggregate.count": aggregation = "count"
            elif prim == "aggregate.sum": aggregation = {"sum": params.get("field")}
            elif prim == "rank.by": ordering = params.get("keys", [])
            elif prim == "render.table": outputs.extend(column.get("field") for column in params.get("columns", []))
            elif prim == "render.metric": outputs.append("metric")
        qparams = [node["parameters"] for node in query_nodes]
        output_paths.append({"output": output, "nodes": [node["id"] for node in path],
            "flow": [node["primitive"] for node in path],
            "entity": [params.get("model") for params in qparams],
            "grain": "aggregate" if aggregation != "none" else "record",
            "scope": [(params.get("company_scope"), params.get("company_ids")) for params in qparams],
            "filters": predicates, "outputs": outputs, "aggregation": aggregation,
            "ordering": ordering, "completeness": [params.get("limit") for params in qparams]})
    unreachable = sorted(set(nodes) - reachable_all)
    # Keep path-specific signatures. Orphan operations do not contribute to any output.
    return {"paths": output_paths, "unreachable_nodes": unreachable}, None


def obligations_to_source(spec):
    """Compile mandatory, entailed obligations into an executable oracle source."""
    def mandatory_values(dimension):
        top = spec[dimension]
        top_claims = top if isinstance(top, list) else [top]
        extra_claims = [claim for claim in spec.get("obligations", []) if claim.get("dimension") == dimension]
        return [claim["value"] for claim in [*top_claims, *extra_claims] if claim["status"] == "mandatory"]

    entities = mandatory_values("entity")[-1]
    if not isinstance(entities, list) or len(entities) != 1:
        return None, "oracle_requires_one_entity"
    scope_values = mandatory_values("scope")
    if not scope_values or any(_canonical(value) != _canonical(scope_values[0]) for value in scope_values[1:]):
        return None, "oracle_scope_conflict_or_missing"
    scope_value = scope_values[-1]
    if not isinstance(scope_value, list) or len(scope_value) != 1 or len(scope_value[0]) != 2:
        return None, "oracle_scope_not_supported"
    scope, company_ids = scope_value[0]
    if scope not in {"active_company", "explicit_allowed_companies"}:
        return None, "oracle_scope_not_supported"
    filter_claims = [claim for claim in spec["filters"] if claim["status"] == "mandatory"]
    filter_claims.extend(claim for claim in spec.get("obligations", [])
                         if claim.get("dimension") == "filters" and claim["status"] == "mandatory")
    predicates = [atom for claim in filter_claims for atom in _flatten_predicate(claim["value"])]
    if not predicates:
        # Odoo record IDs are strictly positive. This explicit tautology keeps the
        # compiler's required typed domain while admitting every valid record.
        domain = {"op": "ne", "field": "id", "value": {"type": "Int", "value": 0}}
    elif len(predicates) == 1:
        domain = predicates[0]
    else:
        if len(predicates) <= 16:
            domain = {"op": "and", "args": predicates}
        else:
            domain = predicates[0]
            for predicate in predicates[1:]:
                domain = {"op": "and", "args": [domain, predicate]}
    outputs = mandatory_values("outputs")
    aggregations = mandatory_values("aggregation")
    if not aggregations or any(_canonical(value) != _canonical(aggregations[0]) for value in aggregations[1:]):
        return None, "oracle_aggregation_conflict_or_missing"
    aggregation = aggregations[-1]
    if not (aggregation == "none" or aggregation == "count" or
            (isinstance(aggregation, dict) and isinstance(aggregation.get("sum"), str))):
        return None, "oracle_aggregation_not_supported"
    if isinstance(aggregation, dict):
        return None, "oracle_sum_unit_not_formalized"
    if not outputs and aggregation == "none":
        return None, "oracle_output_missing"
    limits = mandatory_values("completeness")
    if not limits or any(_canonical(value) != _canonical(limits[0]) for value in limits[1:]):
        return None, "oracle_completeness_conflict_or_missing"
    limit_value = limits[-1]
    if not isinstance(limit_value, list) or len(limit_value) != 1 or type(limit_value[0]) is not int:
        return None, "oracle_limit_not_supported"
    query_fields = list(outputs) if aggregation == "none" else ([aggregation["sum"]] if isinstance(aggregation, dict) else ["id"])
    query = {"model": entities[0], "company_scope": scope, "fields": query_fields,
             "domain": domain, "limit": limit_value[0]}
    if scope == "explicit_allowed_companies":
        query["company_ids"] = company_ids
    nodes = [{"id": "read", "primitive": "query.records", "primitive_version": "1.0",
              "bindings": {}, "parameters": query}]
    current = "read"
    orderings = mandatory_values("ordering")
    if orderings and any(_canonical(value) != _canonical(orderings[0]) for value in orderings[1:]):
        return None, "oracle_order_conflict"
    ordering = orderings[-1] if orderings else "unspecified"
    if ordering != "unspecified":
        if not isinstance(ordering, list) or not ordering:
            return None, "oracle_order_not_supported"
        nodes.append({"id": "rank", "primitive": "rank.by", "primitive_version": "1.0",
                      "bindings": {"records": {"node": current, "port": "records"}}, "parameters": {"keys": ordering}})
        current = "rank"
    if aggregation == "count" or isinstance(aggregation, dict):
        primitive = "aggregate.count" if aggregation == "count" else "aggregate.sum"
        params = {} if aggregation == "count" else {"field": aggregation["sum"]}
        node_id = "aggregate"
        nodes.append({"id": node_id, "primitive": primitive, "primitive_version": "1.0",
                      "bindings": {"records": {"node": current, "port": "records"}}, "parameters": params})
        nodes.append({"id": "show", "primitive": "render.metric", "primitive_version": "1.0",
                      "bindings": {"value": {"node": node_id, "port": "value"}},
                      "parameters": {"label": "Requirement result", "unit": "items" if aggregation == "count" else ""}})
        output = {"node": "show", "port": "metric"}
    else:
        nodes.append({"id": "show", "primitive": "render.table", "primitive_version": "1.0",
                      "bindings": {"records": {"node": current, "port": "records"}},
                      "parameters": {"title": "Requirement result",
                                     "columns": [{"field": field, "label": field} for field in outputs]}})
        output = {"node": "show", "port": "table"}
    return {"source_version": "1.1", "nodes": nodes, "outputs": [output]}, None


def check_contract(spec, source, states=None, evidence_sources=None):
    """Check compiled structure and return bounded counterexample evidence.

    Any unresolved semantic dimension returns inconclusive. The checker only
    assigns requirement IDs from structured claims, not from LLM explanations.
    """
    if evidence_sources is None:
        return {"status": "inconclusive", "reason": "evidence_registry_required"}
    errors = validate_obligations(spec, evidence_sources)
    if errors:
        return {"status": "inconclusive", "reason": "invalid_obligation_evidence", "errors": errors}
    claims = [(dimension, claim) for dimension in DIMENSIONS
              for claim in (spec[dimension] if dimension in {"filters", "outputs"} else [spec[dimension]])]
    claims.extend((claim.get("dimension"), claim) for claim in spec.get("obligations", []))
    unresolved = [claim["id"] for _, claim in claims if claim["status"] in {"ambiguous", "unknown"}]
    if unresolved:
        return {"status": "inconclusive", "reason": "unresolved_requirements", "obligations": unresolved}
    shape, shape_error = _candidate_shape(source)
    if shape_error:
        return {"status": "inconclusive", "reason": shape_error, "states_explored": 0}
    paths = shape["paths"]
    if not paths:
        return {"status": "inconclusive", "reason": "no_query"}
    mismatches = []
    if shape["unreachable_nodes"]:
        mismatches.append({"dimension": "graph", "kind": "unconsumed_nodes", "nodes": shape["unreachable_nodes"]})
    for dimension in DIMENSIONS:
        dimension_claims = spec[dimension] if dimension in {"filters", "outputs"} else [spec[dimension]]
        dimension_claims = [*dimension_claims, *(claim for claim in spec.get("obligations", [])
                                                   if claim.get("dimension") == dimension)]
        expected = [claim for claim in dimension_claims if claim["status"] == "mandatory"]
        actual_paths = [path[dimension] for path in paths]
        if dimension in {"filters", "outputs"}:
            wanted_values = [value for claim in expected for value in (
                _flatten_predicate(claim["value"]) if dimension == "filters" else [claim["value"]])]
            wanted = [_canonical(value) for value in wanted_values]
            missing = [claim["id"] for claim in expected if any(
                any(_canonical(expected_atom) not in [_canonical(value) for value in path_values]
                    for expected_atom in (_flatten_predicate(claim["value"]) if dimension == "filters" else [claim["value"]]))
                for path_values in actual_paths)]
            extra = sorted({ _canonical(value) for path_values in actual_paths for value in path_values
                             if _canonical(value) not in wanted})
            if missing: mismatches.append({"dimension": dimension, "kind": "omitted_on_output_path", "obligations": missing})
            if extra: mismatches.append({"dimension": dimension, "kind": "unjustified_addition", "values": [json.loads(item) for item in extra]})
        elif dimension == "ordering" and any(claim["value"] == "unspecified" for claim in expected):
            continue
        elif expected and any(any(_canonical(claim["value"]) != _canonical(actual) for actual in actual_paths)
                              for claim in expected):
            mismatches.append({"dimension": dimension, "kind": "mismatch", "obligations": [c["id"] for c in expected], "actual": actual_paths})
    flow_paths = [{"output": path["output"], "nodes": path["nodes"], "flow": path["flow"]} for path in paths]
    if mismatches:
        return {"status": "structural_mismatch", "mismatches": mismatches, "flow_paths": flow_paths}
    empty_world = {model for path in paths for model in path["entity"]}
    empty_world = {model: [] for model in empty_world}
    _, compile_error = _compile_and_interpret(source, empty_world)
    if compile_error:
        return {"status": "inconclusive", "reason": compile_error, "states_explored": 0, "flow_paths": flow_paths}
    if states is None:
        return {"status": "inconclusive", "reason": "no_states_supplied", "structural_status": "consistent",
                "flow_paths": flow_paths}
    states = list(states)
    if not states:
        return {"status": "inconclusive", "reason": "zero_states_evaluated", "structural_status": "consistent",
                "states_explored": 0, "flow_paths": flow_paths}
    oracle_source, oracle_error = obligations_to_source(spec)
    if oracle_error:
        return {"status": "inconclusive", "reason": oracle_error, "structural_status": "consistent",
                "states_explored": 0, "flow_paths": flow_paths}
    if len(paths) != 1:
        return {"status": "inconclusive", "reason": "oracle_multiple_output_paths_not_supported",
                "structural_status": "consistent", "states_explored": 0, "flow_paths": flow_paths}
    from probe import find_counterexample
    required_orders = [spec["ordering"], *(claim for claim in spec.get("obligations", [])
                                            if claim.get("dimension") == "ordering")]
    order_is_unspecified = not any(claim["status"] == "mandatory" and claim["value"] != "unspecified"
                                   for claim in required_orders)
    result = find_counterexample(oracle_source, source, states,
        ordering="unspecified" if order_is_unspecified else "preserve")
    if result["status"] == "counterexample":
        return {"status": "semantic_mismatch", "structural_status": "consistent",
                "counterexample": result, "flow_paths": flow_paths}
    if result["status"] != "equivalent_on_bounded_states" or result.get("states_explored", 0) < 1:
        return {"status": "inconclusive", "reason": "counterexample_engine_inconclusive",
                "structural_status": "consistent", "counterexample": result, "flow_paths": flow_paths}
    return {"status": "consistent_on_bounded_states", "states_explored": result["states_explored"],
            "universal_proof": False, "structural_status": "consistent", "flow_paths": flow_paths}


def _base_type(type_def):
    while isinstance(type_def, dict) and type_def.get("kind") == "Optional":
        type_def = type_def.get("of")
    return type_def


def _type_samples(type_def):
    optional = isinstance(type_def, dict) and type_def.get("kind") == "Optional"
    base = _base_type(type_def)
    kind = base.get("kind") if isinstance(base, dict) else base
    if kind == "Bool": values = [False, True]
    elif kind == "Int": values = [-1, 0, 1]
    elif kind in {"Decimal", "Currency"}:
        scale = base.get("scale", 2)
        step = Decimal(1).scaleb(-scale)
        values = [format(-step, f".{scale}f"), format(Decimal(0), f".{scale}f"), format(step, f".{scale}f")]
    elif kind == "Date": values = ["2000-01-01", "2000-01-02"]
    elif kind == "DateTime": values = ["2000-01-01T00:00:00Z", "2000-01-01T00:00:01Z"]
    elif kind == "Enum": values = list(base.get("values", []))
    elif kind == "RecordRef": values = [1, 2]
    elif kind == "String": values = ["", "x"]
    else: values = []
    if optional:
        values = [None, *values]
    return values, kind, base


def generate_state_suite(model_specs, predicates, explicit_values=None, max_states_per_model=128):
    """Generate typed boundary states and return coverage/budget accounting."""
    if type(max_states_per_model) is not int or not 1 <= max_states_per_model <= 512:
        raise ValueError("max_states_per_model must be between 1 and 512")
    explicit_values = explicit_values or {}
    all_states, coverage, first_nonempty = [], {}, {}
    for model, fields in model_specs.items():
        domains = {}
        field_coverage = {}
        for field, type_def in fields.items():
            samples, kind, base = _type_samples(type_def)
            values = list(explicit_values.get((model, field), ()))
            for predicate in predicates:
                if predicate.get("field") != field or "value" not in predicate:
                    continue
                literal = predicate["value"]
                boundary = literal.get("value") if isinstance(literal, dict) else literal
                boundary_values = boundary if isinstance(boundary, list) else [boundary]
                values.extend(boundary_values)
                literal_type = literal.get("type") if isinstance(literal, dict) else None
                literal_base = _base_type(literal_type) if literal_type is not None else base
                literal_kind = literal_base.get("kind") if isinstance(literal_base, dict) else literal_base
                for item in boundary_values:
                    if item is None or isinstance(item, bool):
                        continue
                    if literal_kind in {"Int", "Decimal", "Currency"}:
                        try:
                            number = Decimal(str(item))
                            scale = literal_base.get("scale", 0 if literal_kind == "Int" else 2) if isinstance(literal_base, dict) else 0
                            step = Decimal(1).scaleb(-scale)
                            if literal_kind == "Int":
                                values.extend([int(number - step), int(number + step)])
                            else:
                                values.extend([format(number - step, f".{scale}f"), format(number + step, f".{scale}f")])
                        except (InvalidOperation, ValueError, TypeError):
                            pass
                    elif literal_kind == "Date" and isinstance(item, str):
                        try:
                            day = date.fromisoformat(item)
                            values.extend([(day - timedelta(days=1)).isoformat(), (day + timedelta(days=1)).isoformat()])
                        except ValueError:
                            pass
                    elif literal_kind == "DateTime" and isinstance(item, str):
                        try:
                            moment = datetime.fromisoformat(item.replace("Z", "+00:00"))
                            values.extend([(moment - timedelta(seconds=1)).isoformat().replace("+00:00", "Z"),
                                           (moment + timedelta(seconds=1)).isoformat().replace("+00:00", "Z")])
                        except ValueError:
                            pass
            if field == "company_id":
                values.extend([1, 2, 3, None])
            values.extend(samples)
            values = list(dict.fromkeys(values))
            domains[field] = values[:12]
            field_coverage[field] = {"kind": kind, "optional": isinstance(type_def, dict) and type_def.get("kind") == "Optional",
                                     "distinct_values": len(domains[field]), "budget": 12,
                                     "values_omitted_by_field_budget": max(0, len(values) - 12)}
        product_size = 1
        for values in domains.values():
            product_size *= max(1, len(values))
        generated = []
        combinations = product(*domains.values())
        for idx, combination in enumerate(combinations):
            if idx >= max_states_per_model:
                break
            row = dict(zip(domains, combination))
            row.setdefault("id", idx + 1)
            row.setdefault("company_id", 1)
            generated.append(row)
        product_states = len(generated)
        targeted_states = []
        for field, values in domains.items():
            observed = {_canonical(row.get(field)) for row in generated}
            for value in values:
                encoded = _canonical(value)
                if encoded in observed:
                    continue
                row = dict(generated[0]) if generated else {"id": 1, "company_id": 1}
                row["id"] = len(generated) + len(targeted_states) + 1
                row[field] = value
                targeted_states.append(row)
                observed.add(encoded)
        first_nonempty[model] = generated[0] if generated else {"id": 1, "company_id": 1}
        states_for_model = [{model: [row]} for row in [*generated, *targeted_states]]
        # Multi-row and duplicate-value worlds use distinct IDs so the adapter remains valid.
        if generated:
            second = dict(generated[1] if len(generated) > 1 else generated[0])
            second["id"] = max(int(generated[0].get("id", 1)) + 1, 2)
            duplicate_value = dict(generated[0])
            duplicate_value["id"] = second["id"] + 1
            states_for_model.extend([{model: [generated[0], second]}, {model: [generated[0], duplicate_value]}])
            if "company_id" in fields:
                other_company = dict(generated[0])
                other_company.update(id=second["id"] + 2, company_id=2 if generated[0].get("company_id") != 2 else 1)
                states_for_model.append({model: [generated[0], other_company]})
        states_for_model.append({model: []})
        all_states.extend(states_for_model)
        coverage[model] = {"field_domains": field_coverage, "cartesian_product_size": product_size,
            "single_row_states_generated": product_states + len(targeted_states),
            "targeted_boundary_states": len(targeted_states),
            "multirow_worlds_generated": max(0, len(states_for_model) - len(generated) - len(targeted_states) - 1),
            "empty_world_generated": True, "state_budget": max_states_per_model,
            "budget_exhausted": product_size > max_states_per_model,
            "combinations_omitted": max(0, product_size - len(generated))}
    if len(model_specs) > 1:
        all_states.append({model: [dict(row)] for model, row in first_nonempty.items()})
        all_states.append({model: [] for model in model_specs})
    return {"states": all_states, "coverage": coverage, "total_states": len(all_states),
            "combined_multimodel_worlds": 2 if len(model_specs) > 1 else 0}


def generate_states(model_specs, predicates, explicit_values=None, max_states_per_model=128):
    """Compatibility helper returning the states from ``generate_state_suite``."""
    return generate_state_suite(model_specs, predicates, explicit_values, max_states_per_model)["states"]
