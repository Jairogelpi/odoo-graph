"""Verify that typed observations cannot substitute for authorization or causality."""

from dataclasses import replace
import unittest

from inv00_business_facts import BUILD, Fact, Scope, evaluate, historical


class FactsTests(unittest.TestCase):
    def setUp(self):
        self.scope = Scope("test", BUILD, "lab", "res.partner.category", 42, "write", 5, 6, "80", "receiver-test")

    def fact(self, predicate, value, phase, scope=None):
        return Fact(scope or self.scope, predicate, value, "fixture.json", f"/{predicate}", "synthetic", phase)

    def states(self, *facts):
        return {row["proposition"]:row["state"] for row in evaluate(self.scope, facts)}

    def test_external_effect_does_not_authorize(self):
        outcome = self.states(self.fact("receiver_status", 200, "receiver"),
                              self.fact("receiver_receipt_kind", "application_committed", "receiver"))
        self.assertEqual(outcome["external_effect_applied"], "true")
        self.assertEqual(outcome["technical_authorization"], "unknown")

    def test_acceptance_leaves_effect_unknown(self):
        outcome = self.states(self.fact("receiver_status", 202, "receiver"),
                              self.fact("receiver_receipt_kind", "accepted_only", "receiver"))
        self.assertEqual(outcome["receiver_accepted"], "true")
        self.assertEqual(outcome["external_effect_applied"], "unknown")

    def test_commit_and_tool_success_do_not_prove_persistence(self):
        outcome = self.states(self.fact("committed", True, "transaction"),
                              self.fact("tool_success", True, "execution"),
                              self.fact("value_before", "a", "before"),
                              self.fact("staged_value", "b", "open_transaction"))
        self.assertEqual(outcome["tool_succeeded"], "true")
        self.assertEqual(outcome["persistent_value_changed"], "unknown")

    def test_transaction_identity_and_actor_binding(self):
        before = self.fact("value_before", "a", "before")
        after = self.fact("value_after_durable", "b", "after_commit")
        commit = self.fact("committed", True, "transaction")
        writer = self.fact("write_uid", 5, "after_commit")
        staged = self.fact("staged_value", "b", "open_transaction")
        staged_xid = self.fact("staged_row_xid", "81", "open_transaction")
        after_xid = self.fact("confirmed_row_xid", "81", "after_commit")
        evidence = (before, after, commit, writer, staged)
        self.assertEqual(self.states(*evidence)["persistent_value_changed"], "unknown")
        self.assertEqual(self.states(*evidence, staged_xid, after_xid)["persistent_value_changed"], "true")
        self.assertEqual(self.states(*evidence, staged_xid, replace(after_xid, value="82"))
                         ["persistent_value_changed"], "unknown")
        self.assertEqual(self.states(*evidence, staged_xid, after_xid)["field_change_attributed"], "unknown")
        missing = replace(self.scope, transaction=None)
        self.assertEqual(self.states(before, after, replace(commit, scope=missing), writer, staged)
                         ["persistent_value_changed"], "unknown")
        self.assertEqual(self.states(before, after, commit, writer, replace(staged, value="different"))
                         ["persistent_value_changed"], "unknown")

    def test_explicit_incompatible_identity_or_scope_does_not_join(self):
        status = self.fact("receiver_status", 200, "receiver")
        for key in ("build", "database", "entity", "operation", "transaction", "correlation", "case",
                    "record", "actor", "company"):
            with self.subTest(key=key):
                other = replace(self.scope, **{key:43 if key in {"record", "actor", "company"} else "wrong"})
                receipt = self.fact("receiver_receipt_kind", "application_committed", "receiver", other)
                self.assertEqual(self.states(status, receipt)["external_effect_applied"], "unknown")

    def test_true_false_conflict_is_a_single_proposition(self):
        granted = self.fact("permission_check", True, "authorization")
        normal = self.fact("actor_sudo", False, "authorization")
        denied = self.fact("authorization_denied", True, "authorization")
        self.assertEqual(self.states(granted, normal)["technical_authorization"], "true")
        self.assertEqual(self.states(denied)["technical_authorization"], "false")
        self.assertEqual(self.states(granted, normal, denied)["technical_authorization"], "contradictory")
        self.assertEqual(self.states(granted, normal, self.fact("tool_success", False, "execution"))
                         ["technical_authorization"], "true")

    def test_historical_staged_write_and_lack_of_cataloged_scope(self):
        rows = historical()
        self.assertEqual(len(rows), 12)
        auth_write = {item["proposition"]:item["state"] for item in
                      evaluate(rows["write_authorized"][0].scope, rows["write_authorized"])}
        self.assertEqual(auth_write["persistent_value_changed"], "true")
        self.assertEqual(auth_write["technical_authorization"], "unknown")
        case = rows["ai_field_no_session"]
        self.assertFalse(next(item.value for item in case if item.predicate == "persistent_session_created"))
        self.assertEqual(next(item["state"] for item in evaluate(case[0].scope, case)
                              if item["proposition"] == "persistent_value_changed"), "unknown")


if __name__ == "__main__":
    unittest.main()
