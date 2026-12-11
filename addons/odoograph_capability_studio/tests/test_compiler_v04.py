from uuid import uuid4
from copy import deepcopy

from odoo import api
from odoo.tests import TransactionCase, tagged

from ..compiler_core import CompilationError, compile_source, interpret
from ..services.compiler_adapter import OdooReadAdapter
from ..services.type_discovery import discover_types


@tagged("post_install", "-at_install")
class TestCompilerV04(TransactionCase):
    def test_explicit_companies_revoke_and_exclude_shared_records(self):
        company_a = self.env.company
        company_b = self.env["res.company"].search([("id", "!=", company_a.id)], limit=1)
        self.assertTrue(company_b)
        suffix = uuid4().hex
        partner_model = self.env["res.partner"]
        names = ["v04-A-" + suffix, "v04-B-" + suffix, "v04-shared-" + suffix]
        partner_a = partner_model.create({"name": names[0], "company_id": company_a.id, "color": 0})
        partner_b = partner_model.create({"name": names[1], "company_id": company_b.id, "color": 1})
        partner_model.create({"name": names[2], "company_id": False})
        base_user = self.env.ref("base.group_user")
        user = self.env["res.users"].with_context(no_reset_password=True).create({
            "name": "v04 synthetic user", "login": "v04-" + suffix,
            "company_id": company_a.id, "company_ids": [(6, 0, [company_a.id, company_b.id])],
            "group_ids": [(6, 0, [base_user.id])],
        })
        request_env = api.Environment(self.env.cr, user.id,
                                      {"allowed_company_ids": [company_a.id]})
        adapter = OdooReadAdapter(request_env)
        discovery = discover_types(request_env, ["res.partner"])
        name_type = discovery["models"][0]["fields"]["name"]["type"]
        self.assertTrue(discovery["models"][0]["fields"]["name"]["capabilities"]["filter"])
        if isinstance(name_type, dict) and name_type.get("kind") == "Optional":
            name_type = name_type["of"]
        source = {"source_version": "1.1", "nodes": [
            {"id": "query", "primitive": "query.records", "primitive_version": "1.0",
             "bindings": {}, "parameters": {"model": "res.partner",
                 "company_scope": "explicit_allowed_companies",
                 "company_ids": [company_b.id, company_a.id], "fields": ["name"],
                 "domain": {"op": "in", "field": "name", "value": {"type": {
                     "kind": "List", "of": name_type, "max_items": 3}, "value": names}},
                 "limit": 10}},
            {"id": "table", "primitive": "render.table", "primitive_version": "1.0",
             "bindings": {"records": {"node": "query", "port": "records"}},
             "parameters": {"title": "Synthetic scope", "columns": [
                 {"field": "name", "label": "Name"}]}}],
            "outputs": [{"node": "table", "port": "table"}]}
        ir = compile_source(source, adapter)
        self.assertEqual(ir["nodes"][0]["parameters"]["company_ids"],
                         sorted([company_a.id, company_b.id]))
        rows = interpret(source, ir, adapter)["outputs"][0]["value"]["rows"]
        self.assertEqual({row["name"] for row in rows}, set(names[:2]))
        email_type = discovery["models"][0]["fields"]["email"]["type"]
        email_base = email_type["of"] if isinstance(email_type, dict) and email_type.get("kind") == "Optional" else email_type
        timestamps = sorted({partner.create_date.isoformat() + "Z" for partner in partner_a | partner_b})
        for field, operator, value_type, value, expected_names in (
            ("email", "eq", email_type, None, set(names[:2])),
            ("email", "ne", email_type, None, set()),
            ("email", "not_in", {"kind": "List", "of": email_base, "max_items": 1},
             ["absent@example.invalid"], set(names[:2])),
            ("color", "ne", "Int", 0, {names[1]}),
            ("create_date", "not_in", {"kind": "List", "of": "DateTime", "max_items": 2},
             timestamps, set()),
        ):
            checked = deepcopy(source)
            query = checked["nodes"][0]["parameters"]
            query["fields"].append(field)
            query["domain"] = {"op": "and", "args": [query["domain"], {
                "op": operator, "field": field, "value": {"type": value_type, "value": value}}]}
            checked_ir = compile_source(checked, adapter)
            checked_rows = interpret(checked, checked_ir, adapter)["outputs"][0]["value"]["rows"]
            self.assertEqual({row["name"] for row in checked_rows}, expected_names)
        bounded = deepcopy(source)
        bounded["nodes"][0]["parameters"]["limit"] = 1
        bounded_ir = compile_source(bounded, adapter)
        self.assertEqual(len(interpret(bounded, bounded_ir, adapter)["outputs"][0]["value"]["rows"]), 1)
        self.assertEqual(ir["derived_effects"], [])
        user.write({"company_ids": [(6, 0, [company_a.id])]})
        revoked = OdooReadAdapter(api.Environment(self.env.cr, user.id,
                                                   {"allowed_company_ids": [company_a.id]}))
        with self.assertRaises(CompilationError):
            interpret(source, ir, revoked)
        only_a = deepcopy(source)
        only_a["nodes"][0]["parameters"]["company_ids"] = [company_a.id]
        self.assertEqual(interpret(only_a, compile_source(only_a, revoked), revoked)["outputs"][0]["value"]["rows"],
                         [{"name": names[0]}])
        user_b = self.env["res.users"].with_context(no_reset_password=True).create({
            "name": "v04 synthetic B user", "login": "v04-B-" + suffix,
            "company_id": company_b.id, "company_ids": [(6, 0, [company_b.id])],
            "group_ids": [(6, 0, [base_user.id])],
        })
        adapter_b = OdooReadAdapter(api.Environment(self.env.cr, user_b.id,
                                                    {"allowed_company_ids": [company_b.id]}))
        only_b = deepcopy(source)
        only_b["nodes"][0]["parameters"]["company_ids"] = [company_b.id]
        self.assertEqual(interpret(only_b, compile_source(only_b, adapter_b), adapter_b)["outputs"][0]["value"]["rows"],
                         [{"name": names[1]}])
        with self.assertRaises(CompilationError):
            compile_source(source, adapter_b)
