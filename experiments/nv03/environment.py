"""Synthetic model metadata and a constrained adapter for the frozen compiler."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "addons/odoograph_capability_studio"))

from compiler_core import CompilationError, FieldSpec, ModelSpec  # noqa: E402
from compiler_core.canonical import digest  # noqa: E402
from compiler_core.compiler import PRIMITIVES, CompilerPolicy, field_capabilities  # noqa: E402
from compiler_core.interpreter import _matches  # noqa: E402


def enumeration(*values):
    return {"kind": "Enum", "values": list(values)}


STRING = {"kind": "String", "max_length": 120}
MONEY = {"kind": "Currency", "code": "EUR", "precision": 18, "scale": 2}
DECIMAL = {"kind": "Decimal", "precision": 16, "scale": 2}
DATE = {"kind": "Optional", "of": "Date"}
OWNER = {"kind": "RecordRef", "model": "res.company"}

TYPES = {
    "account.move": {"name": STRING, "state": enumeration("draft", "posted", "cancel"),
                     "move_type": enumeration("out_invoice", "out_refund", "in_invoice"),
                     "invoice_date_due": DATE, "amount_residual": MONEY},
    "crm.lead": {"name": STRING, "type": enumeration("lead", "opportunity"), "active": "Bool",
                 "probability": DECIMAL, "create_date": {"kind": "Optional", "of": "DateTime"}},
    "stock.quant": {"product_id": {"kind": "RecordRef", "model": "product.product"},
                    "quantity": DECIMAL, "reserved_quantity": DECIMAL},
    "res.partner": {"name": STRING, "active": "Bool", "is_company": "Bool", "bank_account": STRING},
}
DENIED = {("res.partner", "bank_account")}
ALLOWED_COMPANIES = (1, 2)


class SyntheticRead:
    def __init__(self, rows=None):
        self.rows = {} if rows is None else rows
        self.queries = []
        self.models = {
            name: ModelSpec(name, {field: FieldSpec(kind, (name, field) not in DENIED)
                                   for field, kind in {**fields, "company_id": OWNER}.items()})
            for name, fields in TYPES.items()
        }
        self.fingerprint = digest(typed_metadata(self))

    def resolve_model(self, name):
        return self.models.get(name)

    def resolve_company_scope(self, companies):
        if not companies or not set(companies).issubset(ALLOWED_COMPANIES):
            raise CompilationError("permission.company_scope", "$.company_ids", "requested companies unavailable")
        return sorted(companies)

    def fingerprint_for_scope(self, names, scopes):
        return digest([self.fingerprint, names, [self.resolve_company_scope(scope) for scope in scopes]])

    def query_records(self, model, domain, fields, limit, company_ids=None):
        companies = [1] if company_ids is None else self.resolve_company_scope(company_ids)
        spec = self.models[model]
        if any(field != "id" and (field not in spec.fields or not spec.fields[field].readable) for field in fields):
            raise CompilationError("permission.field", "$.query.fields", "requested field unavailable")
        self.queries.append({"model": model, "companies": companies, "fields": fields})
        rows = (row for row in sorted(self.rows.get(model, ()), key=lambda row: row["id"])
                if row.get("company_id") in companies and _matches(domain, row))
        return [{field: row.get(field) for field in fields} for row in list(rows)[:limit]]


def typed_metadata(adapter):
    """Use frozen field capabilities with synthetic registry metadata."""
    policy = CompilerPolicy()
    return {"query_row_limit": policy.max_query_rows, "models": {
        name: {field: {"type": spec.type, **field_capabilities(spec.type)}
               for field, spec in sorted(model.fields.items()) if spec.readable}
        for name, model in sorted(adapter.models.items()) if model.readable},
        "primitives": sorted(name for name, _ in PRIMITIVES)}
