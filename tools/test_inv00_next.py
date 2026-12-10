"""Regression checks for the experimental retrieval and grading contracts."""

import unittest
from unittest.mock import patch

from compare_public_graphs import TypedGraph
from inv00_adoption import answer_schema, experiment, grade, trial
from inv00_retrieval import LexicalIndex, adaptive, identity_experiment


class TypedRubricTests(unittest.TestCase):
    def setUp(self):
        self.rule = {"effect": {
            "kind": "label", "expected": "acceptance", "aliases": ["message acceptance"],
            "proof": [["Q1", "Q2"], ["Q3"]],
        }}

    def test_registered_alias_and_alternative_proof(self):
        candidate = {"effect": {"answer": "Message  Acceptance", "evidence": ["Q3"]}}
        self.assertTrue(grade(candidate, self.rule, {"Q3"}, {"Q3"})["effect"]["supported"])
        candidate["effect"]["answer"] = "delivery"
        self.assertFalse(grade(candidate, self.rule, {"Q3"}, {"Q3"})["effect"]["correct"])

    def test_citations_require_observation_and_complete_combination(self):
        candidate = {"effect": {"answer": "acceptance", "evidence": ["Q1", "Q2"]}}
        self.assertFalse(grade(candidate, self.rule, {"Q1", "Q2"}, {"Q1"})["effect"]["supported"])
        candidate["effect"]["evidence"] = ["Q1"]
        self.assertFalse(grade(candidate, self.rule, {"Q1", "Q2"}, {"Q1", "Q2"})["effect"]["supported"])

    def test_json_is_typed_and_schema_does_not_send_the_oracle(self):
        rule = {"write": {"kind": "boolean", "expected": False, "proof": [["Q1"]]}}
        output = answer_schema(rule, {"Q1", "Q2"})
        self.assertEqual(output["properties"]["write"]["properties"]["answer"]["type"], ["boolean", "null"])
        self.assertTrue(grade({"write": {"answer": False, "evidence": ["Q1"]}},
                              rule, {"Q1"}, {"Q1"})["write"]["supported"])
        with self.assertRaises(ValueError):
            grade({"write": {"answer": "false", "evidence": ["Q1"]}}, rule, {"Q1"}, {"Q1"})
        with self.assertRaises(ValueError):
            grade({"write": {"answer": False, "evidence": ["Q99"]}}, rule, {"Q1"}, {"Q1"})

    def test_final_turn_reserved_and_prefetch_charged(self):
        corpus, task = next(item for item in experiment()[0] if item[1]["id"] == "DEV-01")
        observed_final_flags = []

        def responder(client, messages, tools, output, guidance, final_only):
            observed_final_flags.append(final_only)
            if final_only:
                body = {"content": [{"type": "text", "text": "{}"}]}
                return body, {"stop_reason": "end_turn"}
            body = {"content": [{"type": "tool_use", "name": "read_document", "id": "T1",
                                 "input": {"path": "repairs/routes.txt"}}]}
            return body, {"stop_reason": "tool_use"}

        class FakeClient:
            spent = 0

        with patch("inv00_adoption.request", side_effect=responder):
            row = trial(FakeClient(), corpus, task, "A")
        self.assertEqual(observed_final_flags, [False, False, False, False, True])
        self.assertEqual([x["actor"] for x in row["tool_trace"][:2]], ["runner", "runner"])
        self.assertEqual(row["status"], "contract_error")


class ResearchRetrievalTests(unittest.TestCase):
    def test_adaptive_can_reach_evidence_beyond_three_hops(self):
        source = {"fixture/route.py": [
            "def start(): return handoff()", "def handoff(): return stage()",
            "def stage(): return policy()", "def policy(): return effect()",
            "def effect(): return persist_record()", "def persist_record(): return 'done'",
        ]}
        graph = TypedGraph(source)
        task = {"focus": "route.start", "query": "start persist record"}
        hits, trace = adaptive(graph, task)
        self.assertGreater(trace["deepest"], 3)
        self.assertIn("fixture.route.persist_record", {hit.label for hit in hits})
        _, limited = adaptive(graph, task, max_visits=2)
        self.assertEqual(limited["stop"], "work_limit")
        self.assertEqual(limited["visited"], 2)

    def test_lexical_feedback_is_deterministic(self):
        source = {"fixture/route.py": ["def workshop_start():", "    return record_order()"],
                  "fixture/ledger.py": ["def record_order():", "    return new_receipt()"]}
        index = LexicalIndex(source)
        task = {"focus": "route.workshop_start", "query": "start workshop"}
        hits, trace = index.retrieve(task)
        self.assertEqual((hits, trace), index.retrieve(task))
        self.assertIn("fixture/ledger.py", {row.path for row in hits})
        self.assertGreater(trace["queries"], 1)

    def test_relation_identity_follows_semantics(self):
        cases = {item["change"]: item for item in identity_experiment()}
        self.assertEqual(cases["line_shift"]["retained"], 1)
        self.assertEqual(cases["line_shift"]["prior_formula_retained"], 0)
        self.assertEqual(cases["duplicate_same_line"]["unique_evidence_ids"], 2)
        self.assertEqual(cases["different_destination"]["added"], 1)


if __name__ == "__main__":
    unittest.main()
