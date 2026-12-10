"""Pass to Odoo Shell on inv00_lab. Emit private measurements for the two local flows."""

import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from threading import Thread
from time import perf_counter_ns
from uuid import uuid4

from odoo import SUPERUSER_ID, api, release
from odoo.fields import Command


if env.cr.dbname != "inv00_lab":
    raise RuntimeError("Run only on the INV-00 laboratory database")

registry = env.registry
actor = env.ref("base.user_admin")
uid, company = actor.id, actor.company_id.id
model = "res.partner.category"
run = "INV00-facts-" + uuid4().hex[:12]
record_id = None
provider_calls = 0
captures, oracles, timings = [], [], []
WITNESS_QUERY = """
    SELECT cat.name->>'en_US', cat.write_uid, cat.xmin::text, usr.company_id
      FROM res_partner_category AS cat
      JOIN res_users AS usr ON usr.id = cat.write_uid
     WHERE cat.id = %s
"""


def environment(cursor, user=uid):
    return api.Environment(cursor, user, {"allowed_company_ids": [company], "lang": "en_US"})


def orm_state():
    with registry.cursor(readonly=True) as cursor:
        record = environment(cursor)[model].browse(record_id)
        return {"value": record.name, "write_uid": record.write_uid.id}


def sql_state():
    with registry.cursor(readonly=True) as cursor:
        start = perf_counter_ns()
        cursor.execute(WITNESS_QUERY, (record_id,))
        value, write_uid, row_xid, writer_company = cursor.fetchone()
        return {"value": value, "write_uid": write_uid, "row_xid": row_xid,
                "writer_default_company": writer_company, "query_ms": (perf_counter_ns()-start)/1_000_000}


with TemporaryDirectory(prefix="inv00-receiver-") as work:
    db = Path(work) / "receiver.sqlite3"
    with sqlite3.connect(db) as connection:
        connection.execute("CREATE TABLE inbox (correlation TEXT PRIMARY KEY, model TEXT, record INTEGER, status INTEGER)")
        connection.execute("CREATE TABLE applied (correlation TEXT PRIMARY KEY, record INTEGER)")
    captured = {}

    class Receiver(BaseHTTPRequestHandler):
        def do_POST(self):
            entry = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            correlation = entry.get("name")
            if (self.path not in {"/ack", "/apply"} or not isinstance(correlation, str)
                    or not correlation.startswith(run + ":") or entry.get("_model") != model
                    or entry.get("_id") != record_id):
                self.send_error(400)
                return
            applied = self.path == "/apply"
            status = 200 if applied else 202
            with sqlite3.connect(db) as connection:
                connection.execute("INSERT INTO inbox VALUES (?, ?, ?, ?)", (correlation, model, record_id, status))
                if applied:
                    connection.execute("INSERT INTO applied VALUES (?, ?)", (correlation, record_id))
            captured[correlation] = {
                "status": status, "model": model, "record_id": record_id, "correlation": correlation,
                "receipt_kind": "application_committed" if applied else "accepted_only",
            }
            self.send_response(status)
            self.end_headers()

        def log_message(self, *_):
            pass

    server = HTTPServer(("127.0.0.1", 0), Receiver)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()

    try:
        with registry.cursor() as cursor:
            record_id = environment(cursor, SUPERUSER_ID)[model].create({"name": run + ":baseline"}).id
            cursor.commit()

        with registry.cursor(readonly=True) as cursor:
            for _ in range(12):
                start = perf_counter_ns()
                cursor.execute("SELECT 1")
                cursor.fetchone()
                baseline_ms = (perf_counter_ns()-start)/1_000_000
                start = perf_counter_ns()
                cursor.execute(WITNESS_QUERY, (record_id,))
                assert cursor.fetchone() is not None
                timings.append([baseline_ms, (perf_counter_ns()-start)/1_000_000])

        for route in ("apply", "ack"):
            correlation = run + ":" + route
            before = sql_state()
            started = perf_counter_ns()
            with registry.cursor() as cursor:
                current = environment(cursor)
                target = current[model].browse(record_id)
                cursor.execute("SELECT pg_current_xact_id()::text")
                tx = cursor.fetchone()[0]
                permitted = target.has_access("write")
                assert permitted and not current.su and current.company.id == company
                request = [{"model_name": model, "domain": repr([("id", "=", record_id)]),
                            "changes": [{"field": "name", "value": correlation}]}]
                result = current["ai.tool"]._ai_tool_update_records(
                    {"tool_request_confirmed": True}, "INV00 fixture", [], request,
                )
                staged = target.name
                target.flush_recordset(["name", "write_uid"])
                cursor.execute("SELECT xmin::text FROM res_partner_category WHERE id = %s", (record_id,))
                staged_xid = cursor.fetchone()[0]
                action = current["ir.actions.server"].new({
                    "name": "INV00 local receiver",
                    "model_id": current["ir.model"]._get_id(model),
                    "state": "webhook",
                    "webhook_url": f"http://127.0.0.1:{server.server_port}/{route}",
                    "webhook_field_ids": [Command.set(current["ir.model.fields"]._get(model, "name").ids)],
                })
                action.with_context(active_id=record_id, active_model=model)._run_action_webhook()
                assert correlation not in captured and sql_state()["value"] == before["value"]
                commit_started = perf_counter_ns()
                cursor.commit()
                commit_ms = (perf_counter_ns()-commit_started)/1_000_000
            measured_ms = (perf_counter_ns()-started)/1_000_000
            observation = orm_state()
            postgres = sql_state()
            with sqlite3.connect(f"file:{db.as_posix()}?mode=ro", uri=True) as independent:
                inbox = independent.execute("SELECT model, record, status FROM inbox WHERE correlation = ?", (correlation,)).fetchone()
                ledger = independent.execute("SELECT record FROM applied WHERE correlation = ?", (correlation,)).fetchone()
            assert postgres["value"] == observation["value"] == staged == correlation
            assert postgres["write_uid"] == observation["write_uid"] == uid
            assert postgres["row_xid"] == staged_xid
            assert postgres["writer_default_company"] == company
            assert inbox == (model, record_id, 200 if route == "apply" else 202)
            assert ledger == ((record_id,) if route == "apply" else None)
            captures.append({
                "case": route, "correlation": correlation, "model": model, "record_id": record_id,
                "uid": uid, "company": company, "tx": tx, "staged_row_xid": staged_xid, "operation": "write",
                "permission": permitted, "approval_in_fixture": True, "actor_sudo": False,
                "tool_result_success": result["response"].strip() == "Success",
                "staged_value": staged, "before": before["value"], "committed": True,
                "independent_orm_after": observation, "receiver": captured[correlation],
                "durations_ms": {"write_and_commit": measured_ms, "commit_including_postcommit": commit_ms},
            })
            oracles.append({
                "case": route, "correlation": correlation, "postgres": postgres,
                "independent_receiver_inbox": {"model": inbox[0], "record_id": inbox[1], "status": inbox[2]},
                "independent_receiver_application": "applied" if ledger else "pending_or_unknown",
                "application_record_id": ledger[0] if ledger else None,
            })
    finally:
        if record_id is not None:
            with registry.cursor() as cursor:
                owned = environment(cursor, SUPERUSER_ID)[model].browse(record_id).exists()
                if owned:
                    assert owned.name.startswith(run + ":")
                    owned.unlink()
                cursor.commit()
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)

with registry.cursor(readonly=True) as cursor:
    remaining = environment(cursor, SUPERUSER_ID)[model].search_count([("name", "=like", run + ":%")])
assert remaining == 0
print("INV00_BUSINESS " + json.dumps({
    "build": release.version, "database": env.cr.dbname, "run": run, "provider_calls": provider_calls,
    "capture": captures, "oracle": oracles, "fixture_record_remaining": remaining,
    "read_timing_ms": timings, "receiver_requests": len(captured), "external_egress": "loopback_only",
}, ensure_ascii=False))
