import hashlib
import json

from odoo import release
from odoo.exceptions import AccessError, UserError

from odoo.addons.odoograph_explorer.models.explorer import structural_snapshot


def graph_for_models(env, model_names):
    """Overlay caller-readable live registry metadata on the sanitized graph."""
    snapshot = structural_snapshot()
    nodes = {node["id"]: dict(node) for node in snapshot["nodes"]}
    edges = list(snapshot["edges"])
    requested = sorted(set(model_names))
    live_metadata = {}

    for model_name in requested:
        if model_name not in env:
            raise UserError(env._("The model %s is not installed in this Odoo registry.", model_name))
        model = env[model_name]
        model.check_access("read")
        fields = sorted(model._fields)
        evidence = f"live_registry:model:{model_name}"
        node_id = f"model:{model_name}"
        if node_id in nodes:
            node = dict(nodes[node_id])
            node["evidence"] = list(node.get("evidence", [])) + [{"kind": "registered", "at": evidence}]
            node["version"] = release.version
            node["state"] = "installed"
            nodes[node_id] = node
        else:
            nodes[node_id] = {
                "id": node_id,
                "type": "model",
                "label": model_name,
                "version": release.version,
                "state": "installed",
                "evidence": [{"kind": "registered", "at": evidence}],
            }
        live_metadata[model_name] = {"fields": fields, "evidence": evidence}

    for source_name in requested:
        source = env[source_name]
        for field_name, field in source._fields.items():
            target_name = getattr(field, "comodel_name", None)
            if target_name not in live_metadata:
                continue
            edges.append({
                "from": f"model:{source_name}",
                "relation": "field_relates_to",
                "to": f"model:{target_name}",
                "version": release.version,
                "field": field_name,
                "field_type": field.type,
                "evidence": {"kind": "registered", "at": f"live_registry:{source_name}.{field_name}"},
            })

    canonical = json.dumps(live_metadata, sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256((snapshot["source_sha256"] + release.version + canonical).encode()).hexdigest()
    return {
        "nodes": nodes,
        "edges": edges,
        "version": release.version,
        "base_version": snapshot["odoo_version"],
        "source_sha256": snapshot["source_sha256"],
        "overlay_sha256": digest,
        "models": live_metadata,
    }


def model_evidence(graph, model_name):
    node = graph["nodes"].get(f"model:{model_name}")
    if not node:
        return []
    return [item["at"] for item in node.get("evidence", []) if item.get("kind") in {"registered", "declared"}]


def field_is_readable(env, model_name, field_name):
    model = env[model_name]
    field = model._fields.get(field_name)
    if not field:
        return False
    try:
        return model._has_field_access(field, "read")
    except (AccessError, AttributeError):
        return False
