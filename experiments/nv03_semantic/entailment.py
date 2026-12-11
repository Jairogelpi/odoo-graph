"""Deterministic, fail-closed entailment checks for the calibrated vocabulary.

This is not a general language entailment model. Every accepted user phrase is
listed as a rule below. An unlisted phrase cannot certify an obligation.
"""

from decimal import Decimal, InvalidOperation
import json
import re
import unicodedata


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def approval_binding_digest(text, meaning, approved_by, approval_id, authority_id):
    payload = "\0".join([text, canonical(meaning), approved_by, approval_id, authority_id])
    import hashlib
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _norm(text):
    text = unicodedata.normalize("NFKD", text.casefold())
    return "".join(char for char in text if not unicodedata.combining(char))


def _predicate(value):
    if not isinstance(value, dict):
        return None
    val = value.get("value")
    if isinstance(val, dict):
        val = val.get("value")
    field, op = value.get("field"), value.get("op")
    if not field or not op:
        return None
    if isinstance(val, bool):
        normalized = val
    else:
        try:
            normalized = Decimal(str(val))
        except (InvalidOperation, ValueError, TypeError):
            normalized = val
    return field, op, normalized


def _predicate_matches(actual, expected):
    got = _predicate(actual)
    if not got:
        return False
    field, op, val = got
    wanted_field, wanted_op, wanted_value = expected
    return field == wanted_field and op == wanted_op and val == wanted_value


def _direct_entailment(dimension, value, excerpt):
    text = _norm(excerpt)
    if dimension == "entity":
        return False
    if dimension == "filters":
        rules = [
            (r"\bcontactos? activos\b", ("active", "eq", True)),
            (r"\boportunidades activas\b", ("active", "eq", True)),
            (r"\bcantidad (?:sea )?mayor que cero\b|\bcantidad > ?0\b", ("quantity", "gt", Decimal(0))),
            (r"\bsaldo (?:estrictamente )?positivo\b", ("amount_residual", "gt", Decimal(0))),
        ]
        return any(re.search(pattern, text) and _predicate_matches(value, expected) for pattern, expected in rules)
    if dimension == "scope":
        scope_match = re.search(r"\bempresas?\s+(\d+(?:\s*(?:,|y)\s*\d+)*)", text)
        ids = [int(x) for x in re.findall(r"\d+", scope_match.group(1))] if scope_match else []
        if "empresa activa" in text and value == [["active_company", None]]:
            return True
        return bool(ids and "empresa" in text and value == [["explicit_allowed_companies", ids]])
    if dimension == "outputs":
        return (("nombre" in text or "nombres" in text) and value == "name") or (
            ("identificador" in text or "identificadores" in text) and value == "id")
    if dimension == "grain":
        return value == "record" and bool(re.search(r"\b(lista|listar|devuelve|muestra|mu[eé]strame)\b", text))
    if dimension == "aggregation":
        if value == "none":
            return bool(re.search(r"\b(lista|listar|devuelve|muestra|mu[eé]strame)\b", text)) and not re.search(r"\b(cuenta|cu[aá]nt[oa]s?|recuento|suma|total)\b", text)
        if value == "count":
            return bool(re.search(r"\b(cuenta|cu[aá]nt[oa]s?|recuento)\b", text))
        if isinstance(value, dict) and value.get("sum"):
            return "suma" in text and _norm(str(value["sum"])) in text
    if dimension == "ordering":
        if value == "unspecified":
            return bool(re.search(r"orden (?:es )?indiferente|sin orden (?:concreto|especificado)", text))
        return value == [{"field": "name", "direction": "asc"}] and bool(
            re.search(r"se prefiere ordenar por nombre ascendente", text))
    if dimension == "completeness":
        limit = re.search(r"(?:maximo|como maximo|cabe en)\s+(\d+)\s+(?:filas|registros|facturas|quants|oportunidades)", text)
        if limit:
            return value == [int(limit.group(1))]
    return False


def claim_is_entailed(dimension, claim, evidence_item, evidence_sources):
    """Check that at least one authorized meaning or listed phrase entails value."""
    source_id = evidence_item.get("source_id")
    record = evidence_sources.get(source_id) if isinstance(evidence_sources, dict) else None
    if isinstance(record, str):
        text, metadata = record, {}
    elif isinstance(record, dict):
        text, metadata = record.get("text", ""), record
    else:
        return False
    excerpt = evidence_item.get("excerpt", "")
    if not isinstance(text, str) or excerpt not in text:
        return False
    if evidence_item.get("source_type") in {"approved_definition", "security_policy"}:
        meaning = metadata.get("approved_meaning")
        semantic_dimension = claim.get("dimension", dimension)
        return isinstance(meaning, dict) and semantic_dimension in meaning and canonical(meaning[semantic_dimension]) == canonical(claim.get("value"))
    return _direct_entailment(claim.get("dimension", dimension), claim.get("value"), excerpt)


def claim_entailment(dimension, claim, evidence_sources):
    evidence = claim.get("evidence", [])
    if any(claim_is_entailed(dimension, claim, item, evidence_sources) for item in evidence
           if not (dimension == "entity" and item.get("source_type") in {"approved_definition", "security_policy"})):
        return True
    # Entity terms need the user's mention and an approved term-to-model meaning.
    if dimension == "entity":
        user_terms = [_norm(item.get("excerpt", "")) for item in evidence
                      if item.get("source_type") in {"user_request", "clarification"}]
        for item in evidence:
            if item.get("source_type") not in {"approved_definition", "security_policy"}:
                continue
            record = evidence_sources.get(item.get("source_id"), {})
            meaning = record.get("approved_meaning", {}) if isinstance(record, dict) else {}
            aliases = [_norm(alias) for alias in meaning.get("terms", []) if isinstance(alias, str)]
            if (meaning.get("entity") == claim.get("value") and
                    any(term and any(alias in term for alias in aliases) for term in user_terms)):
                return True
    return False
