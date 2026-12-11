"""Bounded, caller-authorized metadata for declarative contract authors."""

import re

from ..compiler_core.compiler import CompilerPolicy, field_capabilities
from ..compiler_core.errors import fail
from .compiler_adapter import OdooReadAdapter


MODEL_NAME = re.compile(r"^[a-z][a-z0-9_]*(?:\.[a-z][a-z0-9_]*)*$")


def discover_types(env, model_names):
    if (not isinstance(model_names, list) or not 1 <= len(model_names) <= 16
            or any(not isinstance(name, str) or not MODEL_NAME.fullmatch(name) for name in model_names)
            or len(set(model_names)) != len(model_names)):
        fail("discovery.models", "$.models", "request 1 to 16 distinct technical model names")
    adapter = OdooReadAdapter(env)
    result = []
    for name in model_names:
        spec = adapter.resolve_model(name)
        if spec is None or not spec.readable:
            fail("discovery.denied", "$.models", "requested model is unavailable to this identity")
        visible = {}
        for field_name, field in sorted(spec.fields.items()):
            if not field.readable:
                continue
            visible[field_name] = {"type": field.type, "capabilities": field_capabilities(field.type)}
        result.append({"model": name, "fields": visible})
    policy = CompilerPolicy()
    return {"models": result, "fingerprint": adapter.fingerprint_for(model_names),
            "source_versions": ["1.0", "1.1"],
            "constraints": {"max_query_rows": policy.max_query_rows,
                            "max_query_cost": policy.max_query_cost,
                            "max_total_cost": policy.max_total_cost,
                            "membership_nulls": "rejected", "shared_company_records": "excluded",
                            "explicit_scope_monetary_fields": "unsupported",
                            "not_in_source_version": "1.1"}}
