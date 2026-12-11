from copy import deepcopy
from datetime import timedelta
from uuid import uuid4

from odoo import fields
from odoo.exceptions import AccessError, UserError
from odoo.tests import TransactionCase, tagged

from ..services.contract_validator import canonical_digest, validate_contract
from ..services.proposal_service import build_collections_proposal


@tagged("post_install", "-at_install")
class TestCapabilityContract(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.contract = build_collections_proposal(
            cls.env, "Gestionar cobros y facturas de cliente vencidas"
        )["contract"]

    def _published_capability(self):
        company = self.env.company
        publisher_group = self.env.ref("odoograph_capability_studio.group_capability_manager")
        user = self.env["res.users"].create({
            "name": "Capability Studio lifecycle test",
            "login": "capability-studio-lifecycle-" + uuid4().hex,
            "company_id": company.id,
            "company_ids": [(6, 0, [company.id])],
            "group_ids": [(6, 0, [publisher_group.id])],
        })
        studio = self.env["odoograph.capability"].with_user(user)
        proposal = studio.create_from_intent("Gestionar facturas de cliente vencidas")
        studio.validate_draft(proposal["version_id"])
        studio.approve_version(proposal["version_id"])
        studio.publish_version(proposal["version_id"])
        return company, user, studio, proposal

    def test_collections_template_is_deterministic_and_graph_grounded(self):
        result = validate_contract(self.env, self.contract)
        self.assertTrue(result["valid"], result["errors"])
        self.assertEqual(result["digest"], canonical_digest(self.contract))
        self.assertTrue(result["graph"]["source_sha256"])

    def test_closed_schema_rejects_unreviewed_side_effects(self):
        contract = deepcopy(self.contract)
        contract["permissions"]["write"].append({
            "model": "account.move", "operation": "write", "fields": ["payment_state"], "approval": "per_item"
        })
        contract["unreviewed_executor"] = "arbitrary_python"
        result = validate_contract(self.env, contract)
        self.assertFalse(result["valid"])
        codes = {error["code"] for error in result["errors"]}
        self.assertIn("unknown_key", codes)
        self.assertIn("policy", codes)

    def test_unknown_model_reference_is_rejected(self):
        contract = deepcopy(self.contract)
        contract["data"]["references"][0]["model"] = "res.fake.model"
        result = validate_contract(self.env, contract)
        self.assertFalse(result["valid"])
        self.assertTrue(any(error["code"] in {"missing_model", "registry"} for error in result["errors"]))

    def test_non_collections_intent_is_rejected_without_contract(self):
        with self.assertRaises(UserError):
            build_collections_proposal(self.env, "Crear una campaña de marketing")

    def test_digest_changes_when_contract_changes(self):
        changed = deepcopy(self.contract)
        changed["objective"] += " Reviewed."
        self.assertNotEqual(canonical_digest(self.contract), canonical_digest(changed))

    def test_internal_user_without_studio_role_is_denied(self):
        user = self.env["res.users"].create({
            "name": "Capability Studio denied test",
            "login": "capability-studio-denied-test",
            "group_ids": [(6, 0, [self.env.ref("base.group_user").id])],
        })
        with self.assertRaises(AccessError):
            self.env["odoograph.capability"].with_user(user)._require_role()

    def test_operator_can_reach_effect_approval_acl_but_cannot_create_audit_directly(self):
        operator_group = self.env.ref("odoograph_capability_studio.group_capability_user")
        user = self.env["res.users"].create({
            "name": "Capability Studio operator test",
            "login": "capability-studio-operator-" + uuid4().hex,
            "company_id": self.env.company.id,
            "company_ids": [(6, 0, [self.env.company.id])],
            "group_ids": [(6, 0, [operator_group.id])],
        })
        approvals = self.env["odoograph.capability.approval"].with_user(user)
        approvals.check_access("create")
        with self.assertRaises(AccessError):
            approvals.create({"approval_type": "effects", "contract_digest": "x", "decision": "approve"})

    def test_contract_cannot_expand_reads_or_add_unknown_fields(self):
        contract = deepcopy(self.contract)
        contract["permissions"]["read"].append({
            "model": "res.users", "operation": "read", "fields": ["login"], "approval": "none"
        })
        contract["data"]["references"][0]["fields"].append("field_not_installed")
        result = validate_contract(self.env, contract)
        self.assertFalse(result["valid"])
        codes = {error["code"] for error in result["errors"]}
        self.assertIn("policy", codes)
        self.assertIn("missing_field", codes)

    def test_malformed_nested_values_are_reported_without_validator_crash(self):
        contract = deepcopy(self.contract)
        contract["data"]["company_scope"] = []
        contract["inputs"][0]["type"] = {"unexpected": True}
        contract["tools"][0]["reference"] = []
        contract["workflow"][0]["failure_policy"] = []
        result = validate_contract(self.env, contract)
        self.assertFalse(result["valid"])
        self.assertTrue(result["errors"])

    def test_preview_payload_with_eligible_invoice_and_cancel_has_no_business_effect(self):
        company, user, studio, proposal = self._published_capability()

        invoice = self.env["account.move"].with_user(user).search([
            ("company_id", "=", company.id), ("move_type", "=", "out_invoice"),
            ("state", "=", "posted"), ("amount_residual", ">", 0),
            ("invoice_date_due", "!=", False), ("currency_id", "=", company.currency_id.id),
        ], order="invoice_date_due,id", limit=1)
        self.assertTrue(invoice, "The isolated synthetic validation clone needs an open customer invoice.")
        business_date = invoice.invoice_date_due + timedelta(days=1)
        activity_model = self.env["mail.activity"].with_user(user)
        activities_before = activity_model.search_count([
            ("res_model", "=", "account.move"), ("res_id", "=", invoice.id),
        ])

        preview = studio.preview_collections(proposal["version_id"], fields.Date.to_string(business_date))
        self.assertTrue(preview["items"])
        selected = next(item for item in preview["items"] if item["invoice_id"] == invoice.id)
        self.assertIn("Borrador sin enviar", selected["draft_message"])
        self.assertEqual(selected["activity_summary"], "Seguimiento de cobro pendiente")
        self.assertEqual(activity_model.search_count([
            ("res_model", "=", "account.move"), ("res_id", "=", invoice.id),
        ]), activities_before)
        cancelled = studio.cancel_run(preview["id"])
        self.assertEqual(cancelled["state"], "cancelled")
        self.assertEqual(activity_model.search_count([
            ("res_model", "=", "account.move"), ("res_id", "=", invoice.id),
        ]), activities_before)

    def test_confirm_effects_is_exact_and_idempotent_for_retry(self):
        company, user, studio, proposal = self._published_capability()
        invoice = self.env["account.move"].with_user(user).search([
            ("company_id", "=", company.id), ("move_type", "=", "out_invoice"),
            ("state", "=", "posted"), ("amount_residual", ">", 0),
            ("invoice_date_due", "!=", False), ("currency_id", "=", company.currency_id.id),
        ], order="invoice_date_due,id", limit=1)
        self.assertTrue(invoice, "The isolated synthetic validation clone needs an open customer invoice.")
        business_date = invoice.invoice_date_due + timedelta(days=1)
        preview = studio.preview_collections(proposal["version_id"], fields.Date.to_string(business_date))
        item = next(item for item in preview["items"] if item["invoice_id"] == invoice.id)
        activity_model = self.env["mail.activity"].with_user(user)
        before = activity_model.search_count([("res_model", "=", "account.move"), ("res_id", "=", invoice.id)])

        result = studio.confirm_run(preview["id"], [item["id"]])
        self.assertEqual(result["state"], "completed")
        self.assertEqual(result["verification_state"], "confirmed")
        run = self.env["odoograph.capability.run"].with_user(user).browse(preview["id"])
        self.assertEqual(run.summary_json, {"approved_activity_count": 1, "failed_or_denied_count": 0})
        self.assertEqual(activity_model.search_count([
            ("res_model", "=", "account.move"), ("res_id", "=", invoice.id),
        ]), before + 1)

        retry = studio.confirm_run(preview["id"], [item["id"]])
        self.assertEqual(retry["state"], "completed")
        self.assertEqual(activity_model.search_count([
            ("res_model", "=", "account.move"), ("res_id", "=", invoice.id),
        ]), before + 1)

    def test_preview_cannot_execute_after_its_version_is_retired(self):
        company, user, studio, proposal = self._published_capability()
        invoice = self.env["account.move"].with_user(user).search([
            ("company_id", "=", company.id), ("move_type", "=", "out_invoice"),
            ("state", "=", "posted"), ("amount_residual", ">", 0),
            ("invoice_date_due", "!=", False), ("currency_id", "=", company.currency_id.id),
        ], order="invoice_date_due,id", limit=1)
        self.assertTrue(invoice, "The isolated synthetic validation clone needs an open customer invoice.")
        preview = studio.preview_collections(
            proposal["version_id"], fields.Date.to_string(invoice.invoice_date_due + timedelta(days=1)))
        item = next(row for row in preview["items"] if row["invoice_id"] == invoice.id)

        revision = studio.create_draft_revision(proposal["capability_id"])
        studio.validate_draft(revision["id"])
        studio.approve_version(revision["id"])
        studio.publish_version(revision["id"])
        self.env["odoograph.capability.version"].browse(proposal["version_id"]).with_user(user).action_retire()

        result = studio.confirm_run(preview["id"], [item["id"]])
        self.assertEqual(result["state"], "denied")
        run = self.env["odoograph.capability.run"].with_user(user).browse(preview["id"])
        self.assertEqual(run.summary_json.get("reason"), "version_inactive")
        self.assertFalse(self.env["mail.activity"].with_user(user).search([
            ("res_model", "=", "account.move"), ("res_id", "=", invoice.id),
            ("summary", "=", "Seguimiento de cobro pendiente"),
        ], limit=1))
