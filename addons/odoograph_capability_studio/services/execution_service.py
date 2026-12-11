from datetime import timedelta

from odoo import fields
from odoo.exceptions import AccessError, UserError
from odoo.tools import SQL

from .collections_service import ACTIVITY_SUMMARY, communication_draft, invoice_state_digest
from .contract_validator import canonical_digest
from .security import INTERNAL_TOKEN


def _deny(run, effects, reason, state="denied"):
    for effect in effects:
        effect._internal_write({"state": "denied", "error_code": reason})
    run._internal_write({"state": state, "verification_state": "absent",
                         "finished_at": fields.Datetime.now(),
                         "summary_json": {"approved_activity_count": 0, "reason": reason}})
    return run._client_payload()


def confirm_effects(run, effect_ids):
    # Serialize retries for the same preview so concurrent approvals cannot duplicate activities.
    run.flush_recordset(["state"])
    run.env.cr.execute(SQL("SELECT id FROM odoograph_capability_run WHERE id = %s FOR UPDATE", run.id))
    run.invalidate_recordset(["state", "verification_state", "summary_json"])
    if run.state in {"completed", "partial", "failed", "denied", "unverified", "cancelled"}:
        return run._client_payload()
    if run.state != "preview":
        raise UserError(run.env._("This run is not awaiting an activity approval."))
    # Publication/retirement and confirmation serialize on the same capability/version rows.
    run.env.cr.execute(SQL("SELECT id FROM odoograph_capability WHERE id = %s FOR UPDATE", run.capability_id.id))
    run.env.cr.execute(SQL("SELECT id FROM odoograph_capability_version WHERE id = %s FOR UPDATE", run.version_id.id))
    run.capability_id.invalidate_recordset(["current_version_id"])
    run.version_id.invalidate_recordset(["state", "contract_digest", "contract_json"])
    if (run.version_id.state != "published"
            or run.capability_id.current_version_id != run.version_id
            or canonical_digest(run.version_id.contract_json) != run.contract_digest):
        return _deny(run, run.effect_ids, "version_inactive")
    if not isinstance(effect_ids, list) or any(type(item) is not int for item in effect_ids):
        raise UserError(run.env._("Select activity items from this preview."))
    selected_ids = sorted(set(effect_ids))
    effects = run.effect_ids.filtered(lambda effect: effect.id in selected_ids)
    if len(effects) != len(selected_ids):
        raise AccessError(run.env._("The selected effects are not part of this run."))
    if not selected_ids:
        return _deny(run, run.effect_ids, "no_effect_selected", state="cancelled")

    # Lock targets in stable ID order so a concurrent edit cannot slip between
    # the approved before-digest check and the activity write.
    invoices = effects.mapped("invoice_id").sorted("id")
    try:
        for invoice in invoices:
            invoice.check_access("read")
    except AccessError:
        return _deny(run, effects, "current_access_denied")
    run.env.cr.execute(SQL(
        "SELECT id FROM account_move WHERE id = ANY(%s) ORDER BY id FOR UPDATE", invoices.ids))
    locked_invoice_ids = {row[0] for row in run.env.cr.fetchall()}
    for invoice in invoices:
        invoice.invalidate_recordset([
            "company_id", "move_type", "state", "amount_residual", "invoice_date_due",
            "currency_id", "name", "payment_state", "partner_id",
        ])
    if locked_invoice_ids != set(invoices.ids):
        return _deny(run, effects, "preview_stale")

    try:
        for effect in effects:
            invoice = effect.invoice_id
            invoice.check_access("read")
            if (invoice.company_id != run.company_id or invoice.move_type != "out_invoice"
                    or invoice.state != "posted" or invoice.amount_residual <= 0
                    or not invoice.invoice_date_due or invoice.invoice_date_due >= run.business_date
                    or invoice.currency_id != run.company_id.currency_id
                    or invoice_state_digest(invoice) != effect.before_digest):
                return _deny(run, effects, "preview_stale")
        run.env["mail.activity"].check_access("create")
    except AccessError:
        return _deny(run, effects, "current_access_denied")

    effect_digest = canonical_digest({
        "version_digest": run.contract_digest,
        "run_id": run.id,
        "items": [(effect.id, effect.invoice_id.id, effect.before_digest) for effect in effects.sorted("id")],
    })
    run.env["odoograph.capability.approval"]._record_effects(run, effect_digest)
    run._internal_write({"state": "executing", "verification_state": "pending",
                         "effect_set_digest": effect_digest})
    for effect in effects:
        effect._internal_write({"state": "approved"})

    committed = 0
    failed = 0
    ir_model_id = run.env["ir.model"]._get_id("account.move")
    activity_type = run.env.ref("mail.mail_activity_data_todo", raise_if_not_found=False)
    if not activity_type:
        return _deny(run, effects, "activity_type_unavailable", state="failed")
    for effect in effects:
        invoice = effect.invoice_id
        try:
            invoice.check_access("read")
            run.env["mail.activity"].check_access("create")
            if invoice_state_digest(invoice) != effect.before_digest:
                effect._internal_write({"state": "denied", "error_code": "preview_stale"})
                failed += 1
                continue
            with run.env.cr.savepoint():
                activity = run.env["mail.activity"].create({
                    "res_model_id": ir_model_id,
                    "res_id": invoice.id,
                    "activity_type_id": activity_type.id,
                    "user_id": run.env.uid,
                    "date_deadline": fields.Date.to_string(run.business_date + timedelta(days=3)),
                    "summary": ACTIVITY_SUMMARY,
                    "note": communication_draft(invoice),
                })
                activity.check_access("read")
                if activity.res_model != "account.move" or activity.res_id != invoice.id or activity.user_id != run.env.user:
                    raise UserError(run.env._("The created activity does not match the approved effect."))
                effect._internal_write({"state": "committed", "activity_id": activity.id,
                                        "evidence_reference": f"orm:mail.activity:{activity.id}"})
                committed += 1
        except (AccessError, UserError):
            effect._internal_write({"state": "failed", "error_code": "effect_write_or_verify_failed"})
            failed += 1

    total = len(effects)
    if committed == total:
        state, verification = "completed", "confirmed"
    elif committed:
        state, verification = "partial", "partial"
    elif failed:
        state, verification = "failed", "absent"
    else:
        state, verification = "denied", "absent"
    run._internal_write({"state": state, "verification_state": verification,
                         "finished_at": fields.Datetime.now(),
                         "summary_json": {"approved_activity_count": committed,
                                          "failed_or_denied_count": failed}})
    return run._client_payload()
