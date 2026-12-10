"""Verify the read-only projection and evidence links of the vertical prototype."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from inv00_vertical import ExecutionIndex, VERTICAL
from run_inv00_vertical import agent_packet, report


class VerticalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path = VERTICAL / "lab.json"
        cls.index = ExecutionIndex(cls.path)

    def test_seven_families_use_frozen_graph(self):
        families = self.index.coverage()
        self.assertEqual(len(families), 7)
        for group in families.values():
            self.assertTrue(group["historical"])
            for name in group["historical"]:
                row = self.index.query(name)
                self.assertEqual(row["coverage"], "partial_attribution")
                self.assertTrue(row["relations"])
                self.assertTrue(row["sources"])

    def test_sales_scope_and_effect(self):
        row = self.index.query("sales_confirmed")
        self.assertEqual(row["coverage"], "demonstrated_attribution")
        self.assertEqual(row["typed_facts"]["technical_authorization"],"true")
        self.assertEqual(row["typed_facts"]["persistent_value_changed"],"true")
        self.assertEqual(row["typed_facts"]["receiver_accepted"],"true")
        self.assertEqual(row["typed_facts"]["external_effect_applied"],"unknown")
        ref = row["sources"][0]["id"]
        self.assertEqual(self.index.resolve(ref)["excerpt"]["id"],"sales_confirmed")
        loaded = ExecutionIndex(self.path).query("sales_confirmed")
        self.assertEqual(row["relations"],loaded["relations"])

    def test_business_oracles_and_negative_paths(self):
        result = report(self.path)
        self.assertTrue(result["capture_cleanup_verified"])
        self.assertTrue(result["all_match"])
        self.assertEqual(len(result["comparisons"]),5)
        partial = self.index.query("stock_partial")["typed_facts"]
        denied = self.index.query("purchase_denied")["typed_facts"]
        self.assertEqual((partial["tool_succeeded"],partial["persistent_value_changed"]),("false","true"))
        self.assertEqual((denied["technical_authorization"],denied["persistent_value_changed"]),("false","false"))

    def test_agent_arms_share_exact_source_material(self):
        cases = agent_packet(self.index)["cases"]
        self.assertEqual(len(cases),5)
        for packet in cases:
            for key, value in packet["baseline"].items():
                self.assertEqual(packet["structured"][key],value)
            # The baseline carries raw observations only, never a derived state or scope prose.
            self.assertTrue(set(packet["baseline"]["receiver"]) <= {"http_status","receipt_matches"})
            self.assertNotIn("typed_facts",packet["baseline"])
            self.assertEqual(packet["expected"]["evidence"],packet["baseline"]["evidence_id"])
            self.assertEqual(packet["expected"]["external_applied"],"unknown")
        denied = next(row for row in cases if row["id"] == "purchase_denied")
        self.assertEqual(denied["baseline"]["tool_error"],"AccessError")
        self.assertEqual(denied["expected"]["authorization"],"false")

    def test_live_capture_never_overclaims(self):
        live = VERTICAL / "lab-live.json"
        result = report(live)
        self.assertTrue(result["capture_cleanup_verified"])
        self.assertEqual(result["overclaims"],0)
        index = ExecutionIndex(live)
        self.assertEqual(index.coverage()["automation"]["new"],["automation_confirmed"])
        self.assertEqual(index.coverage()["mcp"]["new"],["mcp_write","mcp_denied"])
        automation = index.query("automation_confirmed")
        # The hook saw the requester, yet SQL stamped another writer: persistence stays unknown.
        self.assertEqual(automation["coverage"],"partial_attribution")
        self.assertEqual(automation["typed_facts"]["persistent_value_changed"],"unknown")
        mcp = index.query("mcp_write")
        self.assertEqual(mcp["coverage"],"partial_attribution")
        self.assertEqual(mcp["typed_facts"]["technical_authorization"],"unknown")
        denied = index.query("mcp_denied")["typed_facts"]
        self.assertEqual((denied["tool_succeeded"],denied["persistent_value_changed"]),("false","false"))

    def test_altered_reference_and_unknown_id_rejected(self):
        with self.assertRaises(KeyError):
            self.index.query("nonexistent")
        with TemporaryDirectory() as root:
            copied = Path(root) / "lab.json"
            copied.write_bytes(self.path.read_bytes())
            temporary = ExecutionIndex(copied)
            ref = temporary.query("sales_confirmed")["sources"][0]["id"]
            original = json.loads(copied.read_bytes())
            original["fixture_remaining"] = 1
            copied.write_text(json.dumps(original),encoding="utf-8")
            with self.assertRaises(ValueError):
                temporary.resolve(ref)


if __name__ == "__main__":
    unittest.main()
