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
        packet = agent_packet(self.index)
        for key, value in packet["baseline"].items():
            self.assertEqual(packet["structured"][key],value)
        self.assertEqual(packet["expected"]["evidence"],packet["baseline"]["evidence_id"])
        self.assertEqual(packet["expected"]["external_applied"],"unknown")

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
