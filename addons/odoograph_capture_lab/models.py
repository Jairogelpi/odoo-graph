import logging
import os
from contextlib import contextmanager
from contextvars import ContextVar
from uuid import uuid4

from psycopg2 import Error
from psycopg2.extras import Json

from odoo import api, models, release
from odoo.exceptions import AccessError
from odoo.http import request


_logger = logging.getLogger(__name__)
MODEL = "sale.order"
FIELD = "client_order_ref"
PARAMETER = "odoograph_capture_lab.orders"
ORIGIN = ContextVar("odoograph_capture_origin", default=None)
CALL = ContextVar("odoograph_capture_call", default=None)


def enrolled(env):
    if env.cr.dbname != "inv00_lab":
        return ()
    setting = env["ir.config_parameter"].sudo().get_str(PARAMETER)
    return tuple(int(item) for item in setting.split(",") if item.isascii() and item.isdecimal())


@contextmanager
def origin(family, session=None):
    if ORIGIN.get() is not None and not session:
        yield
        return
    token = ORIGIN.set({
        "family": family,
        "request": uuid4().hex,
        "http": bool(request),
        "session": session.id if session else None,
        "parent_session": session.sudo().parent_session_id.id or None if session else None,
    })
    try:
        yield
    finally:
        ORIGIN.reset(token)


def append(env, event):
    """Commit separately so an application rollback cannot erase the attempt."""
    try:
        with env.registry.cursor() as cr:
            cr.execute("SET LOCAL statement_timeout = '500ms'")
            cr.execute("INSERT INTO odoograph_lab_event (id, evidence) VALUES (%s, %s)",
                       (event["id"], Json(event)))
    except Error:
        _logger.warning("Odoograph capture lost a %s event", event["kind"])


def snapshot(cr, record):
    cr.execute("""
        SELECT xmin::text, ctid::text, client_order_ref, company_id, write_uid
          FROM sale_order WHERE id = %s
    """, (record,))
    return cr.fetchone()


class CaptureStore(models.AbstractModel):
    _name = "odoograph.capture.store"
    _description = "Private Odoograph laboratory evidence"

    def init(self):
        self.env.cr.execute("""
            CREATE TABLE IF NOT EXISTS odoograph_lab_event (
                id text PRIMARY KEY, created_at timestamptz NOT NULL DEFAULT now(),
                evidence jsonb NOT NULL
            );
            CREATE INDEX IF NOT EXISTS odoograph_lab_event_created
                ON odoograph_lab_event (created_at);
            CREATE TABLE IF NOT EXISTS odoograph_lab_marker (
                id text PRIMARY KEY, created_at timestamptz NOT NULL DEFAULT now(),
                evidence jsonb NOT NULL
            );
            CREATE INDEX IF NOT EXISTS odoograph_lab_marker_created
                ON odoograph_lab_marker (created_at)
        """)

    @api.model
    def _expire_evidence(self):
        self.env.cr.execute("DELETE FROM odoograph_lab_event WHERE created_at < now() - interval '7 days'")
        self.env.cr.execute("DELETE FROM odoograph_lab_marker WHERE created_at < now() - interval '7 days'")

    @api.model
    def _read_for_order(self, order_id, kind):
        """Internal API. The execution ID cannot grant access to evidence."""
        env = self.env
        if env.su or kind not in {"attempt", "outcome", "prepared"} or env.cr.dbname != "inv00_lab":
            raise AccessError(env._("Laboratory evidence is unavailable."))
        order = env[MODEL].browse(order_id)
        order.check_access("read")
        order.check_field_access(order._fields[FIELD], "read")
        if not order.exists() or order.company_id.id not in env.companies.ids:
            raise AccessError(env._("Laboratory evidence is unavailable."))
        env.cr.execute("""
            SELECT evidence FROM odoograph_lab_event
             WHERE evidence @> %s
             ORDER BY created_at DESC LIMIT 100
        """, (Json({"kind": kind, "model": MODEL, "record": order_id, "actor": env.uid,
                    "company": order.company_id.id, "field": FIELD}),))
        return [row[0] for row in env.cr.fetchall()]


class McpDispatcher(models.AbstractModel):
    _inherit = "ai.mcp.request.dispatcher"

    def _mcp_tools_call(self, params):
        with origin("mcp"):
            return super()._mcp_tools_call(params)


class AiSession(models.Model):
    _inherit = "ai.session"

    def _process_completion_result(self, llm_result):
        if self.env.cr.dbname != "inv00_lab":
            return super()._process_completion_result(llm_result)
        if self.sudo().parent_session_id:
            family = "subagent"
        elif self.sudo().channel_id.from_ai_automation:
            family = "automation"
        else:
            family = "chat_completion"
        with origin(family, self):
            return super()._process_completion_result(llm_result)

    def _get_direct_response(self, *args, **kwargs):
        family = "cron_context" if self.env.context.get("cron_id") else "direct_response"
        with origin(family):
            return super()._get_direct_response(*args, **kwargs)

    def _resume_pending_interaction(self, *args, **kwargs):
        with origin("resume", self):
            return super()._resume_pending_interaction(*args, **kwargs)


class AiTool(models.AbstractModel):
    _inherit = "ai.tool"

    def _ai_tool_update_records(self, tool_context, explanation, preview_menus, updates):
        native = super()._ai_tool_update_records
        orders = enrolled(self.env)
        if not orders or len(updates) != 1:
            return native(tool_context, explanation, preview_menus, updates)
        update = updates[0]
        domains = {repr([("id", "=", record)]): record for record in orders}
        record = domains.get(update["domain"]) if update["model_name"] == MODEL else None
        if record is None or [entry["field"] for entry in update["changes"]] != [FIELD]:
            return native(tool_context, explanation, preview_menus, updates)

        with origin("tool_method"):
            env = self.env
            cr = env.cr
            cr.execute("SELECT pg_current_xact_id()::text")
            transaction = cr.fetchone()[0]
            state = {
                **ORIGIN.get(), "execution": uuid4().hex, "call": uuid4().hex,
                "native_call": tool_context.get("tool_call_id") if
                type(tool_context.get("tool_call_id")) is int else None,
                "database": cr.dbname, "build": release.version, "pid": os.getpid(),
                "transaction": transaction, "actor": env.uid, "company": env.company.id,
                "actor_sudo": env.su, "model": MODEL, "field": FIELD, "record": record,
                "operation": "write", "tool": "ai_tool_update_records",
                "confirmed": tool_context.get("tool_request_confirmed") is True,
            }
            append(env, {**state, "id": uuid4().hex, "kind": "attempt"})
            token = CALL.set({"state": state, "cursor": cr, "pending": None, "writes": 0})
            succeeded, denied = False, False
            try:
                result = native(tool_context, explanation, preview_menus, updates)
                succeeded = True
                return result
            except AccessError:
                denied = True
                raise
            finally:
                CALL.reset(token)
                append(env, {**state, "id": uuid4().hex, "kind": "outcome",
                             "succeeded": succeeded, "authorization_denied": denied})


class SaleOrder(models.Model):
    _inherit = MODEL

    def write(self, vals):
        call = CALL.get()
        if not call or call["cursor"] is not self.env.cr or call["state"]["record"] not in self.ids:
            return super().write(vals)
        if FIELD not in vals:
            return super().write(vals)
        call["writes"] += 1
        call["pending"] = None
        result = super().write(vals)
        if call["writes"] == 1:
            call["pending"] = {
                "actor": self.env.uid, "actor_sudo": self.env.su, "company": self.env.company.id,
                "expected": vals[FIELD] or None,
            }
        return result

    def _write_multi(self, vals_list):
        call = CALL.get()
        cr = self.env.cr
        if not call or call["cursor"] is not cr or call["pending"] is None:
            return super()._write_multi(vals_list)
        record = call["state"]["record"]
        if not any(row_id == record and FIELD in vals for row_id, vals in zip(self.ids, vals_list)):
            return super()._write_multi(vals_list)
        identity = call["pending"]
        call["pending"] = None
        before = snapshot(cr, record)
        result = super()._write_multi(vals_list)
        after = snapshot(cr, record)
        if not before or not after or before[:2] == after[:2] or after[2] != identity.pop("expected"):
            return result
        event = {
            **call["state"], **identity, "id": uuid4().hex, "kind": "prepared",
            "version_before": list(before[:2]), "version_after": list(after[:2]),
            "record_company": after[3], "observed_write_uid": after[4],
            "flush_actor": self.env.uid, "flush_sudo": self.env.su,
            "changed": before[2] != after[2], "technical_check": not identity["actor_sudo"],
        }
        append(self.env, event)
        try:
            with cr.savepoint(flush=False):
                cr.execute("INSERT INTO odoograph_lab_marker (id, evidence) VALUES (%s, %s)",
                           (event["id"], Json(event)))
        except Error:
            _logger.warning("Odoograph capture lost a transaction marker")
        return result
