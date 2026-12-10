"""Pass to Odoo Shell on inv00_lab. Live automation and MCP captures on own fixtures only."""

import json
import urllib.error
import urllib.request
from datetime import timedelta
from time import perf_counter_ns
from unittest.mock import patch
from uuid import uuid4

from odoo import Command, SUPERUSER_ID, api, fields as odoo_fields, release


if env.cr.dbname != "inv00_lab":
    raise RuntimeError("Run only on the INV-00 laboratory database")
if env["base.automation"].sudo().search_count([("active", "=", True)]):
    raise RuntimeError("Laboratory has enabled automations on business fixtures")

registry = env.registry
admin = env.ref("base.user_admin")
uid, company = admin.id, admin.company_id.id
mark = "INV13L-" + uuid4().hex[:12]
quiet = {"allowed_company_ids":[company], "lang":"en_US",
         "tracking_disable":True, "mail_create_nosubscribe":True, "no_reset_password":True}
created, cases = [], []
MODEL, TABLE, FIELD = "sale.order", "sale_order", "client_order_ref"
MCP_URL = "http://127.0.0.1:8069/mcp"  # Odoo HTTP worker inside this container, not this process
CONNECTION = "odoo.addons.ai.models.ai_session.get_odoo_ai_connection_data"
TRANSPORT = "odoo.addons.ai.models.ai_session.call_odoo_ai_transport"
NO_RECEIVER = {"state":"unknown","scope":"no receiver witness"}
# Hook the defining class: registry classes are rebuilt when base.automation records change.
from odoo.addons.ai.models.ir_actions_server import IrActionsServer as actions
original_tool = actions._ai_tool_run
hook_calls = []


def hooked(self, record, arguments, tools_context):
    hook_calls.append({"tool":self.ai_tool_name,"uid":self.env.uid,"company":self.env.company.id,
                       "auto_confirm":bool(tools_context.get("auto_confirm")),
                       "confirmed":bool(tools_context.get("tool_request_confirmed"))})
    return original_tool(self, record, arguments, tools_context)


def new_env(cursor, actor=uid):
    return api.Environment(cursor, actor, dict(quiet))


def remember(record):
    created.append((record._name, record.id))
    return record.id


def snapshot(cursor, key):
    cursor.execute(f"SELECT {FIELD}, state, write_uid, xmin::text FROM {TABLE} WHERE id = %s", (key,))
    value, state, writer, row = cursor.fetchone()
    return {"value":value, "state":state, "writer":writer, "row_xid":row}


def witness(key):
    start = perf_counter_ns()
    with registry.cursor(readonly=True) as cursor:
        row = snapshot(cursor, key)
    row["witness_ms"] = (perf_counter_ns()-start)/1_000_000
    return row


def change(key, value):
    return {"model_name":MODEL,"domain":repr([("id","=",key)]),"changes":[{"field":FIELD,"value":value}]}


def record_case(name, key, actor, start, target, auth, error, staged, committed, tx, after, metadata):
    cases.append({
        "id":name, "model":MODEL, "record_id":key, "operation":"write", "field":FIELD,
        "actor_id":actor, "company_id":company, "tx":tx, "before":start, "target_value":target,
        "effective_access":auth, "error":error, "staged":staged, "commit_called":committed,
        "witness_after":after, "source":"live laboratory experiment", **metadata,
    })


def fixtures():
    with registry.cursor() as cursor:
        e = new_env(cursor, SUPERUSER_ID)
        partner = remember(e["res.partner"].create({"name":mark+" partner","company_id":company}))
        orders = [remember(e[MODEL].create({"partner_id":partner,"company_id":company,
                                             FIELD:f"{mark} {label} initial"}))
                  for label in ("automation","mcp","mcp denied")]
        users = []
        for label, groups in (("seller",("base.group_user","sales_team.group_sale_salesman_all_leads")),
                              ("restricted",("base.group_user",))):
            user = e["res.users"].create({
                "name":f"{mark} {label}", "login":f"{mark}-{label}",
                "company_id":company, "company_ids":[Command.set([company])],
                "group_ids":[Command.set([e.ref(xmlid).id for xmlid in groups])],
            })
            remember(user.partner_id)  # unlinking a user keeps its partner
            users.append(remember(user))
        expiry = odoo_fields.Datetime.now() + timedelta(hours=1)
        keys = [e["res.users.apikeys"].with_user(actor).sudo()._generate("mcp", mark+" key", expiry) for actor in users]
        cursor.commit()
        return orders, users, keys


def complete(*parts):
    return {"result":{"role":"assistant","content":list(parts),"provider_metadata":{}}}


def automation(key):
    target = mark+" automation approved"
    before = witness(key)
    began = perf_counter_ns()
    # Two transactions, as in production: the trigger request, then the model callback request.
    with registry.cursor() as cursor:
        e = new_env(cursor, SUPERUSER_ID)
        update = e.ref("ai.ir_actions_server_update_records")
        load = e.ref("ai.ir_actions_server_load_skills")
        skill = e["ai.skill"].create({"name":mark+" skill","instructions":"Only handle the synthetic order.",
                                     "tool_ids":[Command.set(update.ids)]})
        remember(skill)
        agent = e["ai.agent"].create({"name":mark+" agent","system_prompt":"Handle a synthetic sales reference.",
                                     "skill_ids":[Command.set(skill.ids)]})
        if agent.partner_id and agent.partner_id.name.startswith(mark):
            remember(agent.partner_id)
        remember(agent)
        rule = e["base.automation"].create({
            "name":mark+" on write", "model_id":e["ir.model"]._get_id(MODEL), "trigger":"on_write",
            "trigger_field_ids":[Command.set(e["ir.model.fields"]._get(MODEL,"origin").ids)],
            "filter_domain":repr([("id","=",key)]), "ai_agent_id":agent.id,
            "ai_action_prompt":"<p>Use the assigned skill to set the synthetic order reference.</p>",
        })
        remember(rule)
        assert rule.action_server_ids.state == "ai"
        load_name, update_name, skill_ids, agent_id, skill_id = load.ai_tool_name, update.ai_tool_name, skill.ids, agent.id, skill.id
        with patch(CONNECTION, return_value={"endpoint":"http://127.0.0.1:1"}):
            new_env(cursor)[MODEL].browse(key).write({"origin":mark+" trigger"})
            session = e["ai.session"].search([("agent_id","=",agent.id),("parent_session_id","=",False)])
            assert len(session) == 1 and session.loop_state == "waiting_model" and session.auto_confirm
            assert session.request_user_id.id == uid and session.channel_id.from_ai_automation
            remember(session.channel_id)
            remember(session)
            rule.active = False  # disarm before the trigger becomes visible to other workers
            with patch(TRANSPORT, return_value={"result":{}}) as request_dispatch:
                cursor.commit()
    with registry.cursor() as cursor:
        e = new_env(cursor, SUPERUSER_ID)
        session_id = session.id
        session = e["ai.session"].browse(session_id)
        cursor.execute("SELECT pg_current_xact_id()::text")
        tx = cursor.fetchone()[0]
        auth = new_env(cursor)[MODEL].browse(key).has_access("write")
        with (
            patch(CONNECTION, return_value={"endpoint":"http://127.0.0.1:1"}),
            patch(TRANSPORT, side_effect=AssertionError("unexpected external inference")) as transport,
            patch.object(actions, "_ai_tool_run", hooked),
        ):
            for response in (
                complete({"type":"tool_call","name":load_name,"call_id":1,"args":{"skill_ids":skill_ids}}),
                complete({"type":"tool_call","name":update_name,"call_id":2,
                          "args":{"explanation":"Synthetic order reference","preview_menus":[],
                                  "updates":[change(key, target)]}}),
                complete({"type":"text","text":"Synthetic order updated."}),
            ):
                session.with_env(session._get_completion_env())._process_completion_result(response)
            assert session.loop_state == "ready" and transport.call_count == 0
        e.flush_all()
        staged = snapshot(cursor, key)
        assert staged["value"] == target, staged
        with patch(TRANSPORT, return_value={"result":{}}) as dispatch:
            cursor.commit()
    after = witness(key)
    assert after["value"] == target and after["row_xid"] == staged["row_xid"]
    tools = [call["tool"] for call in hook_calls]
    assert tools == [load_name, update_name], tools
    assert all(call["uid"] == uid and call["auto_confirm"] and call["confirmed"] for call in hook_calls)
    record_case("automation_confirmed",key,uid,before,target,auth,None,staged,True,tx,after,{
        "family":"automation","agent_id":agent_id,"session_id":session_id,"tool":update_name,
        "confirmation":"auto_confirm","provider":"controlled completion",
        "configuration":{"company_id":company,"skill_id":skill_id,"scope":"on_write rule on synthetic order"},
        "capture":"in_process_tool_hook",
        "hook_dispatches":[{"tool":call["tool"],"actor_matches":call["uid"] == uid,
                            "company_matches":call["company"] == company,"auto_confirm":call["auto_confirm"],
                            "confirmed":call["confirmed"]} for call in hook_calls],
        "postcommit_dispatches":[request_dispatch.call_count, dispatch.call_count],"transactions":2,"capture_ms":(perf_counter_ns()-began)/1_000_000,
        "external":NO_RECEIVER,
    })


def mcp_post(token, body):
    request = urllib.request.Request(MCP_URL, data=json.dumps(body).encode(), method="POST",
                                     headers={"Content-Type":"application/json","Authorization":"Bearer "+token})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            raw = response.read()
            status = response.status
    except urllib.error.HTTPError as error:
        raw, status = error.read(), error.code
    return status, (json.loads(raw) if raw else None)


def mcp(name, key, actor, token, target):
    before = witness(key)
    with registry.cursor(readonly=True) as cursor:
        auth = new_env(cursor, actor)[MODEL].browse(key).has_access("write")
    hook_calls.clear()
    began = perf_counter_ns()
    with patch.object(actions, "_ai_tool_run", hooked):
        init, _ = mcp_post(token, {"jsonrpc":"2.0","id":1,"method":"initialize","params":{
            "protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"inv13-lab","version":"1"}}})
        notified, _ = mcp_post(token, {"jsonrpc":"2.0","method":"notifications/initialized"})
        listed, catalog = mcp_post(token, {"jsonrpc":"2.0","id":2,"method":"tools/list"})
        called, reply = mcp_post(token, {"jsonrpc":"2.0","id":3,"method":"tools/call","params":{
            "name":"ai_tool_update_records","arguments":{"explanation":"Synthetic order reference",
                                                         "preview_menus":[],"updates":[change(key, target)]}}})
    elapsed = (perf_counter_ns()-began)/1_000_000
    after = witness(key)
    result = (reply or {}).get("result") or {}
    is_error = bool(result.get("isError")) or called >= 400
    names = [tool["name"] for tool in ((catalog or {}).get("result") or {}).get("tools", [])]
    # The writer's transaction ran in another process: it is not observed here.
    unobserved = {"value":None,"state":None,"writer":None,"row_xid":None}
    record_case(name,key,actor,before,target,auth,"mcp_is_error" if is_error else None,unobserved,None,None,after,{
        "family":"mcp","tool":"ai_tool_update_records","confirmation":"forced_by_mcp_dispatcher",
        "configuration":{"company_id":company,"scope":"api key, scope mcp, default company"},
        "capture":"http_response_and_sql_witness",
        "mcp":{"initialize":init,"notification":notified,"tools_list":listed,"tools_call":called,
               "update_tool_listed":"ai_tool_update_records" in names,"listed_tools":len(names),
               "error_excerpt":(result.get("content") or [{}])[0].get("text","")[:160] if is_error else None},
        "in_process_hook_calls":len(hook_calls),"capture_ms":elapsed,"external":NO_RECEIVER,
    })



def main():
    try:
        (auto_order, mcp_order, denied_order), (seller, restricted), (seller_key, restricted_key) = fixtures()
        automation(auto_order)
        mcp("mcp_write", mcp_order, seller, seller_key, mark+" mcp approved")
        assert cases[-1]["error"] is None and cases[-1]["witness_after"]["value"] == mark+" mcp approved"
        assert cases[-1]["witness_after"]["writer"] == seller
        mcp("mcp_denied", denied_order, restricted, restricted_key, mark+" mcp forbidden")
        assert cases[-1]["error"] == "mcp_is_error"
        assert cases[-1]["witness_after"]["row_xid"] == cases[-1]["before"]["row_xid"]
    finally:
        # Every ID was allocated by this invocation, in this database.
        with registry.cursor() as cursor:
            cleanup = api.Environment(cursor, SUPERUSER_ID, dict(quiet, active_test=False))
            cleanup["res.users.apikeys"].search([("name","=",mark+" key")]).unlink()
            for model, record_id in reversed(created):
                owned = cleanup[model].browse(record_id).exists()
                if owned:
                    if model == MODEL and owned.state not in ("draft", "cancel"):
                        owned._action_cancel()
                    owned.unlink()
            cursor.commit()
    with registry.cursor(readonly=True) as cursor:
        head = api.Environment(cursor, SUPERUSER_ID, dict(quiet, active_test=False))
        remaining = sum(bool(head[name].browse(key).exists()) for name, key in created)
        remaining += head["res.partner"].search_count([("name","=like",mark+"%")])
        remaining += head["res.users.apikeys"].search_count([("name","=",mark+" key")])
        remaining += head["base.automation"].search_count([("name","=like",mark+"%")])
    assert remaining == 0
    print("INV13_LIVE " + json.dumps({
        "schema":"odoograph.vertical.lab.v1","database":env.cr.dbname,"build":release.version,"fixture":mark,
        "cases":cases,"fixture_remaining":remaining,"receiver_requests":0,
        "provider_calls":0,"case_assertions_passed":True,
    },ensure_ascii=False,default=str))

if __name__ == '__main__':
    main()
