import json

from .errors import fail

MAX_SOURCE_BYTES = 1_048_576
MAX_JSON_DEPTH = 32


class _DuplicateKey(ValueError):
    pass


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise _DuplicateKey(f"duplicate object key: {key}")
        result[key] = value
    return result


def _check_depth(value):
    stack = [(value, 1)]
    while stack:
        current, depth = stack.pop()
        if depth > MAX_JSON_DEPTH:
            fail("source.depth_limit", "$", f"JSON nesting exceeds {MAX_JSON_DEPTH} levels")
        if isinstance(current, dict):
            stack.extend((child, depth + 1) for child in current.values())
        elif isinstance(current, list):
            stack.extend((child, depth + 1) for child in current)


def load_source(source):
    if isinstance(source, (str, bytes, bytearray)):
        raw = source.encode("utf-8") if isinstance(source, str) else bytes(source)
        if len(raw) > MAX_SOURCE_BYTES:
            fail("source.size_limit", "$", f"source exceeds {MAX_SOURCE_BYTES} bytes")
        try:
            value = json.loads(raw, object_pairs_hook=_object, parse_constant=lambda value: fail(
                "source.invalid_number", "$", f"non-finite number {value} is forbidden"))
        except _DuplicateKey as error:
            fail("source.duplicate_key", "$", str(error))
        except (json.JSONDecodeError, UnicodeDecodeError, RecursionError) as error:
            fail("source.invalid_json", "$", str(error))
    elif isinstance(source, dict):
        value = source
    else:
        fail("source.type", "$", "source must be a JSON string or object")
    _check_depth(value)
    return value
