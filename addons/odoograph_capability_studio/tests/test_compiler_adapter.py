from datetime import datetime, timedelta, timezone
from uuid import uuid4

from odoo.tests import TransactionCase, tagged

from ..compiler_core import compile_source, interpret
from ..services.compiler_adapter import OdooReadAdapter


@tagged("post_install", "-at_install")
class TestCapabilityCompilerOdooAdapter(TransactionCase):
    def test_inventory_and_crm_contracts_run_with_synthetic_records(self):
        company = self.env.company
        suffix = uuid4().hex

        template = self.env["product.template"].create({
            "name": "Synthetic compiler stock " + suffix,
            "is_storable": True,
            "company_id": company.id,
        })
        product = template.product_variant_id
        warehouse = self.env["stock.warehouse"].search([("company_id", "=", company.id)], limit=1)
        self.assertTrue(warehouse.lot_stock_id)
        quant = self.env["stock.quant"].create({
            "product_id": product.id,
            "location_id": warehouse.lot_stock_id.id,
            "quantity": 3.0,
            "reserved_quantity": 1.0,
        })

        other_company = self.env["res.company"].search([("id", "!=", company.id)], limit=1)
        self.assertTrue(other_company, "the validation database must provide a second synthetic company")
        other_warehouse = self.env["stock.warehouse"].search([("company_id", "=", other_company.id)], limit=1)
        if not other_warehouse:
            other_warehouse = self.env["stock.warehouse"].create({
                "name": "Synthetic other-company warehouse " + suffix,
                "code": "T" + suffix[:4].upper(),
                "company_id": other_company.id,
            })
        self.assertTrue(other_warehouse.lot_stock_id)
        other_template = self.env["product.template"].create({
            "name": "Synthetic other-company stock " + suffix,
            "is_storable": True,
            "company_id": other_company.id,
        })
        other_product = other_template.product_variant_id
        self.env["stock.quant"].create({
            "product_id": other_product.id,
            "location_id": other_warehouse.lot_stock_id.id,
            "quantity": 2.0,
            "reserved_quantity": 0.0,
        })

        lead = self.env["crm.lead"].create({
            "name": "Synthetic compiler stalled opportunity " + suffix,
            "type": "opportunity",
            "active": True,
            "probability": 35.0,
            "company_id": company.id,
        })
        other_lead = self.env["crm.lead"].create({
            "name": "Synthetic other-company opportunity " + suffix,
            "type": "opportunity",
            "active": True,
            "probability": 25.0,
            "company_id": other_company.id,
        })

        adapter = OdooReadAdapter(self.env)
        stock_spec = adapter.resolve_model("stock.quant")
        crm_spec = adapter.resolve_model("crm.lead")
        self.assertTrue(stock_spec and stock_spec.readable)
        self.assertTrue(crm_spec and crm_spec.readable)
        self.assertEqual(stock_spec.fields["quantity"].type["kind"], "Decimal")
        self.assertEqual(crm_spec.fields["probability"].type["kind"], "Decimal")

        quantity_type = stock_spec.fields["quantity"].type
        inventory_source = {
            "source_version": "1.0",
            "nodes": [
                {"id": "query_quants", "primitive": "query.records", "primitive_version": "1.0",
                 "bindings": {}, "parameters": {
                     "model": "stock.quant", "company_scope": "active_company",
                     "fields": ["product_id", "location_id", "quantity", "reserved_quantity"],
                     "domain": {"op": "gt", "field": "quantity",
                                "value": {"type": quantity_type, "value": "0.00"}},
                     "limit": 500,
                 }},
                {"id": "low_stock", "primitive": "filter.compare", "primitive_version": "1.0",
                 "bindings": {"records": {"node": "query_quants", "port": "records"}},
                 "parameters": {"predicate": {"op": "lte", "field": "quantity",
                                "value": {"type": quantity_type, "value": "5.00"}}}},
                {"id": "rank_stock", "primitive": "rank.by", "primitive_version": "1.0",
                 "bindings": {"records": {"node": "low_stock", "port": "records"}},
                 "parameters": {"keys": [{"field": "quantity", "direction": "asc"}]}},
                {"id": "render_stock", "primitive": "render.table", "primitive_version": "1.0",
                 "bindings": {"records": {"node": "rank_stock", "port": "records"}},
                 "parameters": {"title": "Synthetic low stock candidates", "columns": [
                     {"field": "product_id", "label": "Product ID"},
                     {"field": "quantity", "label": "On hand"}]}},
                {"id": "sum_low_stock", "primitive": "aggregate.sum", "primitive_version": "1.0",
                 "bindings": {"records": {"node": "low_stock", "port": "records"}},
                 "parameters": {"field": "quantity"}},
                {"id": "render_total", "primitive": "render.metric", "primitive_version": "1.0",
                 "bindings": {"value": {"node": "sum_low_stock", "port": "value"}},
                 "parameters": {"label": "Total on hand in candidates", "unit": "units"}},
            ],
            "outputs": [{"node": "render_stock", "port": "table"},
                        {"node": "render_total", "port": "metric"}],
        }
        inventory_ir = compile_source(inventory_source, adapter)
        inventory_result = interpret(inventory_source, inventory_ir, adapter)
        stock_rows = inventory_result["outputs"][0]["value"]["rows"]
        inventory_total = inventory_result["outputs"][1]["value"]["value"]
        self.assertIn(product.id, [row["product_id"] for row in stock_rows])
        self.assertNotIn(other_product.id, [row["product_id"] for row in stock_rows])
        self.assertIsInstance(inventory_total, str)
        self.assertEqual(quant.company_id, company)
        self.assertEqual(inventory_ir["derived_effects"], [])

        cutoff = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat().replace("+00:00", "Z")
        probability_type = crm_spec.fields["probability"].type
        crm_source = {
            "source_version": "1.0",
            "nodes": [
                {"id": "query_opportunities", "primitive": "query.records", "primitive_version": "1.0",
                 "bindings": {}, "parameters": {
                     "model": "crm.lead", "company_scope": "active_company",
                     "fields": ["name", "probability", "write_date", "stage_id"],
                     "domain": {"op": "and", "args": [
                         {"op": "eq", "field": "type",
                          "value": {"type": {"kind": "Enum", "values": ["lead", "opportunity"]}, "value": "opportunity"}},
                         {"op": "eq", "field": "active", "value": {"type": "Bool", "value": True}},
                     ]},
                     "limit": 500,
                 }},
                {"id": "stalled", "primitive": "filter.compare", "primitive_version": "1.0",
                 "bindings": {"records": {"node": "query_opportunities", "port": "records"}},
                 "parameters": {"predicate": {"op": "and", "args": [
                     {"op": "lt", "field": "write_date", "value": {"type": "DateTime", "value": cutoff}},
                     {"op": "lt", "field": "probability",
                      "value": {"type": probability_type, "value": "100.00"}},
                 ]}}},
                {"id": "rank_opportunities", "primitive": "rank.by", "primitive_version": "1.0",
                 "bindings": {"records": {"node": "stalled", "port": "records"}},
                 "parameters": {"keys": [{"field": "write_date", "direction": "asc"}]}},
                {"id": "render_opportunities", "primitive": "render.table", "primitive_version": "1.0",
                 "bindings": {"records": {"node": "rank_opportunities", "port": "records"}},
                 "parameters": {"title": "Synthetic stalled opportunities", "columns": [
                     {"field": "name", "label": "Opportunity"},
                     {"field": "write_date", "label": "Last changed"}]}},
            ],
            "outputs": [{"node": "render_opportunities", "port": "table"}],
        }
        crm_ir = compile_source(crm_source, adapter)
        crm_result = interpret(crm_source, crm_ir, adapter)
        opportunity_names = [row["name"] for row in crm_result["outputs"][0]["value"]["rows"]]
        self.assertIn(lead.name, opportunity_names)
        self.assertNotIn(other_lead.name, opportunity_names)
        self.assertEqual(crm_ir["derived_effects"], [])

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
