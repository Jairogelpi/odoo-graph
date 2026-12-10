"""Prepare synthetic fixtures in the dedicated INV-00.04 database."""

import json

from odoo import Command, fields


assert env.cr.dbname == "inv00_worker_20261210"
params = env["ir.config_parameter"].sudo()
assert not params.get_str("ai.endpoint")
assert not env["base.automation"].search_count([("name", "=", "INV00 worker schedule")])
cron = env.ref("base_automation.ir_cron_data_base_automation_check")
env["ir.cron"].search([("active", "=", True)]).write({"active": False})
params.set_str("ai.endpoint", "http://127.0.0.1:18084")
params.set_bool("ai.use_webhook", False)
account = env["iap.account"].get("odoo_ai", force_create=False)
if not account:
    service = env["iap.service"].search([("technical_name", "=", "odoo_ai")], limit=1)
    env["iap.account"].create({"service_id": service.id, "name": "INV00 local simulator account"})

tool = env.ref("ai.ir_actions_server_update_records")
skill = env["ai.skill"].create({
    "name": "INV00 worker skill", "instructions": "Update only the laboratory category.",
    "tool_ids": [Command.set(tool.ids)],
})
agent = env["ai.agent"].with_context(install_mode=True).create({
    "name": "INV00 worker agent", "system_prompt": "Handle only the synthetic cron experiment.",
    "skill_ids": [Command.set(skill.ids)],
})
category = env["res.partner.category"].create({"name": "INV00 worker original"})
automation = env["base.automation"].with_context(ai_preset_trigger="on_schedule")
rule = automation.create({
    "name": "INV00 worker schedule", "active": False, "ai_agent_id": agent.id,
    "model_id": env["ir.model"]._get_id("ai.automation.trigger"), "trigger": "on_time",
    "trg_date_id": env["ir.model.fields"]._get("ai.automation.trigger", "prev_trigger_date").id,
    "trg_date_range": 6, "trg_date_range_type": "hour", "trg_date_range_mode": "after",
    "ai_action_prompt": "<p>Use the assigned skill to rename the synthetic category.</p>",
})
trigger = env["ai.automation.trigger"].create({"automation_id": rule.id, "next_trigger_date": fields.Datetime.now()})
rule.filter_domain = repr([("id", "=", trigger.id)])
cron.write({"active": False, "user_id": env.ref("base.user_admin").id})
env.cr.commit()
print("INV00_WORKER_FIXTURE=" + json.dumps({
    "database": env.cr.dbname, "skill_id": skill.id, "agent_id": agent.id, "record_id": category.id,
    "rule_id": rule.id, "trigger_id": trigger.id, "job_id": cron.id, "job_user_id": cron.user_id.id,
}))
