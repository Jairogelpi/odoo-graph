from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError

from ..services.contract_validator import canonical_digest
from ..services.security import INTERNAL_TOKEN, is_internal


class CapabilityVersion(models.Model):
    _name = "odoograph.capability.version"
    _description = "Odoograph Capability Version"
    _order = "capability_id, revision desc"
    _check_company_auto = True

    capability_id = fields.Many2one("odoograph.capability", required=True, ondelete="cascade", index=True)
    company_id = fields.Many2one(related="capability_id.company_id", store=True, index=True)
    revision = fields.Integer(required=True, readonly=True, index=True)
    source_version_id = fields.Many2one("odoograph.capability.version", ondelete="restrict", readonly=True)
    schema_version = fields.Char(default="1.0", required=True, readonly=True)
    contract_json = fields.Json(required=True, copy=False)
    contract_digest = fields.Char(readonly=True, copy=False, index=True)
    validation_state = fields.Selection([("pending", "Pending"), ("valid", "Valid"), ("invalid", "Invalid")],
                                        default="pending", required=True, readonly=True)
    validation_report = fields.Json(readonly=True, copy=False)
    state = fields.Selection([
        ("draft", "Draft"), ("validated", "Validated"), ("approved", "Approved"),
        ("published", "Published"), ("retired", "Retired"),
    ], default="draft", required=True, readonly=True, index=True)
    published_by = fields.Many2one("res.users", readonly=True, copy=False)
    published_at = fields.Datetime(readonly=True, copy=False)
    approval_ids = fields.One2many("odoograph.capability.approval", "version_id")

    _revision_unique = models.UniqueIndex("(capability_id, revision)")

    @api.model_create_multi
    def create(self, vals_list):
        if not is_internal(self.env):
            self.env["odoograph.capability"]._require_role()
        for vals in vals_list:
            if set(vals) - {"capability_id", "source_version_id", "contract_json", "revision", "schema_version"}:
                raise AccessError(self.env._("Version metadata is created by the capability workflow."))
            capability = self.env["odoograph.capability"].browse(vals.get("capability_id")).exists()
            if not capability:
                raise UserError(self.env._("Select an existing capability."))
            capability.check_access("read")
            self.env["odoograph.capability"]._require_owner(capability)
            vals["revision"] = max(capability.version_ids.mapped("revision") or [0]) + 1
            vals["schema_version"] = "1.0"
        return super().create(vals_list)

    def write(self, vals):
        if is_internal(self.env):
            return super().write(vals)
        protected = {"state", "revision", "schema_version", "contract_digest", "validation_state",
                     "validation_report", "published_by", "published_at", "capability_id", "source_version_id"}
        if protected.intersection(vals):
            raise AccessError(self.env._("Version state and validation metadata are controlled by the capability workflow."))
        if "contract_json" in vals:
            for record in self:
                self.env["odoograph.capability"]._require_owner(record.capability_id)
            if any(record.state != "draft" for record in self):
                raise UserError(self.env._("Published and approved versions are immutable. Create a new draft revision."))
            vals = dict(vals, contract_digest=False, validation_state="pending", validation_report=False)
        return super().write(vals)

    def _internal_write(self, vals):
        return self.with_context(_odoograph_capability_internal=INTERNAL_TOKEN).write(vals)

    def _set_state(self, state, **values):
        allowed = {"draft", "validated", "approved", "published", "retired"}
        if state not in allowed:
            raise UserError(self.env._("Unsupported capability version state."))
        return super(CapabilityVersion, self).write(dict(values, state=state))

    def _approve(self):
        self.ensure_one()
        self.env["odoograph.capability"]._require_role(publisher=True)
        if self.state != "validated" or self.validation_state != "valid" or not self.contract_digest:
            raise UserError(self.env._("Only a validated draft can be approved."))
        if canonical_digest(self.contract_json) != self.contract_digest:
            raise UserError(self.env._("The contract changed after validation; validate it again."))
        self.env["odoograph.capability.approval"]._record_publication(self, self.contract_digest)
        self._set_state("approved")
        return {"id": self.id, "state": self.state, "digest": self.contract_digest}

    def _publish(self):
        self.ensure_one()
        self.env["odoograph.capability"]._require_role(publisher=True)
        capability = self.capability_id
        self.env.cr.execute("SELECT id FROM odoograph_capability WHERE id = %s FOR UPDATE", [capability.id])
        self.env.cr.execute("SELECT id FROM odoograph_capability_version WHERE id = %s FOR UPDATE", [self.id])
        capability.invalidate_recordset(["current_version_id"])
        self.invalidate_recordset(["state", "validation_state", "contract_digest", "contract_json"])
        if self.state != "approved" or self.validation_state != "valid":
            raise UserError(self.env._("Approve the validated version before publishing."))
        if canonical_digest(self.contract_json) != self.contract_digest:
            raise UserError(self.env._("The contract changed after approval; approve it again."))
        approval = self.approval_ids.filtered(lambda row:
            row.approval_type == "publication" and row.decision == "approve"
            and row.contract_digest == self.contract_digest and row.actor_id == self.env.user)
        if not approval:
            raise AccessError(self.env._("A publication approval for this exact digest is required."))
        self._set_state("published", published_by=self.env.uid, published_at=fields.Datetime.now())
        capability.with_context(_odoograph_capability_internal=INTERNAL_TOKEN).write({"current_version_id": self.id})
        return {"id": self.id, "state": self.state, "revision": self.revision,
                "digest": self.contract_digest}

    def action_retire(self):
        self.ensure_one()
        self.env["odoograph.capability"]._require_role(publisher=True)
        capability = self.capability_id
        self.env.cr.execute("SELECT id FROM odoograph_capability WHERE id = %s FOR UPDATE", [capability.id])
        self.env.cr.execute("SELECT id FROM odoograph_capability_version WHERE id = %s FOR UPDATE", [self.id])
        capability.invalidate_recordset(["current_version_id"])
        self.invalidate_recordset(["state"])
        if self.state != "published":
            raise UserError(self.env._("Only a published version can be retired."))
        if self.capability_id.current_version_id == self:
            raise UserError(self.env._("Activate another published version before retiring the current one."))
        self._set_state("retired")
