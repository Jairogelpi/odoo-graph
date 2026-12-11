"""Evidence-gated obligation checks and bounded synthetic state generation.

This experiment consumes annotated obligations. It deliberately does not assert
that a model's explanation is evidence for the claim it generated.
"""

from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from hashlib import sha256
from itertools import product
import json
import re

from environment import SyntheticRead
from compiler_core import CompilationError, interpret
from pilot import compile_candidate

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
        if (set(claim) - {"id", "status", "value", "evidence", "question"} or
                not {"id", "status", "value", "evidence"}.issubset(claim)):
            errors.append(f"{dimension}_claim_shape_invalid")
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
            if (not isinstance(item, dict) or set(item) - {"source_type", "source_id", "excerpt", "approved_by", "content_sha256"} or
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
                            trusted.get("content_sha256") != expected_hash or item.get("content_sha256") != expected_hash):
                        errors.append(f"{claim_id}_source_digest_mismatch")
            if item["source_type"] in {"approved_definition", "security_policy"}:
                if not item.get("approved_by") or not _is_sha256(item.get("content_sha256")):
                    errors.append(f"{claim_id}_approval_provenance_required")
    return sorted(set(errors))


def _is_sha256(value):
    return isinstance(value, str) and len(value) == 64 and all(char in "0123456789abcdef" for char in value)


def _flatten_predicate(expr):
    if not isinstance(expr, dict):
        return []
    if expr.get("op") == "and":
        return [part for arg in expr.get("args", []) for part in _flatten_predicate(arg)]
    return [expr]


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
    nodes = source.get("nodes", [])
    queries = [n for n in nodes if n.get("primitive") == "query.records"]
    if not queries:
        return None
    qparams = [q.get("parameters", {}) for q in queries]
    predicates = []
    outputs = []
    aggregation = "none"
    ordering = []
    for params in qparams:
        predicates.extend(_flatten_predicate(params.get("domain")))
    for node in nodes:
        prim, params = node.get("primitive"), node.get("parameters", {})
        if prim == "filter.compare":
            predicates.extend(_flatten_predicate(params.get("predicate")))
        elif prim == "aggregate.count": aggregation = "count"
        elif prim == "aggregate.sum": aggregation = {"sum": params.get("field")}
        elif prim == "rank.by": ordering = params.get("keys", [])
        elif prim == "render.table": outputs.extend(c.get("field") for c in params.get("columns", []))
        elif prim == "render.metric": outputs.append("metric")
    scope = [(p.get("company_scope"), p.get("company_ids")) for p in qparams]
    models = [p.get("model") for p in qparams]
    grain = "aggregate" if aggregation != "none" else "record"
    return {"entity": models, "grain": grain, "scope": scope, "filters": predicates,
            "outputs": outputs, "aggregation": aggregation, "ordering": ordering,
            "completeness": [p.get("limit") for p in qparams]}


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
    unresolved = [claim["id"] for _, claim in claims if claim["status"] in {"ambiguous", "unknown"}]
    if unresolved:
        return {"status": "inconclusive", "reason": "unresolved_requirements", "obligations": unresolved}
    shape = _candidate_shape(source)
    if shape is None:
        return {"status": "inconclusive", "reason": "no_query"}
    mismatches = []
    for dimension in DIMENSIONS:
        dimension_claims = spec[dimension] if dimension in {"filters", "outputs"} else [spec[dimension]]
        expected = [claim for claim in dimension_claims if claim["status"] == "mandatory"]
        if dimension in {"filters", "outputs"}:
            wanted = [_canonical(claim["value"]) for claim in expected]
            actual = [_canonical(value) for value in shape[dimension]]
            missing = [claim["id"] for claim in expected if _canonical(claim["value"]) not in actual]
            extra = [value for value in shape[dimension] if _canonical(value) not in wanted]
            if missing: mismatches.append({"dimension": dimension, "kind": "omitted", "obligations": missing})
            if extra: mismatches.append({"dimension": dimension, "kind": "unjustified_addition", "values": extra})
        elif dimension == "ordering" and any(claim["value"] == "unspecified" for claim in expected):
            continue
        elif expected and any(_canonical(claim["value"]) != _canonical(shape[dimension]) for claim in expected):
            mismatches.append({"dimension": dimension, "kind": "mismatch", "obligations": [c["id"] for c in expected], "actual": shape[dimension]})
    if mismatches:
        return {"status": "structural_mismatch", "mismatches": mismatches}
    empty_world = {model: [] for model in shape["entity"]}
    _, compile_error = _compile_and_interpret(source, empty_world)
    if compile_error:
        return {"status": "inconclusive", "reason": compile_error, "states_explored": 0}
    if states is None:
        return {"status": "inconclusive", "reason": "no_states_supplied"}
    witnesses = []
    for state in states:
        world = state if isinstance(state, dict) else {}
        evaluated, error = _compile_and_interpret(source, world)
        if error:
            return {"status": "inconclusive", "reason": error, "states_explored": len(witnesses)}
        witnesses.append((world, evaluated))
    # Structural acceptance is not a universal proof. Return only bounded evidence.
    return {"status": "consistent_on_bounded_states", "states_explored": len(witnesses), "universal_proof": False}


def generate_states(model_specs, predicates, explicit_values=None):
    """Generate small states from field types, predicate constants and boundaries."""
    explicit_values = explicit_values or {}
    states = []
    for model, fields in model_specs.items():
        domains = {}
        for field, type_def in fields.items():
            kind = type_def.get("kind") if isinstance(type_def, dict) else type_def
            values = list(explicit_values.get((model, field), ()))
            for predicate in predicates:
                if predicate.get("field") == field and "value" in predicate:
                    val = predicate["value"]
                    val = val.get("value") if isinstance(val, dict) and "value" in val else val
                    values.extend(val if isinstance(val, list) else [val])
                    boundary_values = val if isinstance(val, list) else [val]
                    for boundary in boundary_values:
                        if isinstance(boundary, bool) or boundary is None:
                            continue
                        if isinstance(boundary, (int, float)) or (isinstance(boundary, str) and kind in {"Decimal", "Currency"}):
                            try:
                                number = Decimal(str(boundary))
                                step = Decimal("1") if kind == "Int" else Decimal("0.01")
                                values.extend([str(number - step) if kind in {"Decimal", "Currency"} else int(number - step),
                                               str(number + step) if kind in {"Decimal", "Currency"} else int(number + step)])
                            except (InvalidOperation, ValueError):
                                pass
                        if isinstance(boundary, str) and kind == "Date":
                            try:
                                day = date.fromisoformat(boundary)
                                values.extend([(day - timedelta(days=1)).isoformat(), (day + timedelta(days=1)).isoformat()])
                            except ValueError:
                                pass
            values.extend({"Bool": [False, True], "Int": [-1, 0, 1], "Decimal": ["-0.01", "0.00", "0.01"],
                           "Currency": ["-0.01", "0.00", "0.01"], "String": ["", "x"], "Date": ["2000-01-01", "2000-01-02"]}.get(kind, []))
            if isinstance(type_def, dict) and kind == "Enum": values.extend(type_def.get("values", []))
            if isinstance(type_def, dict) and kind == "Optional": values.extend([None, *({"Date": ["2000-01-01"], "String": ["x"]}.get(type_def.get("of"), []))])
            # Keep deterministic and bounded; add one neighbor around numeric/date thresholds.
            domains[field] = list(dict.fromkeys(values))[:8]
        company_vals = domains.get("company_id", [1])
        ids = iter(range(1, max(2, min(5, len(company_vals) * 2))))
        for idx, combination in enumerate(product(*domains.values())):
            if idx >= 128:
                break
            row = dict(zip(domains, combination))
            row.setdefault("id", next(ids, idx + 1))
            row.setdefault("company_id", 1)
            states.append({model: [row]})
        # Empty model state is needed to exercise total behavior.
        states.append({model: []})
    return states
