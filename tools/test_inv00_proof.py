"""Verify the synthetic proof contract and intervention isolation offline."""

from dataclasses import replace
import unittest

from inv00_proof import ARMS, catalog, evaluate, in_scope, inspect, prompt, retrieve, resolve, verify_claim
from run_inv00_proof import FIXTURES, add_control, build
from verify_inv00 import json_file


class ProofTests(unittest.TestCase):
    def setUp(self):
        self.data, self.contexts = build()
        self.tasks = {item["id"]: item for item in self.data["scenarios"]}

    def test_equal_records_for_all_presentations(self):
        for scenario in self.tasks.values():
            records, contexts = self.contexts[scenario["id"]]
            self.assertEqual(set(contexts), set(ARMS))
            for arm, (text, offered, _) in contexts.items():
                self.assertEqual(offered, {item.ref for item in retrieve(records)}, arm)
                self.assertTrue(all(records[ref].render() in text for ref in offered), arm)
                self.assertTrue(all(records[ref].render() not in text for ref in records.keys() - offered), arm)

    def test_control_adds_omitted_valid_source_without_changing_other_arms(self):
        oracle = json_file(FIXTURES / "oracle.json")
        previous = self.contexts["Q05"][1].copy()
        add_control(self.data, self.contexts, oracle)
        contexts = self.contexts["Q05"][1]
        self.assertNotIn("R56", previous["A"][1])
        self.assertIn("R56", contexts["S"][1])
        self.assertEqual(previous, {arm: contexts[arm] for arm in ARMS})

    def test_ever_current_versus_legacy_and_conflict(self):
        old = self.tasks["Q02"]
        rows = list(catalog(old).values())
        answer = inspect(old["claims"]["posted"], rows, old)
        self.assertEqual(answer["state"], "refuted")
        self.assertNotIn("R25", answer["applicable"])
        conflict = self.tasks["Q03"]
        records = catalog(conflict)
        attempt = verify_claim(conflict, conflict["claims"]["posted"], "supported",
                               ["R31", "R32", "R33"], records, set(records))
        self.assertEqual(attempt, "conflict")

    def test_scope_and_conditions_preserve_unknown(self):
        for name in ("Q04", "Q06"):
            scenario = self.tasks[name]
            result = inspect(scenario["claims"]["delivered"], retrieve(catalog(scenario)), scenario)
            self.assertEqual(result["state"], "insufficient")
            self.assertIn("receipt", result["missing_roles"])

    def test_identity_matching_and_vigency_independently(self):
        scenario = self.tasks["Q01"]
        record = catalog(scenario)["R15"]
        for key in ("transaction", "company", "user", "version"):
            altered = replace(record, scope=record.scope | {key:"other"})
            with self.subTest(key=key):
                self.assertFalse(in_scope(altered, scenario))
        self.assertFalse(in_scope(replace(record, current=False), scenario))
        self.assertFalse(in_scope(replace(record, when={"approved":1}), scenario))

    def test_full_fixture_agrees_with_oracle(self):
        oracle = json_file(FIXTURES / "oracle.json")
        for name, scenario in self.tasks.items():
            records = list(catalog(scenario).values())
            for claim, roles in scenario["claims"].items():
                with self.subTest(scenario=name, claim=claim):
                    self.assertEqual(inspect(roles, records, scenario)["state"], oracle[name][claim]["state"])

    def test_unknown_reference_and_tampering(self):
        scenario = self.tasks["Q01"]
        records = catalog(scenario)
        with self.assertRaises(ValueError):
            resolve("R999", records, set(records))
        changed = records | {"R11": replace(records["R11"], value=False)}
        with self.assertRaises(ValueError):
            resolve("R11", changed, set(records))

    def test_alternative_and_source_eligibility(self):
        scenario = self.tasks["Q01"]
        gold = json_file(FIXTURES / "oracle.json")["Q01"]
        records = catalog(scenario)
        answer = {
            "posted":{"state":"supported","value":True,"citations":["R11","R16","R13"]},
            "delivered":{"state":"supported","value":True,"citations":["R14","R15"]},
        }
        full = evaluate(scenario, gold, answer, records, set(records))
        self.assertTrue(full["posted"]["fully_supported"])
        lacking = evaluate(scenario, gold, answer, records, {item.ref for item in retrieve(records)})
        self.assertFalse(lacking["posted"]["fully_supported"])
        self.assertEqual(lacking["posted"]["invalid_citations"], 1)

    def test_structural_coverage_does_not_assert_when_roles_missing(self):
        scenario = self.tasks["Q05"]
        records = catalog(scenario)
        text = prompt(scenario, retrieve(records), "E")
        self.assertIn('"missing_roles": ["receipt"]', text)
        self.assertEqual(verify_claim(scenario, scenario["claims"]["delivered"], "supported",
                                      ["R54","R55"], records, set(records)-{"R56"}), "insufficient")


if __name__ == "__main__":
    unittest.main()
