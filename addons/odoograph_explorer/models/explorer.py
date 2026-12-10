import json
from functools import lru_cache
from pathlib import Path

from odoo import api, models
from odoo.exceptions import AccessError

from odoo.addons.odoograph_causal_lab.origins import DATABASE, EPOCH, POLICY


@lru_cache(maxsize=1)
def structural_snapshot():
    path = Path(__file__).resolve().parents[1] / "data" / "structural_graph.json"
    return json.loads(path.read_text(encoding="utf-8"))


class Explorer(models.AbstractModel):
    _name = "odoograph.explorer"
    _description = "Odoograph Explorer Read API"

    def _check_reader(self):
        if (self.env.cr.dbname != DATABASE or self.env.su
                or not self.env.user.has_group("odoograph_causal_lab.group_reader")):
            raise AccessError(self.env._("Explorer data is unavailable."))

    @api.model
    def overview(self):
        self._check_reader()
        self.env.cr.execute("""
            SELECT count(*), max(created_at), count(*) FILTER (WHERE payload->>'family' IS NOT NULL)
              FROM odoograph_causal_event
             WHERE kind = 'origin' AND (payload->>'requester')::int = %s
               AND (payload->>'company')::int = ANY(%s)
        """, (self.env.uid, self.env.companies.ids))
        total, last_seen, _ = self.env.cr.fetchone()
        self.env.cr.execute("""
            SELECT count(*) FROM odoograph_causal_loss l
             WHERE EXISTS (SELECT 1 FROM odoograph_causal_event e
               WHERE e.execution = l.execution AND e.kind = 'origin'
                 AND (e.payload->>'requester')::int = %s
                 AND (e.payload->>'company')::int = ANY(%s))
        """, (self.env.uid, self.env.companies.ids))
        losses = self.env.cr.fetchone()[0]
        config = self.env["ir.config_parameter"].sudo()
        policy = config.get_str(POLICY)
        enabled = False
        if policy:
            import json
            try:
                enabled = json.loads(policy).get("enabled") is True
            except (ValueError, AttributeError):
                pass
        return {"executions": total, "last_seen": last_seen.isoformat() if last_seen else None,
                "recorded_losses": losses, "capture_enabled": enabled,
                "retention_days": config.get_int("odoograph.causal.retention_days", 7),
                "coverage": "partial", "scope": "Enrolled Odoo ORM operations only; external effects and gaps remain unknown."}

    @api.model
    def activity(self, offset=0, limit=25):
        self._check_reader()
        offset, limit = max(0, int(offset)), max(1, min(50, int(limit)))
        self.env.cr.execute("""
            SELECT payload, created_at FROM odoograph_causal_event
             WHERE kind = 'origin' AND (payload->>'requester')::int = %s
               AND (payload->>'company')::int = ANY(%s)
             ORDER BY created_at DESC, id DESC LIMIT %s OFFSET %s
        """, (self.env.uid, self.env.companies.ids, limit + 1, offset))
        rows = self.env.cr.fetchall()
        more = len(rows) > limit
        return {"items": [{"id": payload["execution"], "family": payload.get("family", "unknown"),
                           "session": payload.get("session"), "parent_session": payload.get("parent_session"),
                           "requester": payload.get("requester"), "execution_actor": payload.get("execution_actor"),
                           "date": created_at.isoformat(), "coverage": "partial"}
                          for payload, created_at in rows[:limit]],
                "has_more": more, "next_offset": offset + limit if more else None, "limit": limit}

    @api.model
    def execution(self, execution_id, operation_offset=0, effect_offset=0, page_size=25):
        self._check_reader()
        result = self.env["odoograph.causal.store"].execution(
            str(execution_id), int(operation_offset), int(effect_offset), int(page_size))
        if not result.get("observed"):
            return {"schema": "odoograph.causal.execution.v1", "id": str(execution_id),
                    "family": "unknown", "observed": False, "coverage": "unknown",
                    "outcome": "unknown", "operations": [], "effects": [], "sources": [],
                    "recorded_losses": 0, "native_session": None, "parent_session": None,
                    "operations_truncated": False, "effects_truncated": False,
                    "next_operation_offset": None, "next_effect_offset": None,
                    "limit": "The execution is absent or not visible under current access."}
        return result

    @api.model
    def resolve(self, reference):
        self._check_reader()
        result = self.env["odoograph.causal.store"].resolve(str(reference))
        if not result:
            return None
        # Deliberately omit payload values and physical row identity from the product UI.
        return {"reference": reference, "model": result.get("model"), "record": result.get("record"),
                "fields": result.get("fields", []), "verb": result.get("verb"),
                "attribution": "prepared evidence; consult execution for reconciliation"}

    @api.model
    def catalog(self):
        self._check_reader()
        found, edges = [], []
        for model_name in ("ai.agent", "ai.skill", "ai.tool"):
            if model_name not in self.env:
                continue
            model = self.env[model_name]
            self.env.cr.execute("SELECT to_regclass(%s)", (model._table,))
            if not model._auto or not self.env.cr.fetchone()[0]:
                continue
            if not model.has_access("read"):
                continue
            fields = [name for name in ("display_name", "skill_ids", "tool_ids")
                      if name in model._fields and model._has_field_access(model._fields[name], "read")]
            records = model.search_read([], fields, limit=50, order="id")
            for record in records:
                found.append({"model": model_name, "id": record["id"],
                              "name": record.get("display_name") or f"{model_name} #{record['id']}",
                              "source": "live Odoo model", "status": "observed"})
                for relation in ("skill_ids", "tool_ids"):
                    for target in record.get(relation, []):
                        if isinstance(target, (list, tuple)) and len(target) >= 2:
                            edges.append({"from": f"{model_name}:{record['id']}",
                                          "to": f"{relation.removesuffix('_ids')}:{target[0]}",
                                          "label": relation.removesuffix("_ids"),
                                          "source": f"{model_name}.{relation}", "status": "declared"})
        return {"agents": found, "edges": edges, "available": bool(found),
                "message": "Discovered through current user's Odoo permissions." if found else
                "AI agent/tool models are not readable or not installed for this user."}

    @api.model
    def structure_graph(self, query="", node_id="", offset=0, limit=25):
        self._check_reader()
        graph = structural_snapshot()
        node_index = {node["id"]: node for node in graph["nodes"]}
        edge_rows = graph["edges"]
        offset, limit = max(0, int(offset)), max(1, min(50, int(limit)))
        query = str(query or "").strip().casefold()[:120]
        if node_id:
            center = node_index.get(str(node_id))
            if not center:
                return {"nodes": [], "edges": [], "selected": None, "total": 0,
                        "has_more": False, "scope": graph["scope"]}
            matches = [center]
            connected = [edge for edge in edge_rows
                         if edge["from"] == center["id"] or edge["to"] == center["id"]]
            visible_edges = connected[offset:offset + 100]
            related_ids = {center["id"]} | {edge["from"] for edge in visible_edges} | {edge["to"] for edge in visible_edges}
            visible_nodes = [node_index[key] for key in related_ids if key in node_index]
            return {"nodes": visible_nodes, "edges": visible_edges, "selected": center["id"],
                    "total": len(connected), "offset": offset,
                    "has_more": offset + len(visible_edges) < len(connected),
                    "next_offset": offset + len(visible_edges) if offset + len(visible_edges) < len(connected) else None,
                    "scope": graph["scope"], "version": graph["odoo_version"],
                    "source_sha256": graph["source_sha256"]}
        all_matches = [node for node in graph["nodes"] if not query or
                       query in node["id"].casefold() or query in node["label"].casefold()
                       or query in node["type"].casefold()]
        page = all_matches[offset:offset + limit]
        ids = {node["id"] for node in page}
        adjacent = [edge for edge in edge_rows if edge["from"] in ids or edge["to"] in ids]
        return {"nodes": page, "edges": adjacent[:100], "selected": None,
                "total": len(all_matches), "offset": offset, "limit": limit,
                "has_more": offset + len(page) < len(all_matches),
                "next_offset": offset + len(page) if offset + len(page) < len(all_matches) else None,
                "edges_truncated": len(adjacent) > 100, "scope": graph["scope"],
                "version": graph["odoo_version"], "source_sha256": graph["source_sha256"]}
