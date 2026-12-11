"""Nine checks for bounded semantic counterexample search."""

import copy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "nv03"))
from pilot import compile_candidate
from probe import find_counterexample, p08_states


def sources():
    reference = {"source_version": "1.1", "nodes": [
        {"id": "read", "primitive": "query.records", "primitive_version": "1.0", "bindings": {},
         "parameters": {"model": "res.partner", "company_scope": "explicit_allowed_companies",
                        "company_ids": [2], "fields": ["name"],
                        "domain": {"op": "eq", "field": "active", "value": {"type": "Bool", "value": True}},
                        "limit": 500}},
        {"id": "show", "primitive": "render.table", "primitive_version": "1.0",
         "bindings": {"records": {"node": "read", "port": "records"}},
         "parameters": {"title": "Contacts", "columns": [{"field": "name", "label": "Name"}]}}],
        "outputs": [{"node": "show", "port": "table"}]}
    defective = copy.deepcopy(reference)
    defective["nodes"][0]["parameters"]["domain"] = {"op": "and", "args": [
        reference["nodes"][0]["parameters"]["domain"],
        {"op": "eq", "field": "is_company", "value": {"type": "Bool", "value": False}}]}
    return reference, defective


class ProbeTests(unittest.TestCase):
    def test_p08_enumerates_16_bounded_states(self):
        self.assertEqual(len(p08_states()), 16)

    def test_both_p08_candidates_compile_with_frozen_compiler(self):
        for source in sources():
            self.assertIsNotNone(compile_candidate(json.dumps(source))[1])

    def test_finds_smallest_counterexample(self):
        reference, defective = sources()
        result = find_counterexample(reference, defective)
        self.assertEqual(result["status"], "counterexample")
        self.assertEqual(result["states_explored"], 8)
        self.assertTrue(result["row"]["is_company"])
        self.assertEqual(result["reference"]["rows"][0]["name"], "probe")
        self.assertEqual(result["candidate"]["rows"], [])

    def test_corrected_contract_matches_all_bounded_states(self):
        reference, _ = sources()
        result = find_counterexample(reference, reference)
        self.assertEqual(result, {"status": "equivalent_on_bounded_states", "states_explored": 16})

    def test_company_three_is_excluded(self):
        reference, defective = sources()
        rows = [row for row in p08_states() if row["company_id"] in (2, 3) and row["active"] and row["is_company"]]
        result = find_counterexample(reference, defective, rows)
        self.assertEqual(result["row"]["company_id"], 2)

    def test_inactive_contact_is_not_a_counterexample(self):
        reference, defective = sources()
        rows = [row for row in p08_states() if not row["active"]]
        self.assertEqual(find_counterexample(reference, defective, rows)["status"], "equivalent_on_bounded_states")

    def test_missing_field_returns_inconclusive(self):
        reference, _ = sources()
        reference["nodes"][0]["parameters"]["domain"] = {"op": "eq", "field": "unknown",
                                                               "value": {"type": "Bool", "value": True}}
        result = find_counterexample(reference, reference)
        self.assertEqual(result["status"], "inconclusive")

    def test_empty_state_set_is_inconclusive(self):
        reference, defective = sources()
        self.assertEqual(find_counterexample(reference, defective, []),
                         {"status": "inconclusive", "reason": "zero_states_evaluated", "states_explored": 0})

    def test_one_state_reports_failure_when_interpreters_differ(self):
        reference, defective = sources()
        row = next(row for row in p08_states() if row["company_id"] == 2 and row["active"] and row["is_company"])
        self.assertEqual(find_counterexample(reference, defective, [row])["status"], "counterexample")

    def test_date_boundary_is_discriminating(self):
        reference, defective = sources()
        for source in (reference, defective):
            query = source["nodes"][0]["parameters"]
            query["fields"] = ["invoice_date_due"]
            query["model"] = "account.move"
            query["domain"] = {"op": "lt", "field": "invoice_date_due",
                                "value": {"type": "Date", "value": "2026-06-01"}}
            source["nodes"][1]["parameters"]["columns"] = [{"field": "invoice_date_due", "label": "Due"}]
        defective["nodes"][0]["parameters"]["domain"]["op"] = "lte"
        row = {"id": 90, "name": "Exact", "company_id": 2, "invoice_date_due": "2026-06-01",
               "state": "posted", "move_type": "out_invoice", "amount_residual": "4.00"}
        self.assertEqual(find_counterexample(reference, defective, [row])["status"], "counterexample")

    def test_nullable_boundary_is_discriminating(self):
        reference, defective = sources()
        for source in (reference, defective):
            query = source["nodes"][0]["parameters"]
            query["fields"] = ["invoice_date_due"]
            query["model"] = "account.move"
            query["domain"] = {"op": "is_set", "field": "invoice_date_due"}
            source["nodes"][1]["parameters"]["columns"] = [{"field": "invoice_date_due", "label": "Due"}]
        defective["nodes"][0]["parameters"]["domain"] = {"op": "eq", "field": "invoice_date_due",
            "value": {"type": {"kind": "Optional", "of": "Date"}, "value": None}}
        row = {"id": 91, "name": "Missing", "company_id": 2, "invoice_date_due": None,
               "state": "posted", "move_type": "out_invoice", "amount_residual": "4.00"}
        self.assertEqual(find_counterexample(reference, defective, [row])["status"], "counterexample")

    def test_enum_boundary_is_discriminating(self):
        reference, defective = sources()
        for source in (reference, defective):
            query = source["nodes"][0]["parameters"]
            query.update(model="account.move", fields=["state"])
            source["nodes"][1]["parameters"]["columns"] = [{"field": "state", "label": "State"}]
        query = reference["nodes"][0]["parameters"]
        query["domain"] = {"op": "eq", "field": "state", "value": {
            "type": {"kind": "Enum", "values": ["posted"]}, "value": "posted"}}
        defective["nodes"][0]["parameters"]["domain"] = {"op": "eq", "field": "state", "value": {
            "type": {"kind": "Enum", "values": ["draft"]}, "value": "draft"}}
        row = {"id": 92, "name": "Posted", "company_id": 2, "state": "posted", "move_type": "out_invoice",
               "invoice_date_due": None, "amount_residual": "4.00"}
        self.assertEqual(find_counterexample(reference, defective, [row])["status"], "counterexample")

    def test_aggregate_count_detects_missing_condition(self):
        reference, defective = sources()
        for source in (reference, defective):
            source["nodes"] = [
                {"id": "read", "primitive": "query.records", "primitive_version": "1.0", "bindings": {},
                 "parameters": {"model": "stock.quant", "company_scope": "active_company", "fields": ["quantity"],
                                "domain": {"op": "gt", "field": "quantity", "value": {
                                    "type": {"kind": "Decimal", "precision": 16, "scale": 2}, "value": "0.00"}},
                                "limit": 20}},
                {"id": "count", "primitive": "aggregate.count", "primitive_version": "1.0",
                 "bindings": {"records": {"node": "read", "port": "records"}}, "parameters": {}},
                {"id": "show", "primitive": "render.metric", "primitive_version": "1.0",
                 "bindings": {"value": {"node": "count", "port": "value"}},
                 "parameters": {"label": "Positive", "unit": "items"}}]
            source["outputs"] = [{"node": "show", "port": "metric"}]
        defective["nodes"][0]["parameters"]["domain"]["value"]["value"] = "-1.00"
        row = {"id": 93, "company_id": 1, "quantity": "0.00", "product_id": 9, "reserved_quantity": "0.00"}
        self.assertEqual(find_counterexample(reference, defective, [row])["status"], "counterexample")

    def test_company_boundary_is_discriminating(self):
        reference, defective = sources()
        defective["nodes"][0]["parameters"]["company_ids"] = [1]
        row = {"id": 94, "name": "Company two", "company_id": 2, "active": True, "is_company": True}
        self.assertEqual(find_counterexample(reference, defective, [row])["status"], "counterexample")

    def test_limit_truncation_is_discriminating(self):
        reference, _ = sources()
        reference["nodes"][0]["parameters"].update(model="res.partner", company_ids=[2])
        candidate = copy.deepcopy(reference)
        candidate["nodes"][0]["parameters"]["limit"] = 1
        rows = [{"id": 110 + index, "name": f"Person {index}", "company_id": 2,
                 "active": True, "is_company": False} for index in range(2)]
        self.assertEqual(find_counterexample(reference, candidate, [rows])["status"], "counterexample")

    def test_duplicate_grain_is_preserved(self):
        reference, defective = sources()
        rows = [
            {"id": 95, "name": "Same", "company_id": 2, "active": True, "is_company": False},
            {"id": 96, "name": "Same", "company_id": 2, "active": True, "is_company": False},
        ]
        result = find_counterexample(reference, reference, [rows])
        self.assertEqual(result["status"], "equivalent_on_bounded_states")
        defective = copy.deepcopy(reference)
        defective["nodes"][0]["parameters"]["limit"] = 1
        result = find_counterexample(reference, defective, [rows])
        self.assertEqual(result["status"], "counterexample")
        self.assertEqual(len(result["reference"]["rows"]), 2)

    def test_order_is_ignored_when_unspecified(self):
        reference, _ = sources()
        reference["nodes"][0]["parameters"].update(model="account.move", fields=["invoice_date_due"],
            company_scope="active_company", domain={"op": "is_set", "field": "invoice_date_due"})
        reference["nodes"][0]["parameters"].pop("company_ids")
        reference["nodes"][1]["parameters"]["columns"] = [{"field": "invoice_date_due", "label": "Due"}]
        candidate = copy.deepcopy(reference)
        candidate["nodes"].insert(1, {"id": "rank", "primitive": "rank.by", "primitive_version": "1.0",
            "bindings": {"records": {"node": "read", "port": "records"}},
            "parameters": {"keys": [{"field": "invoice_date_due", "direction": "desc"}]}})
        candidate["nodes"][2]["bindings"]["records"] = {"node": "rank", "port": "records"}
        rows = [{"id": 201, "invoice_date_due": "2026-01-01", "company_id": 1},
                {"id": 202, "invoice_date_due": "2026-02-01", "company_id": 1}]
        self.assertEqual(find_counterexample(reference, candidate, [rows], ordering="unspecified")["status"],
                         "equivalent_on_bounded_states")
        self.assertEqual(find_counterexample(reference, candidate, [rows])["status"], "counterexample")

    def test_multiple_outputs_are_compared(self):
        reference, _ = sources()
        reference["nodes"][0]["parameters"]["fields"] = ["name", "active"]
        reference["nodes"].append({"id": "show_active", "primitive": "render.table", "primitive_version": "1.0",
            "bindings": {"records": {"node": "read", "port": "records"}},
            "parameters": {"title": "Activos", "columns": [{"field": "active", "label": "Active"}]}})
        reference["outputs"].append({"node": "show_active", "port": "table"})
        candidate = copy.deepcopy(reference)
        candidate["outputs"] = candidate["outputs"][:1]
        rows = [{"id": 203, "name": "A", "company_id": 2, "active": True, "is_company": False}]
        result = find_counterexample(reference, candidate, [rows])
        self.assertEqual(result["status"], "counterexample")
        self.assertEqual(len(result["reference"]), 2)

    def test_counterexample_rows_are_minimized(self):
        reference, _ = sources()
        candidate = copy.deepcopy(reference)
        candidate["nodes"][0]["parameters"]["limit"] = 1
        rows = [{"id": 204 + i, "name": f"P{i}", "company_id": 2 if i < 2 else 1,
                 "active": True, "is_company": False} for i in range(3)]
        result = find_counterexample(reference, candidate, [rows])
        self.assertEqual(result["status"], "counterexample")
        self.assertEqual(len(result["rows"]["res.partner"]), 2)

    def test_multiple_models_are_read_in_one_synthetic_world(self):
        reference, _ = sources()
        reference["nodes"].extend([
            {"id": "moves", "primitive": "query.records", "primitive_version": "1.0", "bindings": {},
             "parameters": {"model": "account.move", "company_scope": "active_company", "fields": ["name"],
                            "domain": {"op": "eq", "field": "state", "value": {"type": {"kind": "Enum", "values": ["draft", "posted", "cancel"]}, "value": "posted"}}, "limit": 500}},
            {"id": "show_moves", "primitive": "render.table", "primitive_version": "1.0",
             "bindings": {"records": {"node": "moves", "port": "records"}},
             "parameters": {"title": "Facturas", "columns": [{"field": "name", "label": "Nombre"}]}}])
        reference["outputs"].append({"node": "show_moves", "port": "table"})
        candidate = copy.deepcopy(reference)
        candidate["nodes"][2]["parameters"]["domain"]["value"]["value"] = "draft"
        world = {"res.partner": [], "account.move": [{"id": 301, "name": "F1", "company_id": 1,
                   "state": "posted", "move_type": "out_invoice", "invoice_date_due": None, "amount_residual": "2.00"}]}
        self.assertEqual(find_counterexample(reference, candidate, [world])["status"], "counterexample")


if __name__ == "__main__":
    unittest.main()
