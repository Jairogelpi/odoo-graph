import hashlib
import json

from odoo import release
from odoo.exceptions import AccessError

from .graph_resolver import field_is_readable, graph_for_models, model_evidence
from .proposal_service import COLLECTIONS_FIELDS, COLLECTIONS_MODELS, TOOLS, WORKFLOW


ROOT_KEYS = {
    "schema_version", "key", "name", "objective", "inputs", "data", "dependencies",
    "tools", "permissions", "workflow", "ui", "expected_results", "verification",
    "provenance", "compatibility",
}
DATA_KEYS = {"references", "company_scope"}
DATA_REF_KEYS = {"model", "fields", "operation", "evidence"}
DEPENDENCY_KEYS = {"kind", "reference", "version_constraint", "evidence"}
TOOL_KEYS = {"kind", "reference", "operation"}
PERMISSION_KEYS = {"read", "write", "human_approval"}
OPERATION_KEYS = {"model", "operation", "fields", "approval"}
APPROVAL_KEYS = {"publication", "effects", "stale_digest_policy"}
STEP_KEYS = {"id", "type", "inputs", "outputs", "failure_policy"}
UI_KEYS = {"type", "source"}
RESULT_KEYS = {"key", "type", "description"}
VERIFICATION_KEYS = {"key", "source", "expected", "on_unavailable"}
PROVENANCE_KEYS = {"source_kind", "odoo_version", "graph_evidence", "created_by", "source_request_digest"}
COMPATIBILITY_KEYS = {"odoo_major", "required_addons"}
INPUT_KEYS = {"key", "type", "required", "default", "choices"}
ALLOWED_UI = {"invoice_table", "priority_explanation", "communication_draft", "activity_approval_list", "run_summary"}
ALLOWED_TOOLS = set(TOOLS)


def canonical_digest(value):
    canonical = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _error(errors, path, code, message):
    errors.append({"path": path, "code": code, "message": message})


def _check_keys(value, allowed, required, path, errors):
    if not isinstance(value, dict):
        _error(errors, path, "type", "Expected a JSON object.")
        return False
    for key in sorted(set(value) - allowed):
        _error(errors, f"{path}.{key}", "unknown_key", "This key is not allowed by contract schema 1.0.")
    for key in sorted(required - set(value)):
        _error(errors, f"{path}.{key}", "required", "This key is required.")
    return True


def validate_contract(env, contract):
    errors = []
    if not isinstance(contract, dict):
        return {"valid": False, "errors": [{"path": "$", "code": "type", "message": "Contract must be a JSON object."}],
                "digest": "", "schema_version": "1.0"}
    _check_keys(contract, ROOT_KEYS, ROOT_KEYS, "$", errors)
    try:
        digest = canonical_digest(contract)
    except (TypeError, ValueError):
        _error(errors, "$", "serialization", "Contract must contain only finite JSON values.")
        digest = ""
    if contract.get("schema_version") != "1.0":
        _error(errors, "$.schema_version", "version", "Only capability contract schema 1.0 is supported.")
    if not isinstance(contract.get("key"), str) or not contract.get("key", "").replace("_", "a").isalnum():
        _error(errors, "$.key", "format", "Use a stable lowercase identifier containing letters, numbers and underscores.")
    for name in ("name", "objective"):
        if not isinstance(contract.get(name), str) or not contract.get(name, "").strip():
            _error(errors, f"$.{name}", "required", "A non-empty string is required.")

    inputs = contract.get("inputs")
    if not isinstance(inputs, list):
        _error(errors, "$.inputs", "type", "Expected a list.")
    else:
        seen = set()
        for index, item in enumerate(inputs):
            path = f"$.inputs[{index}]"
            if not _check_keys(item, INPUT_KEYS, {"key", "type", "required"}, path, errors):
                continue
            if not isinstance(item.get("type"), str) or item.get("type") not in {"date", "company_id", "record_ids", "boolean", "selection"}:
                _error(errors, path + ".type", "enum", "Unsupported input type.")
            if not isinstance(item.get("required"), bool):
                _error(errors, path + ".required", "type", "Expected a boolean.")
            if not isinstance(item.get("key"), str) or not item["key"].isidentifier() or item["key"] in seen:
                _error(errors, path + ".key", "identifier", "Input keys must be unique identifiers.")
            if isinstance(item.get("key"), str):
                seen.add(item["key"])

    data = contract.get("data")
    model_names = []
    references = []
    if _check_keys(data, DATA_KEYS, DATA_KEYS, "$.data", errors):
        if not isinstance(data.get("company_scope"), str) or data.get("company_scope") not in {"current_company", "explicit_allowed_companies"}:
            _error(errors, "$.data.company_scope", "enum", "Unsupported company scope.")
        references = data.get("references")
        if not isinstance(references, list) or not references:
            _error(errors, "$.data.references", "required", "At least one model reference is required.")
            references = []
        for index, reference in enumerate(references):
            path = f"$.data.references[{index}]"
            if not _check_keys(reference, DATA_REF_KEYS, DATA_REF_KEYS, path, errors):
                continue
            model_name = reference.get("model")
            if isinstance(model_name, str):
                model_names.append(model_name)
            else:
                _error(errors, path + ".model", "type", "Model must be a string.")
            if not isinstance(reference.get("operation"), str) or reference.get("operation") not in {"read", "create_activity"}:
                _error(errors, path + ".operation", "enum", "Only read and create_activity are supported.")
            if not isinstance(reference.get("fields"), list):
                _error(errors, path + ".fields", "type", "Expected a field list.")
            elif any(not isinstance(field, str) for field in reference["fields"]):
                _error(errors, path + ".fields", "type", "Field names must be strings.")
            if not isinstance(reference.get("evidence"), list) or not reference.get("evidence"):
                _error(errors, path + ".evidence", "provenance", "Every model reference needs graph or live-registry provenance.")
    else:
        references = []

    graph = None
    if model_names:
        try:
            graph = graph_for_models(env, model_names)
        except Exception as exc:
            _error(errors, "$.data.references", "registry", f"The live registry could not verify a requested model: {exc}")

    if graph:
        for index, reference in enumerate(references):
            if not isinstance(reference, dict):
                continue
            path = f"$.data.references[{index}]"
            model_name = reference.get("model")
            model = env[model_name] if isinstance(model_name, str) and model_name in env else None
            if model is None:
                _error(errors, path + ".model", "missing_model", "Model is not present in the live Odoo registry.")
                continue
            if reference.get("operation") == "read":
                try:
                    model.check_access("read")
                except AccessError:
                    _error(errors, path + ".model", "access", "The current user cannot read this model.")
            elif reference.get("operation") == "create_activity":
                if model_name != "mail.activity":
                    _error(errors, path + ".operation", "policy", "This pilot permits create_activity only on mail.activity.")
                try:
                    model.check_access("create")
                except AccessError:
                    _error(errors, path + ".model", "access", "The current user cannot create this activity.")
            for field_index, field_name in enumerate(reference.get("fields", [])):
                if not isinstance(field_name, str):
                    continue
                if field_name not in model._fields:
                    _error(errors, f"{path}.fields[{field_index}]", "missing_field", "Field is not present in the live registry.")
                elif reference.get("operation") == "read" and not field_is_readable(env, model_name, field_name):
                    _error(errors, f"{path}.fields[{field_index}]", "field_access", "The current user cannot read this field.")
            model_evidence_rows = set()
            for evidence in graph["nodes"].get(f"model:{model_name}", {}).get("evidence", []):
                model_evidence_rows.add(evidence.get("at"))
            for evidence in reference.get("evidence", []):
                if not isinstance(evidence, str):
                    _error(errors, f"{path}.evidence", "type", "Evidence references must be strings.")
                    continue
                if evidence not in model_evidence_rows:
                    _error(errors, f"{path}.evidence", "unknown_evidence", "Evidence does not match the live or structural graph.")

    dependencies = contract.get("dependencies")
    if not isinstance(dependencies, list):
        _error(errors, "$.dependencies", "type", "Expected a dependency list.")
    else:
        for index, item in enumerate(dependencies):
            path = f"$.dependencies[{index}]"
            if not _check_keys(item, DEPENDENCY_KEYS, DEPENDENCY_KEYS, path, errors):
                continue
            if item.get("kind") != "addon":
                _error(errors, path + ".kind", "enum", "This prototype only supports installed addon dependencies.")
                continue
            addon = item.get("reference")
            if not isinstance(addon, str) or not graph or f"addon:{addon}" not in graph["nodes"]:
                _error(errors, path + ".reference", "missing_addon", "Addon reference is absent from the installed structural graph.")
            elif graph["nodes"][f"addon:{addon}"].get("state") != "installed":
                _error(errors, path + ".reference", "addon_state", "Required addon is not installed in the current structural snapshot.")

    tools = contract.get("tools")
    if not isinstance(tools, list):
        _error(errors, "$.tools", "type", "Expected a tool list.")
    else:
        for index, item in enumerate(tools):
            path = f"$.tools[{index}]"
            if not _check_keys(item, TOOL_KEYS, TOOL_KEYS, path, errors):
                continue
            reference = item.get("reference")
            operation = item.get("operation")
            if item.get("kind") != "capability_operation" or not isinstance(reference, str) or not isinstance(operation, str) or (reference, operation) not in ALLOWED_TOOLS:
                _error(errors, path, "tool_not_allowed", "The tool is not in this laboratory's server-side allow-list.")

    permissions = contract.get("permissions")
    if _check_keys(permissions, PERMISSION_KEYS, PERMISSION_KEYS, "$.permissions", errors):
        permitted_reads = {"account.move", "res.partner"}
        read_refs = {(row["model"], tuple(row["fields"])) for row in references
                     if isinstance(row, dict) and isinstance(row.get("model"), str)
                     and isinstance(row.get("fields"), list) and all(isinstance(v, str) for v in row["fields"])
                     and row.get("operation") == "read"}
        write_refs = {(row["model"], tuple(row["fields"])) for row in references
                      if isinstance(row, dict) and isinstance(row.get("model"), str)
                      and isinstance(row.get("fields"), list) and all(isinstance(v, str) for v in row["fields"])
                      and row.get("operation") == "create_activity"}
        for section in ("read", "write"):
            operations = permissions.get(section)
            if not isinstance(operations, list):
                _error(errors, f"$.permissions.{section}", "type", "Expected an operation list.")
                continue
            for index, operation in enumerate(operations):
                path = f"$.permissions.{section}[{index}]"
                if not _check_keys(operation, OPERATION_KEYS, {"model", "operation", "approval"}, path, errors):
                    continue
                if section == "read" and operation.get("operation") != "read":
                    _error(errors, path + ".operation", "policy", "Read permissions may only declare read.")
                if section == "read":
                    model_name = operation.get("model")
                    fields = operation.get("fields")
                    if not isinstance(model_name, str) or model_name not in permitted_reads or not isinstance(fields, list) or any(not isinstance(v, str) for v in fields):
                        _error(errors, path, "policy", "This pilot only reads approved fields on account.move and res.partner.")
                    elif (model_name, tuple(fields)) not in read_refs:
                        _error(errors, path, "reference_mismatch", "Declared read permissions must match a graph-verified data reference.")
                if section == "write" and (operation.get("model") != "mail.activity" or operation.get("operation") != "create" or operation.get("approval") != "per_item"):
                    _error(errors, path, "policy", "The only write allowed in this pilot is per-item approved mail.activity creation.")
                elif section == "write" and (not isinstance(operation.get("fields"), list)
                        or ("mail.activity", tuple(operation.get("fields", []))) not in write_refs):
                    _error(errors, path, "reference_mismatch", "Declared writes must match the graph-verified activity reference.")
        approval = permissions.get("human_approval")
        if _check_keys(approval, APPROVAL_KEYS, APPROVAL_KEYS, "$.permissions.human_approval", errors):
            if approval.get("publication") is not True or approval.get("effects") is not True or approval.get("stale_digest_policy") != "deny":
                _error(errors, "$.permissions.human_approval", "policy", "Publication/effect approval and stale-digest denial are mandatory.")

    workflow = contract.get("workflow")
    if not isinstance(workflow, list) or [item.get("type") for item in workflow if isinstance(item, dict)] != WORKFLOW:
        _error(errors, "$.workflow", "workflow", "Workflow steps must follow the approved collections sequence exactly.")
    if isinstance(workflow, list):
        for index, step in enumerate(workflow):
            if _check_keys(step, STEP_KEYS, STEP_KEYS, f"$.workflow[{index}]", errors):
                if not isinstance(step.get("failure_policy"), str) or step.get("failure_policy") not in {"stop", "mark_unknown"}:
                    _error(errors, f"$.workflow[{index}].failure_policy", "enum", "Unsupported failure policy.")

    ui = contract.get("ui")
    if not isinstance(ui, list):
        _error(errors, "$.ui", "type", "Expected a UI component list.")
    else:
        for index, component in enumerate(ui):
            path = f"$.ui[{index}]"
            if _check_keys(component, UI_KEYS, UI_KEYS, path, errors) and (
                    not isinstance(component.get("type"), str) or component.get("type") not in ALLOWED_UI):
                _error(errors, path + ".type", "ui_not_allowed", "The UI component is not in the server-side allow-list.")

    for section, keys, required in (("expected_results", RESULT_KEYS, {"key", "type"}),
                                    ("verification", VERIFICATION_KEYS, {"key", "source", "expected"})):
        values = contract.get(section)
        if not isinstance(values, list) or (section == "verification" and not values):
            _error(errors, f"$.{section}", "type", "A non-empty list is required.")
            continue
        for index, value in enumerate(values):
            path = f"$.{section}[{index}]"
            if _check_keys(value, keys, required, path, errors) and section == "verification":
                if (not isinstance(value.get("source"), str)
                        or value.get("source") not in {"live_orm", "causal_evidence", "postcondition"}
                        or value.get("on_unavailable") != "unknown"):
                    _error(errors, path, "verification", "Verification must use an allowed source and report unavailable evidence as unknown.")

    provenance = contract.get("provenance")
    if _check_keys(provenance, PROVENANCE_KEYS, {"source_kind", "odoo_version", "graph_evidence"}, "$.provenance", errors):
        if not isinstance(provenance.get("source_kind"), str) or provenance.get("source_kind") not in {"user_intent", "human_edit", "native_template"}:
            _error(errors, "$.provenance.source_kind", "enum", "Unsupported provenance source.")
        if not isinstance(provenance.get("graph_evidence"), list) or not provenance.get("graph_evidence"):
            _error(errors, "$.provenance.graph_evidence", "provenance", "Graph evidence is required.")
        if provenance.get("odoo_version") != release.version:
            _error(errors, "$.provenance.odoo_version", "compatibility", "Contract must target the current Odoo build.")

    compatibility = contract.get("compatibility")
    if _check_keys(compatibility, COMPATIBILITY_KEYS, COMPATIBILITY_KEYS, "$.compatibility", errors):
        if compatibility.get("odoo_major") != 20:
            _error(errors, "$.compatibility.odoo_major", "compatibility", "This laboratory prototype supports only Odoo 20.")
        if not isinstance(compatibility.get("required_addons"), list):
            _error(errors, "$.compatibility.required_addons", "type", "Expected an addon list.")

    return {"valid": not errors, "errors": errors, "digest": digest, "schema_version": "1.0",
            "graph": ({"version": graph["version"], "source_sha256": graph["source_sha256"],
                       "overlay_sha256": graph["overlay_sha256"]} if graph else {})}
