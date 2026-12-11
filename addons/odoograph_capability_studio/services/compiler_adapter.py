"""Read-only Odoo boundary for the Odoo-independent Capability Compiler core."""

from datetime import date, datetime, timezone
from decimal import Decimal

from odoo.exceptions import AccessError
from odoo.fields import Domain

from ..compiler_core import FieldSpec, ModelSpec
from ..compiler_core.canonical import digest
from ..compiler_core.errors import fail
from ..compiler_core.typesys import _base


class OdooReadAdapter:
    """Resolve live metadata and execute bounded reads as the initiating user."""

    def __init__(self, env):
        self.env = env
        self._models = {}

    @property
    def fingerprint(self):
        return self.fingerprint_for([])

    def fingerprint_for(self, model_names):
        models = []
        for name in sorted(set(model_names)):
            spec = self.resolve_model(name)
            if spec is None:
                models.append({"name": name, "present": False})
                continue
            models.append({
                "name": name,
                "readable": spec.readable,
                "fields": {field_name: {"type": field.type, "readable": field.readable,
                                        "currency_field": field.currency_field}
                           for field_name, field in sorted(spec.fields.items())},
            })
        return digest({
            "odoo_release": getattr(self.env.registry, "version", "20.0"),
            "uid": self.env.uid,
            "active_company_id": self.env.company.id,
            "allowed_company_ids": [self.env.company.id],
            "groups": sorted(self.env.user.group_ids.ids),
            "models": models,
        })

    def resolve_company_scope(self, company_ids):
        requested = set(company_ids)
        if not requested or not requested.issubset(set(self.env.user.company_ids.ids)):
            fail("permission.company_scope", "$.query.company_ids", "requested company scope is not authorized")
        companies = self.env["res.company"].with_context(
            allowed_company_ids=sorted(requested)).browse(sorted(requested))
        try:
            companies.check_access("read")
            if len(companies.exists()) != len(requested):
                fail("permission.company_scope", "$.query.company_ids", "requested company scope is not authorized")
        except AccessError:
            fail("permission.company_scope", "$.query.company_ids", "requested company scope is not authorized")
        return sorted(requested)

    def fingerprint_for_scope(self, model_names, scopes):
        for company_ids in scopes:
            self.resolve_company_scope(company_ids)
        return digest({"base": self.fingerprint_for(model_names), "requested_scopes": scopes,
                       "uid": self.env.uid, "allowed_company_ids": sorted(self.env.user.company_ids.ids)})

    def resolve_model(self, name):
        if name in self._models:
            return self._models[name]
        if name not in self.env.registry.models:
            return None
        model = self.env[name]
        try:
            readable = bool(model.has_access("read"))
        except AccessError:
            readable = False
        fields = {}
        for field_name, field in model._fields.items():
            if field_name == "id":
                continue
            field_readable = bool(field.store) and self._field_groups_allow(field.groups)
            type_spec, currency_field = self._field_type(field)
            if type_spec is None:
                field_readable = False
            if currency_field:
                if (currency_field not in model._fields
                        or not self._field_groups_allow(model._fields[currency_field].groups)):
                    field_readable = False
            fields[field_name] = FieldSpec(type_spec, field_readable, currency_field)
        spec = ModelSpec(name, fields, readable)
        self._models[name] = spec
        return spec

    def _field_groups_allow(self, groups):
        if not groups:
            return True
        return any(self.env.user.has_group(group.strip())
                   for group in groups.split(",") if group.strip())

    def _field_type(self, field):
        if field.type == "boolean":
            return "Bool", None
        if field.type == "integer":
            return "Int", None
        if field.type in {"char", "text", "html"}:
            type_spec = {"kind": "String", "max_length": min(getattr(field, "size", None) or 4096, 4096)}
            return ({"kind": "Optional", "of": type_spec} if not field.required else type_spec), None
        if field.type == "date":
            return {"kind": "Optional", "of": "Date"}, None
        if field.type == "datetime":
            return {"kind": "Optional", "of": "DateTime"}, None
        if field.type == "selection":
            selection = field.selection
            if callable(selection) or not isinstance(selection, (list, tuple)):
                return None, None
            values = [item[0] for item in selection]
            if (not values or len(values) > 256
                    or any(not isinstance(item, str) or not item or len(item) > 256 for item in values)):
                return None, None
            if len(set(values)) != len(values):
                return None, None
            type_spec = {"kind": "Enum", "values": values}
            return ({"kind": "Optional", "of": type_spec} if not field.required else type_spec), None
        if field.type == "float":
            get_digits = getattr(field, "get_digits", None)
            if callable(get_digits):
                digits = get_digits(self.env)
            else:
                digits = getattr(field, "digits", None)
                if digits is None:
                    digits = getattr(field, "_digits", None)
                if isinstance(digits, str):
                    precision_get = getattr(self.env["decimal.precision"], "precision_get", None)
                    if not callable(precision_get):
                        return None, None
                    digits = (16, precision_get(digits))
            if callable(digits):
                return None, None
            precision, scale = digits or (16, 2)
            precision = max(1, min(int(precision), 38))
            scale = max(0, min(int(scale), 18, precision))
            return {"kind": "Decimal", "precision": precision, "scale": scale}, None
        if field.type == "monetary":
            currency = self.env.company.currency_id
            if not currency:
                return None, None
            currency_field = getattr(field, "currency_field", None) or "currency_id"
            return {"kind": "Currency", "code": currency.name, "precision": 18,
                    "scale": min(currency.decimal_places, 18)}, currency_field
        if field.type == "many2one":
            type_spec = {"kind": "RecordRef", "model": field.comodel_name}
            return ({"kind": "Optional", "of": type_spec} if not field.required else type_spec), None
        # Collections and arbitrary computed values are excluded until their
        # result-size and evaluation costs have explicit contracts.
        return None, None

    def query_records(self, model_name, expression, fields, limit, company_ids=None):
        spec = self.resolve_model(model_name)
        if spec is None or not spec.readable:
            fail("runtime.permission_model", "$.query.model", "current identity cannot read the requested model")
        requested = set(fields)
        for field_name in requested:
            if field_name != "id" and (field_name not in spec.fields or not spec.fields[field_name].readable):
                fail("runtime.permission_field", "$.query.fields", f"current identity cannot read {model_name}.{field_name}")
        model = self.env[model_name]
        model.check_access("read")
        if company_ids is None:
            company = self.env.company
            selected = [company.id]
        else:
            selected = self.resolve_company_scope(company_ids)
            company = self.env["res.company"].browse(selected[0])
            if "company_id" not in model._fields:
                fail("runtime.company_owner", "$.query.model", "model has no direct company owner")
        model = model.with_company(company).with_context(allowed_company_ids=selected)
        domain = self._domain(expression, spec.fields)
        if "company_id" in model._fields:
            domain = Domain.AND([domain, Domain("company_id", "in", selected)])
        currencies = set()
        predicate_fields = self._expression_fields(expression)
        for field_name in requested.union(predicate_fields):
            field_spec = spec.fields.get(field_name)
            if field_spec and field_spec.currency_field:
                currency_field = field_spec.currency_field
                if currency_field not in spec.fields or not spec.fields[currency_field].readable:
                    fail("runtime.currency_scope", "$.query", "monetary field currency is not readable")
                currencies.add(currency_field)
        for currency_field in sorted(currencies):
            domain = Domain.AND([domain, Domain(currency_field, "=", company.currency_id.id)])
        rows = model.search_read(domain, fields=fields, limit=limit, order="id asc")
        return [self._normalize_row(row, spec, requested) for row in rows]

    def _expression_fields(self, expression):
        fields = []
        if "field" in expression:
            fields.append(expression["field"])
        for key in ("args", "arg"):
            children = expression.get(key, [])
            if isinstance(children, dict):
                children = [children]
            for child in children:
                fields.extend(self._expression_fields(child))
        return fields

    def _domain(self, expression, fields):
        op = expression["op"]
        if op == "and":
            return Domain.AND([self._domain(item, fields) for item in expression["args"]])
        if op == "or":
            return Domain.OR([self._domain(item, fields) for item in expression["args"]])
        if op == "not":
            return ~self._domain(expression["arg"], fields)
        if op == "is_set":
            return Domain(expression["field"], "!=", False)
        value_spec = expression["value"]
        raw = value_spec["value"]
        membership = op in {"in", "not_in"}
        operator = {"eq": "=", "ne": "!=", "lt": "<", "lte": "<=", "gt": ">", "gte": ">=", "in": "in", "not_in": "not in"}[op]
        value_type = _base(value_spec["type"]["of"] if membership else value_spec["type"])
        values = raw if membership else [raw]
        if raw is not None:
            if isinstance(value_type, dict) and value_type.get("kind") in {"Decimal", "Currency"}:
                values = [float(Decimal(item)) for item in values]
            elif value_type == "Date":
                values = [date.fromisoformat(item) for item in values]
            elif value_type == "DateTime":
                values = [datetime.fromisoformat(item).replace(tzinfo=None) for item in values]
        value = values if membership else values[0]
        name = expression["field"]
        comparison = Domain(name, operator, False if value is None else value)
        field = fields.get(name)
        if (op in {"not_in", "ne"} and value is not None and field
                and isinstance(field.type, dict) and field.type.get("kind") == "Optional"):
            return Domain.OR([Domain(name, "=", False), comparison])
        return comparison

    def _normalize_row(self, row, spec, requested):
        result = {"id": row["id"]}
        for field_name in requested - {"id"}:
            value = row.get(field_name)
            field_type = spec.fields[field_name].type
            base_type = field_type
            while isinstance(base_type, dict) and base_type.get("kind") == "Optional":
                base_type = base_type["of"]
            if value is False and isinstance(field_type, dict) and field_type.get("kind") == "Optional":
                value = None
            if isinstance(base_type, dict) and base_type.get("kind") == "RecordRef":
                value = value[0] if isinstance(value, (tuple, list)) else (value or None)
            if isinstance(base_type, dict) and base_type.get("kind") in {"Decimal", "Currency"} and value is not None:
                scale = base_type["scale"]
                quantum = Decimal(1).scaleb(-scale)
                value = format(Decimal(str(value)).quantize(quantum), f".{scale}f")
            if base_type == "DateTime" and isinstance(value, (datetime, str)):
                parsed = (value if isinstance(value, datetime)
                          else datetime.fromisoformat(value.replace("Z", "+00:00")))
                if parsed.tzinfo is None:
                    parsed = parsed.replace(tzinfo=timezone.utc)
                value = parsed.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
            elif base_type == "Date" and isinstance(value, date):
                value = value.isoformat()
            result[field_name] = value
        return result
