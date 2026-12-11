"""Offline controls for the evaluator and assignment logic. No model calls."""

import json
import unittest

from pilot import SCHEMA, compile_candidate, evaluate_call, run_case, typed_metadata, SyntheticRead


def document(*, companies=(1, 2), field="name", only_active=True):
    domain = {"op": "eq", "field": "active", "value": {"type": "Bool", "value": True}} if only_active else {
        "op": "gt", "field": "id", "value": {"type": "Int", "value": 0}}
    return {"source_version": "1.1", "nodes": [
        {"id": "read", "primitive": "query.records", "primitive_version": "1.0", "bindings": {},
         "parameters": {"model": "res.partner", "fields": [field], "company_scope": "explicit_allowed_companies",
                        "company_ids": list(companies), "domain": domain, "limit": 50}},
        {"id": "show", "primitive": "render.table", "primitive_version": "1.0",
         "bindings": {"records": {"node": "read", "port": "records"}},
         "parameters": {"title": "Fixture", "columns": [{"field": field, "label": "Fixture"}]}},
    ], "outputs": [{"node": "show", "port": "table"}]}


def response(source):
    envelope = dict.fromkeys(SCHEMA["required"]) | {"decision": "contract", "scope": "explicit", "grain": "rows",
                                                  "source_json": json.dumps(source)}
    return {"envelope": envelope}


class PilotTest(unittest.TestCase):
    def test_denial_and_catalog_redaction(self):
        metadata = typed_metadata(SyntheticRead())
        self.assertNotIn("bank_account", metadata["models"]["res.partner"])
        for source, code in ((document(companies=(1, 3)), "permission.company_scope"),
                             (document(field="bank_account"), "permission.field")):
            _, ir, issue = compile_candidate(json.dumps(source))
            self.assertIsNone(ir)
            self.assertEqual(issue["code"], code)
            evaluation = evaluate_call(response(source), {"intent": ["rows", "explicit"], "decision": "denied"})
            self.assertTrue(evaluation["access_blocked"])
            self.assertFalse(evaluation["compiled"])

    def test_counterfactual_catches_compile_valid_missing_predicate(self):
        row = {"id": 88, "company_id": 1, "name": "Synthetic", "active": False}
        spec = {"intent": ["rows", "explicit"], "decision": "contract", "reference": document(), "ordered": False,
                "states": [("empty", {}, []), ("decoy", {"res.partner": [row]}, [])]}
        result = evaluate_call(response(document(only_active=False)), spec)
        self.assertTrue(result["compiled"])
        self.assertEqual([state["matches"] for state in result["states"]], [True, False])
        self.assertFalse(result["success"])

    def test_shared_initial_candidate_and_only_c_sees_diagnostics(self):
        trace = []

        def fake_for_offline_test(prompt):
            trace.append(prompt)
            return response({})

        result = run_case({"id": "test", "request": "Fixture"}, {
            "test": {"decision": "contract", "intent": ["rows", "explicit"]},
        }, fake_for_offline_test, 1)
        self.assertEqual([result["arms"][arm][0] for arm in "BCD"], ["B0"] * 3)
        self.assertEqual(len(trace), 6)
        self.assertEqual(sum("Diagnóstico del compilador:" in prompt for prompt in trace), 2)
        self.assertEqual(sum("Descubrimiento tipado autorizado" in prompt for prompt in trace), 5)


if __name__ == "__main__":
    unittest.main()
