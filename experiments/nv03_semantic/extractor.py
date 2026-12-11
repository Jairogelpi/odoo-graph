"""Small lexical extraction pilot. Unsupported clauses remain unknown."""

from hashlib import sha256
import re

from entailment import approval_binding_digest

SCHEMA_VERSION = "1.0.0"


def extract_contact_request(request, approved_definitions):
    """Extract a narrow contact-list request; never invent a technical model.

    ``approved_definitions`` maps Spanish terms to {value, source_id, text,
    approved_by}. Unrecognized semantics are retained as unknown claims.
    """
    claims = {key: None for key in ("entity", "grain", "scope", "aggregation", "ordering", "completeness")}
    claims["filters"], claims["outputs"], claims["obligations"] = [], [], []

    def request_evidence(excerpt):
        return [{"source_type": "user_request", "source_id": "request", "excerpt": excerpt}]

    def add_unknown(key, question):
        claim = {"id": "U-" + key.upper(), "status": "unknown", "value": None,
                 "evidence": [], "question": question}
        if key in {"filters", "outputs"}:
            claims[key].append(claim)
        elif key in claims and claims[key] is None:
            claims[key] = claim
        else:
            claims["obligations"].append(claim)

    def add_unconsumed_filter(excerpt, index):
        claims["obligations"].append({"id": f"U-UNCONSUMED-FILTER-{index}", "dimension": "filters",
            "status": "unknown", "value": None,
            "evidence": [{"source_type": "user_request", "source_id": "request", "excerpt": excerpt}],
            "question": "¿Qué condición exacta expresa este fragmento y cómo debe aplicarse?"})

    entity_match = re.search(r"\bcontactos?\b", request, re.IGNORECASE)
    if entity_match:
        term = entity_match.group(0).lower()
        definition = approved_definitions.get(term)
        if definition:
            text = definition["text"]
            claims["entity"] = {"id": "R-ENTITY", "status": "mandatory", "value": [definition["value"]],
                "evidence": request_evidence(entity_match.group(0)) + [{"source_type": "approved_definition",
                    "source_id": definition["source_id"], "excerpt": text, "approved_by": definition["approved_by"],
                    "approval_id": definition["approval_id"], "authority_id": definition["authority_id"],
                    "content_sha256": sha256(text.encode("utf-8")).hexdigest(),
                    "binding_sha256": approval_binding_digest(text, definition["approved_meaning"],
                        definition["approved_by"], definition["approval_id"], definition["authority_id"])}]}
        else:
            add_unknown("entity", "¿Qué modelo autorizado corresponde a ‘contacto’ en esta instalación?")
    else:
        add_unknown("entity", "¿Qué entidad debo consultar?")

    if re.search(r"\bcontactos?\s+activos\b", request, re.IGNORECASE):
        excerpt = re.search(r"contactos?\s+activos", request, re.IGNORECASE).group(0)
        claims["filters"].append({"id": "R-ACTIVE", "status": "mandatory", "value":
            {"op": "eq", "field": "active", "value": {"type": "Bool", "value": True}}, "evidence": request_evidence(excerpt)})

    output_match = re.search(r"\bnombres?\b|\bidentificadores?\b", request, re.IGNORECASE)
    if output_match:
        excerpt = output_match.group(0)
        output_field = "id" if excerpt.casefold().startswith("identificador") else "name"
        output_id = "R-ID" if output_field == "id" else "R-NAME"
        claims["outputs"].append({"id": output_id, "status": "mandatory", "value": output_field,
                                  "evidence": request_evidence(excerpt)})
    else:
        add_unknown("outputs", "¿Qué campos deben devolverse?")

    company = re.search(r"\bempresas?\s+(\d+(?:\s*(?:,|y)\s*\d+)*)", request, re.IGNORECASE)
    active_company = re.search(r"empresa activa", request, re.IGNORECASE)
    if company and active_company:
        add_unknown("scope", "La solicitud menciona empresa activa y empresas explícitas. ¿Qué alcance prevalece?")
    elif company:
        ids = [int(value) for value in re.findall(r"\d+", company.group(1))]
        claims["scope"] = {"id": "R-SCOPE", "status": "mandatory", "value": [["explicit_allowed_companies", ids]],
                           "evidence": request_evidence(company.group(0))}
    elif active_company:
        claims["scope"] = {"id": "R-SCOPE", "status": "mandatory", "value": [["active_company", None]],
                           "evidence": request_evidence(active_company.group(0))}
    else:
        add_unknown("scope", "¿Qué compañías deben incluirse?")

    if re.search(r"\b(lista|devuelve|muestra)\b", request, re.IGNORECASE):
        excerpt = re.search(r"\b(lista|devuelve|muestra)\b", request, re.IGNORECASE).group(0)
        claims["grain"] = {"id": "R-GRAIN", "status": "mandatory", "value": "record", "evidence": request_evidence(excerpt)}
        claims["aggregation"] = {"id": "R-AGG", "status": "mandatory", "value": "none", "evidence": request_evidence(excerpt)}
    else:
        add_unknown("grain", "¿Se esperan registros o un agregado?")
        add_unknown("aggregation", "¿Debe calcularse un agregado?")

    order = re.search(r"orden(?:\s+es)?\s+indiferente", request, re.IGNORECASE)
    claims["ordering"] = ({"id": "R-ORDER", "status": "mandatory", "value": "unspecified", "evidence": request_evidence(order.group(0))}
                          if order else {"id": "U-ORDER", "status": "unknown", "value": None, "evidence": [],
                                         "question": "¿El orden de salida es relevante?"})
    claims["completeness"] = {"id": "U-COMPLETE", "status": "unknown", "value": None, "evidence": [],
                              "question": "¿Existe un límite conocido que garantice exhaustividad?"}
    active_match = re.search(r"\bcontactos?\s+activos\b", request, re.IGNORECASE)
    residual_matches = []
    for pattern in (r"\b(?:excluye|excepto|sin)\s+[^.,;!?]+",
                    r"\b(?:pendientes?(?:\s+de\s+recibir)?|vencid[oa]s?|reservad[oa]s?|recientes?|mayor que (?:cero|\d+)|menor que (?:cero|\d+))\b"):
        residual_matches.extend(re.finditer(pattern, request, re.IGNORECASE))
    residual_matches.sort(key=lambda match: (match.start(), -match.end()))
    consumed_spans, selected = [], []
    for match in residual_matches:
        if any(start <= match.start() and match.end() <= end for start, end in consumed_spans):
            continue
        if active_match and active_match.start() <= match.start() < match.end() <= active_match.end():
            continue
        selected.append(match.group(0))
        consumed_spans.append((match.start(), match.end()))
    for index, excerpt in enumerate(dict.fromkeys(selected), 1):
        add_unconsumed_filter(excerpt, index)
    return {"schema_version": SCHEMA_VERSION, "case_id": "extracted", **claims}
