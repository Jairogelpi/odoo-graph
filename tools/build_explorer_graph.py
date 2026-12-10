"""Build the read-only, structural Explorer projection from the verified graph."""

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "specs/001-mapa-agentes-odoo/semantic/graph.json"
OUTPUT = ROOT / "addons/odoograph_explorer/data/structural_graph.json"
NODE_TYPES = {"addon", "model", "web_extension"}
RELATIONS = {
    "depends_on",
    "registered_client_extension",
    "contributes_to_registered_model",
    "client_service_depends_on",
    "field_relates_to",
}
EVIDENCE = {"declared", "registered"}


def build():
    raw = json.loads(SOURCE.read_text(encoding="utf-8"))
    nodes = {}
    for node in raw["nodes"]:
        evidence = [item for item in node.get("evidence", []) if item.get("kind") in EVIDENCE]
        if node.get("type") not in NODE_TYPES or not evidence:
            continue
        nodes[node["id"]] = {
            **{key: node[key] for key in ("id", "type", "label", "version", "state") if key in node},
            "evidence": evidence,
        }

    edges = []
    for edge in raw["edges"]:
        evidence = edge.get("evidence", {})
        if (edge.get("relation") not in RELATIONS or edge.get("from") not in nodes
                or edge.get("to") not in nodes or evidence.get("kind") not in EVIDENCE):
            continue
        item = {key: edge[key] for key in ("from", "relation", "to", "version") if key in edge}
        item["evidence"] = evidence
        item.update({key: edge[key] for key in ("field", "field_type") if key in edge})
        edges.append(item)

    projection = {
        "schema": "odoograph.structural.snapshot.v1",
        "odoo_version": raw["odoo_version"],
        "database": raw["database"],
        "source": "specs/001-mapa-agentes-odoo/semantic/graph.json",
        "source_sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
        "scope": "Only declared/registered addon, model and web-extension structure. Excludes configured agents, execution identities, traces, business effects, raw paths and values.",
        "nodes": list(nodes.values()),
        "edges": edges,
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(projection, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"{len(nodes)} nodes, {len(edges)} edges; source sha256 {projection['source_sha256']}")


if __name__ == "__main__":
    build()
