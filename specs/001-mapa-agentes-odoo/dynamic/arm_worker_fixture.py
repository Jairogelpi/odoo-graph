"""Make the dedicated laboratory job eligible for the real Odoo cron worker."""

from datetime import timedelta
import json

from odoo import fields


assert env.cr.dbname == "inv00_worker_20261210"
assert env["ir.config_parameter"].sudo().get_str("ai.endpoint") == "http://127.0.0.1:18084"
rule = env["base.automation"].with_context(active_test=False).search(
    [("name", "=", "INV00 worker schedule")], limit=1,
)
assert rule and not rule.active and len(rule.ai_automation_trigger_ids) == 1
cron = env.ref("base_automation.ir_cron_data_base_automation_check")
rule.active = True
now = fields.Datetime.now()
rule.ai_automation_trigger_ids.next_trigger_date = now - timedelta(seconds=5)
cron.write({"active": True, "nextcall": now - timedelta(seconds=1)})
cron._trigger()
env.cr.commit()
print("INV00_WORKER_ARMED=" + json.dumps({"job": cron.id, "trigger": rule.ai_automation_trigger_ids.id,
                                         "configured_actor_id": cron.user_id.id}))
