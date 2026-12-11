import hashlib
import json
from odoo import fields
from odoo.exceptions import AccessError

from .contract_validator import canonical_digest
from .proposal_service import COLLECTIONS_MODELS
from .security import INTERNAL_TOKEN

ACTIVITY_SUMMARY = "Seguimiento de cobro pendiente"


def communication_draft(invoice):
    """Return the ephemeral, deterministic text shown to the user and copied to the activity."""
    invoice.check_access("read")
    partner = invoice.partner_id
    partner.check_access("read")
    invoice_name = invoice.name or invoice.display_name
    return "Borrador sin enviar: Hola %s, tenemos registrada la factura %s pendiente de pago. ¿Podrías indicarnos la fecha prevista de pago?" % (
        partner.display_name, invoice_name)


def invoice_state_digest(invoice):
    values = {
        "id": invoice.id,
        "name": invoice.name,
        "move_type": invoice.move_type,
        "state": invoice.state,
        "invoice_date_due": fields.Date.to_string(invoice.invoice_date_due) if invoice.invoice_date_due else None,
        "amount_residual": invoice.amount_residual,
        "payment_state": invoice.payment_state,
        "company_id": invoice.company_id.id,
        "currency_id": invoice.currency_id.id,
        "partner_id": invoice.partner_id.id,
        "partner_name": invoice.partner_id.display_name,
    }
    return canonical_digest(values)


def build_preview(env, version, business_date=None):
    invoice_model = env["account.move"]
    invoice_model.check_access("read")
    activity_model = env["mail.activity"]
    activity_model.check_access("create")
    company = env.company
    company.check_access("read")
    business_date = fields.Date.to_date(business_date) if business_date else fields.Date.context_today(invoice_model)
    domain = [
        ("company_id", "=", company.id),
        ("move_type", "=", "out_invoice"),
        ("state", "=", "posted"),
        ("amount_residual", ">", 0),
        ("invoice_date_due", "<", business_date),
    ]
    invoices = invoice_model.search(domain, order="invoice_date_due asc, id asc")
    unsupported_currency_count = len(invoices.filtered(lambda invoice: invoice.currency_id != company.currency_id))
    eligible = invoices.filtered(lambda invoice: invoice.currency_id == company.currency_id)
    rows = [{"invoice": invoice, "days": (business_date - invoice.invoice_date_due).days,
             "residual": invoice.amount_residual, "digest": invoice_state_digest(invoice)}
            for invoice in eligible]
    rows.sort(key=lambda row: (-row["days"], -row["residual"], row["invoice"].id))
    input_fingerprint = canonical_digest({
        "company": company.id,
        "business_date": fields.Date.to_string(business_date),
        "records": [(row["invoice"].id, row["digest"]) for row in rows],
        "unsupported_currency_count": unsupported_currency_count,
    })
    run = env["odoograph.capability.run"]._create_internal({
        "capability_id": version.capability_id.id,
        "version_id": version.id,
        "company_id": company.id,
        "user_id": env.uid,
        "contract_digest": version.contract_digest,
        "input_fingerprint": input_fingerprint,
        "business_date": business_date,
        "state": "preview",
        "verification_state": "pending",
        "summary_json": {
            "eligible_count": len(rows),
            "unsupported_currency_count": unsupported_currency_count,
            "priority_rule": "overdue_days_desc,residual_company_currency_desc,invoice_id_asc",
            "activity_summary": ACTIVITY_SUMMARY,
            "graph_version": version.contract_json.get("provenance", {}).get("odoo_version"),
        },
    })
    effects = env["odoograph.capability.run.effect"]
    for index, row in enumerate(rows, start=1):
        effects._create_internal({
            "run_id": run.id,
            "invoice_id": row["invoice"].id,
            "due_date": row["invoice"].invoice_date_due,
            "priority": index,
            "before_digest": row["digest"],
        })
    run._internal_write({"effect_set_digest": canonical_digest(
        [(row["invoice"].id, row["digest"], index) for index, row in enumerate(rows, start=1)])})
    return run
