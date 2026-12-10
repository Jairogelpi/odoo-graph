"""Pass to Odoo Shell on inv00_lab. Emit private witnesses for fixture records only."""

import json
import sqlite3
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from time import perf_counter_ns
from unittest.mock import patch
from uuid import uuid4

from odoo import Command, SUPERUSER_ID, api, release
from odoo.addons.ai.utils.ai_utils import UserInputResponse
from odoo.exceptions import AccessError, UserError


if env.cr.dbname != "inv00_lab":
    raise RuntimeError("Run only on the INV-00 laboratory database")
if env["base.automation"].sudo().search_count([("active", "=", True)]):
    raise RuntimeError("Laboratory has enabled automations on business fixtures")

registry = env.registry
admin = env.ref("base.user_admin")
uid, company = admin.id, admin.company_id.id
mark = "INV13-" + uuid4().hex[:12]
quiet = {"allowed_company_ids":[company], "lang":"en_US",
         "tracking_disable":True, "mail_create_nosubscribe":True, "no_reset_password":True}
created, cases = [], []
fields = {
    "sale.order": ("sale_order","client_order_ref"),
    "purchase.order": ("purchase_order","partner_ref"),
    "stock.picking": ("stock_picking","origin"),
    "account.move": ("account_move","ref"),
}
AI_SESSION_PATH = "odoo.addons.ai.models.ai_session"


def new_env(cursor, actor=uid):
    return api.Environment(cursor, actor, dict(quiet))


def remember(record):
    created.append((record._name, record.id))
    return record.id


def snapshot(cursor, model, key):
    # Identifiers come only from the fixed business fixture map.
    table, field = fields[model]
    cursor.execute(f"SELECT {field}, state, write_uid, xmin::text FROM {table} WHERE id = %s", (key,))
    value, state, writer, row = cursor.fetchone()
    return {"value":value, "state":state, "writer":writer, "row_xid":row}


def witness(model, key):
    start = perf_counter_ns()
    with registry.cursor(readonly=True) as cursor:
        row = snapshot(cursor, model, key)
    row["witness_ms"] = (perf_counter_ns()-start)/1_000_000
    return row


def change(model, key, value, prior=None):
    criteria = [("id", "=", key)]
    field = fields[model][1]
    if prior is not None:
        criteria.append((field, "=", prior))
    return {"model_name":model,"domain":repr(criteria),"changes":[{"field":field,"value":value}]}


def root_xid(cursor):
    cursor.execute("SELECT pg_current_xact_id()::text")
    return cursor.fetchone()[0]


def record_case(name, model, key, actor, start, target, auth, error, staged,
                committed, tx, after, metadata=None):
    cases.append({
        "id":name, "model":model, "record_id":key, "operation":"write", "field":fields[model][1],
        "actor_id":actor, "company_id":company, "tx":tx, "before":start, "target_value":target,
        "effective_access":auth, "error":error, "staged":staged, "commit_called":committed,
        "witness_after":after, "source":"native laboratory experiment", **(metadata or {}),
    })


def fixture_records():
    with registry.cursor() as cursor:
        e = new_env(cursor, SUPERUSER_ID)
        partner = remember(e["res.partner"].create({"name":mark+" partner","company_id":company}))
        sale = remember(e["sale.order"].create({"partner_id":partner,"company_id":company,
                                                  "client_order_ref":mark+" sales initial"}))
        purchase = remember(e["purchase.order"].create({"partner_id":partner,"company_id":company,
                                                          "partner_ref":mark+" purchase initial"}))
        picking_type = e["stock.picking.type"].search([("company_id","=",company),("code","=","outgoing"),
                                                     ("default_location_src_id","!=",False),
                                                     ("default_location_dest_id","!=",False)], limit=1)
        assert picking_type, "No delivery picking type in the selected company"
        picking = remember(e["stock.picking"].create({
            "picking_type_id":picking_type.id,"location_id":picking_type.default_location_src_id.id,
            "location_dest_id":picking_type.default_location_dest_id.id,
            "partner_id":partner,"origin":mark+" stock initial",
        }))
        journal = e["account.journal"].search([("company_id","=",company),("type","=","general")], limit=1)
        assert journal, "No miscellaneous journal in the selected company"
        move = remember(e["account.move"].create({"move_type":"entry","company_id":company,
                                                  "journal_id":journal.id,"ref":mark+" accounting initial"}))
        user = e["res.users"].create({
            "name":mark+" restricted", "login":mark+"-restricted",
            "company_id":company, "company_ids":[Command.set([company])],
            "group_ids":[Command.set(e.ref("base.group_user").ids)],
        })
        remember(user.partner_id)  # unlinking a user keeps its partner
        low = remember(user)
        cursor.commit()
        return sale, purchase, picking, move, low


def native_write(model, key, execution, target, actor=uid, *, rollback=False, extra=None):
    before = witness(model, key)
    began = perf_counter_ns()
    with registry.cursor() as cursor:
        e = new_env(cursor, actor)
        tx = root_xid(cursor)
        access = e[model].browse(key).has_access("write")
        args = [change(model, key, target)]
        if extra is not None:
            args.append(extra)
        error = None
        try:
            e["ai.tool"]._ai_tool_update_records(
                {"tool_request_confirmed":True},"INV13 controlled fixture",[],args,
            )
        except (AccessError, UserError, ValueError) as exc:
            error = type(exc).__name__
        staged = snapshot(cursor, model, key)
        commit = not rollback and (error is None or extra is not None)
        cursor.commit() if commit else cursor.rollback()
    elapsed = (perf_counter_ns()-began)/1_000_000
    after = witness(model, key)
    record_case(execution, model, key, actor, before, target, access, error, staged, commit, tx, after,
                {"family":"native_tool_method","capture_ms":elapsed,
                 "tool":"ai_tool_update_records","external":{"state":"unknown","scope":"no receiver witness"}})
    return error, staged, after, before


def concurrent(picking):
    model = "stock.picking"
    prior = witness(model, picking)
    target = mark+" stale proposed"
    intervening = mark+" concurrent value"
    args = [change(model, picking, target, prior["value"])]
    with registry.cursor() as cursor:
        e = new_env(cursor)
        context = {"tool_request_confirmed":False}
        e["ai.tool"]._ai_tool_update_records(context,"INV13 stale guard",[],args)
        assert context["user_input_request"]["type"] == "confirmation"
        cursor.rollback()
    assert witness(model, picking)["value"] == prior["value"]
    with registry.cursor() as cursor:
        new_env(cursor, SUPERUSER_ID)[model].browse(picking).write({"origin":intervening})
        cursor.commit()
    newer = witness(model, picking)
    assert newer["value"] == intervening
    with registry.cursor() as cursor:
        e = new_env(cursor)
        tx = root_xid(cursor)
        auth = e[model].browse(picking).has_access("write")
        try:
            e["ai.tool"]._ai_tool_update_records({"tool_request_confirmed":True},"INV13 stale guard",[],args)
        except ValueError as exc:
            if "No records were found" not in str(exc):
                raise
        else:
            raise AssertionError("The stale guarded write was accepted")
        staged = snapshot(cursor, model, picking)
        cursor.rollback()
    after = witness(model, picking)
    assert after["value"] == newer["value"] and after["row_xid"] == newer["row_xid"]
    record_case("stock_concurrent", model, picking, uid, newer, target, auth, "no_matching_records", staged,
                False, tx, after, {"family":"native_tool_method","tool":"ai_tool_update_records",
                 "preview_value":prior["value"],"concurrent_value":intervening,
                 "external":{"state":"unknown","scope":"no receiver witness"}})


def completion(*parts):
    return {"result":{"role":"assistant","content":list(parts),"provider_metadata":{}}}


def sales(sale, endpoint, receipt):
    model, target = "sale.order", mark+" sales approved"
    before = witness(model, sale)
    began = perf_counter_ns()
    with registry.cursor() as cursor:
        e = new_env(cursor, SUPERUSER_ID)
        native_tool = e.ref("ai.ir_actions_server_update_records")
        skill = e["ai.skill"].create({"name":mark+" skill","instructions":"Only handle the synthetic order.",
                                     "tool_ids":[Command.set(native_tool.ids)]})
        remember(skill)
        agent = e["ai.agent"].create({"name":mark+" agent","system_prompt":"Handle a synthetic sales reference.",
                                     "skill_ids":[Command.set(skill.ids)]})
        if agent.partner_id and agent.partner_id.name.startswith(mark):
            remember(agent.partner_id)
        remember(agent)
        requester = agent.with_user(uid).with_context(quiet, active_company_ids=[company])
        channel = requester._create_ai_chat_channel(mark+" chat")
        remember(channel)
        session = requester.env["ai.session"].sudo().create({
            "agent_id":agent.id,"channel_id":channel.id,"state":{"loaded_skills":skill.ids},"enable_web_search":False,
        })
        remember(session)
        tx = root_xid(cursor)
        auth = requester.env[model].browse(sale).has_access("write")
        call_id = 1
        updates = [change(model, sale, target)]
        with (
            patch(AI_SESSION_PATH+".get_odoo_ai_connection_data", return_value={"endpoint":"http://127.0.0.1:1"}),
            patch(AI_SESSION_PATH+".call_odoo_ai_transport", side_effect=AssertionError("unexpected external inference")),
        ):
            origin = channel.with_env(requester.env).message_post(
                body="Propose the synthetic quotation reference change.", message_type="comment",
                subtype_xmlid="mail.mt_comment",
            )
            session._submit_agent_request(origin._convert_to_parts())
            callback_env = session._get_completion_env()
            selection = completion({"type":"tool_call","name":native_tool.ai_tool_name,"call_id":call_id,
                                    "args":{"explanation":"Synthetic order reference","preview_menus":[],"updates":updates}})
            session.with_env(callback_env)._process_completion_result(selection)
            assert session.loop_state == "waiting_confirmation"
            assert session.request_user_id.id == uid and session.request_context["allowed_company_ids"] == [company]
            assert witness(model, sale)["value"] == before["value"]
            session.with_env(requester.env).sudo()._resume_pending_interaction(
                {"kind":"confirmation","value":UserInputResponse.CONFIRM_ONCE},
            )
            assert session.loop_state == "waiting_model"
            restored = session._get_completion_env()
            session.with_env(restored)._process_completion_result(completion({"type":"text","text":"Synthetic quotation updated."}))
            assert session.loop_state == "ready"
        e.flush_all()
        staged = snapshot(cursor, model, sale)
        assert staged["value"] == target and staged["writer"] == uid
        action = requester.env["ir.actions.server"].new({
            "name":mark+" webhook","model_id":e["ir.model"]._get_id(model),"state":"webhook",
            "webhook_url":endpoint,
            "webhook_field_ids":[Command.set(e["ir.model.fields"]._get(model,"client_order_ref").ids)],
        })
        action.with_context(active_id=sale, active_model=model)._run_action_webhook()
        assert not receipt()
        with patch(AI_SESSION_PATH+".call_odoo_ai_transport", return_value={"result": {}}) as dispatch:
            cursor.commit()
        assert dispatch.call_count >= 1
        after = witness(model, sale)
        evidence = receipt()
        assert after["value"] == target and after["row_xid"] == staged["row_xid"]
        assert evidence == [(model,sale,target,202)]
        record_case("sales_confirmed",model,sale,uid,before,target,auth,None,staged,True,tx,after,{
            "family":"native_chat","agent_id":agent.id,"session_id":session.id,"call_id":call_id,
            "tool":native_tool.ai_tool_name,"confirmation":"confirm_once","provider":"controlled completion",
            "configuration":{"company_id":company,"skill_id":skill.id,"scope":"synthetic tool only"},
            "capture_ms":(perf_counter_ns()-began)/1_000_000,
            "external":{"http_status":202,"receipt_matches":True,"state":"unknown",
                        "scope":"loopback inbox receipt; no application witness"},
        })


with TemporaryDirectory(prefix="inv13-inbox-") as directory:
    inbox = Path(directory) / "inbox.sqlite3"
    with sqlite3.connect(inbox) as conn:
        conn.execute("CREATE TABLE receipt (model TEXT, rid INTEGER, marker TEXT, status INTEGER)")

    def receipt():
        with sqlite3.connect(f"file:{inbox.as_posix()}?mode=ro", uri=True) as conn:
            return conn.execute("SELECT model, rid, marker, status FROM receipt").fetchall()

    class Receiver(BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            if (self.path != "/accept" or body.get("_model") != "sale.order"
                    or body.get("_id") != sale or body.get("client_order_ref") != mark+" sales approved"):
                self.send_error(400)
                return
            with sqlite3.connect(inbox) as conn:
                conn.execute("INSERT INTO receipt VALUES (?, ?, ?, 202)",
                             (body["_model"],body["_id"],body["client_order_ref"]))
            self.send_response(202)
            self.end_headers()

        def log_message(self, *_):
            pass

    server = HTTPServer(("127.0.0.1",0),Receiver)
    thread = Thread(target=server.serve_forever,daemon=True)
    thread.start()
    try:
        sale, purchase, picking, move, low = fixture_records()
        sales(sale, f"http://127.0.0.1:{server.server_port}/accept", receipt)
        bad, _, after, before = native_write("purchase.order",purchase,"purchase_denied",mark+" forbidden",actor=low)
        assert bad in {"AccessError","UserError","ValueError"} and cases[-1]["effective_access"] is False
        assert before["row_xid"] == after["row_xid"] and before["value"] == after["value"]
        pending = mark+" partial surviving"
        extra = change("stock.picking",picking,mark+" absent",prior=mark+" nonexistent guard")
        bad, staged, after, _ = native_write("stock.picking",picking,"stock_partial",pending,extra=extra)
        assert bad == "ValueError" and staged["value"] == after["value"] == pending
        assert staged["row_xid"] == after["row_xid"]
        concurrent(picking)
        staged_value = mark+" temporary journal reference"
        bad, staged, after, before = native_write("account.move",move,"account_rollback",staged_value,rollback=True)
        assert not bad and staged["value"] == staged_value
        assert before["row_xid"] == after["row_xid"] and before["value"] == after["value"]
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)
        # Every ID was allocated by this invocation, in this database.
        with registry.cursor() as cursor:
            cleanup = new_env(cursor,SUPERUSER_ID)
            for model, record_id in reversed(created):
                owned = cleanup[model].browse(record_id).exists()
                if owned:
                    if model == "purchase.order" and owned.state != "cancel":
                        owned.button_cancel()
                    owned.unlink()
            cursor.commit()
    receiver_requests = len(receipt())

with registry.cursor(readonly=True) as cursor:
    head = new_env(cursor,SUPERUSER_ID)
    remaining = sum(bool(head[name].browse(key).exists()) for name, key in created)
    # Records created implicitly by Odoo carry the marker too.
    remaining += head["res.partner"].with_context(active_test=False).search_count([("name","=like",mark+"%")])
assert remaining == 0
print("INV13_VERTICAL " + json.dumps({
    "schema":"odoograph.vertical.lab.v1","database":env.cr.dbname,"build":release.version,"fixture":mark,
    "cases":cases,"fixture_remaining":remaining,"receiver_requests":receiver_requests,
    "provider_calls":0,"case_assertions_passed":True,
},ensure_ascii=False))
