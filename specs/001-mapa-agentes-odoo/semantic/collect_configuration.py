"""Export semantic configuration facts from inv00_lab without prompts or business data."""

import json


assert env.cr.dbname == "inv00_lab"


def model(name):
    return env[name].sudo().with_context(active_test=False)


def facts(records, scalar_names=(), references=None):
    external_ids = records.get_external_id()
    result = []
    for record in records.sorted("id"):
        row = {"id": record.id, "xmlid": external_ids.get(record.id) or None}
        for field in scalar_names:
            if field in record._fields:
                row[field] = record[field]
        for field, converter in (references or {}).items():
            if field in record._fields:
                row[field] = converter(record[field])
        result.append(row)
    return result


def ids(records):
    return records.ids


def native_schema(raw):
    if not raw:
        return None
    try:
        return json.loads(raw, object_hook=lambda mapping: {
            key: value for key, value in mapping.items()
            if not (key in {"description", "$comment", "examples"} and not isinstance(value, dict))
        })
    except (ValueError, TypeError):
        return {"parse_status": "invalid_json"}


def collect():
    agents = model("ai.agent").search([])
    skills = agents.skill_ids | model("ai.skill").search([])
    defaults = {str(agent.id): agent._get_default_tools().ids for agent in agents}
    tools = (skills.tool_ids | model("ir.actions.server").browse(sorted({tool for ids in defaults.values() for tool in ids}))
             | model("ir.actions.server").search(["|", ("use_in_ai", "=", True), ("use_in_mcp", "=", True)]))
    composers = model("ai.composer").search([("ai_agent_id", "!=", False)])
    automations = model("base.automation").search([("ai_agent_id", "!=", False)])
    sources = model("ai.agent.source").search([("agent_id", "in", agents.ids)])
    prompts = composers.available_prompt_ids
    actions = automations.action_server_ids
    result = {
        "db": env.cr.dbname,
        "odoo_version": odoo.release.version,
        "agents": facts(agents, ("name", "active", "is_system_agent"),
                        {"skill_ids": ids, "allowed_agent_ids": ids}),
        "default_tools": defaults,
        "skills": facts(skills, ("name", "is_native_skill"), {"tool_ids": ids}),
        "tools": facts(tools, ("name", "ai_tool_name", "use_in_ai", "use_in_mcp", "is_readonly", "state"),
                       {"model_id": lambda r: r.model or None}),
        "tool_schemas": {str(tool.id): native_schema(tool.ai_tool_schema) for tool in tools},
        "composers": facts(composers, ("interface_key", "is_system_default"), {
            "ai_agent_id": lambda r: r.id, "focused_model_id": lambda r: r.model or None,
        }),
        "automations": facts(automations, ("trigger", "active"), {
            "ai_agent_id": lambda r: r.id, "model_id": lambda r: r.model or None,
            "action_server_ids": ids, "ai_automation_trigger_ids": ids,
        }),
        "actions": facts(actions, ("state",), {"model_id": lambda r: r.model or None}),
        "sources": facts(sources, ("type", "status", "is_active", "is_folder"), {
            "agent_id": lambda r: r.id, "parent_id": lambda r: r.id or None,
            "attachment_id": lambda r: bool(r), "web_page_id": lambda r: bool(r),
        }),
        "prompts": facts(prompts, (), {"composer_id": lambda r: r.id}),
        "model_access": {},
    }
    relevant = {"ai.agent", "ai.skill", "ai.session", "ai.agent.source", "ir.actions.server",
                "res.partner.category", "res.currency", "base.automation"}
    for record in model("ir.access").search([("model_id.model", "in", sorted(relevant))]):
        rule = {"id": record.id, "group": record.group_id.get_external_id().get(record.group_id.id) if record.group_id else None,
                "operation": record.operation if "operation" in record._fields else None,
                "has_domain": bool(record.domain) if "domain" in record._fields else None}
        result["model_access"].setdefault(record.model_id.model, []).append(rule)
    return result


try:
    print("INV00_SEMANTIC_CONFIG=" + json.dumps(collect(), ensure_ascii=False))
finally:
    env.cr.rollback()
