import re
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation

from .errors import fail

SCALARS = {"Bool", "Int", "Date", "DateTime", "TableDescriptor", "MetricDescriptor"}
TYPE_KEYS = {
    "String": {"kind", "max_length"},
    "Decimal": {"kind", "precision", "scale"},
    "Currency": {"kind", "code", "precision", "scale"},
    "Enum": {"kind", "values"},
    "Optional": {"kind", "of"},
    "List": {"kind", "of", "max_items"},
    "RecordRef": {"kind", "model"},
    "RecordSet": {"kind", "model", "fields", "max_items"},
}
_MODEL_RE = re.compile(r"^[a-z][a-z0-9_]*(?:\.[a-z][a-z0-9_]*)*$")
_FIELD_RE = re.compile(r"^[a-z][a-z0-9_]*$")


def normalize_type(value, path="$type"):
    if isinstance(value, str):
        if value in SCALARS:
            return value
        if value == "String":
            return {"kind": "String", "max_length": 256}
        if value == "Decimal":
            return {"kind": "Decimal", "precision": 18, "scale": 2}
        fail("type.unknown", path, f"unknown type {value!r}")
    if not isinstance(value, dict) or not isinstance(value.get("kind"), str):
        fail("type.shape", path, "type must be a supported name or typed object")
    kind = value["kind"]
    if kind not in TYPE_KEYS:
        fail("type.unknown", path, f"unknown type {kind!r}")
    extra = set(value) - TYPE_KEYS[kind]
    required = TYPE_KEYS[kind]
    if extra or not required.issubset(value):
        fail("type.keys", path, f"{kind} requires keys {sorted(required)} and allows no extra keys")
    if kind == "String":
        length = value["max_length"]
        if type(length) is not int or not 1 <= length <= 4096:
            fail("type.string_length", path, "max_length must be an integer from 1 to 4096")
        return {"kind": kind, "max_length": length}
    if kind in {"Decimal", "Currency"}:
        precision, scale = value["precision"], value["scale"]
        if type(precision) is not int or not 1 <= precision <= 38:
            fail("type.decimal_precision", path, "precision must be from 1 to 38")
        if type(scale) is not int or not 0 <= scale <= min(18, precision):
            fail("type.decimal_scale", path, "scale must be from 0 to min(18, precision)")
        result = {"kind": kind, "precision": precision, "scale": scale}
        if kind == "Currency":
            if not isinstance(value["code"], str) or not re.fullmatch(r"[A-Z]{3}", value["code"]):
                fail("type.currency", path, "Currency requires an uppercase ISO-like three-letter code")
            result["code"] = value["code"]
        return result
    if kind == "Enum":
        values = value["values"]
        if (not isinstance(values, list) or not values or len(values) > 256
                or any(not isinstance(item, str) or not item or len(item) > 256 for item in values)
                or len(set(values)) != len(values)):
            fail("type.enum_values", path, "Enum values must be a unique, non-empty list of at most 256 strings")
        return {"kind": kind, "values": list(values)}
    if kind == "Optional":
        return {"kind": kind, "of": normalize_type(value["of"], path + ".of")}
    if kind == "List":
        maximum = value["max_items"]
        if type(maximum) is not int or not 1 <= maximum <= 1000:
            fail("type.list_limit", path, "List max_items must be from 1 to 1000")
        return {"kind": kind, "of": normalize_type(value["of"], path + ".of"), "max_items": maximum}
    if kind == "RecordRef":
        model = value["model"]
        if not isinstance(model, str) or not _MODEL_RE.fullmatch(model):
            fail("type.model", path, "RecordRef model must be a technical model name")
        return {"kind": kind, "model": model}
    model, fields, maximum = value["model"], value["fields"], value["max_items"]
    if not isinstance(model, str) or not _MODEL_RE.fullmatch(model):
        fail("type.model", path, "RecordSet model must be a technical model name")
    if type(maximum) is not int or not 1 <= maximum <= 1000:
        fail("type.recordset_limit", path, "RecordSet max_items must be from 1 to 1000")
    if not isinstance(fields, dict) or not fields:
        fail("type.recordset_fields", path, "RecordSet fields must be a non-empty field-to-type object")
    normalized_fields = {}
    for name in sorted(fields):
        if not isinstance(name, str) or not _FIELD_RE.fullmatch(name):
            fail("type.field", path + ".fields", "field names must be simple technical names without traversal")
        normalized_fields[name] = normalize_type(fields[name], f"{path}.fields.{name}")
    return {"kind": kind, "model": model, "fields": normalized_fields, "max_items": maximum}


def _base(type_def):
    while isinstance(type_def, dict) and type_def.get("kind") == "Optional":
        type_def = type_def["of"]
    return type_def


def compatible(source, target):
    source, target = normalize_type(source), normalize_type(target)
    if source == target:
        return True
    if isinstance(target, dict) and target.get("kind") == "Optional":
        return compatible(source, target["of"])
    return False


def comparable(type_def, operator, path):
    base = _base(type_def)
    kind = base if isinstance(base, str) else base["kind"]
    if operator == "is_set":
        return isinstance(type_def, dict) and type_def.get("kind") == "Optional"
    if operator in {"lt", "lte", "gt", "gte"} and kind not in {"Int", "Decimal", "Currency", "Date", "DateTime"}:
        fail("predicate.operator_type", path, f"{operator} is not valid for {kind}")
    if operator in {"eq", "ne", "in"} and kind in {"TableDescriptor", "MetricDescriptor", "RecordSet", "RecordRef"}:
        fail("predicate.operator_type", path, f"{operator} is not valid for {kind}")


def normalize_literal(type_value, value, path):
    type_def = normalize_type(type_value, path + ".type")
    if isinstance(type_def, str):
        kind = type_def
    else:
        kind = type_def["kind"]
    if kind == "Optional":
        if value is None:
            return type_def, None
        return type_def, normalize_literal(type_def["of"], value, path)[1]
    if kind == "Bool":
        if type(value) is not bool:
            fail("literal.type", path, "expected a boolean")
        return type_def, value
    if kind == "Int":
        if type(value) is not int or abs(value) > 2**53:
            fail("literal.type", path, "expected a safe JSON integer")
        return type_def, value
    if kind in {"Decimal", "Currency"}:
        if not isinstance(value, str):
            fail("literal.decimal", path, "decimal values must be strings, never JSON numbers")
        if len(value) > 64:
            fail("literal.decimal", path, "decimal string exceeds 64 characters")
        try:
            number = Decimal(value)
        except InvalidOperation:
            fail("literal.decimal", path, "invalid decimal string")
        if not number.is_finite():
            fail("literal.decimal", path, "decimal must be finite")
        scale = type_def["scale"]
        quantum = Decimal(1).scaleb(-scale)
        try:
            quantized = number.quantize(quantum)
        except InvalidOperation:
            fail("literal.decimal_precision", path, "decimal exceeds declared precision")
        if quantized != number:
            fail("literal.decimal_scale", path, f"decimal has more than {scale} fractional digits")
        digits = len(quantized.copy_abs().as_tuple().digits)
        integer_digits = max(0, digits - scale)
        if integer_digits + scale > type_def["precision"]:
            fail("literal.decimal_precision", path, "decimal exceeds declared precision")
        normalized = format(quantized, f".{scale}f")
        return type_def, normalized
    if kind == "String":
        if not isinstance(value, str) or len(value) > type_def["max_length"]:
            fail("literal.string", path, "string is invalid or exceeds max_length")
        return type_def, value
    if kind == "Enum":
        if not isinstance(value, str) or value not in type_def["values"]:
            fail("literal.enum", path, "value is not a member of the declared Enum")
        return type_def, value
    if kind == "Date":
        if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            fail("literal.date", path, "Date value must be an ISO-8601 string")
        try:
            return type_def, date.fromisoformat(value).isoformat()
        except ValueError:
            fail("literal.date", path, "Date value must be a valid ISO-8601 calendar date")
    if kind == "DateTime":
        if not isinstance(value, str) or not re.fullmatch(
                r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?(?:Z|\+00:00)", value):
            fail("literal.datetime", path, "DateTime value must be an ISO-8601 string")
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            fail("literal.datetime", path, "DateTime value must be valid ISO-8601")
        if parsed.tzinfo is None or parsed.utcoffset() != timezone.utc.utcoffset(parsed):
            fail("literal.datetime_timezone", path, "DateTime values must use UTC")
        return type_def, parsed.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
    if kind == "List":
        if not isinstance(value, list) or len(value) > type_def["max_items"]:
            fail("literal.list", path, "List value exceeds its declared item bound")
        return type_def, [normalize_literal(type_def["of"], item, f"{path}[{i}]")[1]
                          for i, item in enumerate(value)]
    fail("literal.type", path, f"{kind} is not a supported literal type")


def numeric_type(type_def):
    base = _base(normalize_type(type_def))
    return base == "Int" or (isinstance(base, dict) and base.get("kind") in {"Decimal", "Currency"})


def decimal_value(value):
    if isinstance(value, Decimal):
        return value
    if type(value) is int:
        return Decimal(value)
    if isinstance(value, str):
        return Decimal(value)
    raise TypeError("adapter returned a non-numeric value")
