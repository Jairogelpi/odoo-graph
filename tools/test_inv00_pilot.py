"""Offline tests of pilot isolation, access and provider tool loop."""

from decimal import Decimal
import unittest

from run_inv00_pilot import MODEL, Anthropic, BudgetReached, answer_trial, frozen_inputs
from score_inv00_pilot import grade, unwrap_for_diagnostics


class FixtureClient:
    def __init__(self):
        self.messages = []

    def message(self, messages, tools):
        self.messages.append(len(messages))
        usage = {"input_tokens": 10, "output_tokens": 5}
        if len(messages) == 1:
            return ({"model": MODEL, "usage": usage, "stop_reason": "tool_use", "content": [
                {"type": "tool_use", "name": "retrieve_evidence", "id": "test-call",
                 "input": {"node": "current_revision"}}
            ]}, "synthetic-request", Decimal(0))
        self.assert_tool_response(messages)
        return ({"model": MODEL, "usage": usage, "stop_reason": "end_turn",
                 "content": [{"type": "text", "text": '{"outcome":"stale","record_changed":false,"citations":["P05"]}'}]},
                "synthetic-result", Decimal(0))

    @staticmethod
    def assert_tool_response(messages):
        result = messages[-1]["content"][0]
        assert result["tool_use_id"] == "test-call"
        assert "P05" in result["content"]


class PilotTest(unittest.TestCase):
    def setUp(self):
        self.corpus, self.tasks = frozen_inputs()

    def test_graph_reader_and_evidence_access_share_the_same_corpus(self):
        tools = {arm: {row["name"] for row in self.corpus.tools(arm)} for arm in "ABC"}
        self.assertTrue(tools["A"] < tools["B"] < tools["C"])
        rows = self.corpus.call({"retrieve_evidence": {"node"}}, "retrieve_evidence",
                                {"node": "current_revision"})
        docs = self.corpus.call({"read_document": {"path"}}, "read_document", {"path": rows[0]["path"]})
        self.assertEqual(rows[0]["text"], docs[0]["text"])

    def test_read_document_cannot_access_oracle(self):
        with self.assertRaises(KeyError):
            self.corpus.call({"read_document": {"path"}}, "read_document", {"path": "oracle.json"})

    def test_fake_provider_tools_and_score(self):
        row = answer_trial(FixtureClient(), self.corpus, self.tasks[2], "C")
        self.assertEqual(row["tool_calls"], {"retrieve_evidence": 1})
        self.assertEqual(row["status"], "end_turn")
        self.assertTrue(grade(row["answer"], {"outcome": "stale", "record_changed": False,
                                               "citations": ["P05"]})["correct"])

    def test_admission_blocks_inference_when_remaining_budget_is_insufficient(self):
        client = Anthropic("fixture", Decimal("0.001"))
        calls = []

        def fake_post(url, payload):
            calls.append(url)
            return {"input_tokens": 1000}, "fixture"

        client.post = fake_post
        with self.assertRaises(BudgetReached):
            client.message([], [])
        self.assertEqual(len(calls), 1)
        self.assertTrue(calls[0].endswith("/count_tokens"))

    def test_strict_and_diagnostic_modes_keep_different_format_policies(self):
        expected = {"outcome": "stale", "citations": ["P05"]}
        fence = chr(96) * 3
        response = f'Explanation\n{fence}json\n{{"outcome":"stale","citations":["P05"]}}\n{fence}\nMore prose.'
        self.assertFalse(grade(response, expected)["correct"])
        self.assertTrue(grade(unwrap_for_diagnostics(response), expected)["correct"])
        self.assertEqual(unwrap_for_diagnostics(response + "\n" + response), response + "\n" + response)


if __name__ == "__main__":
    unittest.main()
