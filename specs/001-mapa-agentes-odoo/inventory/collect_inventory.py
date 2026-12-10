"""Export the local Odoo registry and addon source declarations from Odoo Shell."""

import ast
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

import odoo.addons
from odoo.modules.module import Manifest


OUTPUT = Path("/tmp/odoo-inv00-catalog")
MANIFEST_KEYS = (
    "name", "version", "category", "license", "depends", "installable",
    "application", "auto_install", "external_dependencies", "data", "demo", "assets",
    "pre_init_hook", "post_init_hook", "uninstall_hook", "post_load",
)
MODEL_KEYS = ("_name", "_inherit", "_inherits", "_register", "_auto", "_table", "_abstract", "_transient")
EXCLUDED = {".git", "__pycache__", "node_modules", "vendor", "vendored", "lib", "libs"}
REGISTRY = re.compile(
    r"""\b\w*registry\.category\(\s*['"]([^'"]+)['"]\s*\)\.add\(\s*['"]([^'"]+)['"]""",
    re.IGNORECASE,
)
PATCH = re.compile(r"\bpatch\(\s*([A-Za-z_$][\w.$]*)\s*,")
SERVICE = re.compile(
    r"""\b(?:const|let|var)\s+([\w$]+)\s*=\s*\{\s*(?:/\*.*?\*/\s*|//[^\n]*\n\s*)*"""
    r"""dependencies\s*:\s*\[((?:\s*['"][^'"]+['"]\s*,?\s*)*)\]""",
    re.DOTALL,
)
SERVICE_REGISTRATION = re.compile(
    r"""\b\w*registry\.category\(\s*['"]services['"]\s*\)\.add\(\s*['"]([^'"]+)['"]\s*,\s*([\w$]+)""",
    re.IGNORECASE,
)
RELATIONAL = {"fields.Many2one", "fields.One2many", "fields.Many2many", "fields.Many2oneReference", "fields.Reference"}
XML_MODELS = {
    "ir.ui.view", "ir.actions.server", "ir.actions.act_window", "ir.actions.client",
    "ir.actions.report", "ir.cron", "base.automation", "ir.rule", "ir.access",
    "res.groups", "ai.agent", "ai.skill", "ai.composer", "ai.prompt.button",
}


def symbolic(node):
    try:
        return ast.literal_eval(node)
    except (ValueError, TypeError, SyntaxError):
        return {"expression": "<computed>"}


def schema_metadata(mapping):
    return {
        key: value for key, value in mapping.items()
        if not (key in {"description", "$comment", "examples"} and not isinstance(value, dict))
    }


def method(declaration):
    args = declaration.args
    names = [arg.arg for arg in (*args.posonlyargs, *args.args)]
    if args.vararg:
        names.append("*" + args.vararg.arg)
    elif args.kwonlyargs:
        names.append("*")
    names.extend(arg.arg for arg in args.kwonlyargs)
    if args.kwarg:
        names.append("**" + args.kwarg.arg)
    result = {"name": declaration.name, "line": declaration.lineno, "args": names}
    annotations = {
        arg.arg: ast.unparse(arg.annotation)
        for arg in (*args.posonlyargs, *args.args, *args.kwonlyargs)
        if arg.annotation is not None
    }
    if annotations:
        result["annotations"] = annotations
    if declaration.returns is not None:
        result["returns_annotation"] = ast.unparse(declaration.returns)
    for decorator in declaration.decorator_list:
        callee = decorator.func if isinstance(decorator, ast.Call) else decorator
        name = ast.unparse(callee)
        result.setdefault("decorators", []).append(name)
        if isinstance(decorator, ast.Call) and name.rsplit(".", 1)[-1] in {"route", "mail_route"}:
            route = {"paths": symbolic(decorator.args[0])} if decorator.args else {}
            for kw in decorator.keywords:
                if kw.arg in {"route", "type", "auth", "methods", "readonly", "csrf", "website", "bearer_scope"}:
                    route[kw.arg] = symbolic(kw.value)
            result.setdefault("routes", []).append(route)
    return result


def field_options(call, kind):
    keys = {"comodel_name", "inverse_name", "relation", "model_field", "related", "compute",
            "inverse", "search", "store", "readonly", "required", "ondelete"}
    options = {kw.arg: symbolic(kw.value) for kw in call.keywords if kw.arg in keys}
    if kind in {"fields.Many2one", "fields.One2many", "fields.Many2many"} and call.args:
        options.setdefault("comodel_name", symbolic(call.args[0]))
    if kind == "fields.One2many" and len(call.args) > 1:
        options.setdefault("inverse_name", symbolic(call.args[1]))
    return options


def python_declarations(text):
    classes, functions = [], []
    for declaration in ast.parse(text).body:
        if isinstance(declaration, (ast.FunctionDef, ast.AsyncFunctionDef)):
            functions.append(method(declaration))
        if not isinstance(declaration, ast.ClassDef):
            continue
        cls = {
            "name": declaration.name,
            "line": declaration.lineno,
            "bases": [ast.unparse(base) for base in declaration.bases],
        }
        for item in declaration.body:
            if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                cls.setdefault("methods", []).append(method(item))
            if not isinstance(item, (ast.Assign, ast.AnnAssign)):
                continue
            targets = item.targets if isinstance(item, ast.Assign) else [item.target]
            for target in targets:
                if not isinstance(target, ast.Name) or item.value is None:
                    continue
                if target.id in MODEL_KEYS:
                    cls.setdefault("model", {})[target.id] = symbolic(item.value)
                if isinstance(item.value, ast.Call):
                    field_type = ast.unparse(item.value.func)
                    if field_type.startswith("fields."):
                        field = [target.id, field_type, item.lineno]
                        options = field_options(item.value, field_type)
                        if options or field_type in RELATIONAL:
                            field.append(options)
                        cls.setdefault("fields", []).append(field)
        classes.append(cls)
    return {"classes": classes, "functions": functions}


def xml_declarations(text):
    tags = []
    for node in ET.fromstring(text).iter():
        if node.tag == "record":
            model = node.get("model")
            if model in XML_MODELS and node.get("id"):
                declaration = {"model": model, "id": node.get("id")}
                inherit = node.find("./field[@name='inherit_id']")
                if inherit is not None and inherit.get("ref"):
                    declaration["inherits"] = inherit.get("ref")
                if model == "ir.actions.server":
                    for field_name in ("ai_tool_name", "use_in_ai", "use_in_mcp", "is_readonly"):
                        field = node.find(f"./field[@name='{field_name}']")
                        if field is not None:
                            declaration[field_name] = (field.get("eval") or field.text or "").strip()
                    schema = node.find("./field[@name='ai_tool_schema']")
                    if schema is not None and schema.text:
                        try:
                            declaration["input_schema"] = json.loads(schema.text, object_hook=schema_metadata)
                        except ValueError:
                            declaration["input_schema_status"] = "non_literal_json"
                tags.append(declaration)
        elif node.tag in {"template", "report", "act_window", "menuitem"} and node.get("id"):
            tags.append({key: node.get(key) for key in ("id", "inherit_id", "parent", "action") if node.get(key)} | {"tag": node.tag})
        elif node.get("t-name") or node.get("t-inherit"):
            tags.append({key: node.get(key) for key in ("t-name", "t-inherit", "t-inherit-mode") if node.get(key)})
    return {"declarations": tags}


def addon_structure(path):
    declarations, errors, counts = {}, [], Counter()
    fingerprint = hashlib.sha256()
    for source in sorted(path.rglob("*")):
        relative = source.relative_to(path)
        if EXCLUDED.intersection(relative.parts) or not source.is_file():
            continue
        suffix = source.suffix
        if suffix not in {".py", ".js", ".xml", ".csv"}:
            continue
        if suffix == ".csv" and "security" not in relative.parts:
            continue
        try:
            raw = source.read_bytes()
            fingerprint.update(relative.as_posix().encode() + b"\0" + hashlib.sha256(raw).digest())
            text = raw.decode("utf-8-sig")
            if suffix == ".py":
                found = python_declarations(text)
            elif suffix == ".xml":
                found = xml_declarations(text)
            elif suffix == ".js":
                found = {
                    "registry_adds": REGISTRY.findall(text), "patch_candidates": PATCH.findall(text),
                    "service_registrations": SERVICE_REGISTRATION.findall(text),
                    "service_dependency_candidates": {
                        name: re.findall(r"""['"]([^'"]+)['"]""", dependency_list)
                        for name, dependency_list in SERVICE.findall(text)
                    },
                }
            else:
                found = {"access_file": True}
            counts[suffix] += 1
            if any(found.values()):
                declarations[relative.as_posix()] = found
        except (UnicodeError, OSError, SyntaxError, ET.ParseError) as error:
            errors.append({"file": relative.as_posix(), "kind": type(error).__name__, "line": getattr(error, "lineno", None)})
    return {"files": declarations, "parsed_by_suffix": dict(counts), "errors": errors, "structural_source_sha256": fingerprint.hexdigest()}


def snapshot():
    env.cr.execute("SELECT current_database(), current_setting('server_version')")
    database, postgresql = env.cr.fetchone()
    env.cr.execute("SELECT name, state, latest_version FROM ir_module_module ORDER BY name")
    database_modules = {name: {"state": state, "version": version} for name, state, version in env.cr.fetchall()}
    env.cr.execute("SELECT count(*) FROM ir_model")
    db_models, = env.cr.fetchone()
    paths = [Path(path) for path in odoo.addons.__path__ if Path(path).is_dir()]
    physical_paths = {}
    for root in paths:
        for manifest_file in sorted(root.glob("*/__manifest__.py")):
            physical_paths.setdefault(manifest_file.parent.name, []).append(str(manifest_file.parent))
    resolved_paths = {manifest.name: str(manifest.path) for manifest in Manifest.all_addon_manifests()}
    return database, postgresql, database_modules, db_models, paths, physical_paths, resolved_paths


def plain(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), default=lambda v: sorted(v) if isinstance(v, set) else repr(v))


def registry_contracts():
    models = {}
    relational_types = {"many2one", "one2many", "many2many", "reference", "many2one_reference"}
    for model_name, model in sorted(env.registry.models.items()):
        relations = {}
        for name, field in sorted(model._fields.items()):
            if field.type in relational_types:
                relations[name] = {
                    key: value for key in ("type", "comodel_name", "inverse_name", "model_field", "related")
                    if (value := getattr(field, key, None))
                }
        modules = sorted({cls.__module__.split(".")[2] for cls in model.__mro__
                          if cls.__module__.startswith("odoo.addons.")})
        models[model_name] = {"addons_in_mro": modules, "relations": relations}
    routes = []
    for rule in env["ir.http"].routing_map().iter_rules():
        endpoint = rule.endpoint
        route = getattr(endpoint, "routing", {})
        routes.append({
            "path": rule.rule, "methods": sorted(rule.methods or ()),
            "endpoint": f"{getattr(endpoint, '__module__', '')}.{getattr(endpoint, '__qualname__', type(endpoint).__name__)}",
            **{key: route[key] for key in ("type", "auth", "readonly", "bearer_scope") if isinstance(route.get(key), (str, bool))},
        })
    return {"models": models, "routes": sorted(routes, key=lambda route: (route["path"], route["endpoint"]))}


def main():
    database, postgresql, modules, model_count, paths, physical, resolved = snapshot()
    OUTPUT.mkdir(exist_ok=True)
    runtime = registry_contracts()
    with (OUTPUT / "registry-contracts.json.gz").open("wb") as file, gzip.GzipFile(
        filename="", mode="wb", fileobj=file, mtime=0,
    ) as compressed:
        compressed.write((plain(runtime) + "\n").encode())
    summary = {
        "db": database, "odoo_version": odoo.release.version, "python": sys.version.split()[0],
        "postgresql": postgresql, "addons_paths": [str(path) for path in paths],
        "runtime_registry_model_count": len(env.registry.models), "db_model_count": model_count,
        "runtime_route_count": len(runtime["routes"]),
        "runtime_relational_field_count": sum(len(model["relations"]) for model in runtime["models"].values()),
        "db_states": dict(Counter(item["state"] for item in modules.values())),
    }
    db_states, sources, totals = Counter(), Counter(), Counter()
    affected = []
    installed = {name for name, value in modules.items() if value["state"] == "installed"}
    with (OUTPUT / "addons.jsonl").open("w", encoding="utf-8", newline="\n") as index, (
        OUTPUT / "structure.jsonl.gz"
    ).open("wb") as target, gzip.GzipFile(filename="", mode="wb", fileobj=target, mtime=0) as structure:
        for name in sorted(set(modules) | set(physical) | set(resolved)):
            alternatives = physical.get(name, [])
            active = resolved.get(name)
            path = Path(active or alternatives[0]) if active or alternatives else None
            row = {
                "addon": name, "db": modules.get(name), "odoo_resolved_path": active,
                "source_paths": alternatives, "source_group": (
                    "extra-addons" if path and path.is_relative_to("/mnt/extra-addons") else
                    "odoo-volume" if path and path.is_relative_to("/opt/odoo") else
                    "data-addons" if path else None
                ),
            }
            db_states[row["db"]["state"] if row["db"] else "not_registered"] += 1
            sources[row["source_group"] or "db_only"] += 1
            if path:
                manifest_file = path / "__manifest__.py"
                raw_manifest = manifest_file.read_bytes()
                try:
                    declarations = ast.literal_eval(raw_manifest.decode("utf-8-sig"))
                    row["manifest"] = {key: declarations[key] for key in MANIFEST_KEYS if key in declarations}
                except (ValueError, TypeError, SyntaxError, UnicodeError) as error:
                    row["manifest_error"] = type(error).__name__
                row["manifest_sha256"] = hashlib.sha256(raw_manifest).hexdigest()
                details = addon_structure(path)
                row["source_files"] = details["parsed_by_suffix"]
                row["parse_error_count"] = len(details["errors"])
                totals.update(details["parsed_by_suffix"])
                totals["parse_errors"] += len(details["errors"])
                if details["errors"] or row.get("manifest_error"):
                    affected.append(name)
                structure.write((plain({"addon": name, **details}) + "\n").encode())
            deps = set(row.get("manifest", {}).get("depends", []))
            row["depends_missing_from_catalog"] = sorted(deps - resolved.keys())
            if name in installed:
                row["depends_not_installed"] = sorted(deps - installed)
            index.write(plain(row) + "\n")
    summary.update(catalog_states=dict(db_states), source_groups=dict(sources),
                   physical_sources=sum(len(paths) for paths in physical.values()),
                   odoo_resolved=len(resolved), catalog_addons=sum(db_states.values()),
                   catalog_only=sorted(set(physical) - set(modules)), db_only=sorted(set(modules) - set(physical)),
                   duplicate_names={name: paths for name, paths in physical.items() if len(paths) > 1},
                   source_totals=dict(totals), addons_with_parse_errors=affected)
    (OUTPUT / "snapshot.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(plain(summary))


try:
    main()
finally:
    env.cr.rollback()
