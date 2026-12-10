"""Reconcile evidence observed at different transaction boundaries."""


def reconcile(prepared, marker, witness, transaction_status, terminal_match=None):
    states = {"historical_persistence": "unknown", "historical_attribution": "unknown",
              "current_version": "unknown", "authorization": "unknown",
              "external_effect": "unknown", "commit_marker": marker is not None}
    if prepared and prepared.get("kind") == "denied":
        states["authorization"] = "denied"
    if prepared and prepared.get("kind") == "prepared":
        checks = prepared.get("authorization", {})
        if all(checks.get(key) is True for key in ("model", "record", "fields")) and checks.get("elevated") is False:
            states["authorization"] = "technical_checks_passed"
    if marker is None:
        if prepared and transaction_status == "aborted":
            states.update(historical_persistence="aborted", historical_attribution="refuted")
        return states
    if prepared != marker or not prepared or prepared.get("kind") != "prepared" or terminal_match is not True:
        return states
    keys = ("id", "operation", "execution", "transaction", "epoch", "database", "model",
            "record", "company", "write_actor", "verb")
    if any(prepared.get(key) is None for key in keys) or not prepared.get("fields"):
        return states
    states.update(historical_persistence="committed", historical_attribution="attributed")
    if witness and all(witness.get(key) == prepared[key] for key in ("epoch", "database", "model", "record")):
        current = witness.get("version")
        observed_after = prepared.get("after_version")
        if observed_after is not None and current is not None and current == observed_after:
            states["current_version"] = "matches"
        elif current is not None or witness.get("observed_missing") is True:
            states["current_version"] = "continuity_unverified"
    return states
