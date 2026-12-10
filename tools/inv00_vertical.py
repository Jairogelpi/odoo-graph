"""Read-only query projection linking INV-00 executions to original observations."""

import hashlib
import json
from pathlib import Path

from inv00_business_facts import Fact, Scope, evaluate
from migrate_inv00 import projection
from run_inv00_pilot import canonical_sha
from verify_inv00 import EvidenceResolver, INV, ROOT, json_file, local_path


BASE = ROOT / INV
VERTICAL = ROOT / "specs/002-integracion-vertical"
SCHEMA = "odoograph.execution_view.v1"
TOOL_ID = "ai.ir_actions_server_update_records"
FAMILIES = {
    "native_chat": ("iap/native_confirmed_write", "chat/confirmed", "chat/permission_revoked"),
    "synchronous_ai": ("direct/synchronous_server_action",),
    "ai_field": ("direct/ai_field",),
    "automation": ("automation/record_change_confirmed", "automation/company_revoked", "automation/schedule_confirmed"),
    "cron": ("automation/worker_cron_confirmed",),
    "mcp": ("mcp/oauth_read",),
    "subagent": ("subagent/delegated_confirmation",),
}
HISTORICAL_FACTS = {
    "iap/native_confirmed_write": "write_authorized", "chat/permission_revoked": "write_denied",
    "direct/ai_field": "ai_field_no_session", "automation/worker_cron_confirmed": "scheduled_automation",
    "mcp/oauth_read": "mcp", "subagent/delegated_confirmation": "subagent",
}
ENTITY_FIELDS = {"actor_id":"actor","company_id":"company","record_id":"record",
                 "session_id":"session","agent_id":"agent","skill_id":"skill","writer":"actor"}
LIMIT = "Conclusions apply only to the fixture and observed operation."


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def relation(source, kind, target, occurrence):
    return {"id":canonical_sha([SCHEMA,source,kind,target]),"from":source,"relation":kind,"to":target,
            "evidence_occurrence":occurrence}


def pointer_key(value):
    return str(value).replace("~", "~0").replace("/", "~1")


class Sources:
    def __init__(self):
        self.resolver = EvidenceResolver(BASE)
        self._references = {}
        self._paths = {}
        self._digests = {}

    def at(self, directory, source, selector=None):
        label, _, fragment = source.partition("#")
        # Identify and verify the source once when building the read index.
        path = local_path(BASE, directory, label)
        anchor = fragment if selector is None else selector
        self.resolver.check(directory, label + ("#"+anchor if anchor else ""))
        scope = path.relative_to(BASE).as_posix()
        return self.add(path, scope, anchor, "public_prior_trace")

    def add(self, path, source, selector, provenance):
        if path not in self._digests:
            self._digests[path] = digest(path)
        checksum = self._digests[path]
        token = "R" + canonical_sha([source,selector,checksum])[:16]
        item = {"id":token,"source":source,"selector":selector,"sha256":checksum,"provenance":provenance}
        self._references[token] = item
        self._paths[token] = path
        return item

    def resolve(self, token):
        if token not in self._references:
            raise KeyError("Unknown evidence reference")
        item = self._references[token]
        path = self._paths[token]
        if digest(path) != item["sha256"]:
            raise ValueError(f"Evidence changed after indexing: {token}")
        if path.suffix == ".md":
            # Markdown extras are public historical docs. Selector was verified at index build.
            return item | {"excerpt":path.read_text(encoding="utf-8-sig")}
        value = self.resolver.load(path)
        if item["selector"]:
            value = self.resolver.select(path.name, value, item["selector"])
        return item | {"excerpt":value}


def sanitize_lab(private):
    labels = {}
    owned_prefix = private["fixture"]

    def mask(value, key=None):
        group = ENTITY_FIELDS.get(key)
        if group and isinstance(value, int) and not isinstance(value, bool):
            entry = (group, value)
            if entry not in labels:
                labels[entry] = f"{group}-{sum(k[0] == group for k in labels)+1}"
            return labels[entry]
        if key in {"tx","row_xid"} and isinstance(value, str):
            entry = ("tx", value)
            if entry not in labels:
                labels[entry] = f"tx-{sum(k[0]=='tx' for k in labels)+1}"
            return labels[entry]
        if isinstance(value, str):
            return value.replace(owned_prefix,"fixture")
        if isinstance(value, dict):
            return {key:mask(item,key) for key,item in value.items() if key != "fixture"}
        if isinstance(value, list):
            return [mask(item) for item in value]
        return value

    return mask(private)


def lab_coverage(row):
    # Legacy captures do not have a same-operation transaction marker.
    if row["tx"] is None or (row["commit_called"] and row["witness_after"]["writer"] != row["actor_id"]):
        return "partial_attribution"
    return "observed_execution"


def laboratory_states(row, build, database, source):
    """Reuse the scoped fact evaluator with per-execution pseudonyms."""
    scope = Scope(row["id"],build,database,row["model"],row["record_id"],row["operation"],
                  row["actor_id"],row["company_id"],row["tx"],row["id"],row["field"],row["id"])
    after, staged = row["witness_after"], row["staged"]
    primitives = [
        ("permission_check",row["effective_access"],"authorization","/effective_access"),
        ("tool_success",row["error"] is None,"execution","/error"),
        ("value_before",row["before"]["value"],"before","/before/value"),
        ("value_after_durable",after["value"],"after_commit","/witness_after/value"),
        ("staged_value",staged["value"],"open_transaction","/staged/value"),
        ("write_uid",after["writer"],"after_commit","/witness_after/writer"),
        ("committed",row["commit_called"],"transaction","/commit_called"),
        ("staged_row_xid",staged["row_xid"],"open_transaction","/staged/row_xid"),
        ("confirmed_row_xid",after["row_xid"],"after_commit","/witness_after/row_xid"),
    ]
    if type(row.get("actor_sudo")) is bool:
        primitives.append(("actor_sudo",row["actor_sudo"],"authorization","/actor_sudo"))
    external = row["external"]
    if external.get("receipt_matches"):
        primitives.extend([
            ("receiver_status",external["http_status"],"receiver","/external/http_status"),
            ("receiver_receipt_kind","accepted_only","receiver","/external/scope"),
        ])
    findings = evaluate(scope,[Fact(scope,key,value,source["source"],source["selector"]+suffix,
                                   source["sha256"],phase) for key,value,phase,suffix in primitives])
    results = {item["proposition"]:item["state"] for item in findings}
    # A before/after independent oracle for this fixture can refute the proposed change
    # on rollback/denial without assuming absence of every intermediate execution.
    if (not row["commit_called"] and after["row_xid"] is not None
            and after["row_xid"] == row["before"]["row_xid"] and after["value"] == row["before"]["value"]):
        results["persistent_value_changed"] = "false"
    return results


class ExecutionIndex:
    def __init__(self, lab_path=None, live=None):
        self.live = live
        self.sources = Sources()
        self.semantic = json_file(BASE / "semantic/graph.json")
        self.dynamic = json_file(BASE / "dynamic/execution-graph.json")
        cross = json_file(BASE / "closure/cross-graph.json")
        self.projected = projection(self.semantic, self.dynamic, cross)
        self.tools = json_file(BASE / "inventory/tool-outputs.json")["tools"]
        self.security = json_file(BASE / "security/matrix.json")
        self.inventory = json_file(BASE / "inventory/snapshot.json")
        self.catalog = json_file(BASE / "integration/catalog.json")
        self.business = json_file(BASE / "business/summary.json")
        self.families = {item:family for family, ids in FAMILIES.items() for item in ids}
        self.history = {row["dynamic_case"]:row for row in self.projected["executions"] if row["dynamic_case"] in self.families}
        self.lab_path = lab_path
        self.lab = json_file(lab_path) if lab_path else None
        if self.lab and (self.lab.get("schema") != "odoograph.vertical.lab.v1" or not self.lab.get("case_assertions_passed")):
            raise ValueError("Invalid fixture capture schema or guard status")

    def list(self):
        rows = [{"id":name,"family":self.families[name],"coverage":"partial_attribution"} for name in sorted(self.history)]
        if self.lab:
            rows.extend({"id":item["id"],"family":item["family"],"coverage":lab_coverage(item)}
                        for item in self.lab["cases"])
        if self.live:
            rows.extend(self.live.list())
        return rows

    def coverage(self):
        rows = self.list()
        return {family:{"historical":list(FAMILIES.get(family, ())),
                        "new": [row["id"] for row in rows
                                if row["family"] == family and row["id"] not in FAMILIES.get(family, ())],
                        "outside": "unobserved executions and effects without an independent witness"}
                for family in dict.fromkeys([*FAMILIES, *(row["family"] for row in rows if row["id"].startswith("live-"))])}

    def resolve(self, token):
        if self.live and token.startswith("causal:"):
            return self.live.resolve(token)
        return self.sources.resolve(token)

    def concepts(self, tool):
        result = []
        if tool:
            matches = [(index, row) for index,row in enumerate(self.tools) if row["name"]==tool]
            for index, row in matches:
                source = self.sources.at(BASE, "inventory/tool-outputs.json", f"/tools/{index}")
                result.append({"tool":tool,"xmlid":row["xmlid"],"model":row["model"],"reference":source})
        descriptors = {
            "inventory": self.sources.at(BASE,"inventory/snapshot.json","/runtime_registry_model_count"),
            "security": self.sources.at(BASE,"security/matrix.json", "/control_points/1"),
            "adjudication": self.sources.at(BASE,"business/summary.json","/historical_review/results_weighted_by_original_trials"),
            "integration": self.sources.at(BASE,"integration/catalog.json","/points/7"),
        }
        concepts = {node["id"]:node["label"] for node in self.semantic["nodes"]}
        declared = f"tool:{TOOL_ID}"
        if tool == "ai_tool_update_records" and declared in concepts:
            descriptors["semantic_tool"] = concepts[declared]
        return result, descriptors

    def history_query(self, name):
        run = self.history[name]
        steps = [row for row in self.dynamic["nodes"] if row["id"] in run["steps"]]
        refs = {step["evidence"]:self.sources.at(BASE/"dynamic",step["evidence"]) for step in steps}
        bindings = {"agent":None,"requester":None,"company":None,"configuration":None,"tool":None,"proposal":None,
                    "effective_authorization":"unknown","entity":None,"before":None,"after":None,
                    "persistence":"unknown","external":"unknown"}
        raw_facts = self.business["cases"].get(HISTORICAL_FACTS.get(name), {})
        for item in raw_facts.get("facts", ()):
            matched = {"value_before":"before","value_after_durable":"after","value_after_open":"after",
                       "selected_tool":"tool","approval_requested":"proposal","principal_type":"requester"}
            if (key := matched.get(item["predicate"])) is not None:
                bindings[key] = {"value":item["value"],"source":item["source"],"selector":item["selector"]}
        bindings["entity"] = raw_facts.get("scope",{}).get("entity")
        conclusions = {item["proposition"]:item["state"] for item in raw_facts.get("conclusions",())}
        bindings["effective_authorization"] = conclusions.get("technical_authorization","unknown")
        bindings["persistence"] = conclusions.get("persistent_value_changed","unknown")
        bindings["external"] = conclusions.get("external_effect_applied","unknown")
        edges = [row for row in self.projected["dynamic"]["edges"] if row["from"] in run["steps"]]
        concept_edges = [row for row in self.projected["concept_relations"] if row["from"]==run["id"]]
        tool = bindings["tool"]["value"] if bindings["tool"] else None
        tools, catalog = self.concepts(tool)
        return {"schema":SCHEMA,"id":name,"family":self.families[name],"coverage":"partial_attribution",
                "observed":True,"bindings":bindings,"steps":steps,"relations":edges+concept_edges,
                "typed_facts":raw_facts.get("facts",[]),"tools":tools,"catalog":catalog,
                "sources":list(refs.values()),"limit":"Historical evidence and identifiers vary by family."}

    def query(self, name):
        if self.live and name.startswith("live-"):
            return self.live.query(name)
        if name in self.history:
            return self.history_query(name)
        if self.lab:
            for index, row in enumerate(self.lab["cases"]):
                if row["id"] == name:
                    return self.lab_query(index,row)
        raise KeyError("Execution outside the provided capture")

    def lab_query(self, index, row):
        name = row["id"]
        source = self.sources.add(self.lab_path,self.lab_path.name,f"/cases/{index}","independent_lab_witness")
        states = laboratory_states(row,self.lab["build"],self.lab["database"],source)
        tools,catalog = self.concepts(row["tool"])
        keys = {
            "agent":row.get("agent_id"),"requester":row["actor_id"],"company":row["company_id"],
            "configuration":row.get("configuration", {"scope":"native method fixture", "company":row["company_id"]}),
            "tool":row["tool"],"proposal":{"field":row["field"],"value":row["target_value"],
                                           "confirmation":row.get("confirmation")},
            "effective_authorization":states["technical_authorization"],
            "entity":{"model":row["model"],"record":row["record_id"]},
            "before":row["before"],"after":row["witness_after"],
            "persistence":states["persistent_value_changed"],"external":row["external"],
        }
        link = f"{row['model']}:{row['record_id']}"
        edges = [relation(name,"observed_on",link,source["id"]),
                 relation(name,"used_tool",row["tool"],source["id"])]
        if row.get("agent_id"):
            edges.append(relation(name,"executed_by",str(row["agent_id"]),source["id"]))
        if row["external"].get("receipt_matches"):
            edges.append(relation(name,"receiver_acknowledged","external_receipt",source["id"]))
        return {"schema":SCHEMA,"id":name,"family":row["family"],"observed":True,
                "coverage":lab_coverage(row),
                "bindings":keys,"relations":edges,"typed_facts":states,"tools":tools,"catalog":catalog,
                "sources":[source],"limit":LIMIT,"provider":row.get("provider"),"native_session":row.get("session_id")}
