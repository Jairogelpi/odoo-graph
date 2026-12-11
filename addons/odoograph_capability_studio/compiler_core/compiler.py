import re
from dataclasses import dataclass, field

from .canonical import digest
from .errors import CompilationError, fail
from .parser import load_source
from .typesys import compatible, normalize_literal, normalize_type, numeric_type

COMPILER_VERSION = "0.4.0"
SOURCE_VERSION = "1.1"
IR_VERSION = "1.1"
NODE_ID = re.compile(r"^[a-z][a-z0-9_]{0,47}$")
FIELD_ID = re.compile(r"^[a-z][a-z0-9_]*$")


@dataclass(frozen=True)
class FieldSpec:
    type: object
    readable: bool = True
    currency_field: str | None = None


@dataclass(frozen=True)
class ModelSpec:
    name: str
    fields: dict
    readable: bool = True


@dataclass(frozen=True)
class CompilerPolicy:
    version: str = "readonly-v2"
    max_nodes: int = 64
    max_outputs: int = 16
    max_query_rows: int = 500
    max_query_cost: int = 20_000
    max_total_cost: int = 40_000

    def __post_init__(self):
        bounds = (self.max_nodes, self.max_outputs, self.max_query_rows,
                  self.max_query_cost, self.max_total_cost)
        if not isinstance(self.version, str) or not self.version or any(type(value) is not int or value < 1 for value in bounds):
            raise ValueError("compiler policy requires a version and positive integer limits")
        if self.max_nodes > 128 or self.max_outputs > 16 or self.max_query_rows > 1000:
            raise ValueError("compiler policy exceeds hard-coded resource ceilings")


@dataclass
class _CompiledNode:
    id: str
    primitive: str
    version: str
    bindings: dict
    parameters: dict
    dependencies: set = field(default_factory=set)
    input_types: dict = field(default_factory=dict)
    output_types: dict = field(default_factory=dict)
    permissions: list = field(default_factory=list)
    effects: list = field(default_factory=list)
    cost: int = 0

    def to_json(self):
        return {
            "id": self.id,
            "primitive": self.primitive,
            "primitive_version": self.version,
            "execution_class": PRIMITIVES[(self.primitive, self.version)].execution_class,
            "bindings": self.bindings,
            "parameters": self.parameters,
            "depends_on": sorted(self.dependencies),
            "inputs": self.input_types,
            "outputs": self.output_types,
            "permissions": self.permissions,
            "effects": self.effects,
            "cost": self.cost,
            "provenance": [f"source:nodes.{self.id}", "resolver:live_registry"],
        }


class _Primitive:
    def __init__(self, input_names=(), execution_class="read", effect="none"):
        self.input_names = tuple(input_names)
        self.execution_class = execution_class
        self.effect = effect


PRIMITIVES = {
    ("query.records", "1.0"): _Primitive(execution_class="read"),
    ("filter.compare", "1.0"): _Primitive(("records",), execution_class="pure"),
    ("aggregate.count", "1.0"): _Primitive(("records",), execution_class="pure"),
    ("aggregate.sum", "1.0"): _Primitive(("records",), execution_class="pure"),
    ("rank.by", "1.0"): _Primitive(("records",), execution_class="pure"),
    ("render.table", "1.0"): _Primitive(("records",), execution_class="render"),
    ("render.metric", "1.0"): _Primitive(("value",), execution_class="render"),
}


def _exact_keys(value, expected, path):
    if not isinstance(value, dict):
        fail("source.object_required", path, "expected an object")
    extra = set(value) - set(expected)
    missing = set(expected) - set(value)
    if extra or missing:
        fail("source.keys", path, f"unexpected keys {sorted(extra)}; missing keys {sorted(missing)}")


def _type_kind(type_def):
    return type_def if isinstance(type_def, str) else type_def["kind"]


def _literal_compatible(source, target):
    if compatible(source, target):
        return True
    if isinstance(target, dict) and target.get("kind") == "Optional":
        return _literal_compatible(source, target["of"])
    if (isinstance(source, dict) and isinstance(target, dict)
            and source.get("kind") == target.get("kind") == "Enum"):
        return set(source["values"]).issubset(target["values"])
    return False


def _field_type(fields, name, path):
    if name not in fields:
        fail("reference.field", path, f"field {name!r} is not declared in the input record set")
    return fields[name]


def _predicate(expression, fields, path, budget, source_version):
    budget[0] += 1
    if budget[0] > 256:
        fail("predicate.size_limit", path, "predicate contains more than 256 operations")
    if not isinstance(expression, dict) or not isinstance(expression.get("op"), str):
        fail("predicate.shape", path, "predicate must be a closed typed expression object")
    op = expression["op"]
    if op in {"and", "or"}:
        _exact_keys(expression, {"op", "args"}, path)
        args = expression["args"]
        if not isinstance(args, list) or not 2 <= len(args) <= 16:
            fail("predicate.boolean_arity", path, f"{op} requires between 2 and 16 operands")
        return {"op": op, "args": [_predicate(arg, fields, f"{path}.args[{i}]", budget, source_version)
                                   for i, arg in enumerate(args)]}
    if op == "not":
        _exact_keys(expression, {"op", "arg"}, path)
        return {"op": op, "arg": _predicate(expression["arg"], fields, path + ".arg", budget, source_version)}
    if op == "is_set":
        _exact_keys(expression, {"op", "field"}, path)
        name = expression["field"]
        if not isinstance(name, str) or not FIELD_ID.fullmatch(name):
            fail("reference.field", path + ".field", "field must be a simple technical field name")
        type_def = _field_type(fields, name, path + ".field")
        if not (isinstance(type_def, dict) and type_def.get("kind") == "Optional"):
            fail("predicate.is_set", path, "is_set requires an Optional field")
        return {"op": op, "field": name}
    operators = {"eq", "ne", "lt", "lte", "gt", "gte", "in"}
    if source_version == "1.1":
        operators.add("not_in")
    if op not in operators:
        fail("predicate.operator", path + ".op", f"operator {op!r} is not supported")
    _exact_keys(expression, {"op", "field", "value"}, path)
    name = expression["field"]
    if not isinstance(name, str) or not FIELD_ID.fullmatch(name):
        fail("reference.field", path + ".field", "field must be a simple technical field name")
    field_type = _field_type(fields, name, path + ".field")
    literal = expression["value"]
    _exact_keys(literal, {"type", "value"}, path + ".value")
    literal_type, normalized = normalize_literal(literal["type"], literal["value"], path + ".value")
    declared_literal_type = literal_type
    target_type = field_type
    if op in {"in", "not_in"}:
        if not (isinstance(literal_type, dict) and literal_type.get("kind") == "List"):
            fail("predicate.in_type", path + ".value.type", "membership requires a typed List literal")
        if any(item is None for item in normalized):
            fail("predicate.membership_null", path + ".value.value", "membership lists cannot contain null; use eq or ne")
        literal_type = literal_type["of"]
    elif normalized is None and op not in {"eq", "ne"}:
        fail("predicate.null_operator", path, "null is supported only with eq or ne")
    if not _literal_compatible(literal_type, target_type):
        fail("predicate.type_mismatch", path + ".value.type",
             f"literal type {literal_type!r} does not match field type {target_type!r}")
    _validate_operator_type(target_type, op, path)
    return {"op": op, "field": name, "value": {"type": declared_literal_type, "value": normalized}}


def _validate_operator_type(field_type, op, path):
    kind = _type_kind(field_type)
    if kind == "Optional":
        field_type = field_type["of"]
        kind = _type_kind(field_type)
    if op in {"lt", "lte", "gt", "gte"} and kind not in {"Int", "Decimal", "Currency", "Date", "DateTime"}:
        fail("predicate.operator_type", path, f"{op} is not supported for {kind}")
    if op in {"eq", "ne", "in", "not_in"} and kind in {"RecordSet", "RecordRef", "TableDescriptor", "MetricDescriptor"}:
        fail("predicate.operator_type", path, f"{op} is not supported for {kind}")


def field_capabilities(type_def):
    """Describe operations using the same type rules as compilation."""
    normalized = normalize_type(type_def)
    operators = []
    for operator in ("eq", "ne", "lt", "lte", "gt", "gte", "in", "not_in"):
        try:
            _validate_operator_type(normalized, operator, "$.type")
        except CompilationError:
            continue
        operators.append(operator)
    if isinstance(normalized, dict) and normalized.get("kind") == "Optional":
        operators.append("is_set")
    return {"read": True, "filter": bool(operators), "rank": "lt" in operators,
            "aggregate": numeric_type(normalized), "supported_operators": operators}


def _domain(expr, fields, path, budget, source_version):
    return _predicate(expr, fields, path, budget, source_version)


def _topological(nodes):
    indegree = {node_id: len(node.dependencies) for node_id, node in nodes.items()}
    children = {node_id: [] for node_id in nodes}
    for node_id, node in nodes.items():
        for dependency in node.dependencies:
            children[dependency].append(node_id)
    ready = sorted(node_id for node_id, count in indegree.items() if count == 0)
    result = []
    while ready:
        node_id = ready.pop(0)
        result.append(node_id)
        for child in sorted(children[node_id]):
            indegree[child] -= 1
            if indegree[child] == 0:
                ready.append(child)
                ready.sort()
    if len(result) != len(nodes):
        fail("graph.cycle", "nodes", "dependency graph contains a cycle")
    return result


def _recordset(type_def, path):
    normalized = normalize_type(type_def, path)
    if not isinstance(normalized, dict) or normalized.get("kind") != "RecordSet":
        fail("type.recordset_required", path, "primitive requires a RecordSet input")
    return normalized


def _parameters_for(node, primitive, resolver, policy, path, source_version):
    p = node.parameters
    name = node.primitive
    if name == "query.records":
        required = {"model", "company_scope", "fields", "domain", "limit"}
        _exact_keys(p, required | ({"company_ids"} if p.get("company_scope") == "explicit_allowed_companies" else set()), path)
        model_name, requested, limit = p["model"], p["fields"], p["limit"]
        if not isinstance(model_name, str) or not re.fullmatch(r"^[a-z][a-z0-9_]*(?:\.[a-z][a-z0-9_]*)*$", model_name):
            fail("query.model", path + ".model", "model must be a technical model name")
        model = resolver.resolve_model(model_name)
        if model is None:
            fail("reference.model", path + ".model", f"model {model_name!r} is absent from the live resolver")
        if not model.readable:
            fail("permission.model", path + ".model", "current identity cannot read this model")
        scope = p["company_scope"]
        if scope != "active_company" and (scope != "explicit_allowed_companies" or source_version != "1.1"):
            fail("permission.company_scope", path + ".company_scope", "scope is not enabled for this source version")
        company_ids = None
        if scope == "explicit_allowed_companies":
            company_ids = p["company_ids"]
            if (not isinstance(company_ids, list) or not 1 <= len(company_ids) <= 16
                    or any(type(item) is not int or item <= 0 for item in company_ids)
                    or len(set(company_ids)) != len(company_ids)):
                fail("permission.company_ids", path + ".company_ids", "provide 1 to 16 distinct positive company IDs")
            company_field = model.fields.get("company_id")
            company_type = company_field.type if company_field else None
            while isinstance(company_type, dict) and company_type.get("kind") == "Optional":
                company_type = company_type["of"]
            if (not company_field or not company_field.readable or company_type != {"kind": "RecordRef", "model": "res.company"}):
                fail("permission.company_owner", path + ".company_scope", "model has no readable direct company owner")
            check_scope = getattr(resolver, "resolve_company_scope", None)
            if not callable(check_scope):
                fail("permission.company_scope", path + ".company_scope", "resolver cannot authorize explicit company scope")
            check_scope(company_ids)
            company_ids = sorted(company_ids)
        if not isinstance(requested, list) or not requested or len(requested) > 64:
            fail("query.fields", path + ".fields", "fields must contain 1 to 64 technical names")
        if any(not isinstance(field_name, str) or not FIELD_ID.fullmatch(field_name) for field_name in requested):
            fail("query.fields", path + ".fields", "field names must be simple technical names without traversal")
        if len(set(requested)) != len(requested):
            fail("query.fields", path + ".fields", "duplicate field names are not allowed")
        if type(limit) is not int or not 1 <= limit <= policy.max_query_rows:
            fail("query.limit", path + ".limit", f"limit must be from 1 to {policy.max_query_rows}")
        if not isinstance(p["domain"], dict):
            fail("query.domain", path + ".domain", "domain must be a typed expression")
        fields = {"id": "Int"}
        checked_fields = ["id"]
        for field_name in requested:
            if field_name == "id":
                continue
            spec = model.fields.get(field_name)
            if spec is None:
                fail("reference.field", path + ".fields", f"field {field_name!r} does not exist on {model_name}")
            if not spec.readable:
                fail("permission.field", path + ".fields", f"current identity cannot read {model_name}.{field_name}")
            fields[field_name] = normalize_type(spec.type, path + ".fields." + field_name)
            checked_fields.append(field_name)
        domain_budget = [0]
        domain = _domain(p["domain"], {**fields, **{
            field_name: normalize_type(spec.type, path + ".domain")
            for field_name, spec in model.fields.items() if spec.readable
        }}, path + ".domain", domain_budget, source_version)
        # Domain fields are also part of effective read authority, even when not returned.
        permission_fields = sorted(set(checked_fields + _predicate_fields(domain)))
        for field_name in list(permission_fields):
            spec = model.fields.get(field_name)
            if spec and spec.currency_field:
                permission_fields.append(spec.currency_field)
        permission_fields = sorted(set(permission_fields))
        for field_name in permission_fields:
            if field_name != "id":
                spec = model.fields.get(field_name)
                if spec is None or not spec.readable:
                    fail("permission.field", path + ".domain", f"current identity cannot read {model_name}.{field_name}")
        if company_ids:
            for field_name in permission_fields:
                spec = model.fields.get(field_name)
                field_type = spec.type if spec else None
                while isinstance(field_type, dict) and field_type.get("kind") == "Optional":
                    field_type = field_type["of"]
                if isinstance(field_type, dict) and field_type.get("kind") == "Currency":
                    fail("permission.currency_scope", path, "multi-company monetary fields need an explicit currency policy")
        normalized = {"model": model_name, "company_scope": scope, "fields": checked_fields,
                      "domain": domain, "limit": limit}
        if company_ids is not None:
            normalized["company_ids"] = company_ids
        node.output_types = {"records": {"kind": "RecordSet", "model": model_name,
                                          "fields": fields, "max_items": limit}}
        node.permissions = [{"model": model_name, "operation": "read", "fields": permission_fields}]
        node.cost = limit * (len(checked_fields) + domain_budget[0])
        if node.cost > policy.max_query_cost:
            fail("query.cost", path, f"query cost {node.cost} exceeds {policy.max_query_cost}")
        return normalized
    if name == "filter.compare":
        _exact_keys(p, {"predicate"}, path)
        records = _recordset(node.input_types["records"], path + ".input.records")
        budget = [0]
        predicate = _predicate(p["predicate"], records["fields"], path + ".predicate", budget, source_version)
        node.output_types = {"records": records}
        node.cost = records["max_items"] * budget[0]
        return {"predicate": predicate}
    if name == "rank.by":
        _exact_keys(p, {"keys"}, path)
        records = _recordset(node.input_types["records"], path + ".input.records")
        keys = p["keys"]
        if not isinstance(keys, list) or not 1 <= len(keys) <= 8:
            fail("rank.keys", path + ".keys", "keys must contain 1 to 8 ordered fields")
        normalized_keys = []
        for index, key in enumerate(keys):
            key_path = f"{path}.keys[{index}]"
            _exact_keys(key, {"field", "direction"}, key_path)
            field_name, direction = key["field"], key["direction"]
            if not isinstance(field_name, str) or not FIELD_ID.fullmatch(field_name):
                fail("rank.field", key_path + ".field", "field must be a simple technical field name")
            field_type = _field_type(records["fields"], field_name, key_path + ".field")
            _validate_operator_type(field_type, "lt", key_path + ".field")
            if not isinstance(direction, str) or direction not in {"asc", "desc"}:
                fail("rank.direction", key_path + ".direction", "direction must be asc or desc")
            normalized_keys.append({"field": field_name, "direction": direction})
        node.output_types = {"records": records}
        node.cost = records["max_items"] * len(keys)
        return {"keys": normalized_keys}
    if name == "aggregate.count":
        _exact_keys(p, set(), path)
        records = _recordset(node.input_types["records"], path + ".input.records")
        node.output_types = {"value": "Int"}
        node.cost = records["max_items"]
        return {}
    if name == "aggregate.sum":
        _exact_keys(p, {"field"}, path)
        records = _recordset(node.input_types["records"], path + ".input.records")
        field_name = p["field"]
        if not isinstance(field_name, str) or not FIELD_ID.fullmatch(field_name):
            fail("aggregate.field", path + ".field", "field must be a simple technical field name")
        field_type = _field_type(records["fields"], field_name, path + ".field")
        if not numeric_type(field_type):
            fail("aggregate.numeric", path + ".field", "sum requires a numeric field")
        node.output_types = {"value": field_type}
        node.cost = records["max_items"]
        return {"field": field_name}
    if name == "render.table":
        _exact_keys(p, {"title", "columns"}, path)
        records = _recordset(node.input_types["records"], path + ".input.records")
        title, columns = p["title"], p["columns"]
        if not isinstance(title, str) or len(title) > 120:
            fail("render.title", path + ".title", "title must be a string of at most 120 characters")
        if not isinstance(columns, list) or not 1 <= len(columns) <= 32:
            fail("render.columns", path + ".columns", "columns must contain 1 to 32 entries")
        normalized_columns, seen = [], set()
        for index, column in enumerate(columns):
            col_path = f"{path}.columns[{index}]"
            _exact_keys(column, {"field", "label"}, col_path)
            field_name, label = column["field"], column["label"]
            if not isinstance(field_name, str) or not FIELD_ID.fullmatch(field_name):
                fail("render.field", col_path + ".field", "field must be a simple technical field name")
            _field_type(records["fields"], field_name, col_path + ".field")
            if field_name in seen:
                fail("render.field_duplicate", col_path + ".field", "duplicate columns are not allowed")
            if not isinstance(label, str) or not 1 <= len(label) <= 80:
                fail("render.label", col_path + ".label", "label must contain 1 to 80 characters")
            seen.add(field_name)
            normalized_columns.append({"field": field_name, "label": label})
        node.output_types = {"table": "TableDescriptor"}
        node.cost = records["max_items"] * len(columns)
        return {"title": title, "columns": normalized_columns}
    if name == "render.metric":
        _exact_keys(p, {"label", "unit"}, path)
        value_type = normalize_type(node.input_types["value"], path + ".input.value")
        if not numeric_type(value_type):
            fail("render.metric_type", path + ".input.value", "metric input must be numeric")
        label, unit = p["label"], p["unit"]
        if not isinstance(label, str) or not 1 <= len(label) <= 120:
            fail("render.label", path + ".label", "label must contain 1 to 120 characters")
        if not isinstance(unit, str) or len(unit) > 24:
            fail("render.unit", path + ".unit", "unit must be a string of at most 24 characters")
        node.output_types = {"metric": "MetricDescriptor"}
        node.cost = 1
        return {"label": label, "unit": unit}
    fail("primitive.unimplemented", path + ".primitive", f"primitive {name!r} is not enabled by this read-only compiler")


def _predicate_fields(expression):
    if "field" in expression:
        return [expression["field"]]
    result = []
    for key in ("args", "arg"):
        children = expression.get(key, [])
        if isinstance(children, dict):
            children = [children]
        for child in children:
            result.extend(_predicate_fields(child))
    return result


def compile_source(source, resolver, policy=None):
    policy = policy or CompilerPolicy()
    source = load_source(source)
    _exact_keys(source, {"source_version", "nodes", "outputs"}, "$" )
    if source["source_version"] not in ("1.0", SOURCE_VERSION):
        fail("source.version", "$.source_version", "supported source versions are 1.0 and 1.1")
    raw_nodes = source["nodes"]
    if not isinstance(raw_nodes, list) or not 1 <= len(raw_nodes) <= policy.max_nodes:
        fail("graph.node_limit", "$.nodes", f"nodes must contain 1 to {policy.max_nodes} entries")
    nodes = {}
    for index, raw in enumerate(raw_nodes):
        path = f"$.nodes[{index}]"
        _exact_keys(raw, {"id", "primitive", "primitive_version", "bindings", "parameters"}, path)
        node_id = raw["id"]
        if not isinstance(node_id, str) or not NODE_ID.fullmatch(node_id):
            fail("graph.node_id", path + ".id", "id must be a stable lowercase identifier")
        if node_id in nodes:
            fail("graph.duplicate_id", path + ".id", f"duplicate node id {node_id!r}")
        primitive, version = raw["primitive"], raw["primitive_version"]
        if not isinstance(primitive, str) or not isinstance(version, str):
            fail("primitive.shape", path + ".primitive", "primitive and version must be strings")
        if (primitive, version) not in PRIMITIVES:
            fail("primitive.unknown", path + ".primitive", f"primitive/version {primitive!r}/{version!r} is not registered")
        definition = PRIMITIVES[(primitive, version)]
        bindings = raw["bindings"]
        if not isinstance(bindings, dict):
            fail("binding.shape", path + ".bindings", "bindings must map each declared input to a node output")
        if set(bindings) != set(definition.input_names):
            fail("binding.inputs", path + ".bindings", f"expected bindings for {sorted(definition.input_names)}")
        normalized_bindings = {}
        dependencies = set()
        for input_name, reference in bindings.items():
            ref_path = f"{path}.bindings.{input_name}"
            _exact_keys(reference, {"node", "port"}, ref_path)
            if not isinstance(reference["node"], str) or not NODE_ID.fullmatch(reference["node"]):
                fail("binding.node", ref_path + ".node", "binding node must be a stable node id")
            if not isinstance(reference["port"], str) or not NODE_ID.fullmatch(reference["port"]):
                fail("binding.port", ref_path + ".port", "binding port must be a stable port id")
            normalized_bindings[input_name] = dict(reference)
            dependencies.add(reference["node"])
        parameters = raw["parameters"]
        if not isinstance(parameters, dict):
            fail("parameters.shape", path + ".parameters", "parameters must be an object")
        nodes[node_id] = _CompiledNode(node_id, primitive, version, normalized_bindings, parameters,
                                       dependencies=dependencies)
    for node in nodes.values():
        for dependency in node.dependencies:
            if dependency not in nodes:
                fail("binding.missing_node", f"$.nodes.{node.id}.bindings", f"node {dependency!r} does not exist")
    order = _topological(nodes)
    for node_id in order:
        node = nodes[node_id]
        path = f"$.nodes.{node_id}"
        for input_name, reference in node.bindings.items():
            producer = nodes[reference["node"]]
            if reference["port"] not in producer.output_types:
                fail("binding.missing_port", f"{path}.bindings.{input_name}.port",
                     f"{reference['port']!r} is not an output of node {producer.id!r}")
            node.input_types[input_name] = producer.output_types[reference["port"]]
        node.parameters = _parameters_for(node, PRIMITIVES[(node.primitive, node.version)], resolver, policy, path + ".parameters", source["source_version"])
    outputs = source["outputs"]
    if not isinstance(outputs, list) or not 1 <= len(outputs) <= policy.max_outputs:
        fail("graph.outputs", "$.outputs", f"outputs must contain 1 to {policy.max_outputs} references")
    normalized_outputs = []
    seen_outputs = set()
    for index, output in enumerate(outputs):
        path = f"$.outputs[{index}]"
        _exact_keys(output, {"node", "port"}, path)
        node_id, port = output["node"], output["port"]
        if not isinstance(node_id, str) or not isinstance(port, str):
            fail("graph.output_reference", path, "output node and port ids must be strings")
        if node_id not in nodes or port not in nodes[node_id].output_types:
            fail("graph.output_reference", path, "output must reference an existing node and output port")
        if (node_id, port) in seen_outputs:
            fail("graph.output_duplicate", path, "duplicate outputs are not allowed")
        normalized_outputs.append({"node": node_id, "port": port})
        seen_outputs.add((node_id, port))
    total_cost = sum(nodes[node_id].cost for node_id in order)
    if total_cost > policy.max_total_cost:
        fail("graph.cost", "$.nodes", f"total query/operation cost {total_cost} exceeds {policy.max_total_cost}")
    canonical_source = {
        "source_version": source["source_version"],
        "nodes": [{"id": nodes[node_id].id, "primitive": nodes[node_id].primitive,
                   "primitive_version": nodes[node_id].version, "bindings": nodes[node_id].bindings,
                   "parameters": nodes[node_id].parameters} for node_id in sorted(nodes)],
        "outputs": normalized_outputs,
    }
    source_digest = digest(canonical_source)
    model_names = sorted({node.parameters["model"] for node in nodes.values() if node.primitive == "query.records"})
    scopes = sorted({tuple(node.parameters.get("company_ids", ())) for node in nodes.values()
                     if node.primitive == "query.records" and node.parameters["company_scope"] == "explicit_allowed_companies"})
    if scopes:
        scoped_fingerprint = getattr(resolver, "fingerprint_for_scope", None)
        if not callable(scoped_fingerprint):
            fail("resolver.company_scope", "$", "resolver cannot fingerprint explicit company scope")
        registry_fingerprint = scoped_fingerprint(model_names, [list(ids) for ids in scopes])
    else:
        registry_fingerprint = (resolver.fingerprint_for(model_names)
                                if callable(getattr(resolver, "fingerprint_for", None)) else resolver.fingerprint)
    if not isinstance(registry_fingerprint, str) or not re.fullmatch(r"sha256:[0-9a-f]{64}", registry_fingerprint):
        fail("resolver.fingerprint", "$", "resolver must provide a SHA-256 metadata fingerprint")
    ir = {
        "ir_version": IR_VERSION,
        "compiler_version": COMPILER_VERSION,
        "source_digest": source_digest,
        "registry_fingerprint": registry_fingerprint,
        "policy_version": policy.version,
        "execution_order": order,
        "nodes": [nodes[node_id].to_json() for node_id in order],
        "outputs": normalized_outputs,
        "derived_effects": [],
        "total_cost": total_cost,
    }
    ir["ir_digest"] = digest(ir)
    return ir
