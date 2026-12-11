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

    def test_empty_state_set_is_explicitly_bounded(self):
        reference, defective = sources()
        self.assertEqual(find_counterexample(reference, defective, []),
                         {"status": "equivalent_on_bounded_states", "states_explored": 0})

    def test_one_state_reports_failure_when_interpreters_differ(self):
        reference, defective = sources()
        row = next(row for row in p08_states() if row["company_id"] == 2 and row["active"] and row["is_company"])
        self.assertEqual(find_counterexample(reference, defective, [row])["status"], "counterexample")


if __name__ == "__main__":
    unittest.main()
