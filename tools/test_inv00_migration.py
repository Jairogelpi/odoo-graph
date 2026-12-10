"""Positive and negative controls for the offline graph migration."""

from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from migrate_inv00 import projection, relation_id, summarize
from verify_inv00 import INV, ROOT, EvidenceResolver, check_graph, json_file


class MigrationChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        base = ROOT / INV
        cls.semantic = json_file(base / "semantic/graph.json")
        cls.dynamic = json_file(base / "dynamic/execution-graph.json")
        cls.crosswalk = json_file(base / "closure/cross-graph.json")

    def test_projection_preserves_every_original_edge_and_node(self):
        result = projection(self.semantic, self.dynamic, self.crosswalk)
        for family, origin in (("semantic", self.semantic), ("dynamic", self.dynamic)):
            self.assertEqual(result[family]["nodes"], origin["nodes"])
            self.assertEqual([{k: v for k, v in edge.items() if k != "id"}
                              for edge in result[family]["edges"]], origin["edges"])
        self.assertEqual(summarize(result)["correlated_cases"], 12)
        self.assertEqual(summarize(result)["projected_from_dynamic_trace"], 9)

    def test_relation_identity_stable_across_order_and_with_distinct_provenance(self):
        edge = self.semantic["edges"][0]
        inverse_order = dict(reversed(list(edge.items())))
        self.assertEqual(relation_id("semantic", edge), relation_id("semantic", inverse_order))
        revised = dict(edge, evidence={**edge["evidence"], "at": "test-distinct-location"})
        self.assertNotEqual(relation_id("semantic", edge), relation_id("semantic", revised))

    def test_projected_evidence_links_resolve(self):
        base = ROOT / INV
        resolver = EvidenceResolver(base)
        result = projection(self.semantic, self.dynamic, self.crosswalk)
        for execution in result["executions"]:
            resolver.check(base / execution["evidence_base"], execution["evidence"])
        for relation in result["concept_relations"]:
            resolver.check(base, relation["evidence"])

    def test_unknown_crosswalk_schema_rejected(self):
        invalid = dict(self.crosswalk, schema="inv00.cross_graph.unknown")
        with self.assertRaisesRegex(ValueError, "Unsupported cross-graph schema"):
            projection(self.semantic, self.dynamic, invalid)

    def test_crosswalk_rejects_missing_semantic_node(self):
        invalid = deepcopy(self.crosswalk)
        invalid["cases"][0]["semantic_concepts"].append("test:does-not-exist")
        with self.assertRaisesRegex(ValueError, "Invalid or duplicate semantic concepts"):
            projection(self.semantic, self.dynamic, invalid)

    def test_integrity_rejects_dangling_relation(self):
        import json
        with TemporaryDirectory() as directory:
            base = Path(directory)
            graph_dir = base / "semantic"
            graph_dir.mkdir()
            graph = {"nodes": [{"id": "test:source", "evidence": [{"at": "test.json"}], "version": "fixture"}],
                     "edges": [{"from": "test:source", "to": "test:absent", "relation": "test"}]}
            (graph_dir / "graph.json").write_text(json.dumps(graph), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Dangling edge"):
                check_graph(base, "semantic", "graph.json", EvidenceResolver(base))

    def test_missing_evidence_and_invented_selector_are_rejected(self):
        with TemporaryDirectory() as directory:
            base = Path(directory)
            resolver = EvidenceResolver(base)
            with self.assertRaisesRegex(ValueError, "Unresolved local path"):
                resolver.check(base, "missing.json")
            (base / "evidence.json").write_text('{"present": true}', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Unresolved evidence selector"):
                resolver.check(base, "evidence.json#/absent")


if __name__ == "__main__":
    unittest.main()
