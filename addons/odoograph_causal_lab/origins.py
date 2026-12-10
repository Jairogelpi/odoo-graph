import json
import os
from contextlib import contextmanager
from contextvars import ContextVar
from uuid import uuid4

from odoo import models, release
from odoo.http import request

from .storage import journal


DATABASE = "inv00_lab"
POLICY = "odoograph.causal.policy"
EPOCH = "odoograph.causal.epoch"
FIXTURE = "odoograph.causal.fixture"
MODELS = frozenset({"sale.order", "purchase.order", "stock.picking", "account.move", FIXTURE})
ORIGIN = ContextVar("odoograph_causal_origin", default=None)
TOOL = ContextVar("odoograph_causal_tool", default=None)
OPERATION = ContextVar("odoograph_causal_operation", default=None)


def new_id():
    return uuid4().hex


def capture_policy(env):
    if env.cr.dbname != DATABASE:
        return None
    raw = env["ir.config_parameter"].sudo().get_str(POLICY)
    if not raw or len(raw) > 16000:
        return None
    try:
        policy = json.loads(raw)
    except ValueError:
        return None
    return policy if isinstance(policy, dict) and policy.get("enabled") is True else None


@contextmanager
def span(env, family, *, session=None, cron=None):
    existing = ORIGIN.get()
    if existing is not None:
        yield existing
        return
    policy = capture_policy(env)
    if not policy or env.uid not in policy.get("actors", []) or (cron and cron not in policy.get("crons", [])):
        yield None
        return
    epoch = env["ir.config_parameter"].sudo().get_str(EPOCH)
    if not epoch:
        yield None
        return
    execution = "live-" + new_id()
    event = {
        "id": new_id(), "kind": "origin", "family": family, "execution": execution,
        "request": new_id(), "http": bool(request), "pid": os.getpid(),
        # A deferred callback executes as its worker, but the native session's creator
        # remains the requester. Keep those principals distinct for authorization and audit.
        "requester": session.sudo().create_uid.id if session and session.sudo().create_uid else env.uid,
        "execution_actor": env.uid, "execution_sudo": env.su,
        "company": env.company.id, "database": env.cr.dbname, "build": release.version,
        "epoch": epoch, "cron": cron, "session": session.id if session else None,
        "parent_session": (session.sudo().parent_session_id.id or None) if session else None,
    }
    scope = {"event": event, "policy": policy, "cursor": env.cr}
    journal(env.registry, event)
    token = ORIGIN.set(scope)
    outcome = "error"
    try:
        yield scope
        outcome = "returned"
    finally:
        ORIGIN.reset(token)
        journal(env.registry, {**event, "id": new_id(), "kind": "origin_outcome", "outcome": outcome})


class McpDispatcher(models.AbstractModel):
    _inherit = "ai.mcp.request.dispatcher"

    def _mcp_tools_call(self, params):
        with span(self.env, "mcp"):
            return super()._mcp_tools_call(params)


class AiSession(models.Model):
    _inherit = "ai.session"

    def _submit_agent_request(self, *args, **kwargs):
        with span(self.env, "chat_submission", session=self):
            return super()._submit_agent_request(*args, **kwargs)

    def _process_completion_result(self, llm_result):
        if self.env.cr.dbname != DATABASE:
            return super()._process_completion_result(llm_result)
        if self.sudo().parent_session_id:
            family = "subagent_callback"
        elif self.sudo().channel_id.from_ai_automation:
            family = "automation_callback"
        else:
            family = "chat_callback"
        with span(self.env, family, session=self):
            return super()._process_completion_result(llm_result)

    def _resume_pending_interaction(self, *args, **kwargs):
        with span(self.env, "chat_resume", session=self):
            return super()._resume_pending_interaction(*args, **kwargs)


class Actions(models.Model):
    _inherit = "ir.actions.server"

    def _ai_action_run(self, record):
        with span(record.env, "synchronous_action"):
            return super()._ai_action_run(record)

    def _ai_tool_run(self, record, arguments, tools_context):
        if ORIGIN.get() is None:
            return super()._ai_tool_run(record, arguments, tools_context)
        native_call = (tools_context or {}).get("tool_call_id")
        token = TOOL.set({"action": self.id, "call": new_id(),
                          "native_call": native_call if type(native_call) is int else None,
                          "principal": self.env.uid, "elevated": self.env.su})
        try:
            return super()._ai_tool_run(record, arguments, tools_context)
        finally:
            TOOL.reset(token)


class IrCron(models.Model):
    _inherit = "ir.cron"

    def _callback(self, cron_name, server_action_id):
        with span(self.env, "cron", cron=self.id):
            return super()._callback(cron_name, server_action_id)
