"""Extract scoped business observations from INV-00 traces and local experiments."""

from dataclasses import asdict, dataclass
import hashlib
import json
from pathlib import Path
import re
from statistics import median
from time import perf_counter

from verify_inv00 import INV, ROOT


BASE = ROOT / INV
BUILD = "20.0+e-20261202"


@dataclass(frozen=True)
class Scope:
    case: str
    build: str | None
    database: str | None
    entity: str | None
    record: int | None
    operation: str
    actor: int | None = None
    company: int | None = None
    transaction: str | None = None
    correlation: str | None = None
    field: str | None = None
    operation_id: str | None = None


@dataclass(frozen=True)
class Fact:
    scope: Scope
    predicate: str
    value: bool | str | int
    source: str
    selector: str
    sha256: str
    phase: str


class Trace:
    def __init__(self, path, source=None):
        blob = path.read_bytes()
        self.source = source or path.relative_to(BASE).as_posix()
        # Text normalization keeps published references reproducible across Git checkouts.
        self.text = blob.decode("utf-8-sig").replace("\r\n", "\n")
        self.digest = hashlib.sha256(self.text.encode()).hexdigest()
        self.data = json.loads(self.text) if path.suffix == ".json" else None

    def read(self, selector):
        node = self.data
        for key in selector.strip("/").split("/"):
            node = node[int(key)] if isinstance(node, list) else node[key]
        return node

    def observed(self, scope, predicate, selector, phase):
        return self.derived(scope, predicate, self.read(selector), selector, phase)

    def derived(self, scope, predicate, value, selector, phase):
        if type(value) not in {bool, str, int}:
            raise TypeError(f"Unrepresentable observation at {self.source}{selector}")
        return Fact(scope, predicate, value, self.source, selector, self.digest, phase)

    def log_flags(self, prefix):
        matching = [line for line in self.text.splitlines() if f": {prefix} " in line]
        if len(matching) != 1:
            raise ValueError(f"Expected a single {prefix} marker")
        tokens = matching[0].split(f": {prefix} ", 1)[1]
        return dict(re.findall(r"([a-z_]+)=([^ ]+)", tokens))


def observations(trace, scope, selectors):
    return [trace.observed(scope, name, selector, phase) for name, selector, phase in selectors]


def historical():
    cases = {}

    trace = Trace(BASE / "dynamic/iap-native-turn.json")
    scope = Scope("read_authorized", BUILD, trace.data["database"],
                  trace.read("/model_interaction/tool_arguments/model_name"), None, "metadata_read")
    cases[scope.case] = observations(trace, scope, [
        ("selected_tool", "/model_interaction/remote_model_selected_tool", "intention"),
        ("read_result", "/model_interaction/tool_execution", "execution"),
        ("observed_business_write", "/effects/business_write", "observation"),
    ])

    trace = Trace(BASE / "dynamic/iap-confirmed-turn.json")
    data = trace.data
    for label in ("write_authorized", "persisted_after_commit"):
        scope = Scope(label, data["odoo_version"], data["database"], data["model"], data["synthetic_record_id"],
                      "write", correlation=data["verification"]["call_id"])
        cases[label] = observations(trace, scope, [
            ("selected_tool", "/verification/remote_tool", "intention"),
            ("approval_requested", "/verification/preview_user_input_type", "approval"),
            ("tool_success", "/verification/tool_result_success", "execution"),
            ("value_before", "/verification/before_confirmation_committed_sql", "before"),
            ("value_after_durable", "/verification/after_confirmation_committed_sql", "after_commit"),
            ("write_actor_matches", "/verification/sql_write_user_matches_requester", "after_commit"),
        ])

    trace = Trace(BASE / "dynamic/native-turn.json")
    denied = trace.read("/cases/1")
    if denied["case"] != "permission_revoked":
        raise ValueError("Unexpected native permission case")
    scope = Scope("write_denied", BUILD, trace.data["database"], denied["related_model"], None, "write")
    cases[scope.case] = observations(trace, scope, [
        ("approval_choice", "/cases/1/confirmation", "approval"),
        ("tool_success", "/cases/1/tool_result/success", "execution"),
        ("authorization_denied", "/cases/1/tool_result/access_denied", "authorization"),
        ("value_before", "/cases/1/before", "before"),
        ("value_after_open", "/cases/1/database_value_after", "open_transaction"),
    ])

    trace = Trace(BASE / "compatibility/http-results.txt")
    for label, marker, predicates in [
        ("permission_revoked", "INV00_REVOCATION", {"actor_revoked":"revocation_observed", "result_success":"tool_success",
                                                    "tag_unchanged":"unchanged_in_test", "resume_token_consumed":"approval_consumed"}),
        ("partial_execution", "INV00_PARTIAL", {"first_success":"first_tool_success", "second_success":"second_tool_success",
                                               "both_business_values_written":"both_values_observed",
                                               "postgres_verified":"open_transaction_sql_verified"}),
    ]:
        scope = Scope(label, BUILD, None, "res.partner.category", None, "write")
        flags = trace.log_flags(marker)
        if any(flags.get(key) not in {"true", "false"} for key in predicates):
            raise ValueError(f"Missing typed log flag in {marker}")
        cases[label] = [trace.derived(scope, name, flags[key] == "true", f"#{marker}/{key}", "native_test")
                        for key, name in predicates.items()]

    trace = Trace(BASE / "closure/preview-conflict.json")
    scope = Scope("concurrent_update", trace.data["build"], trace.data["database"], "res.partner.category", None, "write")
    cases[scope.case] = observations(trace, scope, [
        ("id_only_intervening", "/observations/0/intervening_value", "before_confirmation"),
        ("id_only_final", "/observations/0/after", "after_commit"),
        ("guarded_intervening", "/observations/1/intervening_value", "before_confirmation"),
        ("guarded_final", "/observations/1/after", "after_commit"),
        ("guarded_result", "/observations/1/approval_result", "execution"),
        ("guarded_independent_state", "/observations/1/verified_query_in_separate_connection", "after_commit"),
    ])

    trace = Trace(BASE / "compatibility/README.md")
    rollback = next(line for line in trace.text.splitlines() if "test_rollback_on_exception" in line)
    if "conservó el nombre original después del error" not in rollback:
        raise ValueError("Rollback report no longer matches the original account")
    scope = Scope("rollback", BUILD, None, None, None, "write")
    cases[scope.case] = [trace.derived(scope, "rollback_preservation_reported", True,
                                       "#u4--atribución-empresarial/test_rollback_on_exception", "historical_report")]

    trace = Trace(BASE / "dynamic/worker-cron.json")
    scope = Scope("scheduled_automation", BUILD, trace.data["database"], trace.data["model"], None, "scheduled_write",
                  correlation=f"job:{trace.data['job_id']}/session:{trace.data['session_id']}")
    cases[scope.case] = observations(trace, scope, [
        ("cron_last_run", "/cron_last_run_utc", "execution"),
        ("value_before", "/before", "before"),
        ("value_after_durable", "/after", "after_commit"),
        ("committed_independently", "/committed_in_separate_connection", "after_commit"),
        ("write_actor_matches", "/job_actor_matches_session_and_write_uid", "after_commit"),
    ])

    trace = Trace(BASE / "dynamic/direct-paths.json")
    ai_field = trace.read("/cases/1")
    if ai_field["case"] != "ai_field":
        raise ValueError("Unexpected field case")
    scope = Scope("ai_field_no_session", BUILD, trace.data["database"], ai_field["model"], None, "field_write")
    cases[scope.case] = observations(trace, scope, [
        ("field", "/cases/1/field", "identity"),
        ("value_before", "/cases/1/before", "before"),
        ("value_after_open", "/cases/1/after", "open_transaction"),
        ("tool_dispatches", "/cases/1/tool_dispatches", "execution"),
        ("persistent_session_created", "/cases/1/persistent_session_created", "execution"),
    ])

    trace = Trace(BASE / "dynamic/verified-paths.json")
    scope = Scope("mcp", BUILD, trace.read("/cases/1/database"), "res.currency", None, "metadata_read")
    cases[scope.case] = observations(trace, scope, [
        ("oauth_scope", "/cases/1/steps/2/observed/scope", "authentication"),
        ("principal_type", "/cases/1/steps/4/observed/principal", "execution"),
        ("returned_fields", "/cases/1/steps/5/observed/field_count", "result"),
        ("status_after_revocation", "/cases/1/steps/6/observed/after_revocation", "authentication"),
    ])
    scope = Scope("subagent", BUILD, trace.read("/cases/2/database"), None, None, "delegated_turn")
    cases[scope.case] = observations(trace, scope, [
        ("child_linked", "/cases/2/steps/1/observed/child_linked", "delegation"),
        ("child_confirmation_state", "/cases/2/steps/2/observed/child_state", "approval"),
        ("parent_final_state", "/cases/2/steps/3/observed/parent_state", "execution"),
        ("child_final_state", "/cases/2/steps/3/observed/child_state", "execution"),
    ])
    return cases


def live(trace):
    cases = {}
    data = trace.data
    for index, row in enumerate(data["capture"]):
        label = "external_confirmed" if row["case"] == "apply" else "external_acceptance_only"
        scope = Scope(label, data["build"], data["database"], row["model"], row["record_id"],
                      row["operation"], row["uid"], row["company"], row["tx"], row["correlation"],
                      row.get("field"), row["correlation"])
        loc = f"/capture/{index}"
        receiver = row["receiver"]
        binding = (receiver["correlation"], receiver["model"], receiver["record_id"])
        if binding != (scope.correlation, scope.entity, scope.record):
            raise ValueError("Receiver observation cannot be attributed to the Odoo operation")
        cases[label] = observations(trace, scope, [
            ("permission_check", f"{loc}/permission", "authorization"),
            ("actor_sudo", f"{loc}/actor_sudo", "authorization"),
            ("fixture_approved", f"{loc}/approval_in_fixture", "approval"),
            ("tool_success", f"{loc}/tool_result_success", "execution"),
            ("value_before", f"{loc}/before", "before"),
            ("staged_value", f"{loc}/staged_value", "open_transaction"),
            ("staged_row_xid", f"{loc}/staged_row_xid", "open_transaction"),
            ("committed", f"{loc}/committed", "transaction"),
            ("value_after_durable", f"{loc}/independent_orm_after/value", "after_commit"),
            ("write_uid", f"{loc}/independent_orm_after/write_uid", "after_commit"),
            ("receiver_status", f"{loc}/receiver/status", "receiver"),
            ("receiver_receipt_kind", f"{loc}/receiver/receipt_kind", "receiver"),
        ])
        for oracle_index, oracle in enumerate(data.get("oracle", [])):
            if oracle["correlation"] == scope.correlation and "row_xid" in oracle["postgres"]:
                states = cases[label]
                states.append(trace.observed(scope, "confirmed_row_xid",
                                             f"/oracle/{oracle_index}/postgres/row_xid", "after_commit"))
    return cases


def evaluate(scope, observations):
    """Whitelisted rules for the exact operation. Unknown scope is not a wildcard."""
    grouped = {}
    for item in observations:
        if item.scope == scope:
            grouped.setdefault((item.predicate, item.phase), []).append(item)

    def known(predicate, phase):
        return {value.value for value in grouped.get((predicate, phase), [])}

    def value(predicate, phase):
        values = known(predicate, phase)
        return next(iter(values)) if len(values) == 1 else None

    def conclusion(proposition, resolved, keys, rule):
        support = [item for key in keys for item in grouped.get(key, [])]
        contradictory = any(len(known(*key)) > 1 for key in keys)
        state = "contradictory" if contradictory else "true" if resolved is True else "false" if resolved is False else "unknown"
        return {"proposition": proposition, "state": state, "rule": rule,
                "evidence": [{"source":item.source,"selector":item.selector} for item in support]}

    auditable = all(field is not None for field in (scope.actor, scope.company, scope.transaction, scope.record,
                                                    scope.build, scope.database, scope.entity))
    allowed = value("permission_check", "authorization")
    denied = value("authorization_denied", "authorization") is True
    permit = False if denied or allowed is False else (
        allowed if auditable and value("actor_sudo", "authorization") is False else None)
    authorization = conclusion("technical_authorization", permit, [
        ("permission_check","authorization"), ("actor_sudo","authorization"), ("authorization_denied","authorization")],
        "explicit_effective_check_or_observed_denial")
    if denied and allowed is True:
        authorization["state"] = "contradictory"

    execution = conclusion("tool_succeeded", value("tool_success", "execution"), [("tool_success","execution")],
                           "native_tool_result")
    initial = value("value_before", "before")
    durable = value("value_after_durable", "after_commit")
    writer = value("write_uid", "after_commit")
    durable_pair = initial is not None and durable is not None
    staged_xid = value("staged_row_xid", "open_transaction")
    confirmed_xid = value("confirmed_row_xid", "after_commit")
    durable_match = (durable_pair and writer == scope.actor and auditable and value("committed","transaction") is True
                     and staged_xid is not None and staged_xid == confirmed_xid
                     and value("staged_value","open_transaction") == durable)
    scoped_historical = scope.case in {"write_authorized", "persisted_after_commit", "scheduled_automation"}
    scoped_historical = scoped_historical and value("write_actor_matches", "after_commit") is True
    persisted = (initial != durable) if (durable_match or (durable_pair and scoped_historical)) else None
    persistence = conclusion("persistent_value_changed", persisted, [
        ("value_before","before"), ("value_after_durable","after_commit"), ("committed","transaction"),
        ("write_uid","after_commit"), ("write_actor_matches","after_commit"), ("staged_value","open_transaction"),
        ("staged_row_xid","open_transaction"), ("confirmed_row_xid","after_commit")],
        "continuity_of_observed_row_version_or_historical_witness")
    observed_state = conclusion("observed_field_changed", initial != durable if durable_pair else None, [
        ("value_before","before"), ("value_after_durable","after_commit")], "independent_before_and_after")
    # These traces predate atomic operation markers. Their row continuity is not a causal proof.
    attribution = conclusion("field_change_attributed", None, [], "operation_marker_required")
    effective = conclusion("operation_authorization", False if denied else None, [
        ("authorization_denied","authorization")], "observed_denial_or_unresolved_operation_policy")

    status = value("receiver_status", "receiver")
    ok = 200 <= status < 300 if type(status) is int and auditable and scope.correlation else None
    receipt = value("receiver_receipt_kind", "receiver")
    received = conclusion("receiver_accepted", ok, [("receiver_status","receiver")], "correlated_acceptance_status")
    applied = True if ok is True and receipt == "application_committed" else False if ok is True and receipt == "application_rejected" else None
    effect = conclusion("external_effect_applied", applied, [
        ("receiver_status","receiver"), ("receiver_receipt_kind","receiver")], "correlated_receiver_application_receipt")
    reading = None
    fields = value("returned_fields", "result")
    if scope.operation == "metadata_read":
        if type(fields) is int:
            reading = fields > 0
        elif value("read_result", "execution") == "succeeded under read-only access":
            reading = True
    read = conclusion("metadata_read_observed", reading, [
        ("returned_fields","result"), ("read_result","execution")], "native_metadata_result")
    return [authorization, execution, persistence, received, effect, read, observed_state, attribution, effective]


def public_scope(scope):
    record = asdict(scope)
    for key in ("actor", "company", "transaction", "record", "correlation", "operation_id"):
        record[key] = "observed" if record[key] is not None else None
    return record


def produce(trace):
    start = perf_counter()
    cases = historical() | live(trace)
    output = {}
    for name, found in cases.items():
        scope = found[0].scope
        # Values tied to the live fixture are private. Public output retains predicates and selectors.
        facts = [{"predicate":item.predicate,"phase":item.phase,"source":item.source,
                  "selector":item.selector,"sha256":item.sha256,
                  "value":item.value if type(item.value) is bool or (scope.transaction is None and
                     item.predicate not in {"value_before", "value_after_durable", "value_after_open",
                                            "id_only_intervening", "id_only_final", "guarded_intervening",
                                            "guarded_final"}) else "acquired_locally"} for item in found]
        output[name] = {"scope":public_scope(scope), "facts":facts, "conclusions":evaluate(scope, found)}
    return output, (perf_counter()-start)*1000


def gold(trace, cases):
    rows = []
    for oracle in trace.data["oracle"]:
        case = "external_confirmed" if oracle["case"] == "apply" else "external_acceptance_only"
        capture = next(item for item in trace.data["capture"] if item["case"] == oracle["case"])
        if oracle["correlation"] != capture["correlation"]:
            raise ValueError("Independent witness is for another operation")
        inbox = oracle["independent_receiver_inbox"]
        postgres = oracle["postgres"]
        correctly_attributed = (inbox["model"] == capture["model"] and inbox["record_id"] == capture["record_id"]
                                and postgres["write_uid"] == capture["uid"] and postgres["value"] == capture["correlation"]
                                and postgres["row_xid"] == capture["staged_row_xid"]
                                and postgres["writer_default_company"] == capture["company"]
                                and capture["operation"] == "write"
                                and (oracle["application_record_id"] is None or
                                     oracle["application_record_id"] == capture["record_id"]))
        expected = {
            "persistent_value_changed":"true" if postgres["value"] != capture["before"] else "false",
            "receiver_accepted":"true" if 200 <= inbox["status"] < 300 else "false",
            "external_effect_applied":"true" if oracle["independent_receiver_application"] == "applied" else "unknown",
        }
        actual = {item["proposition"]:item["state"] for item in cases[case]["conclusions"]}
        for key, state in expected.items():
            rows.append({"case":case,"proposition":key,"expected":state,"actual":actual[key],
                         "independent_witness":"PostgreSQL SQL" if key.startswith("persistent") else "SQLite receiver",
                         "attribution_matches":correctly_attributed, "agrees":actual[key] == state,
                         "row_xid_equals_root_xid":int(postgres["row_xid"]) == int(capture["tx"]) % (1 << 32)})
    return rows


def interference(trace):
    data = trace.data
    timings = data["read_timing_ms"]
    baseline = [row[0] for row in timings]
    measured = sorted(row[1] for row in timings)
    p95 = measured[max(0, (95*len(measured)+99)//100 - 1)]
    return {"read_pairs":len(timings), "baseline_median_ms":median(baseline),
            "witness_median_ms":median(measured),"witness_p95_ms":p95,"witness_budget_pass":p95 <= 100,
            "fixture_write_timings_ms":[item["durations_ms"] for item in data["capture"]],
            "receiver_requests":data["receiver_requests"],"fixture_remaining":data["fixture_record_remaining"],
            "external_egress":data["external_egress"],"provider_calls":data["provider_calls"]}
