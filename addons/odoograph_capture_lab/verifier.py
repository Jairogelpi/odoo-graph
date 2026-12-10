"""Verify one operation against its committed marker and an independent snapshot."""


def verify(operation, marker, witness, transaction_status):
    observed = witness.get("version") if witness else None
    result = {
        "state_observed": observed is not None,
        "operation_persisted": "unknown",
        "field_change_attributed": "unknown",
        "technical_authorization": "unknown",
        "operation_authorization": "unknown",
    }
    if not operation:
        return result
    if operation.get("authorization_denied") is True:
        result["technical_authorization"] = "denied"
        result["operation_authorization"] = "denied"
    elif operation.get("technical_check") is True and operation.get("actor_sudo") is False:
        result["technical_authorization"] = "allowed"
    if transaction_status == "aborted" and marker is None:
        result.update(operation_persisted="false", field_change_attributed="false")
        return result
    if marker != operation or transaction_status != "committed":
        return result
    result["operation_persisted"] = "true"
    if (
        operation.get("actor_sudo") is False
        and operation.get("record_company") == operation.get("company")
        and all(operation.get(key) is not None for key in
                ("id", "execution", "request", "call", "actor", "company", "transaction",
                 "record", "model", "field", "operation", "database", "build"))
        and operation.get("kind") == "prepared"
        and observed is not None
        and witness.get("record") == operation["record"]
        and witness.get("company") == operation["company"]
        and witness.get("model") == operation["model"]
        and witness.get("field") == operation["field"]
        and witness.get("database") == operation["database"]
        and observed == operation.get("version_after")
        and observed != operation.get("version_before")
        and type(operation.get("changed")) is bool
    ):
        result["field_change_attributed"] = "true" if operation["changed"] else "false"
    return result
