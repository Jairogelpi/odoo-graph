"""Public controls for evidence-backed semantic requirement checks."""

import copy
from hashlib import sha256
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "nv03"))
from requirements import check_contract, generate_states, validate_obligations  # noqa: E402
from extractor import extract_contact_request  # noqa: E402


REQUEST = "Lista solo los nombres de los contactos activos de la empresa 2."


def claim(claim_id, value, status="mandatory", excerpt=REQUEST):
    result = {"id": claim_id, "status": status, "value": value,
              "evidence": [{"source_type": "user_request", "source_id": "request", "excerpt": excerpt}]}
    if status in {"ambiguous", "unknown"}:
        result["question"] = "¿Qué alcance debe aplicarse?"
    return result


def obligations():
    return {"schema_version": "1.0.0", "case_id": "PUB-01",
            "entity": claim("R-ENTITY", ["res.partner"]),
            "grain": claim("R-GRAIN", "record"),
            "scope": claim("R-SCOPE", [["explicit_allowed_companies", [2]]]),
            "filters": [claim("R-ACTIVE", {"op": "eq", "field": "active", "value": {"type": "Bool", "value": True}})],
            "outputs": [claim("R-OUT", "name")],
            "aggregation": claim("R-AGG", "none"),
            "ordering": claim("R-ORDER", "unspecified"),
            "completeness": claim("R-LIMIT", [500]), "obligations": []}


def contract():
    return {"source_version": "1.1", "nodes": [
        {"id": "read", "primitive": "query.records", "primitive_version": "1.0", "bindings": {},
         "parameters": {"model": "res.partner", "company_scope": "explicit_allowed_companies", "company_ids": [2],
                        "fields": ["name"], "domain": {"op": "eq", "field": "active", "value": {"type": "Bool", "value": True}}, "limit": 500}},
        {"id": "show", "primitive": "render.table", "primitive_version": "1.0",
         "bindings": {"records": {"node": "read", "port": "records"}},
         "parameters": {"title": "Contactos", "columns": [{"field": "name", "label": "Nombre"}]}}],
        "outputs": [{"node": "show", "port": "table"}]}


def checked(spec, source, states=None):
    return check_contract(spec, source, states, {"request": REQUEST})


class RequirementTests(unittest.TestCase):
    def test_valid_versioned_obligations(self):
        self.assertEqual(validate_obligations(obligations()), [])

    def test_missing_evidence_rejects_mandatory_claim(self):
        spec = obligations()
        spec["entity"]["evidence"] = []
        self.assertIn("R-ENTITY_evidence_required", validate_obligations(spec))

    def test_evidence_excerpt_must_exist_in_source_registry(self):
        errors = validate_obligations(obligations(), {"request": "Petición distinta"})
        self.assertIn("R-ENTITY_evidence_not_found_in_source", errors)

    def test_approved_definition_requires_identity_and_digest(self):
        spec = obligations()
        spec["entity"]["evidence"] = [{"source_type": "approved_definition", "source_id": "DEF-1",
            "excerpt": "Contact model", "approved_by": "Data owner", "content_sha256": "0" * 64}]
        self.assertIn("R-ENTITY_source_digest_mismatch", validate_obligations(spec, {"DEF-1": "Contact model"}))

    def test_ambiguous_requirement_is_inconclusive(self):
        spec = obligations()
        spec["scope"] = claim("R-SCOPE", None, "ambiguous")
        result = checked(spec, contract(), [])
        self.assertEqual(result["status"], "inconclusive")
        self.assertEqual(result["obligations"], ["R-SCOPE"])

    def test_unknown_requirement_is_inconclusive(self):
        spec = obligations()
        spec["entity"] = claim("R-ENTITY", None, "unknown")
        self.assertEqual(checked(spec, contract(), [])["status"], "inconclusive")

    def test_omitted_mandatory_condition_is_detected(self):
        source = contract()
        source["nodes"][0]["parameters"]["domain"] = {"op": "eq", "field": "is_company", "value": {"type": "Bool", "value": False}}
        result = checked(obligations(), source, [])
        self.assertEqual(result["status"], "structural_mismatch")
        self.assertIn("R-ACTIVE", result["mismatches"][0]["obligations"])

    def test_added_unjustified_condition_is_detected(self):
        source = contract()
        source["nodes"][0]["parameters"]["domain"] = {"op": "and", "args": [
            source["nodes"][0]["parameters"]["domain"],
            {"op": "eq", "field": "is_company", "value": {"type": "Bool", "value": False}}]}
        result = checked(obligations(), source, [])
        self.assertEqual(result["status"], "structural_mismatch")
        self.assertTrue(any(x["kind"] == "unjustified_addition" for x in result["mismatches"]))

    def test_false_extraction_does_not_pass_due_to_its_own_rationale(self):
        spec = obligations()
        spec["filters"].append(claim("R-HALLUCINATED", {"op": "eq", "field": "is_company", "value": {"type": "Bool", "value": False}}, excerpt="lista solo los nombres"))
        self.assertIn("R-HALLUCINATED_evidence_not_found_in_source", validate_obligations(spec, {"request": REQUEST}))

    def test_scope_mismatch_is_detected(self):
        source = contract()
        source["nodes"][0]["parameters"].update(company_scope="active_company")
        source["nodes"][0]["parameters"].pop("company_ids")
        self.assertEqual(checked(obligations(), source, [])["status"], "structural_mismatch")

    def test_aggregation_and_grain_mismatch_are_detected(self):
        spec = obligations()
        source = contract()
        source["nodes"].insert(1, {"id": "count", "primitive": "aggregate.count", "primitive_version": "1.0",
            "bindings": {"records": {"node": "read", "port": "records"}}, "parameters": {}})
        spec["aggregation"] = claim("R-AGG", "count")
        spec["grain"] = claim("R-GRAIN", "aggregate")
        source["nodes"][2]["primitive"] = "render.metric"
        source["nodes"][2]["bindings"] = {"value": {"node": "count", "port": "value"}}
        source["nodes"][2]["parameters"] = {"label": "Total", "unit": "items"}
        source["outputs"] = [{"node": "show", "port": "metric"}]
        self.assertEqual(checked(spec, source, [])["status"], "structural_mismatch")

    def test_missing_output_is_detected(self):
        spec = obligations()
        spec["outputs"] = [claim("R-OUT", "bank_account")]
        result = checked(spec, contract(), [])
        self.assertEqual(result["status"], "structural_mismatch")

    def test_unspecified_order_does_not_require_rank(self):
        self.assertEqual(checked(obligations(), contract(), [])["status"], "consistent_on_bounded_states")

    def test_preference_does_not_become_a_mandatory_constraint(self):
        spec = obligations()
        spec["ordering"] = claim("R-ORDER", [{"field": "name", "direction": "asc"}], "preference")
        self.assertEqual(checked(spec, contract(), [])["status"], "consistent_on_bounded_states")

    def test_missing_states_means_inconclusive(self):
        self.assertEqual(checked(obligations(), contract())["reason"], "no_states_supplied")

    def test_permission_denial_is_inconclusive(self):
        source = contract()
        source["nodes"][0]["parameters"]["fields"] = ["bank_account"]
        source["nodes"][1]["parameters"]["columns"] = [{"field": "bank_account", "label": "Private"}]
        spec = copy.deepcopy(obligations())
        spec["outputs"] = [claim("R-OUT", "bank_account")]
        result = checked(spec, source, [{"res.partner": [{"id": 1, "company_id": 2, "active": True, "bank_account": "secret"}]}])
        self.assertEqual(result["status"], "inconclusive")

    def test_generator_uses_predicate_values_types_and_empty_state(self):
        states = generate_states({"demo": {"flag": "Bool", "state": {"kind": "Enum", "values": ["a", "b"]}}},
                                 [{"op": "eq", "field": "flag", "value": {"type": "Bool", "value": True}}])
        rows = [state["demo"][0] for state in states if state["demo"]]
        self.assertTrue(any(row["flag"] is False for row in rows))
        self.assertTrue(any(row["state"] == "b" for row in rows))
        self.assertTrue(any(not state["demo"] for state in states))

    def test_generator_creates_neighbors_around_date_cutoff(self):
        states = generate_states({"demo": {"deadline": "Date"}},
                                 [{"op": "lt", "field": "deadline", "value": {"type": "Date", "value": "2026-06-01"}}])
        values = {row["deadline"] for state in states for row in state.get("demo", [])}
        self.assertIn("2026-05-31", values)
        self.assertIn("2026-06-01", values)
        self.assertIn("2026-06-02", values)

    def test_empty_state_evaluation_is_only_bounded_consistency(self):
        result = checked(obligations(), contract(), [])
        self.assertEqual(result["status"], "consistent_on_bounded_states")
        self.assertFalse(result["universal_proof"])

    def test_write_like_or_unknown_primitive_never_passes_empty_states(self):
        source = contract()
        source["nodes"].append({"id": "write", "primitive": "record.write", "primitive_version": "1.0",
                                "bindings": {}, "parameters": {}})
        self.assertEqual(checked(obligations(), source, [])["status"], "inconclusive")

    def test_version_rejects_future_or_missing_shape(self):
        self.assertEqual(validate_obligations({"schema_version": "9.0.0"}), ["schema_version_or_object_invalid"])

    def test_malformed_claim_identifiers_fail_closed(self):
        spec = obligations()
        spec["entity"]["id"] = ["not", "an", "id"]
        errors = validate_obligations(spec)
        self.assertIn("claim_id_missing_or_duplicate", errors)

    def test_extractor_requires_approved_mapping_and_quotes_request(self):
        definitions = {"contactos": {"value": "res.partner", "source_id": "DEF-CONTACT",
                       "text": "Aprobado: contacto corresponde al modelo res.partner.", "approved_by": "Master Data"}}
        extracted = extract_contact_request(REQUEST, definitions)
        self.assertEqual(extracted["entity"]["value"], ["res.partner"])
        self.assertEqual(extracted["filters"][0]["evidence"][0]["excerpt"], "contactos activos")
        definition_text = definitions["contactos"]["text"]
        registry = {"request": REQUEST, "DEF-CONTACT": {"source_type": "approved_definition",
            "approved_by": "Master Data", "text": definition_text,
            "content_sha256": sha256(definition_text.encode("utf-8")).hexdigest()}}
        self.assertEqual(validate_obligations(extracted, registry), [])

    def test_extractor_keeps_unmapped_entity_unknown(self):
        extracted = extract_contact_request(REQUEST, {})
        self.assertEqual(extracted["entity"]["status"], "unknown")
        self.assertTrue(extracted["entity"]["question"])

    def test_extractor_marks_unstated_order_and_exhaustiveness_unknown(self):
        extracted = extract_contact_request("Lista contactos activos y nombres de empresa 2.", {})
        self.assertEqual(extracted["ordering"]["status"], "unknown")
        self.assertEqual(extracted["completeness"]["status"], "unknown")


if __name__ == "__main__":
    unittest.main()
