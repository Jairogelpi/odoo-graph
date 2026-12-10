"""Verify record-triggered and time-based agent routes using isolated Odoo Shell."""

import json
from datetime import timedelta
from unittest.mock import patch

from odoo import Command, fields
from odoo.exceptions import AccessError


DATABASE = "inv00_routes_20261210"
INITIAL = "INV00.04 original"
UPDATED = "INV00.04 verified"
CONNECTION = "odoo.addons.ai.models.ai_session.get_odoo_ai_connection_data"
TRANSPORT = "odoo.addons.ai.models.ai_session.call_odoo_ai_transport"


def tool_message(tool, arguments, call_id):
    return {"result": {"role": "assistant", "provider_metadata": {}, "content": [
        {"type": "tool_call", "name": tool.ai_tool_name, "args": arguments, "call_id": call_id},
    ]}}


def deliver(session, response):
    requester = session._get_completion_env()
    session.with_env(requester)._process_completion_result(response)


def events(session):
    keys = ("type", "name", "call_id", "tool_name", "tool_call_id", "success")
    return [
        {"role": item["role"], "parts": [{key: part[key] for key in keys if key in part}
                                         for part in item.get("content", [])]}
        for item in session._get_history()
    ]


def fixture():
    company_a, company_b = env["res.company"].create([
        {"name": "INV00.04 company A"}, {"name": "INV00.04 company B"},
    ])
    group = env.ref("base.group_user") | env.ref("base.group_partner_manager")
    user = env["res.users"].with_context(no_reset_password=True, tracking_disable=True).create({
        "name": "INV00.04 caller", "login": "inv00_04_automation_fixture",
        "company_id": company_a.id, "company_ids": [Command.set([company_a.id, company_b.id])],
        "group_ids": [Command.set(group.ids)],
    })
    update = env.ref("ai.ir_actions_server_update_records")
    load = env.ref("ai.ir_actions_server_load_skills")
    skill = env["ai.skill"].create({
        "name": "INV00.04 write skill", "instructions": "Rename only the laboratory category.",
        "tool_ids": [Command.set(update.ids)],
    })
    agent = env["ai.agent"].create({
        "name": "INV00.04 agent", "system_prompt": "Handle the synthetic automation task.",
        "skill_ids": [Command.set(skill.ids)],
    })
    category = env["res.partner.category"].create({"name": INITIAL})
    return company_b, user, agent, skill, category, load, update


def make_automation(agent, company, scheduled):
    automation = env["base.automation"]
    if scheduled:
        target = env["ai.automation.trigger"]
        rule = automation.with_context(ai_preset_trigger="on_schedule").create({
            "name": "INV00.04 scheduled", "ai_agent_id": agent.id,
            "model_id": env["ir.model"]._get_id(target._name), "trigger": "on_time",
            "trg_date_id": env["ir.model.fields"]._get(target._name, "prev_trigger_date").id,
            "trg_date_range": 1, "trg_date_range_type": "hour", "trg_date_range_mode": "after",
            "ai_action_prompt": "<p>Use the assigned skill to rename the synthetic category.</p>",
        })
        due = env.cr.now() - timedelta(minutes=5)
        marker = target.create({"automation_id": rule.id, "next_trigger_date": due})
        rule.filter_domain = repr([("id", "=", marker.id)])
        return rule, marker
    partner = env["res.partner"].create({"name": "INV00.04 trigger original", "company_id": company.id})
    rule = automation.create({
        "name": "INV00.04 on write", "model_id": env["ir.model"]._get_id(partner._name),
        "trigger": "on_write", "trigger_field_ids": [Command.set(env["ir.model.fields"]._get(partner._name, "name").ids)],
        "filter_domain": repr([("id", "=", partner.id)]), "ai_agent_id": agent.id,
        "ai_action_prompt": "<p>Use the assigned skill to rename the synthetic category.</p>",
    })
    return rule, partner


def run_case(scheduled=False, revoke=False):
    company, user, agent, skill, category, load, update = fixture()
    rule, trigger_record = make_automation(agent, company, scheduled)
    assert rule.action_server_ids.state == "ai"
    caller = rule.with_user(user).with_context(allowed_company_ids=company.ids, active_company_ids=company.ids).env
    actions = env.registry["ir.actions.server"]
    categories = env.registry["res.partner.category"]
    original_dispatch = actions._ai_tool_run
    original_write = categories.write
    dispatches, writes = [], []

    def dispatch(action, record, arguments, context):
        if action in action.browse((load | update).ids):
            dispatches.append({"tool": action.ai_tool_name, "call_id": context.get("tool_call_id"),
                               "auto_confirm": context["auto_confirm"], "confirmed": context["tool_request_confirmed"],
                               "uid_matches": action.env.uid == user.id})
        return original_dispatch(action, record, arguments, context)

    def observe_write(records, values):
        result = original_write(records, values)
        if category.id in records.ids and "name" in values:
            writes.append({"model": records._name, "field": "name", "uid_matches": records.env.uid == user.id,
                           "sudo": records.env.su})
        return result

    def category_in_sql():
        category.flush_recordset(["name"])
        env.cr.execute("SELECT name FROM res_partner_category WHERE id = %s", (category.id,))
        value, = env.cr.fetchone()
        return (value.get("en_US") or next(iter(value.values()))) if isinstance(value, dict) else value

    with (
        patch(CONNECTION, return_value={"endpoint": "http://127.0.0.1:1"}),
        patch(TRANSPORT, side_effect=AssertionError("unexpected external call")) as transport,
        patch.object(actions, "_ai_tool_run", dispatch),
        patch.object(categories, "write", observe_write),
    ):
        schedule = None
        if scheduled:
            due = trigger_record.next_trigger_date
            assert due < env.cr.now()
            clock = caller["base.automation"].sudo()
            assert clock.search([("trigger", "in", ["on_time", "on_time_created", "on_time_updated"])]) == rule
            with patch.object(env.registry["ir.cron"], "_commit_progress", return_value=float("inf")) as commit_guard:
                clock._cron_process_time_based_actions()
                assert commit_guard.call_count == 1
            assert rule.last_run and trigger_record.next_trigger_date > env.cr.now()
            schedule = {"due": True, "next_slot_advanced": True, "last_run_recorded": True, "job_commit_suppressed": True}
        else:
            trigger_record.with_env(caller).write({"name": "INV00.04 trigger changed"})
            assert trigger_record.name == "INV00.04 trigger changed"
        session = env["ai.session"].sudo().search([("agent_id", "=", agent.id), ("parent_session_id", "=", False)])
        assert len(session) == 1 and session.loop_state == "waiting_model" and session.auto_confirm
        assert session.channel_id.from_ai_automation and session.request_user_id == user
        restored = session._get_completion_env()
        assert restored.uid == user.id and not restored.su and restored.companies == company
        trace = {
            "case": "schedule_confirmed" if scheduled else "company_revoked" if revoke else "record_change_confirmed",
            "trigger": "time_based_job_body" if scheduled else "orm_write",
            "trigger_model": trigger_record._name,
            "automation_session": True, "trigger_effect_observed": True,
            "action_state": rule.action_server_ids.state, "auto_confirm": session.auto_confirm,
            "request_user_matches": session.request_user_id == user, "company_matches": restored.companies == company,
            "completion_sudo": restored.su, "schedule": schedule,
            "before": category_in_sql(), "target_model": category._name,
        }
        states = [session.loop_state]
        if revoke:
            user.write({"company_ids": [Command.unlink(company.id)]})
            try:
                deliver(session, tool_message(load, {"skill_ids": skill.ids}, 1))
            except AccessError as error:
                assert "company access changed" in str(error).lower()
                trace["callback_denied"] = True
            else:
                raise AssertionError("A callback with revoked company access was accepted")
            states.append(session.loop_state)
            assert not dispatches and not writes and category_in_sql() == INITIAL
        else:
            deliver(session, tool_message(load, {"skill_ids": skill.ids}, 1))
            states.append(session.loop_state)
            assert session.loop_state == "waiting_model" and skill.id in session.state["loaded_skills"]
            assert update.id in session.state["available_tools"] and category_in_sql() == INITIAL
            arguments = {"explanation": "Apply the synthetic category change", "preview_menus": [],
                         "updates": [{"model_name": category._name, "domain": repr([("id", "=", category.id)]),
                                      "changes": [{"field": "name", "value": UPDATED}]}]}
            deliver(session, tool_message(update, arguments, 2))
            states.append(session.loop_state)
            assert session.loop_state == "waiting_model" and not session.pending_tool_call
            assert category_in_sql() == UPDATED
            final = {"result": {"role": "assistant", "provider_metadata": {}, "content": [
                {"type": "text", "text": "INV00.04 update complete"},
            ]}}
            deliver(session, final)
            states.append(session.loop_state)
            assert session.loop_state == "ready"
            assert any("INV00.04 update complete" in (msg.body or "") for msg in session.channel_id.message_ids)
            assert len(writes) == 1 and writes[0]["uid_matches"] and not writes[0]["sudo"]
            assert len(dispatches) == 2 and all(call["uid_matches"] and call["auto_confirm"] and call["confirmed"] for call in dispatches)
            assert [call["call_id"] for call in dispatches] == [1, 2]
        assert transport.call_count == 0
        trace.update({"states": states, "dispatch": dispatches, "writes": writes, "events": events(session),
                      "database_value_after": category_in_sql(), "transport_calls": transport.call_count})
        return trace


assert env.cr.dbname == DATABASE
traces = []
for scheduled, revoke in ((False, False), (False, True), (True, False)):
    try:
        traces.append(run_case(scheduled, revoke))
    finally:
        env.cr.rollback()
print("INV00_AUTOMATION_JSON=" + json.dumps({"database": DATABASE, "cases": traces}))
