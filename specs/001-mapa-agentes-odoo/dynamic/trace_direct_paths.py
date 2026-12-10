"""Verify synchronous AI action and typed AI field with an isolated loopback provider."""

import json
from unittest.mock import patch

from odoo import Command


assert env.cr.dbname == "inv00_worker_20261210"
assert env["ir.config_parameter"].sudo().get_str("ai.endpoint") == "http://127.0.0.1:18084"
user = env.ref("base.user_admin")
fixture_name = "INV00 synchronous initial"
sync_final = "INV00 synchronous verified"
field_final = "INV00 AI field verified"
actions = env.registry["ir.actions.server"]
original_dispatch = actions._ai_tool_run
original_action = actions._ai_action_run


def synchronous():
    record = env["res.partner.category"].with_user(user).create({"name": fixture_name})
    model_id = env["ir.model"]._get_id(record._name)
    tool = env["ir.actions.server"].create({
        "name": "INV00 sync tool", "model_id": model_id, "state": "code", "use_in_ai": True,
        "ai_tool_name": "inv00_sync_rename", "code": (
            "record.write({'name': 'INV00 synchronous verified'})\n"
            "ai['result'] = {'response': 'Laboratory category renamed'}"
        ),
    })
    action = env["ir.actions.server"].create({
        "name": "INV00 synchronous action", "model_id": model_id, "state": "ai",
        "ai_tool_ids": [Command.set(tool.ids)], "ai_action_prompt": "<p>Use the assigned laboratory tool.</p>",
    })
    count_before = env["ai.session"].sudo().search_count([])
    dispatches, history = [], []

    def observe_dispatch(self, target, args, context):
        if self.id == tool.id:
            dispatches.append({
                "name": self.ai_tool_name, "session_id": context.get("session_id"),
                "agent_id": context.get("agent_id"), "technical_action_sudo": self.env.su,
                "actor_matches": self.env.uid == user.id,
            })
        return original_dispatch(self, target, args, context)

    def observe_result(self, target):
        response, tool_results = original_action(self, target)
        if self.id == action.id:
            history.extend({"tool": item["action"].ai_tool_name, "error": bool(item["error"]),
                            "result": item["result"]}
                           for item in tool_results)
        return response, tool_results

    with patch.object(actions, "_ai_tool_run", observe_dispatch), patch.object(actions, "_ai_action_run", observe_result):
        action.with_user(user).with_context(active_model=record._name, active_id=record.id, active_ids=record.ids).run()
    record.flush_recordset(["name"])
    env.cr.execute("SELECT name, write_uid FROM res_partner_category WHERE id = %s", (record.id,))
    value, uid = env.cr.fetchone()
    after = value.get("en_US") if isinstance(value, dict) else value
    assert after == sync_final and uid == user.id
    assert len(dispatches) == 1 and dispatches[0]["actor_matches"]
    assert not dispatches[0]["session_id"] and not dispatches[0]["agent_id"]
    assert len(history) == 1 and not history[0]["error"]
    assert env["ai.session"].sudo().search_count([]) == count_before
    return {"case": "synchronous_server_action", "dispatches": dispatches, "tool_history": history,
            "model": record._name, "before": fixture_name, "after": after, "write_uid_matches": True,
            "persistent_session_created": False}


def ai_field():
    field_name = "x_inv00_dynamic_ai_field"
    partner = env["res.partner"].with_user(user).create({"name": "INV00 synthetic field target"})
    model_id = env["ir.model"]._get_id(partner._name)
    field = env["ir.model.fields"].create({
        "name": field_name, "field_description": "INV00 synthetic AI field", "model_id": model_id,
        "state": "manual", "ttype": "char", "ai": True, "system_prompt": "<p>Return the synthetic verification text.</p>",
    })
    field_def = partner._fields[field_name]
    assert field.ai
    count_before = env["ai.session"].sudo().search_count([])
    before = partner[field_name]
    with patch.object(actions, "_ai_tool_run", side_effect=AssertionError("unexpected tool dispatch")) as dispatch:
        partner._fill_ai_field(field_def)
        assert dispatch.call_count == 0
    partner.flush_recordset([field_name])
    env.cr.execute("SELECT x_inv00_dynamic_ai_field, write_uid FROM res_partner WHERE id = %s", (partner.id,))
    after, uid = env.cr.fetchone()
    assert not before and after == field_final and uid == user.id
    assert env["ai.session"].sudo().search_count([]) == count_before
    return {"case": "ai_field", "field": field_name, "model": partner._name, "before": before,
            "after": after, "tool_dispatches": 0, "write_uid_matches": True, "persistent_session_created": False}


cases = []
for test in (synchronous, ai_field):
    try:
        cases.append(test())
    finally:
        env.cr.rollback()
print("INV00_DIRECT_PATHS=" + json.dumps({"database": env.cr.dbname, "cases": cases}))
