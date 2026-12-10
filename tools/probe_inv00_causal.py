"""Private Odoo shell experiment. Outputs only aggregate observations."""

import json
import os
import runpy
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from statistics import median, quantiles
from threading import Event, Thread
from time import perf_counter, sleep
from urllib.request import Request, urlopen
from uuid import uuid4

from odoo import Command, SUPERUSER_ID, fields
from odoo.addons.ai.utils.ai_utils import UserInputResponse
from odoo.addons.odoograph_causal_lab.origins import EPOCH, FIXTURE, POLICY, span
from odoo.exceptions import AccessError
from odoo.tools import SQL, hmac


legacy = runpy.run_path(str(Path(__file__).with_name("probe_inv00_vertical_live.py")),
                        init_globals={"env": env})
registry = env.registry
created, mark = legacy["created"], legacy["mark"]
company, new_env, remember = (legacy[key] for key in ("company", "new_env", "remember"))
change, complete, mcp_post = (legacy[key] for key in ("change", "complete", "mcp_post"))
BASE = "http://127.0.0.1:8069"
EPOCH_VALUE = uuid4().hex
KEYS = (POLICY, EPOCH, "ai.endpoint", "ai.use_webhook", "ai.webhook_url")


class Provider(BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if self.path == "/synthetic-receiver":
            self.server.receipts.append((body.get("_model"), body.get("_id")))
            self.send_response(202)
            self.end_headers()
            return
        params = body["params"]
        result = {}
        if self.path.endswith("/get_completions_sync"):
            if params.get("usage") == "ai_field":
                result = complete({"type": "text", "text": json.dumps({
                    "value": mark+" AI field", "could_not_resolve": False, "unresolved_cause": None,
                })})
            elif params.get("usage") == "ai_action":
                called = any(part.get("type") == "tool_result" for message in params["messages"]
                             for part in message.get("content", []))
                name = next(tool["name"] for tool in params["tools"] if tool["name"].startswith("inv13_causal_"))
                part = ({"type": "text", "text": "Synthetic write finished."} if called else
                        {"type": "tool_call", "name": name, "call_id": 1, "args": {}})
                result = complete(part)
        reply = json.dumps({"jsonrpc": "2.0", "id": body["id"],
                            "result": {"status": "success", **result}}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(reply)

    def log_message(self, *_):
        pass


def settings(**values):
    with registry.cursor() as cr:
        params = new_env(cr, SUPERUSER_ID)["ir.config_parameter"]
        for key, value in values.items():
            params.set_str(key, value)


def install_policy(active=True):
    settings(**{POLICY: json.dumps({**policy, "enabled": active})})


def snapshot(model, record_id, *names):
    with registry.cursor(readonly=True) as cr:
        record = new_env(cr, SUPERUSER_ID)[model]
        cr.execute(SQL("SELECT %s FROM %s WHERE id = %s",
                       SQL(", ").join(map(SQL.identifier, names)), SQL.identifier(record._table), record_id))
        return cr.fetchone()


def origins():
    with registry.cursor(readonly=True) as cr:
        cr.execute("SELECT payload FROM odoograph_causal_event WHERE kind='origin' AND payload->>'epoch' = %s",
                   (EPOCH_VALUE,))
        return {row[0]["execution"]: row[0] for row in cr.fetchall()}


def changes(previous, family, expected):
    current = [event for key, event in origins().items() if key not in previous and event["family"] == family]
    with registry.cursor(readonly=True) as cr:
        cr.execute("""
            SELECT e.payload, CASE WHEN m.terminal_version_matches THEN m.payload END FROM odoograph_causal_event e
                 JOIN odoograph_causal_marker m USING (id)
             WHERE e.kind = 'prepared' AND e.execution = ANY(%s)
        """, ([event["execution"] for event in current],))
        rows = cr.fetchall()
    actual = {(event["model"], event["record"], field, event["verb"])
              for event, marker in rows for field in event["fields"] if marker == event}
    assert actual == expected, (family, sorted(actual), sorted(expected))
    return current, rows


def post(path, payload, opener=urlopen, headers=None, rpc=False):
    if rpc:
        payload = {"jsonrpc": "2.0", "id": 13, "method": "call", "params": payload}
    route_headers = {} if rpc else {"X-Odoo-Database": "inv00_lab"}
    req = Request(BASE+path, json.dumps(payload).encode(),
                  headers={"Content-Type": "application/json", **route_headers, **(headers or {})})
    with opener(req, timeout=30) as resp:
        data = json.load(resp)
    if rpc:
        assert "error" not in data, (path, data.get("error", {}).get("data", {}).get("message"))
        return data["result"]
    return data


def callback(session_id, result):
    with registry.cursor(readonly=True) as cr:
        session = new_env(cr, SUPERUSER_ID)["ai.session"].browse(session_id)
        assert session.loop_state == "waiting_model"
        request_id = session.request_uuid
        signature = hmac(None, "odoo_ai-webhook", (request_id, result, None),
                         secret=session.request_webhook_secret)
    post("/ai/completion_result_ready", {"request_uuid": request_id, "llm_result": result,
                                        "llm_error": None, "signature": signature})


def interactive(record):
    with registry.cursor() as cr:
        admin = new_env(cr, SUPERUSER_ID)
        user = new_env(cr, seller)
        load = admin.ref("ai.ir_actions_server_load_skills")
        update = admin.ref("ai.ir_actions_server_update_records")
        skill = admin["ai.skill"].create({"name": mark, "instructions": "Synthetic order.",
                                         "tool_ids": [Command.set(update.ids)]})
        remember(skill)
        agent = admin["ai.agent"].create({"name": mark+" chat", "system_prompt": "Handle the order.",
                                          "skill_ids": [Command.set(skill.ids)]})
        if agent.partner_id and agent.partner_id.name.startswith(mark):
            remember(agent.partner_id)
        remember(agent)
        channel = agent.with_env(user)._create_ai_chat_channel(mark)
        channel_id = remember(channel)
        session = admin["ai.session"].search([("channel_id", "=", channel.id), ("parent_session_id", "=", False)])
        if not session:
            session = admin["ai.session"].create({"agent_id": agent.id, "channel_id": channel.id})
        session_id = remember(session)
        for body in ("Synthetic setup", "Update the synthetic reference."):
            message = channel.message_post(body=body, message_type="comment", subtype_xmlid="mail.mt_comment")
        message_id = message.id
        load_name, update_name, skill_id = load.ai_tool_name, update.ai_tool_name, skill.id
        visible = user["discuss.channel"].search([("id", "=", channel.id)])
        roots = admin["ai.session"].search([("channel_id", "=", channel.id), ("parent_session_id", "=", False)])
        assert visible and len(roots) == 1, (bool(visible), len(roots))
    jar = SimpleCookie()
    def cookie(req, timeout):
        if "session_id" in jar:
            req.add_header("Cookie", "session_id="+jar["session_id"].value)
        reply = urlopen(req, timeout=timeout)
        for header in reply.headers.get_all("Set-Cookie", []):
            jar.load(header)
        return reply
    login_result = post("/web/session/authenticate", {"db": "inv00_lab", "login": login, "password": password},
                        opener=cookie, rpc=True)
    assert login_result["uid"] == seller and "session_id" in jar
    assert post("/web/session/get_session_info", {}, opener=cookie, rpc=True)["uid"] == seller
    state = post("/ai/start_session_advance", {"channel_id": channel_id, "mail_message_id": message_id},
                 opener=cookie, rpc=True)
    assert state["loop_state"] == "waiting_model"
    callback(session_id, complete({"type": "tool_call", "name": load_name, "call_id": 1,
                                   "args": {"skill_ids": [skill_id]}}))
    callback(session_id, complete({"type": "tool_call", "name": update_name, "call_id": 2, "args": {
        "explanation": "Synthetic reference", "preview_menus": [], "updates": [change(record, mark+" chat")],
    }}))
    with registry.cursor(readonly=True) as cr:
        session = new_env(cr, SUPERUSER_ID)["ai.session"].browse(session_id)
        assert session.loop_state == "waiting_confirmation"
        resume_token = session.resume_token
    previous = origins()
    post("/ai/resume_pending_interaction", {"channel_id": channel_id, "session_id": session_id,
         "resume_token": resume_token, "response": {"kind": "confirmation", "value": UserInputResponse.CONFIRM_ONCE}},
         opener=cookie, rpc=True)
    callback(session_id, complete({"type": "text", "text": "Synthetic write completed."}))
    assert snapshot("sale.order", record, "client_order_ref") == (mark+" chat",)
    event, rows = changes(previous, "chat_resume", {("sale.order", record, "client_order_ref", "write")})
    assert len(event) == 1 and event[0]["http"] and event[0]["pid"] != os.getpid()
    assert event[0]["session"] == session_id and rows[0][0]["tool"]["native_call"] == 2
    return event[0]["execution"]


def action(model, ids, code, *, cron=False):
    with registry.cursor() as cr:
        admin = new_env(cr, SUPERUSER_ID)
        model_id = admin["ir.model"]._get_id(model)
        tool = admin["ir.actions.server"].create({
            "name": mark, "model_id": model_id, "state": "code", "use_in_ai": True,
            "ai_tool_name": "inv13_causal_"+uuid4().hex[:12], "code": code,
        })
        remember(tool)
        server = admin["ir.actions.server"].create({
            "name": mark, "model_id": model_id, "state": "ai",
            "ai_tool_ids": [Command.set(tool.ids)], "ai_action_prompt": "<p>Use the assigned synthetic tool.</p>",
        })
        server_id = remember(server)
        if cron:
            job = admin["ir.cron"].create({
                "name": mark+" causal cron", "model_id": model_id,
                "state": "code", "user_id": seller, "interval_number": 1, "interval_type": "days",
                "nextcall": fields.Datetime.now()+timedelta(days=1),
                "code": f"env['ir.actions.server'].browse({server_id}).with_context(active_model={model!r}, "
                        f"active_ids={ids!r}, active_id={ids[0]}).run()",
            })
            cron_id = remember(job)
    if cron:
        policy["crons"].append(cron_id)
        install_policy()
        with registry.cursor() as cr:
            new_env(cr, SUPERUSER_ID)["ir.cron"].browse(cron_id)._trigger()
        return
    with registry.cursor() as cr:
        new_env(cr, seller)["ir.actions.server"].browse(server_id).with_context(
            active_model=model, active_ids=ids, active_id=ids[0],
        ).run()


def field_fill(record):
    field_name = "x_inv13_causal_probe"
    policy["targets"]["sale.order"]["fields"].append(field_name)
    install_policy()
    previous = origins()
    with registry.cursor() as cr:
        admin = new_env(cr, SUPERUSER_ID)
        field = admin["ir.model.fields"].create({
            "name": field_name, "field_description": mark, "model_id": admin["ir.model"]._get_id("sale.order"),
            "state": "manual", "ttype": "char", "ai": True, "system_prompt": "<p>Return the synthetic text.</p>",
        })
        remember(field)
        field.ai_domain = repr([("id", "=", record)])
        order = new_env(cr, seller)["sale.order"].browse(record)
        order._fill_ai_field(order._fields[field_name])
    assert snapshot("sale.order", record, field_name) == (mark+" AI field",)
    changes(previous, "ai_field", {("sale.order", record, field_name, "write")})


def mcp(record, target):
    before = perf_counter()
    status, reply = mcp_post(mcp_key, {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {
        "name": "ai_tool_update_records", "arguments": {
            "explanation": "Synthetic benchmark", "preview_menus": [], "updates": [change(record, target)],
        },
    }})
    assert status == 200 and not reply["result"]["isError"], status
    return (perf_counter()-before)*1000


def metrics():
    with registry.cursor(readonly=True) as cr:
        cr.execute("""
            SELECT pg_current_wal_insert_lsn()::text,
                   pg_indexes_size('odoograph_causal_event') + pg_indexes_size('odoograph_causal_marker'),
                   pg_total_relation_size('odoograph_causal_event') + pg_total_relation_size('odoograph_causal_marker')
        """)
        return cr.fetchone()


def wal_bytes(before, after):
    with registry.cursor(readonly=True) as cr:
        cr.execute("SELECT pg_wal_lsn_diff(%s::pg_lsn, %s::pg_lsn)", (after, before))
        return int(cr.fetchone()[0])


def benchmark(ids):
    result = {}
    with ThreadPoolExecutor(max_workers=max(ids_by_load)) as pool:
        for load in ids_by_load:
            previous = origins()
            values = {False: [], True: []}
            _, before_indexes, before_size = metrics()
            peak = [0]
            wal = {False: 0, True: 0}
            stop = Event()
            def sample():
                with registry.cursor(readonly=True) as cr:
                    while not stop.wait(0.03):
                        cr.execute("SELECT pg_stat_clear_snapshot()")
                        cr.execute("""
                            SELECT count(*) FROM pg_stat_activity WHERE datname=current_database()
                             AND state IN ('active', 'idle in transaction') AND pid<>pg_backend_pid()
                        """)
                        peak[0] = max(peak[0], cr.fetchone()[0])
            sampler = Thread(target=sample, daemon=True)
            sampler.start()
            try:
                for pair in range(18):
                    for active in (False, True) if pair % 2 == 0 else (True, False):
                        install_policy(active)
                        targets = [f"{mark} {load} {pair} {active} {position}" for position in range(load)]
                        start_lsn, _, _ = metrics()
                        batch = list(pool.map(mcp, ids[:load], targets))
                        end_lsn, _, _ = metrics()
                        assert all(snapshot("sale.order", key, "client_order_ref") == (target,)
                                   for key, target in zip(ids, targets))
                        if pair >= 2:
                            values[active].extend(batch)
                            wal[active] += wal_bytes(start_lsn, end_lsn)
            finally:
                stop.set()
                sampler.join()
            _, indexes, size = metrics()
            with registry.cursor(readonly=True) as cr:
                ids_new = [key for key, row in origins().items() if key not in previous and row["family"] == "mcp"]
                cr.execute("""
                    SELECT count(*) FROM odoograph_causal_marker
                     WHERE execution = ANY(%s) AND terminal_version_matches
                """, (ids_new,))
                markers = cr.fetchone()[0]
            assert len(ids_new) == markers == 18*load, (load, len(ids_new), markers)
            result[load] = {"conditions": {
                str(active): {"n": len(samples), "p50_ms": round(median(samples), 2),
                              "p95_ms": round(quantiles(samples, n=100, method="inclusive")[94], 2),
                              "p99_ms": round(quantiles(samples, n=100, method="inclusive")[98], 2),
                              "cluster_wal_bytes": wal[active]}
                for active, samples in values.items()},
                "index_growth_bytes": indexes-before_indexes,
                "relation_growth_bytes": size-before_size, "peak_active_connections_observed": peak[0],
                "missing_origins": 0, "missing_markers": 0}
    return result


with registry.cursor(readonly=True) as cr:
    params = new_env(cr, SUPERUSER_ID)["ir.config_parameter"]
    previous_settings = {key: params.get_str(key) for key in KEYS}
    assert not previous_settings[POLICY], "Capture already enrolled"

transport = ThreadingHTTPServer(("127.0.0.1", 0), Provider)
transport.receipts = []
Thread(target=transport.serve_forever, daemon=True).start()
try:
    (first, second, third), (seller, restricted), (mcp_key, _) = legacy["fixtures"]()
    ids_by_load = (1, 2, 4)
    password = uuid4().hex
    with registry.cursor() as cr:
        admin = new_env(cr, SUPERUSER_ID)
        user = admin["res.users"].browse(seller)
        login = user.login
        group = admin.ref("odoograph_causal_lab.group_reader")
        groups = [group.id, *(admin.ref(xmlid).id for xmlid in
                  ("purchase.group_purchase_user", "stock.group_stock_user", "account.group_account_invoice"))]
        user.write({"password": password, "group_ids": [Command.link(key) for key in groups]})
        admin["res.users"].browse(restricted).write({"group_ids": [Command.link(group.id)]})
        rpc_key = admin["res.users.apikeys"].with_user(seller).sudo()._generate(
            "rpc", mark+" reader", fields.Datetime.now()+timedelta(hours=1))
        partner = admin["sale.order"].browse(first).partner_id
        fourth = remember(admin["sale.order"].create({"partner_id": partner.id, "company_id": company}))
        purchase = remember(admin["purchase.order"].create({"partner_id": partner.id, "company_id": company}))
        picking_type = admin["stock.picking.type"].search([("company_id", "=", company), ("code", "=", "outgoing")], limit=1)
        picking = remember(admin["stock.picking"].create({"picking_type_id": picking_type.id,
            "location_id": picking_type.default_location_src_id.id, "location_dest_id": picking_type.default_location_dest_id.id}))
        journal = admin["account.journal"].search([("company_id", "=", company), ("type", "=", "general")], limit=1)
        move = remember(admin["account.move"].create({"move_type": "entry", "company_id": company, "journal_id": journal.id}))
        fixture_a, fixture_b = admin[FIXTURE].create([{"name": mark, "note": "prior"}, {"name": mark}]).ids
        created.extend([(FIXTURE, fixture_a), (FIXTURE, fixture_b)])
    order_ids = [first, second, third, fourth]
    policy = {"actors": [seller], "crons": [], "targets": {
        "sale.order": {"ids": order_ids, "fields": ["client_order_ref", "origin"]},
        "purchase.order": {"ids": [purchase], "fields": ["partner_ref"]},
        "stock.picking": {"ids": [picking], "fields": ["origin"]},
        "account.move": {"ids": [move], "fields": ["ref"]},
        FIXTURE: {"ids": [fixture_a, fixture_b], "fields": ["name", "note", "related_fixture_id"], "create": True},
    }}
    settings(**{EPOCH: EPOCH_VALUE, "ai.endpoint": f"http://127.0.0.1:{transport.server_port}",
                "ai.use_webhook": "True", "ai.webhook_url": BASE})
    install_policy()
    report = {}

    previous = origins()
    action("sale.order", [first, second],
           f"env['sale.order'].browse({[first, second]!r}).write({{'client_order_ref': {mark!r}, 'origin': {mark!r}}})")
    assert all(snapshot("sale.order", key, "client_order_ref", "origin") == (mark, mark) for key in (first, second))
    changes(previous, "synchronous_action",
            {("sale.order", key, name, "write") for key in (first, second) for name in ("client_order_ref", "origin")})
    report["synchronous_multi"] = {"records": 2, "fields_per_record": 2}

    previous = origins()
    action("sale.order", [third], f"record.write({{'origin': {mark!r}}})", cron=True)
    deadline = perf_counter()+45
    while snapshot("sale.order", third, "origin") != (mark,) and perf_counter() < deadline:
        sleep(0.4)
    assert snapshot("sale.order", third, "origin") == (mark,)
    origin, _ = changes(previous, "cron", {("sale.order", third, "origin", "write")})
    assert origin[0]["pid"] != os.getpid() and origin[0]["cron"] is not None
    report["cron"] = True
    field_fill(first)
    report["ai_field"] = True
    execution_id = interactive(second)
    report["interactive_http_resume"] = True

    reader = {"Authorization": "Bearer "+rpc_key}
    prefix = "/json/2/odoograph.causal.store/"
    live = post(prefix+"execution", {"execution_id": execution_id}, headers=reader)
    assert live["effects"][0]["historical_attribution"] == "attributed"
    assert live["effects"][0]["current_version"] == "matches" and live["effects"][0]["authorization"] == "technical_checks_passed"
    assert post(prefix+"resolve", {"reference": live["sources"][0]["id"]}, headers=reader)["kind"] == "prepared"
    assert any(row["id"] == execution_id for row in post(prefix+"recent", {}, headers=reader))
    with registry.cursor() as cr:
        owner = new_env(cr, seller)
        other = new_env(cr, restricted)["odoograph.causal.store"]
        assert other.resolve(live["sources"][0]["id"]) is None
        assert not other.execution(execution_id)["observed"]
        owner["sale.order"].browse(second).write({"client_order_ref": mark+" superseded"})
    assert post(prefix+"execution", {"execution_id": execution_id}, headers=reader)["effects"][0]["current_version"] == "continuity_unverified"
    report["authorized_live_projection"] = True

    for model, record, field in (("purchase.order", purchase, "partner_ref"),
                                  ("stock.picking", picking, "origin"), ("account.move", move, "ref")):
        previous = origins()
        action(model, [record], f"record.write({{{field!r}: {mark!r}}})")
        assert snapshot(model, record, field) == (mark,)
        changes(previous, "synchronous_action", {(model, record, field, "write")})
    report["business_models"] = 4

    previous = origins()
    action(FIXTURE, [fixture_a], f"record.write({{'related_fixture_id': {fixture_b}}})")
    assert snapshot(FIXTURE, fixture_a, "related_fixture_id") == (fixture_b,)
    changes(previous, "synchronous_action", {(FIXTURE, fixture_a, "related_fixture_id", "write")})
    previous = origins()
    action(FIXTURE, [fixture_a], "record.write({'note': 'deferred'})")
    assert snapshot(FIXTURE, fixture_a, "note", "related_fixture_id", "computed_note") == (
        "deferred", fixture_b, "DEFERRED")
    _, deferred_rows = changes(previous, "synchronous_action", set())
    assert len(deferred_rows) == 1 and deferred_rows[0][0]["fields"] == ["note"]
    report["relationship_and_deferred"] = {"many2one_attributed": True, "computed_independently_observed": True}
    previous = origins()
    with registry.cursor() as cr:
        user = new_env(cr, seller)
        with span(user, "synthetic_lifecycle"):
            made = user[FIXTURE].create({"name": mark+" created"})
            created_id = remember(made)
            user[FIXTURE].browse(fixture_b).unlink()
    assert snapshot(FIXTURE, created_id, "name") == (mark+" created",) and not snapshot(FIXTURE, fixture_b, "name")
    changes(previous, "synthetic_lifecycle",
            {(FIXTURE, row, field, verb) for row, verb in ((created_id, "create"), (fixture_b, "unlink"))
             for field in ("name", "note", "related_fixture_id")})
    report["fixture_lifecycle"] = True

    previous = origins()
    with registry.cursor() as cr:
        user = new_env(cr, seller)
        with span(user, "synthetic_replacement"):
            record = user[FIXTURE].browse(fixture_a)
            record.write({"name": "intermediate"})
            record.write({"name": "terminal"})
    assert snapshot(FIXTURE, fixture_a, "name") == ("terminal",)
    roots, rows = changes(previous, "synthetic_replacement", {(FIXTURE, fixture_a, "name", "write")})
    assert len(rows) == 2 and sum(bool(marker) for _, marker in rows) == 1
    with registry.cursor(readonly=True) as cr:
        projection = new_env(cr, seller)["odoograph.causal.store"].execution(roots[0]["execution"])
    assert sorted(effect["historical_attribution"] for effect in projection["effects"]) == ["attributed", "unknown"]
    report["superseded_in_same_transaction"] = {"committed_markers": 2, "verified_terminal_effects": 1}

    with registry.cursor() as cr:
        user = new_env(cr, seller)
        admin = new_env(cr, SUPERUSER_ID)
        outbound = admin["ir.actions.server"].create({
            "name": mark+" receipt", "model_id": admin["ir.model"]._get_id("sale.order"),
            "state": "webhook", "webhook_url": f"http://127.0.0.1:{transport.server_port}/synthetic-receiver",
        })
        remember(outbound)
        with span(user, "synthetic_external"):
            outbound.with_env(user).with_context(active_id=first, active_model="sale.order").run()
            assert not transport.receipts
    assert transport.receipts == [("sale.order", first)]
    report["external"] = {"independent_acceptance_receipts": 1, "application": "unknown", "automatic_attribution": False}

    report["benchmark"] = benchmark(order_ids)
    print("INV13_CAUSAL " + json.dumps(report, sort_keys=True))
finally:
    settings(**previous_settings)
    transport.shutdown()
    transport.server_close()
    with registry.cursor() as cr:
        admin = new_env(cr, SUPERUSER_ID)
        admin["res.users.apikeys"].search([("name", "in", [mark+" key", mark+" reader"])]).unlink()
        for model, key in reversed(created):
            record = admin[model].browse(key).exists()
            if not record:
                continue
            if model == "purchase.order" and record.state != "cancel":
                record.button_cancel()
            if model == "stock.picking" and record.state != "cancel":
                record.action_cancel()
            record.unlink()
