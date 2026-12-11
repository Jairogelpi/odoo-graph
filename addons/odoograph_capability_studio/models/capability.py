from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError

from ..services.contract_validator import validate_contract
from ..services.security import INTERNAL_TOKEN, is_internal
from ..services.proposal_service import build_collections_proposal
from ..services.type_discovery import discover_types


class Capability(models.Model):
    _name = "odoograph.capability"
    _description = "Odoograph Business Capability"
    _order = "write_date desc, id desc"
    _check_company_auto = True

    name = fields.Char(required=True, index=True)
    key = fields.Char(required=True, index=True)
    description = fields.Text()
    company_id = fields.Many2one("res.company", required=True, default=lambda self: self.env.company, index=True)
    owner_id = fields.Many2one("res.users", required=True, default=lambda self: self.env.user, index=True)
    active = fields.Boolean(default=True)
    current_version_id = fields.Many2one("odoograph.capability.version", ondelete="restrict", copy=False)
    version_ids = fields.One2many("odoograph.capability.version", "capability_id")
    run_ids = fields.One2many("odoograph.capability.run", "capability_id")

    @api.model_create_multi
    def create(self, vals_list):
        self._require_role()
        for vals in vals_list:
            vals.setdefault("company_id", self.env.company.id)
            vals.setdefault("owner_id", self.env.uid)
            if vals["company_id"] != self.env.company.id or vals["owner_id"] != self.env.uid:
                raise AccessError(self.env._("A capability must be created for the current company and owner."))
        return super().create(vals_list)

    def write(self, vals):
        if "current_version_id" in vals and not is_internal(self.env):
            raise AccessError(self.env._("Published versions can only be activated by the publication workflow."))
        if any(cap.owner_id != self.env.user for cap in self) and not self.env.user.has_group(
                "odoograph_capability_studio.group_capability_manager"):
            raise AccessError(self.env._("Only the capability owner or a publisher can edit this capability."))
        if {"owner_id", "company_id", "active"}.intersection(vals) and not self.env.user.has_group(
                "odoograph_capability_studio.group_capability_manager"):
            raise AccessError(self.env._("Only a publisher can change capability ownership, company or archive state."))
        return super().write(vals)

    @api.model
    def _require_role(self, publisher=False):
        group = "odoograph_capability_studio.group_capability_manager" if publisher else "odoograph_capability_studio.group_capability_user"
        if not self.env.user.has_group(group):
            raise AccessError(self.env._("You are not allowed to use Odoograph Capability Studio."))

    @api.model
    def _require_owner(self, capability):
        if capability.owner_id != self.env.user and not self.env.user.has_group(
                "odoograph_capability_studio.group_capability_manager"):
            raise AccessError(self.env._("Only the capability owner or a publisher can edit this draft."))

    @api.model
    def discover_compiler_types(self, model_names):
        self._require_role()
        return discover_types(self.env, model_names)

    @api.model
    def create_from_intent(self, intent):
        self._require_role()
        if not isinstance(intent, str) or not intent.strip() or len(intent) > 4000:
            raise UserError(self.env._("Enter a short business intention (up to 4,000 characters)."))
        proposal = build_collections_proposal(self.env, intent.strip())
        capability = self.create({
            "name": proposal["name"],
            "key": proposal["key"],
            "description": proposal["objective"],
            "company_id": self.env.company.id,
            "owner_id": self.env.uid,
        })
        version = self.env["odoograph.capability.version"].create({
            "capability_id": capability.id,
            "contract_json": proposal["contract"],
        })
        return {"capability_id": capability.id, "version_id": version.id,
                "name": capability.name, "contract": version.contract_json,
                "proposal_kind": "deterministic_collections_recipe",
                "graph": proposal["graph_summary"]}

    @api.model
    def list_capabilities(self):
        self._require_role()
        records = self.search([("company_id", "=", self.env.company.id), ("active", "=", True)], limit=100)
        result = []
        for rec in records:
            latest = rec.version_ids.sorted("revision")[-1:] or rec.current_version_id
            result.append({"id": rec.id, "name": rec.name, "key": rec.key,
                           "current_version_id": rec.current_version_id.id or False,
                           "version_id": latest.id if latest else False,
                           "current_state": latest.state if latest else "draft",
                           "revision": latest.revision if latest else 0})
        return result

    @api.model
    def studio_context(self):
        self._require_role()
        return {"can_publish": self.env.user.has_group("odoograph_capability_studio.group_capability_manager"),
                "company": self.env.company.display_name,
                "business_date": fields.Date.to_string(fields.Date.context_today(self))}

    @api.model
    def get_version(self, version_id):
        self._require_role()
        version = self.env["odoograph.capability.version"].browse(int(version_id)).exists()
        if not version:
            raise UserError(self.env._("The capability version is unavailable."))
        version.check_access("read")
        return {"id": version.id, "capability_id": version.capability_id.id,
                "name": version.capability_id.name, "revision": version.revision,
                "state": version.state, "digest": version.contract_digest or "",
                "contract": version.contract_json or {},
                "validation": version.validation_report or {}}

    @api.model
    def save_draft(self, version_id, contract):
        self._require_role()
        version = self.env["odoograph.capability.version"].browse(int(version_id)).exists()
        if not version:
            raise UserError(self.env._("The draft is unavailable."))
        version.check_access("write")
        self._require_owner(version.capability_id)
        if version.state != "draft":
            raise UserError(self.env._("Create a new draft revision before editing this version."))
        if not isinstance(contract, dict):
            raise UserError(self.env._("The capability contract must be a JSON object."))
        version.write({"contract_json": contract})
        return {"id": version.id, "digest": version.contract_digest}

    @api.model
    def validate_draft(self, version_id):
        self._require_role()
        version = self.env["odoograph.capability.version"].browse(int(version_id)).exists()
        if not version:
            raise UserError(self.env._("The draft is unavailable."))
        version.check_access("write")
        if version.state != "draft":
            raise UserError(self.env._("Only a draft version can be validated."))
        result = validate_contract(self.env, version.contract_json)
        version.with_context(_odoograph_capability_internal=INTERNAL_TOKEN).write({
            "contract_digest": result["digest"], "validation_report": result,
            "validation_state": "valid" if result["valid"] else "invalid"})
        if result["valid"]:
            version._set_state("validated")
        return result

    @api.model
    def create_draft_revision(self, capability_id):
        self._require_role()
        capability = self.browse(int(capability_id)).exists()
        if not capability:
            raise UserError(self.env._("The capability is unavailable."))
        capability.check_access("read")
        self._require_owner(capability)
        source = capability.current_version_id
        if not source or source.state != "published":
            raise UserError(self.env._("Publish a first version before creating a revision."))
        source.check_access("read")
        version = self.env["odoograph.capability.version"].create({
            "capability_id": capability.id,
            "source_version_id": source.id,
            "contract_json": source.contract_json,
        })
        return {"id": version.id, "revision": version.revision,
                "contract": version.contract_json, "state": version.state}

    @api.model
    def approve_version(self, version_id):
        self._require_role(publisher=True)
        version = self.env["odoograph.capability.version"].browse(int(version_id)).exists()
        if not version:
            raise UserError(self.env._("The capability version is unavailable."))
        version.check_access("write")
        return version._approve()

    @api.model
    def publish_version(self, version_id):
        self._require_role(publisher=True)
        version = self.env["odoograph.capability.version"].browse(int(version_id)).exists()
        if not version:
            raise UserError(self.env._("The capability version is unavailable."))
        version.check_access("write")
        return version._publish()

    @api.model
    def preview_collections(self, version_id, business_date=None):
        self._require_role()
        version = self.env["odoograph.capability.version"].browse(int(version_id)).exists()
        if not version or version.state != "published":
            raise UserError(self.env._("Only a published collections capability can be run."))
        version.check_access("read")
        if version.capability_id.company_id != self.env.company:
            raise AccessError(self.env._("The capability is outside the active company."))
        run = self.env["odoograph.capability.run"]._preview(version, business_date)
        return run._client_payload()

    @api.model
    def confirm_run(self, run_id, effect_ids):
        self._require_role()
        run = self.env["odoograph.capability.run"].browse(int(run_id)).exists()
        if not run:
            raise UserError(self.env._("The run is unavailable."))
        run.check_access("write")
        return run._confirm_effects(effect_ids)

    @api.model
    def cancel_run(self, run_id):
        self._require_role()
        run = self.env["odoograph.capability.run"].browse(int(run_id)).exists()
        if not run:
            raise UserError(self.env._("The run is unavailable."))
        run.check_access("write")
        run.action_cancel()
        return run._client_payload()

    @api.model
    def run_history(self, capability_id):
        self._require_role()
        capability = self.browse(int(capability_id)).exists()
        if not capability:
            return []
        capability.check_access("read")
        runs = self.env["odoograph.capability.run"].search(
            [("capability_id", "=", capability.id)], order="create_date desc,id desc", limit=20)
        return [{"id": run.id, "version": run.version_id.revision,
                 "state": run.state, "verification_state": run.verification_state,
                 "created_at": fields.Datetime.to_string(run.create_date),
                 "summary": run.summary_json or {}}
                for run in runs]
