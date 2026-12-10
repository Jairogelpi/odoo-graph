"""Odoo Shell experiment with synthetic contact tags in inv00_lab only."""

import json
from uuid import uuid4

from odoo import api, SUPERUSER_ID


if env.cr.dbname != "inv00_lab":
    raise RuntimeError("Run only in the INV-00 synthetic laboratory.")

registry = env.registry
actor = env.ref("base.user_admin").id
model = "res.partner.category"
marker = "INV00 closure " + uuid4().hex[:8]
created_ids = []


def new_env(cursor, uid=SUPERUSER_ID):
    return api.Environment(cursor, uid, {"lang": "en_US"})


def persisted_name(record_id):
    with registry.cursor() as cursor:
        cursor.execute("SELECT name->>'en_US' FROM res_partner_category WHERE id = %s", (record_id,))
        return cursor.fetchone()[0]


def test_case(guarded):
    suffix = " guarded" if guarded else " id-only"
    initial = marker + suffix + " before"
    intervening = marker + suffix + " intervening"
    proposed = marker + suffix + " proposed"
    with registry.cursor() as cursor:
        record = new_env(cursor)[model].create({"name": initial})
        record_id = record.id
        created_ids.append(record_id)
        cursor.commit()

    domain = [("id", "=", record_id)]
    if guarded:
        domain.append(("name", "=", initial))
    payload = [{"model_name": model, "domain": repr(domain),
                "changes": [{"field": "name", "value": proposed}]}]
    with registry.cursor() as cursor:
        context = {"tool_request_confirmed": False}
        new_env(cursor, actor)["ai.tool"]._ai_tool_update_records(context, "Synthetic preview", [], payload)
        preview = context["user_input_request"]
        assert preview["type"] == "confirmation" and proposed in preview["body"]
    before = persisted_name(record_id)

    with registry.cursor() as cursor:
        new_env(cursor)[model].browse(record_id).write({"name": intervening})
        cursor.commit()
    before_resume = persisted_name(record_id)

    with registry.cursor() as cursor:
        tool = new_env(cursor, actor)["ai.tool"]
        assert not tool.env.su
        try:
            result = tool._ai_tool_update_records({"tool_request_confirmed": True}, "Synthetic preview", [], payload)
            outcome = result["response"]
            cursor.commit()
        except ValueError as error:
            if not guarded or "No records were found" not in str(error):
                raise
            cursor.rollback()
            outcome = "no matching records"

    after = persisted_name(record_id)
    assert before == initial and before_resume == intervening
    assert after == (intervening if guarded else proposed)
    return {"guarded_domain": guarded, "preview_requested": True, "before": before,
            "intervening_value": before_resume, "approval_result": outcome, "after": after,
            "verified_query_in_separate_connection": True, "actor_superuser": False}


try:
    observations = [test_case(False), test_case(True)]
finally:
    with registry.cursor() as cursor:
        records = new_env(cursor)[model].browse(created_ids).exists()
        assert all(record.name.startswith(marker) for record in records)
        records.unlink()
        cursor.commit()

with registry.cursor() as cursor:
    assert not new_env(cursor)[model].browse(created_ids).exists()
print("INV00_CONFLICT " + json.dumps({"database": "inv00_lab", "observations": observations,
                                   "fixture_records_remaining": 0, "provider_calls": 0}))
