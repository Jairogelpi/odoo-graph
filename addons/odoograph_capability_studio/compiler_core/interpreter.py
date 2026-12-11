from decimal import Decimal
from typing import Protocol

from .canonical import digest
from .compiler import CompilerPolicy, PRIMITIVES, compile_source
from .errors import fail
from .typesys import _base, decimal_value


class ReadAdapter(Protocol):
    fingerprint: str

    def resolve_model(self, name): ...

    def query_records(self, model, domain, fields, limit): ...


def _literal_value(expression):
    return expression["value"]["value"]


def _matches(expression, row):
    op = expression["op"]
    if op in {"and", "or"}:
        values = [_matches(item, row) for item in expression["args"]]
        return all(values) if op == "and" else any(values)
    if op == "not":
        return not _matches(expression["arg"], row)
    value = row.get(expression["field"])
    if op == "is_set":
        return value is not None and value is not False
    expected = _literal_value(expression)
    if op in {"in", "not_in"}:
        if value is None:
            return op == "not_in"
        literal_type = expression["value"]["type"]
        element_type = _base(literal_type["of"])
        if element_type == "Int" or (isinstance(element_type, dict)
                                      and element_type.get("kind") in {"Decimal", "Currency"}):
            value = decimal_value(value)
            expected = [decimal_value(item) for item in expected]
        matched = value in expected
        return matched if op == "in" else not matched
    if expected is None and op in {"eq", "ne"}:
        return (value is None) if op == "eq" else (value is not None)
    if value is None:
        return op == "ne"
    literal_type = _base(expression["value"]["type"])
    numeric = literal_type == "Int" or (
        isinstance(literal_type, dict) and literal_type.get("kind") in {"Decimal", "Currency"})
    if numeric:
        value, expected = decimal_value(value), decimal_value(expected)
    return {
        "eq": lambda: value == expected,
        "ne": lambda: value != expected,
        "lt": lambda: value < expected,
        "lte": lambda: value <= expected,
        "gt": lambda: value > expected,
        "gte": lambda: value >= expected,
    }[op]()


def _sort_value(value, type_def):
    if value is None:
        return (1, "")
    kind = type_def if isinstance(type_def, str) else type_def["kind"]
    while kind == "Optional":
        type_def = type_def["of"]
        kind = type_def if isinstance(type_def, str) else type_def["kind"]
    if kind in {"Decimal", "Currency", "Int"}:
        return (0, decimal_value(value))
    return (0, value)


def _execute_node(node, inputs, adapter):
    name = node["primitive"]
    params = node["parameters"]
    if name == "query.records":
        args = (params["model"], params["domain"], params["fields"], params["limit"])
        records = (adapter.query_records(*args, params["company_ids"])
                   if params["company_scope"] == "explicit_allowed_companies" else adapter.query_records(*args))
        if not isinstance(records, list) or len(records) > params["limit"]:
            fail("runtime.query_bound", f"$.nodes.{node['id']}", "adapter violated the declared result limit")
        expected = set(node["outputs"]["records"]["fields"])
        seen_ids = set()
        for index, record in enumerate(records):
            if not isinstance(record, dict) or set(record) != expected or type(record.get("id")) is not int:
                fail("runtime.query_shape", f"$.nodes.{node['id']}.rows[{index}]",
                     "adapter returned an invalid record shape")
            if record["id"] in seen_ids:
                fail("runtime.query_duplicate", f"$.nodes.{node['id']}.rows[{index}].id",
                     "adapter returned a duplicate record id")
            seen_ids.add(record["id"])
        return {"records": records}
    if name == "filter.compare":
        return {"records": [row for row in inputs["records"] if _matches(params["predicate"], row)]}
    if name == "aggregate.count":
        return {"value": len(inputs["records"])}
    if name == "aggregate.sum":
        rows = inputs["records"]
        field_name = params["field"]
        total = sum((decimal_value(row[field_name]) for row in rows if row.get(field_name) is not None), Decimal(0))
        type_def = node["inputs"]["records"]["fields"][field_name]
        while isinstance(type_def, dict) and type_def.get("kind") == "Optional":
            type_def = type_def["of"]
        if type_def == "Int":
            return {"value": int(total)}
        scale = type_def.get("scale", 0) if isinstance(type_def, dict) else 0
        return {"value": format(total, f".{scale}f")}
    if name == "rank.by":
        rows = list(inputs["records"])
        record_type = node["inputs"]["records"]
        # Stable tie-break first, then stable sorts from the least to most
        # significant user key. Missing values always remain last.
        rows.sort(key=lambda row: row["id"])
        for key in reversed(params["keys"]):
            field_name = key["field"]
            field_type = record_type["fields"][field_name]
            rows.sort(key=lambda row: _sort_value(row.get(field_name), field_type)[1],
                      reverse=key["direction"] == "desc")
            rows.sort(key=lambda row: _sort_value(row.get(field_name), field_type)[0])
        return {"records": rows}
    if name == "render.table":
        columns = params["columns"]
        return {"table": {
            "kind": "table",
            "title": params["title"],
            "columns": columns,
            "rows": [{column["field"]: row.get(column["field"]) for column in columns}
                     for row in inputs["records"]],
        }}
    if name == "render.metric":
        return {"metric": {
            "kind": "metric", "label": params["label"],
            "value": inputs["value"], "unit": params["unit"],
        }}
    fail("runtime.primitive_disabled", f"$.nodes.{node['id']}.primitive", "primitive is not executable")


def _validate_ir_shape(ir):
    if not isinstance(ir, dict) or not isinstance(ir.get("ir_digest"), str):
        fail("runtime.ir_shape", "$", "expected a compiler-produced IR document")
    payload = dict(ir)
    actual = payload.pop("ir_digest")
    if digest(payload) != actual:
        fail("runtime.ir_digest", "$.ir_digest", "IR was changed after compilation")
    if ir.get("ir_version") != "1.1":
        fail("runtime.ir_version", "$.ir_version", "runtime supports only IR 1.1")
    if ir.get("derived_effects") != []:
        fail("runtime.effect_disabled", "$.derived_effects", "this interpreter enables read-only and rendering effects only")
    nodes = ir.get("nodes")
    order = ir.get("execution_order")
    if not isinstance(nodes, list) or not isinstance(order, list) or [item.get("id") for item in nodes] != order:
        fail("runtime.execution_order", "$.execution_order", "node sequence must match the canonical execution order")
    prior = set()
    for node in nodes:
        primitive_key = (node.get("primitive"), node.get("primitive_version"))
        if primitive_key not in PRIMITIVES:
            fail("runtime.primitive", f"$.nodes.{node.get('id')}", "primitive is not in the code-owned registry")
        if node.get("execution_class") != PRIMITIVES[primitive_key].execution_class:
            fail("runtime.execution_class", f"$.nodes.{node.get('id')}.execution_class",
                 "execution class differs from the code-owned primitive registry")
        if node.get("effects") != []:
            fail("runtime.effect_disabled", f"$.nodes.{node.get('id')}.effects", "effectful node is not executable")
        dependencies = node.get("depends_on")
        if not isinstance(dependencies, list) or any(dep not in prior for dep in dependencies):
            fail("runtime.dependency_order", f"$.nodes.{node.get('id')}.depends_on", "dependencies must precede the node")
        prior.add(node.get("id"))


class Interpreter:
    """Deterministic interpreter restricted to the registered read-only primitive set."""

    def __init__(self, adapter, policy=None):
        self.adapter = adapter
        self.policy = policy or CompilerPolicy()

    def run(self, source, ir):
        _validate_ir_shape(ir)
        # Recompile against current metadata and permissions. A digest alone is not
        # an authorization token; it only detects accidental or post-compile edits.
        current = compile_source(source, self.adapter, self.policy)
        if current["ir_digest"] != ir["ir_digest"]:
            fail("runtime.stale_ir", "$.ir_digest", "compiled IR no longer matches source, metadata or current permissions")
        results = {}
        for node in ir["nodes"]:
            inputs = {}
            for name, binding in node["bindings"].items():
                inputs[name] = results[binding["node"]][binding["port"]]
            results[node["id"]] = _execute_node(node, inputs, self.adapter)
        outputs = [{"node": item["node"], "port": item["port"],
                    "value": results[item["node"]][item["port"]]} for item in ir["outputs"]]
        return {"ir_digest": ir["ir_digest"], "outputs": outputs}


def interpret(source, ir, adapter, policy=None):
    return Interpreter(adapter, policy).run(source, ir)
