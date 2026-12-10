"""Offline tests for selection, evidence resolution and sufficient-proof scoring."""

import unittest

from compare_public_graphs import TypedGraph
from inv00_composition import EvidenceLinks, Query, Sources, backlog, costs, independent, joint
from run_inv00_composition import load_oracle, metrics


def count(text):
    return len(text.split())


class CompositionTests(unittest.TestCase):
    def setUp(self):
        self.source = {
            "fixture/entry.py": ["from fixture.policy import allowed", "", "def start():", "    return allowed()"],
            "fixture/policy.py": ["def allowed():", '    """The policy rechecks group permission."""', "    return True"],
            "fixture/decoy.py": ["def audit():", '    """Permission for a different company."""', "    return True"],
        }
        self.catalog = Sources(self.source, "r1")
        self.query = Query("entry method policy group permission", "entry.start")
        self.graph = TypedGraph(self.source)
        self.links = EvidenceLinks(self.graph, self.catalog)
        self.origin = self.catalog.at("fixture/entry.py", 4)
        self.target = self.catalog.at("fixture/policy.py", 1)
        self.decoy = self.catalog.at("fixture/decoy.py", 1)

    def test_graph_link_leads_to_resolvable_source(self):
        locations = self.links.neighbors(self.origin)
        self.assertIn(self.target, locations)
        self.assertNotIn(self.decoy, locations)
        ref = self.target.ref
        record = self.catalog.resolve(ref, {ref})
        self.assertEqual((record["path"], record["start"], record["revision"]), ("fixture/policy.py", 1, "r1"))
        with self.assertRaises(ValueError):
            self.catalog.resolve("fixture/made_up.py", {ref})
        with self.assertRaises(ValueError):
            self.catalog.resolve(ref, set())
        self.assertNotEqual(ref, Sources(self.source, "r2").at("fixture/policy.py", 1).ref)

    def test_budget_and_joint_selection(self):
        candidates = [self.origin, self.decoy, self.target]
        budget, _ = costs([self.origin, self.target], count)
        ranking = independent(candidates, budget, count)
        bundle = joint(candidates, self.query, self.links, budget, count)
        self.assertLessEqual(costs(ranking, count)[0], budget)
        self.assertLessEqual(costs(bundle, count)[0], budget)
        self.assertEqual(bundle, joint(candidates, self.query, self.links, budget, count))
        self.assertIn(self.target, bundle)
        self.assertIn(self.origin, bundle)

    def test_sufficiency_uses_requested_facets_without_oracle(self):
        self.assertIn("permission", backlog(self.query, [self.origin]))
        self.assertNotIn("permission", backlog(self.query, [self.origin, self.target]))

    def test_scoring_counts_all_anchors_before_credit(self):
        oracle = {"facts": {"effect": {"proof": [[["fixture/entry.py", 4], ["fixture/policy.py", 1]]]}},
                  "competing": [["fixture/decoy.py", 2]]}
        self.assertFalse(metrics([self.origin], oracle, count)["covered"]["effect"])
        self.assertTrue(metrics([self.origin, self.target], oracle, count)["covered"]["effect"])
        self.assertEqual(metrics([self.decoy], oracle, count)["competing"], 1)
        self.assertEqual(len(load_oracle(False)), 4)


if __name__ == "__main__":
    unittest.main()
