import re
import unicodedata

from odoo import release
from odoo.exceptions import UserError

from .graph_resolver import graph_for_models, model_evidence


COLLECTIONS_MODELS = ("account.move", "res.partner", "mail.activity")
COLLECTIONS_FIELDS = {
    "account.move": ["name", "move_type", "state", "invoice_date_due", "amount_residual",
                     "payment_state", "partner_id", "company_id", "currency_id"],
    "res.partner": ["name"],
    "mail.activity": ["res_model_id", "res_id", "activity_type_id", "user_id",
                       "date_deadline", "summary", "note"],
}
WORKFLOW = [
    "discover_overdue_invoices", "rank", "draft_communication", "preview_effects",
    "human_approval", "create_activity", "verify_effects",
]
TOOLS = [
    ("collections.read_overdue", "read"),
    ("collections.rank", "rank"),
    ("collections.draft_text", "draft_text"),
    ("collections.create_activity", "create_activity"),
    ("collections.verify_effects", "verify"),
]


def _fold(text):
    normalized = unicodedata.normalize("NFKD", text.casefold())
    return " ".join("".join(char for char in normalized if not unicodedata.combining(char)).split())


def _is_collections_intent(intent):
    text = _fold(intent)
    has_collections = any(word in text for word in ("cobro", "cobros", "collections", "collection"))
    has_overdue_invoice = "factura" in text and any(word in text for word in ("venc", "pend", "deuda"))
    return has_collections or has_overdue_invoice


def build_collections_proposal(env, intent):
    if not _is_collections_intent(intent):
        raise UserError(env._("This laboratory prototype only recognizes the collections capability. Try describing overdue customer invoices and follow-up."))
    graph = graph_for_models(env, COLLECTIONS_MODELS)
    model_refs = []
    evidence = []
    for model_name, field_names in COLLECTIONS_FIELDS.items():
        model_refs.append({
            "model": model_name,
            "fields": field_names,
            "operation": "read" if model_name != "mail.activity" else "create_activity",
            "evidence": model_evidence(graph, model_name),
        })
        evidence.extend(model_evidence(graph, model_name))

    contract = {
        "schema_version": "1.0",
        "key": "intelligent_collections",
        "name": "Intelligent Collections",
        "objective": "Identificar facturas de cliente vencidas, priorizar el seguimiento y crear actividades solo después de una aprobación explícita.",
        "inputs": [
            {"key": "business_date", "type": "date", "required": True},
            {"key": "company_id", "type": "company_id", "required": True},
            {"key": "selected_invoice_ids", "type": "record_ids", "required": False},
        ],
        "data": {"references": model_refs, "company_scope": "current_company"},
        "dependencies": [
            {"kind": "addon", "reference": name, "version_constraint": "20.0.*", "evidence": [f"addon:{name}"]}
            for name in ("account", "account_followup", "mail", "ai", "web")
        ],
        "tools": [
            {"kind": "capability_operation", "reference": reference, "operation": operation}
            for reference, operation in TOOLS
        ],
        "permissions": {
            "read": [
                {"model": "account.move", "operation": "read", "fields": COLLECTIONS_FIELDS["account.move"], "approval": "none"},
                {"model": "res.partner", "operation": "read", "fields": COLLECTIONS_FIELDS["res.partner"], "approval": "none"},
            ],
            "write": [
                {"model": "mail.activity", "operation": "create", "fields": COLLECTIONS_FIELDS["mail.activity"], "approval": "per_item"},
            ],
            "human_approval": {"publication": True, "effects": True, "stale_digest_policy": "deny"},
        },
        "workflow": [{"id": f"step_{index + 1}", "type": kind,
                       "inputs": [], "outputs": [], "failure_policy": "stop" if kind != "verify_effects" else "mark_unknown"}
                      for index, kind in enumerate(WORKFLOW)],
        "ui": [
            {"type": "invoice_table", "source": "account.move"},
            {"type": "priority_explanation", "source": "ranking_policy"},
            {"type": "communication_draft", "source": "ephemeral_template"},
            {"type": "activity_approval_list", "source": "proposed_effects"},
            {"type": "run_summary", "source": "verified_run"},
        ],
        "expected_results": [
            {"key": "eligible_invoice_ids", "type": "record_set", "description": "Invoices matching the approved overdue rule."},
            {"key": "approved_activity_count", "type": "count", "description": "Exactly the selected and approved activity count."},
            {"key": "run_outcome", "type": "status", "description": "Execution and verification status."},
        ],
        "verification": [
            {"key": "approved_activity_exists", "source": "postcondition", "expected": "Each approved activity exists on the intended invoice and belongs to the initiating user.", "on_unavailable": "unknown"},
            {"key": "disallowed_effects_absent", "source": "causal_evidence", "expected": "No email, SMS, payment, reconciliation or journal entry was produced.", "on_unavailable": "unknown"},
        ],
        "provenance": {"source_kind": "user_intent", "odoo_version": release.version,
                       "graph_evidence": sorted(set(evidence)), "created_by": str(env.uid)},
        "compatibility": {"odoo_major": 20, "required_addons": ["account", "account_followup", "ai", "mail", "web"]},
    }
    return {"name": "Intelligent Collections", "key": "intelligent_collections",
            "objective": contract["objective"], "contract": contract,
            "graph_summary": {"version": graph["version"], "base_version": graph["base_version"],
                              "source_sha256": graph["source_sha256"], "overlay_sha256": graph["overlay_sha256"],
                              "models": list(COLLECTIONS_MODELS), "evidence": sorted(set(evidence))}}
