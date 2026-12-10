from pathlib import Path
from runpy import run_path
import unittest

from inv00_vertical import ExecutionIndex


ROOT = Path(__file__).resolve().parents[1]
reconcile = run_path(str(ROOT / "addons/odoograph_causal_lab/evidence.py"))["reconcile"]


class CausalTest(unittest.TestCase):
    def setUp(self):
        self.operation = {
            "id": "p", "kind": "prepared", "operation": "o", "execution": "x", "transaction": "99",
            "epoch": "lab-1", "database": "db", "model": "m", "record": 4, "company": 1,
            "write_actor": 2, "verb": "write", "fields": ["name"], "after_version": ["1", "94", "(0,13)"],
        }
        self.witness = {"epoch": "lab-1", "database": "db", "model": "m", "record": 4,
                        "version": ["1", "94", "(0,13)"]}

    def test_historical_survives_row_replacement_or_physical_rewrite(self):
        for version in (["1", "95", "(0,14)"], ["5", "94", "(0,13)"]):
            verdict = reconcile(self.operation, dict(self.operation), self.witness | {"version": version}, None, True)
            self.assertEqual(verdict["historical_attribution"], "attributed")
            self.assertEqual(verdict["current_version"], "continuity_unverified")
        restore = reconcile(self.operation, self.operation, self.witness | {"epoch": "restored"}, None, True)
        self.assertEqual(restore["current_version"], "unknown")

    def test_loss_before_commit_and_missing_result_are_distinct(self):
        self.assertEqual(reconcile(None, None, None, None)["historical_persistence"], "unknown")
        self.assertEqual(reconcile(self.operation, None, self.witness, "aborted")["historical_persistence"], "aborted")
        self.assertEqual(reconcile(self.operation, None, self.witness, "committed")["historical_persistence"], "unknown")
        self.assertEqual(reconcile(self.operation, self.operation, self.witness, "committed", True)
                         ["historical_attribution"], "attributed")

    def test_intermediate_version_in_committed_transaction_is_not_the_durable_effect(self):
        result = reconcile(self.operation, self.operation, self.witness, "committed", False)
        self.assertTrue(result["commit_marker"])
        self.assertEqual(result["historical_attribution"], "unknown")

    def test_missing_journal_and_forged_scope_never_attribute(self):
        for candidate in (None, self.operation | {"record": 3}, self.operation | {"epoch": "other"}):
            self.assertEqual(reconcile(candidate, self.operation, None, "committed", True)
                             ["historical_attribution"], "unknown")

    def test_technical_claim_rejects_missing_or_elevated_checks(self):
        checks = {"model": True, "record": True, "fields": True, "elevated": False}
        for failure in ({"record": None}, {"fields": False}, {"elevated": True}):
            row = self.operation | {"authorization": checks | failure}
            self.assertEqual(reconcile(row, row, self.witness, "committed")["authorization"], "unknown")
        row = self.operation | {"authorization": checks}
        self.assertEqual(reconcile(row, row, self.witness, "committed")["authorization"], "technical_checks_passed")

    def test_index_delegates_live_references(self):
        class Adapter:
            def list(self):
                return [{"id": "live-example", "family": "cron"}]

            def query(self, execution_id):
                return {"id": execution_id, "sources": [{"id": "causal:event"}]}

            def resolve(self, reference):
                return {"id": reference, "kind": "prepared"}

        index = ExecutionIndex(live=Adapter())
        self.assertIn("live-example", index.coverage()["cron"]["new"])
        self.assertEqual(index.query("live-example")["sources"][0]["id"], "causal:event")
        self.assertEqual(index.resolve("causal:event")["kind"], "prepared")


if __name__ == "__main__":
    unittest.main()
