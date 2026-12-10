"""Reproduce the native chat turn for INV-00.04 from Odoo Shell in the routes lab."""

import json
from unittest.mock import patch

from odoo import Command
from odoo.addons.ai.utils.ai_utils import UserInputResponse


DATABASE = "inv00_routes_20261210"
INITIAL = "INV00 dynamic original"
UPDATED = "INV00 dynamic verified"
SOURCE_TEXT = "INV00 synthetic source: the approved category name is INV00 dynamic verified."
VECTOR = [0.1] * 1536


def completion(*parts):
    return {"result": {"role": "assistant", "content": list(parts), "provider_metadata": {}}}


def tool_round(session, content):
    restored = session._get_completion_env()
    session.with_env(restored)._process_completion_result(content)
    return {"user_matches": restored.uid == session.request_user_id.id, "sudo": restored.su}


def event_summary(session):
    return [
        {
            "role": event["role"],
            "parts": [
                {key: part[key] for key in ("type", "name", "call_id", "tool_name", "tool_call_id", "success") if key in part}
                for part in event.get("content", [])
            ],
        }
        for event in session._get_history()
    ]


def run_case(revoke):
    company = env["res.company"].create({"name": "INV00 synthetic company"})
    internal = env.ref("base.group_user")
    manager = env.ref("base.group_partner_manager")
    user = env["res.users"].with_context(no_reset_password=True, tracking_disable=True).create({
        "name": "INV00 dynamic user", "login": "inv00_dynamic_probe",
        "company_id": company.id, "company_ids": [Command.set(company.ids)],
        "group_ids": [Command.set((internal | manager).ids)],
    })
    category = env["res.partner.category"].create({"name": INITIAL})
    tool = env.ref("ai.ir_actions_server_update_records")
    skill = env["ai.skill"].create({
        "name": "INV00 synthetic skill",
        "instructions": "Only propose the synthetic category update described by the source.",
        "tool_ids": [Command.set(tool.ids)],
    })
    agent = env["ai.agent"].create({
        "name": "INV00 dynamic agent",
        "system_prompt": "Handle the synthetic inventory category exercise.",
        "skill_ids": [Command.set(skill.ids)],
    })
    attachment = env["ir.attachment"].create({
        "name": "inv00-dynamic-source.txt", "mimetype": "text/plain", "raw": SOURCE_TEXT.encode(),
    })
    source = env["ai.agent.source"].create({"agent_id": agent.id, "attachment_id": attachment.id})
    env["ai.embedding"].create({
        "res_model": "ir.attachment", "res_id": attachment.id, "content": SOURCE_TEXT,
        "embedding_model": agent.embedding_model, "embedding_vector": VECTOR,
    })
    requester = agent.with_user(user).with_context(
        allowed_company_ids=company.ids, active_company_ids=company.ids,
    )
    channel = requester._create_ai_chat_channel("INV00 dynamic trace")
    session = requester.env["ai.session"].sudo().create({
        "agent_id": agent.id, "channel_id": channel.id,
        "state": {"loaded_skills": skill.ids}, "enable_web_search": False,
    })
    record_type = env.registry["res.partner.category"]
    action_type = env.registry["ir.actions.server"]
    original_write = record_type.write
    original_dispatch = action_type._ai_tool_run
    writes, denied_writes, dispatches = [], [], []

    def observe_write(records, values):
        if category.id not in records.ids or "name" not in values:
            return original_write(records, values)
        observation = {
            "uid_matches_requester": records.env.uid == user.id,
            "sudo": records.env.su,
            "operation": "write", "field": "name",
        }
        try:
            result = original_write(records, values)
        except Exception as error:
            denied_writes.append(observation | {"exception": type(error).__name__})
            raise
        writes.append(observation)
        return result

    def observe_dispatch(actions, record, arguments, context):
        if actions.id == tool.id:
            dispatches.append({
                "tool": actions.ai_tool_name,
                "confirmed": context["tool_request_confirmed"],
                "uid_matches_requester": actions.env.uid == user.id,
                "technical_action_sudo": actions.env.su,
            })
        return original_dispatch(actions, record, arguments, context)

    model_module = "odoo.addons.ai.models.ai_session"
    with (
        patch.object(env.registry["ai.embedding"], "_get_embeddings", return_value={"embeddings": [VECTOR]}) as embeddings,
        patch(model_module + ".get_odoo_ai_connection_data", return_value={"endpoint": "http://127.0.0.1:1"}),
        patch(model_module + ".call_odoo_ai_transport", side_effect=AssertionError("unexpected external call")) as transport,
        patch.object(record_type, "write", observe_write),
        patch.object(action_type, "_ai_tool_run", observe_dispatch),
    ):
        origin = channel.with_env(requester.env).message_post(
            body="Read the synthetic source and propose the change.", message_type="comment",
            subtype_xmlid="mail.mt_comment",
        )
        states = [session.loop_state]
        before = category.name
        session._submit_agent_request(origin._convert_to_parts())
        states.append(session.loop_state)
        payload = session.request_payload
        assert SOURCE_TEXT in json.dumps(payload)
        assert f"(source_id: {source.id})" in json.dumps(payload)
        assert tool.ai_tool_name in session.env["ir.actions.server"].browse(session.state["available_tools"]).mapped("ai_tool_name")
        trace = {
            "case": "permission_revoked" if revoke else "confirmed",
            "source": {"kind": "synthetic attachment", "status": source.status, "chunk_in_request": True},
            "request": {"user_matches": session.request_user_id == user, "company_matches": session.request_context["allowed_company_ids"] == company.ids,
                        "user_message_persisted": bool(origin.id), "tool_in_catalog": True},
            "related_model": category._name,
            "before": before,
        }
        tool_args = {
            "explanation": "Apply the synthetic source instruction", "preview_menus": [],
            "updates": [{"model_name": category._name, "domain": repr([("id", "=", category.id)]),
                         "changes": [{"field": "name", "value": UPDATED}]}],
        }
        identity = tool_round(session, completion({"type": "tool_call", "name": tool.ai_tool_name, "args": tool_args, "call_id": 1}))
        states.append(session.loop_state)
        assert session.loop_state == "waiting_confirmation"
        assert UPDATED in session.pending_tool_call["user_input_request"]["body"]
        assert category.name == before and not writes
        trace["callback_context"] = identity
        trace["preview"] = {"kind": session.pending_tool_call["user_input_request"]["type"], "business_value": category.name}
        if revoke:
            user.write({"group_ids": [Command.unlink(manager.id)]})
            assert manager not in user.all_group_ids
        session.with_env(requester.env).sudo()._resume_pending_interaction({
            "kind": "confirmation", "value": UserInputResponse.CONFIRM_ONCE,
        })
        states.append(session.loop_state)
        assert session.loop_state == "waiting_model"
        trace["confirmation"] = "confirm_once"
        trace["after_confirmation"] = category.name
        tool_result = next(
            part for event in session._get_history() for part in event.get("content", [])
            if part.get("type") == "tool_result" and part.get("tool_call_id") == 1
        )
        assert tool_result["success"] is not revoke
        trace["tool_result"] = {"success": tool_result["success"]}
        if revoke:
            assert "not allowed" in json.dumps(tool_result).lower()
            trace["tool_result"]["access_denied"] = True
        final_text = "The change was denied by Odoo." if revoke else "The synthetic category was updated."
        tool_round(session, completion({"type": "text", "text": final_text}))
        states.append(session.loop_state)
        expected = INITIAL if revoke else UPDATED
        category.flush_recordset(["name"])
        env.cr.execute("SELECT name FROM res_partner_category WHERE id = %s", (category.id,))
        value, = env.cr.fetchone()
        assert value == expected or isinstance(value, dict) and expected in value.values()
        assert any(final_text in (message.body or "") for message in channel.message_ids)
        assert len(writes) == (0 if revoke else 1), (revoke, writes, denied_writes)
        assert all(write["uid_matches_requester"] and not write["sudo"] for write in writes)
        assert len(dispatches) == 2 and [item["confirmed"] for item in dispatches] == [False, True]
        assert all(item["uid_matches_requester"] for item in dispatches)
        assert states == ["ready", "waiting_model", "waiting_confirmation", "waiting_model", "ready"]
        assert transport.call_count == 0
        trace.update({
            "states": states, "dispatch": dispatches, "business_writes": writes, "denied_writes": denied_writes,
            "database_value_after": expected, "final_message_published": True,
            "events": event_summary(session), "embedding_responses_simulated": embeddings.call_count,
            "transport_calls": transport.call_count,
        })
        return trace


assert env.cr.dbname == DATABASE
traces = []
for revoke in (False, True):
    try:
        traces.append(run_case(revoke))
    finally:
        env.cr.rollback()
print("INV00_DYNAMIC_JSON=" + json.dumps({"database": DATABASE, "cases": traces}, ensure_ascii=False))
