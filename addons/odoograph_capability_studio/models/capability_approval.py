from odoo import api, fields, models
from odoo.exceptions import AccessError

from ..services.security import INTERNAL_TOKEN, is_internal


class CapabilityApproval(models.Model):
    _name = "odoograph.capability.approval"
    _description = "Odoograph Capability Approval"
    _order = "approved_at desc, id desc"
    _check_company_auto = True

    company_id = fields.Many2one(related="version_id.company_id", store=True, index=True)
    version_id = fields.Many2one("odoograph.capability.version", required=True, ondelete="restrict", index=True)
    run_id = fields.Many2one("odoograph.capability.run", ondelete="cascade", index=True)
    approval_type = fields.Selection([("publication", "Publication"), ("effects", "Run effects")], required=True)
    contract_digest = fields.Char(required=True, index=True)
    effect_set_digest = fields.Char(index=True)
    decision = fields.Selection([("approve", "Approve"), ("reject", "Reject"), ("revoke", "Revoke")], required=True)
    actor_id = fields.Many2one("res.users", required=True, default=lambda self: self.env.user, index=True)
    reason = fields.Char()
    approved_at = fields.Datetime(required=True, default=fields.Datetime.now, index=True)

    @api.model_create_multi
    def create(self, vals_list):
        if not is_internal(self.env):
            raise AccessError(self.env._("Approval records can only be created by an approval workflow."))
        return super().create(vals_list)

    def write(self, vals):
        raise AccessError(self.env._("Approval records are immutable."))

    def unlink(self):
        if not is_internal(self.env):
            raise AccessError(self.env._("Approval records are immutable."))
        return super().unlink()

    @api.model
    def _record_publication(self, version, digest):
        return self.with_context(_odoograph_capability_internal=INTERNAL_TOKEN).create({
                "version_id": version.id,
                "approval_type": "publication",
                "contract_digest": digest,
                "decision": "approve",
                "actor_id": self.env.uid,
            })

    @api.model
    def _record_effects(self, run, effect_digest):
        return self.with_context(_odoograph_capability_internal=INTERNAL_TOKEN).create({
                "version_id": run.version_id.id,
                "run_id": run.id,
                "approval_type": "effects",
                "contract_digest": run.contract_digest,
                "effect_set_digest": effect_digest,
                "decision": "approve",
                "actor_id": self.env.uid,
            })
