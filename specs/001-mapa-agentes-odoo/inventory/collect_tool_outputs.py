"""Describe server action output contracts without executing any configured action."""

import ast
import inspect
import json
import textwrap


assert env.cr.dbname == "inv00_lab"


def shape(value):
    if isinstance(value, ast.Dict):
        return {"object_keys": [key.value if isinstance(key, ast.Constant) else "<dynamic>" for key in value.keys]}
    if isinstance(value, ast.Constant):
        return {"kind": "none" if value.value is None else type(value.value).__name__}
    if isinstance(value, (ast.List, ast.ListComp)):
        return {"kind": "list"}
    if isinstance(value, ast.Tuple):
        return {"tuple_items": len(value.elts)}
    if isinstance(value, ast.Name):
        return {"value_from": value.id}
    if isinstance(value, ast.Call):
        return {"delegates_to": ast.unparse(value.func)}
    return {"kind": type(value).__name__}


class Outputs(ast.NodeVisitor):
    def __init__(self):
        self.returns = []
        self.assignments = {}
        self.context_keys = set()

    def visit_Return(self, node):
        self.returns.append(node.value)

    def visit_Assign(self, node):
        for target in node.targets:
            if isinstance(target, ast.Name):
                self.assignments.setdefault(target.id, []).append(shape(node.value))
            if isinstance(target, ast.Subscript) and isinstance(target.slice, ast.Constant):
                if isinstance(target.value, ast.Name) and target.value.id in {"ai", "tool_context"}:
                    self.context_keys.add(str(target.slice.value))
        self.generic_visit(node.value)

    def visit_FunctionDef(self, node):
        return

    visit_AsyncFunctionDef = visit_FunctionDef
    visit_Lambda = visit_FunctionDef

    def describe_returns(self):
        result = []
        for value in self.returns:
            if isinstance(value, ast.Name) and value.id in self.assignments:
                result.extend(self.assignments[value.id])
            else:
                result.append(shape(value) if value is not None else {"kind": "none"})
        return list({json.dumps(item, sort_keys=True): item for item in result}.values())


def method_descriptor(model, member):
    function = inspect.unwrap(getattr(model, member))
    lines, line = inspect.getsourcelines(function)
    declared = ast.parse(textwrap.dedent("".join(lines))).body[0]
    outputs = Outputs()
    for statement in declared.body:
        outputs.visit(statement)
    return {
        "symbol": f"{function.__module__}.{function.__qualname__}",
        "line": line,
        "return_annotation": ast.unparse(declared.returns) if declared.returns else None,
        "return_shapes": outputs.describe_returns(),
        "updates_tool_context": sorted(outputs.context_keys),
    }


def receiver_model(action, receiver):
    if isinstance(receiver, ast.Call) and isinstance(receiver.func, ast.Attribute):
        if receiver.func.attr in {"sudo", "with_context", "with_user", "with_company"}:
            return receiver_model(action, receiver.func.value)
    if isinstance(receiver, ast.Name) and receiver.id in {"record", "records", "model"}:
        return env[action.model_id.model]
    if (isinstance(receiver, ast.Subscript) and isinstance(receiver.value, ast.Name)
            and receiver.value.id == "env" and isinstance(receiver.slice, ast.Constant)):
        return env.get(receiver.slice.value)
    return None


def output_contract(action):
    try:
        syntax = ast.parse(textwrap.dedent(action.code or "").strip())
    except SyntaxError:
        return {"status": "configured_code_not_parsed"}
    assignments = []
    methods = []
    for node in ast.walk(syntax):
        if not isinstance(node, ast.Assign):
            continue
        is_output = any(
            isinstance(target, ast.Subscript) and isinstance(target.value, ast.Name)
            and target.value.id == "ai" and isinstance(target.slice, ast.Constant) and target.slice.value == "result"
            for target in node.targets
        )
        if not is_output:
            continue
        assignments.append(shape(node.value))
        if isinstance(node.value, ast.Call) and isinstance(node.value.func, ast.Attribute):
            method = node.value.func
            model = receiver_model(action, method.value)
            if model is not None and hasattr(model, method.attr):
                try:
                    methods.append(method_descriptor(model, method.attr))
                except (OSError, TypeError):
                    methods.append({"symbol": method.attr, "source_status": "unavailable"})
    return {
        "status": "source_traced" if methods else "action_expression" if assignments else "no_direct_result_assignment",
        "action_result": assignments, "producers": methods,
    }


try:
    actions = env["ir.actions.server"].sudo().with_context(active_test=False).search(
        ["|", ("use_in_ai", "=", True), ("use_in_mcp", "=", True)],
    )
    external_ids = actions.get_external_id()
    rows = [{"id": action.id, "xmlid": external_ids.get(action.id), "name": action.ai_tool_name,
             "model": action.model_id.model, **output_contract(action)} for action in actions.sorted("id")]
    print("INV00_TOOL_OUTPUTS=" + json.dumps({"database": env.cr.dbname, "tools": rows}, ensure_ascii=False))
finally:
    env.cr.rollback()
