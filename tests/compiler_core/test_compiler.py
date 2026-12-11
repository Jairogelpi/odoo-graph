import json
import unittest
from copy import deepcopy
from pathlib import Path

from compiler_core import (
    CompilationError, CompilerPolicy, FieldSpec, ModelSpec, compile_source, interpret, load_source,
)
from compiler_core.canonical import digest
from compiler_core.interpreter import _matches

try:
    import jsonschema
except ImportError:
    jsonschema = None

ROOT = Path(__file__).resolve().parents[2]
EXAMPLES = ROOT / "specs" / "005-capability-compiler-v03" / "examples"


class SyntheticAdapter:
    def __init__(self, blocked=()):
        self.blocked = set(blocked)
        self.models = {
            "account.move": ModelSpec("account.move", {
                "name": FieldSpec({"kind": "String", "max_length": 120}, "account.move.name" not in self.blocked),
                "state": FieldSpec({"kind": "Enum", "values": ["draft", "posted", "cancel"]}),
                "move_type": FieldSpec({"kind": "Enum", "values": ["out_invoice", "out_refund"]}),
                "invoice_date_due": FieldSpec({"kind": "Optional", "of": "Date"}),
                "amount_residual": FieldSpec({"kind": "Currency", "code": "EUR", "precision": 18, "scale": 2}),
                "company_id": FieldSpec("Int"),
            }),
            "stock.quant": ModelSpec("stock.quant", {
                "product_id": FieldSpec({"kind": "RecordRef", "model": "product.product"}),
                "location_id": FieldSpec({"kind": "RecordRef", "model": "stock.location"}),
                "quantity": FieldSpec({"kind": "Decimal", "precision": 16, "scale": 2}),
                "reserved_quantity": FieldSpec({"kind": "Decimal", "precision": 16, "scale": 2}),
                "company_id": FieldSpec("Int"),
            }),
            "crm.lead": ModelSpec("crm.lead", {
                "name": FieldSpec({"kind": "String", "max_length": 120}),
                "type": FieldSpec({"kind": "Enum", "values": ["lead", "opportunity"]}),
                "active": FieldSpec("Bool"),
                "probability": FieldSpec({"kind": "Decimal", "precision": 16, "scale": 2}),
                "write_date": FieldSpec({"kind": "Optional", "of": "DateTime"}),
                "stage_id": FieldSpec({"kind": "Optional", "of": {"kind": "RecordRef", "model": "crm.stage"}}),
                "company_id": FieldSpec("Int"),
            }),
        }
        self.fingerprint = digest({
            model_name: {name: {"type": spec.type, "readable": spec.readable}
                         for name, spec in model.fields.items()}
            for model_name, model in self.models.items()
        })
        self.rows = [
            {"id": 9, "name": "INV/009", "state": "posted", "move_type": "out_invoice",
             "invoice_date_due": "2026-03-01", "amount_residual": "80.00", "company_id": 1},
            {"id": 1, "name": "INV/001", "state": "posted", "move_type": "out_invoice",
             "invoice_date_due": "2026-02-01", "amount_residual": "80.00", "company_id": 1},
            {"id": 2, "name": "INV/002", "state": "posted", "move_type": "out_invoice",
             "invoice_date_due": "2026-02-01", "amount_residual": "80.00", "company_id": 1},
            {"id": 7, "name": "INV/007", "state": "posted", "move_type": "out_invoice",
             "invoice_date_due": None, "amount_residual": "120.00", "company_id": 1},
            {"id": 4, "name": "INV/004", "state": "draft", "move_type": "out_invoice",
             "invoice_date_due": "2026-01-01", "amount_residual": "999.00", "company_id": 1},
            {"id": 5, "name": "INV/005", "state": "posted", "move_type": "out_invoice",
             "invoice_date_due": "2026-04-01", "amount_residual": "0.00", "company_id": 1},
            {"id": 6, "name": "INV/006", "state": "posted", "move_type": "out_invoice",
             "invoice_date_due": "2026-05-01", "amount_residual": "90.00", "company_id": 2},
        ]
        self.rows_by_model = {
            "account.move": self.rows,
            "stock.quant": [
                {"id": 101, "product_id": 501, "location_id": 21, "quantity": "3.00", "reserved_quantity": "1.00", "company_id": 1},
                {"id": 102, "product_id": 502, "location_id": 21, "quantity": "5.00", "reserved_quantity": "4.00", "company_id": 1},
                {"id": 103, "product_id": 503, "location_id": 21, "quantity": "7.00", "reserved_quantity": "0.00", "company_id": 1},
                {"id": 104, "product_id": 504, "location_id": 21, "quantity": "0.00", "reserved_quantity": "0.00", "company_id": 1},
                {"id": 105, "product_id": 505, "location_id": 22, "quantity": "2.00", "reserved_quantity": "0.00", "company_id": 2},
            ],
            "crm.lead": [
                {"id": 201, "name": "Synthetic stalled opportunity", "type": "opportunity", "active": True,
                 "probability": "35.00", "write_date": "2026-01-10T00:00:00Z", "stage_id": 3, "company_id": 1},
                {"id": 202, "name": "Synthetic recent opportunity", "type": "opportunity", "active": True,
                 "probability": "50.00", "write_date": "2026-11-10T00:00:00Z", "stage_id": 3, "company_id": 1},
                {"id": 203, "name": "Synthetic lead", "type": "lead", "active": True,
                 "probability": "20.00", "write_date": "2026-01-01T00:00:00Z", "stage_id": 2, "company_id": 1},
                {"id": 204, "name": "Synthetic won opportunity", "type": "opportunity", "active": True,
                 "probability": "100.00", "write_date": "2026-01-01T00:00:00Z", "stage_id": 4, "company_id": 1},
                {"id": 205, "name": "Synthetic other-company opportunity", "type": "opportunity", "active": True,
                 "probability": "25.00", "write_date": "2026-01-01T00:00:00Z", "stage_id": 3, "company_id": 2},
            ],
        }

    def resolve_model(self, name):
        return self.models.get(name)

    def query_records(self, model, domain, fields, limit):
        records = [row for row in self.rows_by_model[model] if _matches(domain, row)]
        if "company_id" in self.models[model].fields:
            records = [row for row in records if row.get("company_id") == 1]
        return [{field: row.get(field) for field in fields} for row in records[:limit]]


class CompilerTests(unittest.TestCase):
    def setUp(self):
        self.adapter = SyntheticAdapter()
        self.source = json.loads((EXAMPLES / "collections_source.json").read_text(encoding="utf-8"))

    def scenario_source(self, name):
        return json.loads((EXAMPLES / f"{name}_source.json").read_text(encoding="utf-8"))

    def compile(self, source=None, adapter=None):
        return compile_source(self.source if source is None else source, adapter or self.adapter)

    def test_collections_pipeline_runs_through_one_generic_interpreter(self):
        ir = self.compile()
        result = interpret(self.source, ir, self.adapter)
        table = result["outputs"][0]["value"]
        self.assertEqual(table["kind"], "table")
        self.assertEqual([row["name"] for row in table["rows"]], ["INV/001", "INV/002", "INV/009"])
        self.assertEqual(ir["derived_effects"], [])
        self.assertEqual(ir["execution_order"], ["query_invoices", "positive_balance", "rank_invoices", "render_results"])
        self.assertEqual(ir["nodes"][0]["permissions"][0]["model"], "account.move")

    def test_inventory_contract_runs_without_a_scenario_executor_or_writes(self):
        source = self.scenario_source("inventory")
        ir = self.compile(source)
        result = interpret(source, ir, self.adapter)
        table, metric, total_quantity = [item["value"] for item in result["outputs"]]
        self.assertEqual([row["quantity"] for row in table["rows"]], ["3.00", "5.00"])
        self.assertEqual(metric["value"], 2)
        self.assertEqual(total_quantity["value"], "8.00")
        self.assertEqual(ir["derived_effects"], [])
        self.assertEqual({node["primitive"] for node in ir["nodes"]}, {
            "query.records", "filter.compare", "aggregate.count", "aggregate.sum", "rank.by", "render.table", "render.metric"})

    def test_crm_contract_runs_without_a_scenario_executor_or_writes(self):
        source = self.scenario_source("crm")
        ir = self.compile(source)
        result = interpret(source, ir, self.adapter)
        table, metric = [item["value"] for item in result["outputs"]]
        self.assertEqual([row["name"] for row in table["rows"]], ["Synthetic stalled opportunity"])
        self.assertEqual(metric["value"], 1)
        self.assertEqual(ir["derived_effects"], [])
        self.assertEqual({node["primitive"] for node in ir["nodes"]}, {
            "query.records", "filter.compare", "aggregate.count", "rank.by", "render.table", "render.metric"})

    @unittest.skipIf(jsonschema is None, "jsonschema is installed in CI for schema conformance")
    def test_source_and_compiled_ir_conform_to_closed_json_schemas(self):
        schema_dir = ROOT / "specs" / "005-capability-compiler-v03"
        source_schema = json.loads((schema_dir / "source-v1.schema.json").read_text(encoding="utf-8"))
        ir_schema = json.loads((ROOT / "specs" / "006-capability-compiler-v04" / "ir-v1.1.schema.json").read_text(encoding="utf-8"))
        jsonschema.Draft202012Validator.check_schema(source_schema)
        jsonschema.Draft202012Validator.check_schema(ir_schema)
        jsonschema.Draft202012Validator(source_schema).validate(self.source)
        jsonschema.Draft202012Validator(ir_schema).validate(self.compile())
        for scenario_path in sorted(EXAMPLES.glob("*_source.json")):
            scenario = json.loads(scenario_path.read_text(encoding="utf-8"))
            jsonschema.Draft202012Validator(source_schema).validate(scenario)
            jsonschema.Draft202012Validator(ir_schema).validate(self.compile(scenario))
        with self.assertRaises(jsonschema.ValidationError):
            jsonschema.Draft202012Validator(source_schema).validate(
                json.loads((EXAMPLES / "invalid" / "effect_expansion.json").read_text(encoding="utf-8")))

    def test_pipeline_can_count_sum_and_render_metrics(self):
        query = deepcopy(next(node for node in self.source["nodes"] if node["id"] == "query_invoices"))
        source = {
            "source_version": "1.0",
            "nodes": [query,
                {"id": "count_rows", "primitive": "aggregate.count", "primitive_version": "1.0",
                 "bindings": {"records": {"node": "query_invoices", "port": "records"}}, "parameters": {}},
                {"id": "render_count", "primitive": "render.metric", "primitive_version": "1.0",
                 "bindings": {"value": {"node": "count_rows", "port": "value"}},
                 "parameters": {"label": "Invoice count", "unit": "items"}},
                {"id": "sum_balance", "primitive": "aggregate.sum", "primitive_version": "1.0",
                 "bindings": {"records": {"node": "query_invoices", "port": "records"}},
                 "parameters": {"field": "amount_residual"}},
                {"id": "render_sum", "primitive": "render.metric", "primitive_version": "1.0",
                 "bindings": {"value": {"node": "sum_balance", "port": "value"}},
                 "parameters": {"label": "Open balance", "unit": "EUR"}},
            ],
            "outputs": [{"node": "render_count", "port": "metric"},
                        {"node": "render_sum", "port": "metric"}],
        }
        ir = self.compile(source)
        result = interpret(source, ir, self.adapter)
        self.assertEqual([item["value"]["value"] for item in result["outputs"]], [4, "240.00"])

    def test_compilation_is_stable_across_whitespace_and_node_order(self):
        ir = self.compile()
        reversed_source = deepcopy(self.source)
        reversed_source["nodes"].reverse()
        self.assertEqual(ir["ir_digest"], self.compile(reversed_source)["ir_digest"])
        text = json.dumps(self.source, indent=4, ensure_ascii=False)
        self.assertEqual(ir["ir_digest"], self.compile(text)["ir_digest"])

    def test_inventory_and_crm_contract_digests_are_deterministic(self):
        for scenario_name in ("inventory", "crm"):
            with self.subTest(scenario=scenario_name):
                source = self.scenario_source(scenario_name)
                expected = self.compile(source)["ir_digest"]
                reordered = deepcopy(source)
                reordered["nodes"].reverse()
                self.assertEqual(expected, self.compile(reordered)["ir_digest"])

    def test_graph_cycle_is_rejected(self):
        source = deepcopy(self.source)
        rank = next(node for node in source["nodes"] if node["id"] == "rank_invoices")
        filter_node = next(node for node in source["nodes"] if node["id"] == "positive_balance")
        rank["bindings"]["records"] = {"node": "positive_balance", "port": "records"}
        filter_node["bindings"]["records"] = {"node": "rank_invoices", "port": "records"}
        with self.assertRaises(CompilationError) as caught:
            self.compile(source)
        self.assertEqual(caught.exception.diagnostics[0].code, "graph.cycle")

    def test_typed_enum_membership_and_decimal_canonicalization(self):
        source = deepcopy(self.source)
        query = next(node for node in source["nodes"] if node["id"] == "query_invoices")
        original_domain = query["parameters"]["domain"]["args"]
        query["parameters"]["domain"] = {"op": "and", "args": [
            {"op": "in", "field": "state",
             "value": {"type": {"kind": "List", "of": {"kind": "Enum", "values": ["posted"]},
                                "max_items": 2}, "value": ["posted"]}},
            original_domain[1], original_domain[2],
        ]}
        compiled = self.compile(source)
        filtered = interpret(source, compiled, self.adapter)
        self.assertEqual(len(filtered["outputs"][0]["value"]["rows"]), 3)
        source_a, source_b = deepcopy(self.source), deepcopy(self.source)
        source_a["nodes"][2]["parameters"]["predicate"]["value"]["value"] = "0"
        source_b["nodes"][2]["parameters"]["predicate"]["value"]["value"] = "0.0"
        self.assertEqual(self.compile(source_a)["ir_digest"], self.compile(source_b)["ir_digest"])

    def test_policy_cannot_raise_hard_resource_ceilings(self):
        with self.assertRaises(ValueError):
            CompilerPolicy(max_nodes=129)

    def test_invalid_conformance_examples_are_rejected(self):
        for path in sorted((EXAMPLES / "invalid").glob("*.json")):
            with self.subTest(example=path.name):
                with self.assertRaises(CompilationError):
                    self.compile(json.loads(path.read_text(encoding="utf-8")))

    def test_duplicate_json_keys_are_rejected(self):
        with self.assertRaises(CompilationError) as caught:
            load_source('{"source_version":"1.0","source_version":"1.0"}')
        self.assertEqual(caught.exception.diagnostics[0].code, "source.duplicate_key")

    def test_source_limits_are_enforced(self):
        with self.assertRaises(CompilationError):
            load_source(" " * 1_048_577)
        with self.assertRaises(CompilationError):
            load_source("{" + '"a":' * 40 + "null" + "}" * 40)

    def test_unknown_keys_and_effect_declarations_are_rejected(self):
        source = deepcopy(self.source)
        source["nodes"][2]["effects"] = [{"kind": "none"}]
        with self.assertRaises(CompilationError):
            self.compile(source)

    def test_user_cannot_register_a_primitive_or_choose_a_method(self):
        source = deepcopy(self.source)
        source["nodes"][0]["primitive"] = "act.create_payment"
        with self.assertRaises(CompilationError):
            self.compile(source)

    def test_fields_must_be_live_and_readable(self):
        with self.assertRaises(CompilationError):
            self.compile(adapter=SyntheticAdapter(blocked={"account.move.name"}))
        source = deepcopy(self.source)
        next(node for node in source["nodes"] if node["id"] == "query_invoices")["parameters"]["fields"].append("partner_id.name")
        with self.assertRaises(CompilationError):
            self.compile(source)

    def test_nonexistent_ports_and_incompatible_types_are_rejected(self):
        source = json.loads((EXAMPLES / "invalid" / "unbound_port.json").read_text(encoding="utf-8"))
        with self.assertRaises(CompilationError):
            self.compile(source)
        source = deepcopy(self.source)
        filter_node = source["nodes"][1]
        filter_node["primitive"] = "filter.compare"
        filter_node["parameters"] = {"predicate": {
            "op": "gt", "field": "amount_residual",
            "value": {"type": "Date", "value": "2026-01-01"}}}
        filter_node["bindings"] = {"records": {"node": "query_invoices", "port": "records"}}
        with self.assertRaises(CompilationError):
            self.compile(source)

    def test_query_bounds_and_cost_are_enforced(self):
        source = deepcopy(self.source)
        next(node for node in source["nodes"] if node["id"] == "query_invoices")["parameters"]["limit"] = 501
        with self.assertRaises(CompilationError):
            self.compile(source)

    def test_runtime_rejects_modified_ir_and_stale_metadata(self):
        ir = self.compile()
        tampered = deepcopy(ir)
        tampered["total_cost"] += 1
        with self.assertRaises(CompilationError):
            interpret(self.source, tampered, self.adapter)
        other = SyntheticAdapter()
        other.fingerprint = "sha256:" + "0" * 64
        with self.assertRaises(CompilationError):
            interpret(self.source, ir, other)

    def test_adapters_cannot_return_unrequested_fields(self):
        ir = self.compile()

        class BadAdapter(SyntheticAdapter):
            def query_records(self, model, domain, fields, limit):
                return [{"id": 1, "unrequested_secret": "hidden"}]

        with self.assertRaises(CompilationError):
            interpret(self.source, ir, BadAdapter())

    def test_markup_is_returned_as_data_and_never_evaluated(self):
        source = deepcopy(self.source)
        source["nodes"][0]["parameters"]["title"] = "<script>alert(1)</script>"
        ir = self.compile(source)
        result = interpret(source, ir, self.adapter)
        self.assertEqual(result["outputs"][0]["value"]["title"], "<script>alert(1)</script>")
        self.assertNotIn("code", ir)


if __name__ == "__main__":
    unittest.main()
