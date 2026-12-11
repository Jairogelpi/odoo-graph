from copy import deepcopy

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
