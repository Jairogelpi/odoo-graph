import json
import unittest
from copy import deepcopy
from pathlib import Path

from compiler_core import CompilationError, FieldSpec, ModelSpec, compile_source, interpret
from compiler_core.canonical import digest
from compiler_core.compiler import field_capabilities
from compiler_core.interpreter import _matches

try:
    import jsonschema
except ImportError:
    jsonschema = None


ROOT = Path(__file__).resolve().parents[2]
ENUM = {"kind": "Enum", "values": ["draft", "sent", "purchase"]}


class ScopedAdapter:
    def __init__(self):
        self.allowed = {1, 2}
        self.models = {"purchase.order": ModelSpec("purchase.order", {
            "name": FieldSpec({"kind": "String", "max_length": 80}),
            "state": FieldSpec({"kind": "Optional", "of": ENUM}),
            "company_id": FieldSpec({"kind": "RecordRef", "model": "res.company"}),
        })}
        self.rows = [{"id": 1, "name": "A", "state": "draft", "company_id": 1},
                     {"id": 2, "name": "B", "state": "sent", "company_id": 2},
                     {"id": 3, "name": "shared", "state": "draft", "company_id": None},
                     {"id": 4, "name": "outside", "state": "draft", "company_id": 3}]

    def resolve_model(self, name):
        return self.models.get(name)

    def resolve_company_scope(self, ids):
        if not set(ids).issubset(self.allowed):
            raise CompilationError("permission.company_scope", "$.company_ids", "scope denied")
        return sorted(ids)

    def fingerprint_for_scope(self, names, scopes):
        for ids in scopes:
            self.resolve_company_scope(ids)
        return digest({"names": names, "scopes": scopes, "allowed": sorted(self.allowed)})

    def query_records(self, model, domain, fields, limit, company_ids):
        rows = [r for r in self.rows if r["company_id"] in company_ids and _matches(domain, r)]
        return [{field: row.get(field) for field in fields} for row in rows[:limit]]


def source(ids=(1, 2), op="in", values=("draft", "sent")):
    return {"source_version": "1.1", "nodes": [
        {"id": "query", "primitive": "query.records", "primitive_version": "1.0", "bindings": {},
         "parameters": {"model": "purchase.order", "company_scope": "explicit_allowed_companies",
                        "company_ids": list(ids), "fields": ["name", "state"], "limit": 500,
                        "domain": {"op": op, "field": "state", "value": {"type": {
                            "kind": "List", "of": {"kind": "Enum", "values": list(values)},
                            "max_items": 3}, "value": list(values)}}}},
        {"id": "render", "primitive": "render.table", "primitive_version": "1.0",
         "bindings": {"records": {"node": "query", "port": "records"}},
         "parameters": {"title": "Candidates", "columns": [{"field": "name", "label": "Name"}]}}],
        "outputs": [{"node": "render", "port": "table"}]}


class V04Tests(unittest.TestCase):
    def test_invalid_version_and_company_scope_return_diagnostics(self):
        for invalid in ([], {}):
            document = source()
            document["source_version"] = invalid
            with self.assertRaises(CompilationError) as denied:
                compile_source(document, ScopedAdapter())
            self.assertEqual(denied.exception.diagnostics[0].code, "source.version")
            document = source()
            parameters = document["nodes"][0]["parameters"]
            del parameters["company_ids"]
            parameters["company_scope"] = invalid
            with self.assertRaises(CompilationError) as denied:
                compile_source(document, ScopedAdapter())
            self.assertEqual(denied.exception.diagnostics[0].code, "permission.company_scope")

    def test_multi_company_scope_is_exact_and_global(self):
        adapter = ScopedAdapter()
        document = source()
        ir = compile_source(document, adapter)
        rows = interpret(document, ir, adapter)["outputs"][0]["value"]["rows"]
        self.assertEqual(rows, [{"name": "A"}, {"name": "B"}])
        self.assertEqual(ir["nodes"][0]["parameters"]["company_ids"], [1, 2])
        self.assertEqual(ir["derived_effects"], [])
        self.assertEqual(ir["nodes"][0]["parameters"]["limit"], 500)
        self.assertEqual(ir["ir_digest"], compile_source(document, adapter)["ir_digest"])

    def test_scope_revocation_and_unauthorized_company_deny_whole_request(self):
        adapter = ScopedAdapter()
        document = source()
        ir = compile_source(document, adapter)
        adapter.allowed = {1}
        with self.assertRaises(CompilationError):
            interpret(document, ir, adapter)
        with self.assertRaises(CompilationError):
            compile_source(document, adapter)

    def test_company_less_model_and_monetary_field_are_rejected(self):
        adapter = ScopedAdapter()
        adapter.models["purchase.order"].fields.pop("company_id")
        with self.assertRaises(CompilationError):
            compile_source(source(), adapter)
        adapter = ScopedAdapter()
        adapter.models["purchase.order"].fields["amount_total"] = FieldSpec(
            {"kind": "Currency", "code": "EUR", "precision": 18, "scale": 2})
        document = source()
        document["nodes"][0]["parameters"]["fields"].append("amount_total")
        with self.assertRaises(CompilationError):
            compile_source(document, adapter)

    def test_membership_and_null_semantics(self):
        adapter = ScopedAdapter()
        document = source(op="not_in", values=("purchase",))
        ir = compile_source(document, adapter)
        self.assertEqual([r["name"] for r in interpret(document, ir, adapter)["outputs"][0]["value"]["rows"]], ["A", "B"])
        for op, expected in (("in", False), ("not_in", True)):
            expr = {"op": op, "field": "state", "value": {"type": {"kind": "List", "of": ENUM, "max_items": 3}, "value": []}}
            self.assertEqual(_matches(expr, {"state": None}), expected)
        for op, expected in (("eq", True), ("ne", False)):
            expr = {"op": op, "field": "state", "value": {"type": {"kind": "Optional", "of": ENUM}, "value": None}}
            self.assertEqual(_matches(expr, {"state": None}), expected)
        self.assertEqual(_matches({"op": "not_in", "field": "state", "value": {"type": {"kind": "List", "of": ENUM, "max_items": 3}, "value": []}}, {"state": "draft"}), True)

    def test_empty_lists_and_null_predicates_compile_consistently(self):
        adapter = ScopedAdapter()
        for op, expected in (("in", []), ("not_in", ["A", "B"])):
            document = source(op=op)
            document["nodes"][0]["parameters"]["domain"]["value"]["value"] = []
            ir = compile_source(document, adapter)
            rows = interpret(document, ir, adapter)["outputs"][0]["value"]["rows"]
            self.assertEqual([row["name"] for row in rows], expected)
        for op, expected in (("eq", []), ("ne", ["A", "B"])):
            document = source()
            document["nodes"][0]["parameters"]["domain"] = {
                "op": op, "field": "state", "value": {"type": {"kind": "Optional", "of": ENUM}, "value": None}}
            ir = compile_source(document, adapter)
            rows = interpret(document, ir, adapter)["outputs"][0]["value"]["rows"]
            self.assertEqual([row["name"] for row in rows], expected)

    def test_invalid_enum_and_null_membership_are_rejected(self):
        adapter = ScopedAdapter()
        document = source(values=("invalid",))
        with self.assertRaises(CompilationError):
            compile_source(document, adapter)
        legacy = source(op="not_in")
        legacy["source_version"] = "1.0"
        legacy["nodes"][0]["parameters"]["company_scope"] = "active_company"
        legacy["nodes"][0]["parameters"].pop("company_ids")
        with self.assertRaises(CompilationError) as denied:
            compile_source(legacy, adapter)
        self.assertEqual(denied.exception.diagnostics[0].code, "predicate.operator")
        document = source()
        document["nodes"][0]["parameters"]["domain"]["value"] = {
            "type": {"kind": "List", "of": {"kind": "Optional", "of": ENUM}, "max_items": 3},
            "value": [None]}
        with self.assertRaises(CompilationError):
            compile_source(document, adapter)

    def test_capabilities_derive_from_compiler_rules(self):
        spec = field_capabilities({"kind": "Optional", "of": ENUM})
        self.assertEqual(spec["supported_operators"], ["eq", "ne", "in", "not_in", "is_set"])
        self.assertFalse(spec["rank"])
        self.assertFalse(spec["aggregate"])

    @unittest.skipIf(jsonschema is None, "jsonschema required for schema conformance")
    def test_source_and_ir_v11_schemas(self):
        directory = ROOT / "specs" / "006-capability-compiler-v04"
        source_schema = json.loads((directory / "source-v1.1.schema.json").read_text(encoding="utf-8"))
        ir_schema = json.loads((directory / "ir-v1.1.schema.json").read_text(encoding="utf-8"))
        jsonschema.Draft202012Validator(source_schema).validate(source())
        jsonschema.Draft202012Validator(ir_schema).validate(compile_source(source(), ScopedAdapter()))
