"""Verify the committed worker effect from a fresh transaction, then disarm the fixture."""

import json


assert env.cr.dbname == "inv00_worker_20261210"
rule = env["base.automation"].search([("name", "=", "INV00 worker schedule")], limit=1)
cron = env.ref("base_automation.ir_cron_data_base_automation_check")
assert rule and rule.active and cron.active and rule.last_run
agent = rule.ai_agent_id
session = env["ai.session"].sudo().search([("agent_id", "=", agent.id), ("parent_session_id", "=", False)])
assert len(session) == 1 and session.loop_state == "ready"
assert "Tool auto-confirmation is enabled" in json.dumps(session.request_payload)
assert not session.auto_confirm
assert session.request_context.get("cron_id") == cron.id
assert session.request_user_id == cron.user_id
assert rule.ai_automation_trigger_ids.next_trigger_date > rule.last_run

record = env["res.partner.category"].search([("name", "=", "INV00 worker verified")], limit=1)
assert record and record.write_uid == cron.user_id
assert not env["res.partner.category"].search_count([("name", "=", "INV00 worker original")])
results = [
    {key: part[key] for key in ("tool_name", "tool_call_id", "success")}
    for event in session._get_history() for part in event["content"] if part["type"] == "tool_result"
]
assert [item["tool_name"] for item in results] == ["ai_tool_load_skills", "ai_tool_update_records"]
assert all(item["success"] for item in results)
assert any("INV00 worker finished" in (message.body or "") for message in session.channel_id.message_ids)

data = {
    "database": env.cr.dbname, "job_id": cron.id, "cron_context_matches": True, "session_id": session.id,
    "job_actor_matches_session_and_write_uid": True, "auto_confirm_in_request_context": True,
    "auto_confirm_after_finish": session.auto_confirm,
    "cron_last_run_utc": str(rule.last_run), "next_slot_utc": str(rule.ai_automation_trigger_ids.next_trigger_date),
    "session_state": session.loop_state, "tool_results": results, "model": record._name,
    "before": "INV00 worker original", "after": record.name, "committed_in_separate_connection": True,
    "final_message_published": True, "provider": "loopback_simulator",
}
rule.active = False
cron.active = False
env["ir.config_parameter"].sudo().search([("key", "in", ["ai.endpoint", "ai.use_webhook"])]).unlink()
env["iap.account"].sudo().search([("name", "=", "INV00 local simulator account")]).unlink()
env.cr.commit()
data["job_disarmed"] = not cron.active and not rule.active
assert data["job_disarmed"]
print("INV00_WORKER_RESULT=" + json.dumps(data))
