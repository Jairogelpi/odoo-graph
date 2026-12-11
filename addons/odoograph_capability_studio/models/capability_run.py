import uuid
from datetime import timedelta

from odoo import api, fields, models
from odoo.exceptions import AccessError
from odoo.tools import SQL

from ..services.collections_service import build_preview, communication_draft
from ..services.execution_service import confirm_effects
from ..services.security import INTERNAL_TOKEN, is_internal


class CapabilityRun(models.Model):
    _name = "odoograph.capability.run"
    _description = "Odoograph Capability Run"
    _order = "create_date desc, id desc"
    _check_company_auto = True

    capability_id = fields.Many2one("odoograph.capability", required=True, ondelete="restrict", index=True)
    version_id = fields.Many2one("odoograph.capability.version", required=True, ondelete="restrict", index=True)
    company_id = fields.Many2one("res.company", required=True, index=True)
    user_id = fields.Many2one("res.users", required=True, default=lambda self: self.env.user, index=True)
    request_key = fields.Char(required=True, default=lambda self: uuid.uuid4().hex, index=True, copy=False)
    contract_digest = fields.Char(required=True, index=True)
    input_fingerprint = fields.Char(required=True)
    business_date = fields.Date(required=True)
    state = fields.Selection([
        ("preview", "Preview"), ("awaiting_effect_approval", "Awaiting approval"),
        ("executing", "Executing"), ("completed", "Completed"), ("denied", "Denied"),
        ("failed", "Failed"), ("partial", "Partial"), ("unverified", "Unverified"),
        ("cancelled", "Cancelled"),
    ], default="preview", required=True, index=True)
    verification_state = fields.Selection([
        ("pending", "Pending"), ("confirmed", "Confirmed"), ("absent", "Absent"),
        ("partial", "Partial"), ("unknown", "Unknown"),
    ], default="pending", required=True)
    effect_set_digest = fields.Char(copy=False)
    summary_json = fields.Json(copy=False)
    effect_ids = fields.One2many("odoograph.capability.run.effect", "run_id")
    finished_at = fields.Datetime(copy=False)
    approval_ids = fields.One2many("odoograph.capability.approval", "run_id")

    _request_key_unique = models.UniqueIndex("(request_key)")

    @api.model_create_multi
    def create(self, vals_list):
        if not is_internal(self.env):
            raise AccessError(self.env._("Run records are created by the preview workflow."))
        return super().create(vals_list)

    def write(self, vals):
        if not is_internal(self.env):
            raise AccessError(self.env._("Run state is controlled by the execution workflow."))
        return super().write(vals)

    def unlink(self):
        if not is_internal(self.env):
            raise AccessError(self.env._("Run records are retained for the configured laboratory window."))
        return super().unlink()

    @api.model
    def _create_internal(self, vals):
        return self.with_context(_odoograph_capability_internal=INTERNAL_TOKEN).create(vals)

    def _internal_write(self, vals):
        return self.with_context(_odoograph_capability_internal=INTERNAL_TOKEN).write(vals)

    @api.model
    def _preview(self, version, business_date=None):
        return build_preview(self.env, version, business_date)

    def _client_payload(self):
        self.ensure_one()
        summary = self.summary_json or {}
        items = []
        for effect in self.effect_ids.sorted(lambda row: (row.priority, row.invoice_id.id)):
            invoice = effect.invoice_id
            invoice.check_access("read")
            values = invoice.read(["name", "partner_id", "invoice_date_due", "amount_residual", "currency_id"])[0]
            partner = invoice.partner_id
            partner.check_access("read")
            days = (self.business_date - effect.due_date).days
            draft = communication_draft(invoice)
            items.append({
                "id": effect.id,
                "invoice_id": invoice.id,
                "invoice": values.get("name") or invoice.display_name,
                "partner": partner.display_name,
                "due_date": fields.Date.to_string(effect.due_date),
                "overdue_days": days,
                "residual": values.get("amount_residual"),
                "currency": values.get("currency_id", [False, ""])[1],
                "priority": effect.priority,
                "draft_message": draft,
                "activity_summary": summary.get("activity_summary", "Seguimiento de cobro pendiente"),
                "state": effect.state,
            })
        return {"id": self.id, "capability_id": self.capability_id.id,
                "version_id": self.version_id.id, "revision": self.version_id.revision,
                "state": self.state, "verification_state": self.verification_state,
                "business_date": fields.Date.to_string(self.business_date),
                "company": self.company_id.display_name, "items": items,
                "unsupported_currency_count": summary.get("unsupported_currency_count", 0),
                "effect_set_digest": self.effect_set_digest or ""}

    def _confirm_effects(self, effect_ids):
        self.ensure_one()
        if self.user_id != self.env.user:
            raise AccessError(self.env._("Only the initiating user can approve this run."))
        return confirm_effects(self, effect_ids)

    def action_cancel(self):
        self.ensure_one()
        self.env.cr.execute(SQL("SELECT id FROM odoograph_capability_run WHERE id = %s FOR UPDATE", self.id))
        self.invalidate_recordset(["state", "user_id"])
        if self.user_id != self.env.user or self.state not in {"preview", "awaiting_effect_approval"}:
            raise AccessError(self.env._("This run cannot be cancelled by the current user."))
        self._internal_write({"state": "cancelled", "verification_state": "absent",
                              "finished_at": fields.Datetime.now(),
                              "summary_json": {"approved_activity_count": 0, "reason": "cancelled"}})

    @api.model
    def _cron_prune_expired_runs(self):
        """Prune run/effect details after seven days; retain capability versions and publication approvals."""
        cutoff = fields.Datetime.now() - timedelta(days=7)
        runs = self.search([("finished_at", "<", cutoff),
                            ("state", "in", ["completed", "denied", "failed", "partial", "unverified", "cancelled"])])
        for run in runs:
            internal_run = run.with_context(_odoograph_capability_internal=INTERNAL_TOKEN)
            internal_run.effect_ids.unlink()
            internal_run.approval_ids.unlink()
            internal_run.unlink()
        return len(runs)


class CapabilityRunEffect(models.Model):
    _name = "odoograph.capability.run.effect"
    _description = "Odoograph Capability Proposed Effect"
    _order = "priority, id"
    _check_company_auto = True

    run_id = fields.Many2one("odoograph.capability.run", required=True, ondelete="cascade", index=True)
    company_id = fields.Many2one(related="run_id.company_id", store=True, index=True)
    invoice_id = fields.Many2one("account.move", required=True, ondelete="restrict", index=True)
    due_date = fields.Date(required=True)
    priority = fields.Integer(required=True)
    before_digest = fields.Char(required=True)
    state = fields.Selection([
        ("proposed", "Proposed"), ("approved", "Approved"), ("denied", "Denied"),
        ("attempted", "Attempted"), ("committed", "Committed"), ("failed", "Failed"),
        ("unknown", "Unknown"),
    ], default="proposed", required=True, index=True)
    activity_id = fields.Many2one("mail.activity", ondelete="set null", readonly=True)
    evidence_reference = fields.Char(readonly=True)
    error_code = fields.Char(readonly=True)

    @api.model_create_multi
    def create(self, vals_list):
        if not is_internal(self.env):
            raise AccessError(self.env._("Proposed effects are created by the preview workflow."))
        return super().create(vals_list)

    def write(self, vals):
        if not is_internal(self.env):
            raise AccessError(self.env._("Effect state is controlled by the execution workflow."))
        return super().write(vals)

    def unlink(self):
        if not is_internal(self.env):
            raise AccessError(self.env._("Run effects are immutable evidence."))
        return super().unlink()

    @api.model
    def _create_internal(self, vals):
        return self.with_context(_odoograph_capability_internal=INTERNAL_TOKEN).create(vals)

    def _internal_write(self, vals):
        return self.with_context(_odoograph_capability_internal=INTERNAL_TOKEN).write(vals)
