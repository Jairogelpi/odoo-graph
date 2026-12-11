from uuid import uuid4

from odoo.tests import TransactionCase, tagged

from ..compiler_core import compile_source, interpret
from ..services.compiler_adapter import OdooReadAdapter


@tagged("post_install", "-at_install")
class TestCapabilityCompilerOdooAdapter(TransactionCase):
    def test_synthetic_company_scoped_read_uses_the_generic_interpreter(self):
        company = self.env.company
        name = "Synthetic compiler adapter " + uuid4().hex
        partner = self.env["res.partner"].create({"name": name, "company_id": company.id})
        adapter = OdooReadAdapter(self.env)
        partner_spec = adapter.resolve_model("res.partner")
        self.assertTrue(partner_spec and partner_spec.readable)
        name_type = partner_spec.fields["name"].type
        if isinstance(name_type, dict) and name_type.get("kind") == "Optional":
            name_type = name_type["of"]
        source = {
            "source_version": "1.0",
            "nodes": [
                {"id": "query_partner", "primitive": "query.records", "primitive_version": "1.0",
                 "bindings": {}, "parameters": {
                     "model": "res.partner", "company_scope": "active_company", "fields": ["name"],
                     "domain": {"op": "eq", "field": "name",
                                "value": {"type": name_type, "value": name}},
                     "limit": 10,
                 }},
                {"id": "table", "primitive": "render.table", "primitive_version": "1.0",
                 "bindings": {"records": {"node": "query_partner", "port": "records"}},
                 "parameters": {"title": "Synthetic adapter witness",
                                "columns": [{"field": "name", "label": "Partner"}]}},
            ],
            "outputs": [{"node": "table", "port": "table"}],
        }
        ir = compile_source(source, adapter)
        result = interpret(source, ir, adapter)
        rows = result["outputs"][0]["value"]["rows"]
        self.assertEqual(rows, [{"name": name}])
        self.assertEqual(partner.company_id, company)
