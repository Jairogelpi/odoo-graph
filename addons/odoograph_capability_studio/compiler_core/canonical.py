import hashlib
import json

from .errors import fail


def _reject_ambiguous_values(value, path="$", depth=0):
    if depth > 64:
        fail("canonical.depth_limit", path, "canonical value is too deeply nested")
    if isinstance(value, float):
        fail("canonical.float_forbidden", path, "floating-point values are forbidden; use typed decimal strings")
    if isinstance(value, dict):
        for key, child in value.items():
            if not isinstance(key, str):
                fail("canonical.object_key", path, "object keys must be strings")
            _reject_ambiguous_values(child, f"{path}.{key}", depth + 1)
    elif isinstance(value, (list, tuple)):
        for index, child in enumerate(value):
            _reject_ambiguous_values(child, f"{path}[{index}]", depth + 1)
    elif value is not None and type(value) not in (str, int, bool):
        fail("canonical.value_type", path, f"unsupported value type {type(value).__name__}")


def canonical_json(value):
    _reject_ambiguous_values(value)
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(value):
    return "sha256:" + hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()
