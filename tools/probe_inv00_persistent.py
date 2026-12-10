"""Odoo shell probe for inv00_lab. Emit aggregate measurements only."""

import json
import os
import runpy
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from statistics import median, quantiles
from threading import Thread
from time import perf_counter, sleep
from urllib.request import Request, urlopen

from odoo import Command, SUPERUSER_ID, api
from odoo.exceptions import AccessError
from odoo.tools import hmac
from odoo.addons.odoograph_capture_lab.models import PARAMETER
from odoo.addons.odoograph_capture_lab.verifier import verify


helpers = runpy.run_path(str(Path(__file__).with_name("probe_inv00_vertical_live.py")),
                         init_globals={"env": env})
registry = env.registry
created, mark = helpers["created"], helpers["mark"]
actor, company = helpers["uid"], helpers["company"]
change, complete, remember = (helpers[key] for key in ("change", "complete", "remember"))
new_env, mcp_post = (helpers[key] for key in ("new_env", "mcp_post"))
BASE = "http://127.0.0.1:8069"
KEYS = (PARAMETER, "ai.endpoint", "ai.use_webhook", "ai.webhook_url")


class LocalCompletionTransport(BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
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
                part = ({"type": "text", "text": "Synthetic indirect write completed."} if called else
                        {"type": "tool_call", "name": "inv13_synthetic_indirect", "call_id": 1, "args": {}})
                result = complete(part)
        response = json.dumps({"jsonrpc": "2.0", "id": body["id"],
                               "result": {"status": "success", **result}}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(response)

    def log_message(self, *_):
        pass


def settings(**values):
    with registry.cursor() as cr:
        params = new_env(cr, SUPERUSER_ID)["ir.config_parameter"]
        for key, value in values.items():
            params.set_str(key, value)


def witness(record):
    with registry.cursor(readonly=True) as cr:
        cr.execute("""
            SELECT xmin::text, ctid::text, client_order_ref, company_id, write_uid
              FROM sale_order WHERE id = %s
        """, (record,))
        xmin, ctid, value, company_id, writer = cr.fetchone()
        return {"version": [xmin, ctid], "value": value, "company": company_id,
                "writer": writer, "record": record, "model": "sale.order", "field": "client_order_ref",
                "database": cr.dbname}


def events(record):
    with registry.cursor(readonly=True) as cr:
        cr.execute("""
            SELECT e.evidence, m.evidence, pg_xact_status((e.evidence->>'transaction')::xid8)
              FROM odoograph_lab_event e LEFT JOIN odoograph_lab_marker m USING (id)
             WHERE e.evidence @> %s::jsonb
             ORDER BY e.created_at, e.id
        """, (json.dumps({"record": record}),))
        return cr.fetchall()


def new_events(record, known):
    return [row for row in events(record) if row[0]["id"] not in known]


def seen(record):
    return {row[0]["id"] for row in events(record)}


def mcp(token, record, value):
    started = perf_counter()
    status, reply = mcp_post(token, {
        "jsonrpc": "2.0", "id": 3, "method": "tools/call",
        "params": {"name": "ai_tool_update_records", "arguments": {
            "explanation": "Synthetic sales reference", "preview_menus": [],
            "updates": [change(record, value)],
        }},
    })
    return status < 400 and not (reply or {}).get("result", {}).get("isError"), (perf_counter()-started)*1000


def automate(record, target):
    with registry.cursor() as cr:
        admin = new_env(cr, SUPERUSER_ID)
        load = admin.ref("ai.ir_actions_server_load_skills")
        update = admin.ref("ai.ir_actions_server_update_records")
        skill = admin["ai.skill"].create({"name": mark, "instructions": "Synthetic order.",
                                         "tool_ids": [Command.set(update.ids)]})
        remember(skill)
        agent = admin["ai.agent"].create({"name": mark, "system_prompt": "Handle the synthetic reference.",
                                          "skill_ids": [Command.set(skill.ids)]})
        if agent.partner_id and agent.partner_id.name.startswith(mark):
            remember(agent.partner_id)
        remember(agent)
        rule = admin["base.automation"].create({
            "name": mark, "model_id": admin["ir.model"]._get_id("sale.order"), "trigger": "on_write",
            "trigger_field_ids": [Command.set(admin["ir.model.fields"]._get("sale.order", "origin").ids)],
            "filter_domain": repr([("id", "=", record)]), "ai_agent_id": agent.id,
            "ai_action_prompt": "<p>Use the assigned skill on the synthetic order.</p>",
        })
        remember(rule)
        new_env(cr)["sale.order"].browse(record).write({"origin": mark})
        session = admin["ai.session"].search([("agent_id", "=", agent.id), ("parent_session_id", "=", False)])
        assert len(session) == 1 and session.loop_state == "waiting_model"
        assert session.request_user_id.id == actor and session.auto_confirm
        remember(session.channel_id)
        session_id = remember(session)
        rule.active = False
        rounds = [
            complete({"type": "tool_call", "name": load.ai_tool_name, "call_id": 1,
                      "args": {"skill_ids": skill.ids}}),
            complete({"type": "tool_call", "name": update.ai_tool_name, "call_id": 2,
                      "args": {"explanation": "Synthetic reference", "preview_menus": [],
                               "updates": [change(record, target)]}}),
            complete({"type": "text", "text": "Synthetic order updated."}),
        ]
    deliver(session_id, rounds)


def deliver(session_id, rounds):
    for result in rounds:
        with registry.cursor(readonly=True) as cr:
            session = new_env(cr, SUPERUSER_ID)["ai.session"].browse(session_id)
            assert session.loop_state == "waiting_model"
            request_id = session.request_uuid
            signature = hmac(None, "odoo_ai-webhook", (request_id, result, None),
                             secret=session.request_webhook_secret)
        payload = {"request_uuid": request_id, "llm_result": result, "llm_error": None,
                   "signature": signature}
        http_request = Request(BASE+"/ai/completion_result_ready", json.dumps(payload).encode(),
                               headers={"Content-Type": "application/json", "X-Odoo-Database": "inv00_lab"})
        with urlopen(http_request, timeout=30) as reply:
            assert reply.status == 200
    with registry.cursor(readonly=True) as cr:
        assert new_env(cr, SUPERUSER_ID)["ai.session"].browse(session_id).loop_state == "ready"


def subagent(record, target):
    with registry.cursor() as cr:
        admin = new_env(cr, SUPERUSER_ID)
        load = admin.ref("ai.ir_actions_server_load_skills")
        update = admin.ref("ai.ir_actions_server_update_records")
        skill = admin["ai.skill"].create({"name": mark, "instructions": "Synthetic order.",
                                         "tool_ids": [Command.set(update.ids)]})
        remember(skill)
        child_agent = admin["ai.agent"].create({"name": mark+" child", "system_prompt": "Handle the order.",
                                                "skill_ids": [Command.set(skill.ids)]})
        parent_agent = admin["ai.agent"].create({"name": mark+" parent", "system_prompt": "Delegate.",
                                                 "allowed_agent_ids": [Command.set(child_agent.ids)]})
        for agent in (child_agent, parent_agent):
            if agent.partner_id and agent.partner_id.name.startswith(mark):
                remember(agent.partner_id)
            remember(agent)
        requester = new_env(cr)
        channel = parent_agent.with_env(requester)._create_ai_chat_channel(mark)
        remember(channel)
        root = admin["ai.session"].create({"agent_id": parent_agent.id, "channel_id": channel.id,
                                          "auto_confirm": True})
        parent_id = remember(root)
        child_id = requester["ai.tool"]._ai_tool_start_session(
            {"session_id": parent_id}, child_agent.id, "Update the synthetic order."
        )["child_session_id"]
        remember(admin["ai.session"].browse(child_id))
        rounds = [
            complete({"type": "tool_call", "name": load.ai_tool_name, "call_id": 1,
                      "args": {"skill_ids": skill.ids}}),
            complete({"type": "tool_call", "name": update.ai_tool_name, "call_id": 2,
                      "args": {"explanation": "Synthetic reference", "preview_menus": [],
                               "updates": [change(record, target)]}}),
            complete({"type": "text", "text": "Synthetic order updated."}),
        ]
    deliver(child_id, rounds)
    return parent_id, child_id


def direct_paths(record):
    """Negative coverage controls for paths that do not use the update tool."""
    previous = seen(record)
    with registry.cursor() as cr:
        admin = new_env(cr, SUPERUSER_ID)
        model_id = admin["ir.model"]._get_id("sale.order")
        tool = admin["ir.actions.server"].create({
            "name": mark+" indirect", "model_id": model_id, "state": "code", "use_in_ai": True,
            "ai_tool_name": "inv13_synthetic_indirect",
            "code": "record.write({'client_order_ref': record.client_order_ref + ' indirect'})",
        })
        remember(tool)
        action = admin["ir.actions.server"].create({
            "name": mark+" action", "model_id": model_id, "state": "ai",
            "ai_tool_ids": [Command.set(tool.ids)], "ai_action_prompt": "<p>Use the assigned tool.</p>",
        })
        action_id = remember(action)
        new_env(cr)["ir.actions.server"].browse(action_id).with_context(
            active_model="sale.order", active_id=record, active_ids=[record],
        ).run()
    synchronous = witness(record)["value"]
    assert synchronous.endswith(" indirect") and not new_events(record, previous)
    with registry.cursor() as cr:
        admin = new_env(cr, SUPERUSER_ID)
        job = admin["ir.cron"].create({
            "name": mark+" cron", "model_id": admin["ir.model"]._get_id("ir.actions.server"),
            "state": "code", "user_id": actor, "interval_number": 1, "interval_type": "days",
            "code": f"model.browse({action_id}).with_context(active_model='sale.order', "
                    f"active_id={record}, active_ids=[{record}]).run()",
        })
        remember(job)
        job._trigger()
    deadline = perf_counter() + 55
    while witness(record)["value"] == synchronous and perf_counter() < deadline:
        sleep(0.5)
    assert witness(record)["value"] == synchronous+" indirect" and not new_events(record, previous)
    with registry.cursor() as cr:
        admin = new_env(cr, SUPERUSER_ID)
        field = admin["ir.model.fields"].create({
            "name": "x_inv13_capture_probe", "field_description": mark+" AI field",
            "model_id": model_id, "state": "manual", "ttype": "char", "ai": True,
            "system_prompt": "<p>Return the synthetic value.</p>",
        })
        remember(field)
        field.ai_domain = repr([("id", "=", record)])
        order = new_env(cr)["sale.order"].browse(record)
        order._fill_ai_field(order._fields[field.name])
    with registry.cursor(readonly=True) as cr:
        cr.execute("SELECT x_inv13_capture_probe FROM sale_order WHERE id = %s", (record,))
        assert cr.fetchone()[0] == mark+" AI field"
    assert not new_events(record, previous)
    return {family: {"witnessed_change": True, "attribution": "unknown"}
            for family in ("synchronous_ai_action", "cron_worker", "ai_field")}


def operation_result(record, known, expect_change, expected_actor, family, target):
    observed = witness(record)
    rows = new_events(record, known)
    attempts = [row[0] for row in rows if row[0]["kind"] == "attempt"]
    outcomes = [row[0] for row in rows if row[0]["kind"] == "outcome"]
    prepared = [row for row in rows if row[0]["kind"] == "prepared"]
    assert len(attempts) == len(outcomes) == len(prepared) == 1, [row[0]["kind"] for row in rows]
    attempt, outcome = attempts[0], outcomes[0]
    operation, marker, status = prepared[0]
    assert attempt["execution"] == outcome["execution"] == operation["execution"]
    assert observed["value"] == target
    assert operation["actor"] == expected_actor and operation["family"] == family
    assert outcome["succeeded"] and operation["http"] == (family in {"mcp", "automation", "subagent"})
    assert (operation["pid"] != os.getpid()) == operation["http"]
    verdict = verify(operation, marker, observed, status)
    expected = "true" if expect_change else "false"
    assert verdict["operation_persisted"] == "true" and verdict["field_change_attributed"] == expected, (
        verdict, operation["version_after"] == observed["version"], operation["actor_sudo"])
    return {"tool_success": True, "attribution": expected, "separate_worker": operation["http"],
            "write_uid_matches_actor": observed["writer"] == expected_actor,
            "native_call_observed": operation["native_call"] is not None}


def rollback(record, user, savepoint):
    before, known = witness(record), seen(record)
    with registry.cursor() as cr:
        tool = new_env(cr, user)["ai.tool"]
        with cr.savepoint() as scope:
            tool._ai_tool_update_records({"tool_request_confirmed": True}, "synthetic", [],
                                         [change(record, mark+" rolled back")])
            if savepoint:
                scope.rollback()
        if not savepoint:
            cr.rollback()
    after = witness(record)
    assert before == after
    operation, marker, state = next(row for row in new_events(record, known) if row[0]["kind"] == "prepared")
    assert marker is None and state == ("committed" if savepoint else "aborted"), state
    actual = verify(operation, marker, after, state)
    assert actual["field_change_attributed"] == ("unknown" if savepoint else "false")
    return {"transaction": state, "marker_present": False, "attribution": actual["field_change_attributed"]}


def benchmark(record, token, order_ids):
    times = {False: [], True: []}
    for pair in range(14):
        for active in (False, True) if pair % 2 == 0 else (True, False):
            settings(**{PARAMETER: order_ids if active else ""})
            previous = seen(record)
            target = f"{mark} benchmark {pair} {active}"
            ok, elapsed = mcp(token, record, target)
            assert ok and witness(record)["value"] == target
            if active:
                operation_result(record, previous, True, seller, "mcp", target)
            else:
                assert not new_events(record, previous)
            if pair >= 2:
                times[active].append(elapsed)
    return {str(active): {"n": len(values), "median_ms": round(median(values), 2),
                          "p90_ms": round(quantiles(values, n=10, method="inclusive")[8], 2)}
            for active, values in times.items()}


def cleanup():
    with registry.cursor() as cr:
        admin = api.Environment(cr, SUPERUSER_ID, dict(helpers["quiet"], active_test=False))
        admin["res.users.apikeys"].search([("name", "=", mark+" key")]).unlink()
        for model, record_id in reversed(created):
            admin[model].browse(record_id).exists().unlink()
    with registry.cursor(readonly=True) as cr:
        admin = new_env(cr, SUPERUSER_ID)
        return sum(bool(admin[model].browse(record_id).exists()) for model, record_id in created)


with registry.cursor(readonly=True) as cr:
    params = new_env(cr, SUPERUSER_ID)["ir.config_parameter"]
    previous_settings = {key: params.get_str(key) for key in KEYS}
    assert not previous_settings[PARAMETER], "Another run has enrolled fixtures"

transport = ThreadingHTTPServer(("127.0.0.1", 0), LocalCompletionTransport)
Thread(target=transport.serve_forever, daemon=True).start()
report = {}
try:
    (auto, order, denied), (seller, restricted), (token, limited_token) = helpers["fixtures"]()
    order_ids = ",".join(map(str, (auto, order, denied)))
    settings(**{PARAMETER: order_ids, "ai.endpoint": f"http://127.0.0.1:{transport.server_port}",
                "ai.use_webhook": "True", "ai.webhook_url": BASE})
    previous = seen(order)
    target = mark+" MCP"
    assert mcp(token, order, target)[0]
    report["write"] = operation_result(order, previous, True, seller, "mcp", target)
    previous = seen(order)
    assert mcp(token, order, target)[0] and witness(order)["value"] == target
    assert {row[0]["kind"] for row in new_events(order, previous)} == {"attempt", "outcome"}
    report["same_value"] = {"attempt_captured": True, "prepared_markers": 0}
    before = witness(denied)
    assert not mcp(limited_token, denied, mark+" denied")[0]
    assert witness(denied) == before
    denied_events = events(denied)
    assert {row[0]["kind"] for row in denied_events} == {"attempt", "outcome"}
    outcome = next(row[0] for row in denied_events if row[0]["kind"] == "outcome")
    assert outcome["authorization_denied"] and outcome["actor"] == restricted and outcome["pid"] != os.getpid()
    report["denial"] = {"captured": True, "write_unchanged": True, "separate_worker": True}

    previous = seen(auto)
    automate(auto, mark+" callback")
    report["automation"] = operation_result(auto, previous, True, actor, "automation", mark+" callback")
    previous = seen(auto)
    parent_id, child_id = subagent(auto, mark+" child")
    report["subagent"] = operation_result(auto, previous, True, actor, "subagent", mark+" child")
    delegated = next(row[0] for row in new_events(auto, previous) if row[0]["kind"] == "prepared")
    assert (delegated["parent_session"], delegated["session"]) == (parent_id, child_id)
    report["subagent"]["parent_link_verified"] = True
    for nested in (False, True):
        report["savepoint_rollback" if nested else "rollback"] = rollback(order, seller, nested)

    previous = seen(order)
    target = mark+" identical competing transactions"
    with ThreadPoolExecutor(max_workers=2) as pool:
        pending = [pool.submit(mcp, token, order, target) for _ in range(2)]
        succeeded = sum(result.result()[0] for result in pending)
        assert succeeded > 0
    observed = witness(order)
    candidates = [row for row in new_events(order, previous) if row[0]["kind"] == "prepared"]
    verdicts = [verify(operation, marker, observed, state)["field_change_attributed"]
                for operation, marker, state in candidates]
    assert candidates and sum(value == "true" for value in verdicts) <= 1, verdicts
    assert not any(operation["changed"] and version == "true" and operation["version_after"] != observed["version"]
                   for (operation, _, _), version in zip(candidates, verdicts))
    assert observed["value"] == target
    report["concurrency"] = {"successful_responses": succeeded, "prepared": len(candidates),
                             "verdicts": sorted(verdicts)}

    previous = seen(order)
    target = mark+" competing same writer and value"
    assert mcp(token, order, target)[0]
    with registry.cursor() as cr:
        # Independent transaction, same value and write_uid, different row version.
        cr.execute("UPDATE sale_order SET client_order_ref = %s, write_uid = %s WHERE id = %s",
                   (target, seller, order))
    operation, marker, state = next(row for row in new_events(order, previous) if row[0]["kind"] == "prepared")
    observed = witness(order)
    assert observed["value"] == target and observed["writer"] == seller
    assert verify(operation, marker, observed, state)["field_change_attributed"] == "unknown"
    report["superseded_same_writer_and_value"] = "unknown"

    with registry.cursor(readonly=True) as cr:
        store = new_env(cr, seller)["odoograph.capture.store"]
        assert store._read_for_order(order, "prepared")
        for forbidden, kind in ((store.with_user(actor), "prepared"), (store, "marker"),
                                (store.with_user(restricted), "prepared"), (store.sudo(), "prepared")):
            try:
                assert not forbidden._read_for_order(order, kind)
            except AccessError:
                pass
        report["access_checks"] = True
    report["mcp_benchmark"] = benchmark(order, token, order_ids)
    settings(**{PARAMETER: order_ids})
    report.update(direct_paths(auto))
    for retry in range(3):
        previous = seen(order)
        if mcp(token, order, mark+" after registry rebuild")[0]:
            break
        sleep(0.5)
    else:
        raise AssertionError("MCP failed following the schema change")
    report["registry_rebuild"] = operation_result(order, previous, True, seller, "mcp",
                                                  mark+" after registry rebuild")
    report["registry_rebuild"]["retries"] = retry
    with registry.cursor(readonly=True) as cr:
        cr.execute("""
            SELECT count(*), coalesce(sum(pg_column_size(e)), 0)
              FROM odoograph_lab_event e
             WHERE (e.evidence->>'record')::int = ANY(%s)
        """, ([auto, order, denied],))
        report["journal_events"], report["journal_row_bytes"] = cr.fetchone()
        cr.execute("""
            SELECT count(*), coalesce(sum(pg_column_size(m)), 0)
              FROM odoograph_lab_marker m
             WHERE (m.evidence->>'record')::int = ANY(%s)
        """, ([auto, order, denied],))
        report["markers"], report["marker_row_bytes"] = cr.fetchone()
finally:
    settings(**previous_settings)
    transport.shutdown()
    transport.server_close()
    remaining = cleanup()
    assert remaining == 0

print("INV13_PERSISTENT " + json.dumps(report, sort_keys=True))
