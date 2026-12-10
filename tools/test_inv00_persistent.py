"""Verify attribution against deliberately independent or adversarial witnesses."""

import unittest
from pathlib import Path
from runpy import run_path


ROOT = Path(__file__).resolve().parents[1]
verify = run_path(str(ROOT / "addons/odoograph_capture_lab/verifier.py"))["verify"]


class PersistentAttributionTests(unittest.TestCase):
    def setUp(self):
        self.operation = {
            "id": "op", "execution": "execution", "request": "http", "call": "call",
            "transaction": "4294967307", "database": "laboratory", "build": "synthetic",
            "actor": 22, "company": 2, "record_company": 2, "record": 4,
            "model": "sale.order", "field": "client_order_ref", "operation": "write",
            "kind": "prepared", "actor_sudo": False, "technical_check": True,
            "observed_write_uid": 1, "version_before": ["9", "(0,1)"],
            "version_after": ["12", "(0,2)"], "changed": True,
        }
        # This version is from a subtransaction. The witness is independent of the marker.
        self.witness = {
            "database": "laboratory", "model": "sale.order", "field": "client_order_ref",
            "company": 2, "record": 4, "version": ["12", "(0,2)"], "writer": 1,
        }

    def test_committed_subtransaction_with_privileged_flush(self):
        verdict = verify(self.operation, dict(self.operation), self.witness, "committed")
        self.assertEqual(verdict["field_change_attributed"], "true")
        self.assertEqual(verdict["technical_authorization"], "allowed")
        self.assertEqual(verdict["operation_authorization"], "unknown")

    def test_parent_commit_without_marker_after_savepoint_rollback(self):
        verdict = verify(self.operation, None, self.witness, "committed")
        self.assertEqual(verdict["operation_persisted"], "unknown")
        self.assertEqual(verdict["field_change_attributed"], "unknown")

    def test_outer_rollback_retains_attempt_but_refutes_attribution(self):
        verdict = verify(self.operation, None, self.witness, "aborted")
        self.assertEqual(verdict["operation_persisted"], "false")
        self.assertEqual(verdict["field_change_attributed"], "false")

    def test_same_actor_and_value_after_competing_write(self):
        for version in (["13", "(0,3)"], ["12", "(0,3)"]):
            with self.subTest(version=version):
                verdict = verify(self.operation, dict(self.operation),
                                 self.witness | {"version": version}, "committed")
                self.assertEqual(verdict["operation_persisted"], "true")
                self.assertEqual(verdict["field_change_attributed"], "unknown")

    def test_marker_from_other_operation_cannot_be_substituted(self):
        for field in ("execution", "request", "call", "actor", "record", "company",
                      "transaction", "field", "operation"):
            with self.subTest(field=field):
                marker = self.operation | {field: "different"}
                verdict = verify(self.operation, marker, self.witness, "committed")
                self.assertEqual(verdict["field_change_attributed"], "unknown")

    def test_wrong_witness_scope_and_missing_privilege_evidence(self):
        for field in ("database", "model", "company", "record", "field"):
            with self.subTest(field=field):
                witness = self.witness | {field: "different"}
                self.assertEqual(verify(self.operation, self.operation, witness, "committed")
                                 ["field_change_attributed"], "unknown")
        unknown = self.operation | {"actor_sudo": None}
        self.assertEqual(verify(unknown, unknown, self.witness, "committed")
                         ["field_change_attributed"], "unknown")

    def test_unobserved_and_denied_are_distinct(self):
        self.assertEqual(verify(None, None, self.witness, None)["field_change_attributed"], "unknown")
        denial = {"kind": "outcome", "authorization_denied": True, "actor_sudo": False}
        result = verify(denial, None, self.witness, "committed")
        self.assertEqual(result["technical_authorization"], "denied")
        self.assertEqual(result["operation_authorization"], "denied")
        self.assertEqual(result["field_change_attributed"], "unknown")


if __name__ == "__main__":
    unittest.main()
