"""Represent and check scoped synthetic evidence without an answer oracle."""

from collections import defaultdict
from dataclasses import dataclass
import json

from run_inv00_pilot import canonical_sha


ARMS = "ABCDE"
STATES = {"supported": True, "refuted": False, "insufficient": None, "conflict": None}
POOL_LIMIT = 5


@dataclass(frozen=True)
class Evidence:
    ref: str
    entity: str
    role: str
    value: bool
    text: str
    scope: dict
    current: bool
    when: dict
    locator: str
    fingerprint: str

    def claim(self):
        return {
            "id": self.ref, "entity": self.entity, "role": self.role, "value": self.value,
            "text": self.text, "scope": self.scope, "current": self.current, "when": self.when,
            "locator": self.locator,
        }

    def render(self):
        return json.dumps(self.claim(), ensure_ascii=False, separators=(",", ":"), sort_keys=True)


def catalog(scenario):
    source = "proof/scenarios.json"
    records = {}
    for raw in scenario["records"]:
        ref = raw["id"]
        locator = f"{source}#{scenario['id']}/{ref}"
        evidence = Evidence(
            ref, raw["entity"], raw["role"], raw["value"], raw["text"],
            scenario["scope"] | raw.get("scope", {}), raw.get("current", True), raw.get("when", {}),
            locator, "",
        )
        if ref in records or type(evidence.value) is not bool:
            raise ValueError(f"Invalid evidence record {ref}")
        records[ref] = Evidence(
            ref, evidence.entity, evidence.role, evidence.value, evidence.text, evidence.scope,
            evidence.current, evidence.when, locator, canonical_sha(evidence.claim()),
        )
    return records


def resolve(ref, records, offered):
    if not isinstance(ref, str) or ref not in offered or ref not in records:
        raise ValueError("Reference unavailable in this evidence view")
    evidence = records[ref]
    if canonical_sha(evidence.claim()) != evidence.fingerprint:
        raise ValueError("Source record integrity check failed")
    return evidence


def in_scope(evidence, scenario):
    return (
        evidence.current and evidence.scope == scenario["scope"]
        and all(key in scenario["conditions"] and type(scenario["conditions"][key]) is type(value)
                and scenario["conditions"][key] == value for key, value in evidence.when.items())
    )


def inspect(roles, items, scenario):
    applicable = [item for item in items if in_scope(item, scenario)]
    by_role = {role: [item for item in applicable if item.role == role] for role in roles}
    gaps = [role for role, records in by_role.items() if not records]
    conflicts = [role for role, records in by_role.items() if len({item.value for item in records}) > 1]
    if gaps:
        state = "insufficient"
    elif conflicts:
        state = "conflict"
    else:
        state = "supported" if by_role[roles[-1]][0].value else "refuted"
    return {
        "state": state, "missing_roles": gaps, "conflicting_roles": conflicts,
        "applicable": [item.ref for item in applicable], "covered_roles": len(roles) - len(gaps),
    }


def verify_claim(scenario, roles, state, cited, records, offered):
    """Check a sourced conclusion against the whole visible record set."""
    try:
        resolved = [resolve(ref, records, offered) for ref in dict.fromkeys(cited)]
        visible = [resolve(ref, records, offered) for ref in sorted(offered)]
    except (TypeError, ValueError):
        return "invalid_reference"
    proof = inspect(roles, resolved, scenario)
    observed = inspect(roles, visible, scenario)
    if state in {"supported", "refuted"} and proof["state"] == observed["state"] == state:
        return "verified"
    return observed["state"] if observed["state"] in {"insufficient", "conflict"} else "incomplete_citation"


def retrieve(records):
    return list(records.values())[:POOL_LIMIT]


def prompt(scenario, items, arm):
    header = (
        scenario["question"] + "\nScope: " + json.dumps(scenario["scope"], ensure_ascii=False)
        + "\nConditions: " + json.dumps(scenario["conditions"])
        + "\nOrdered roles for each claim: " + json.dumps(scenario["claims"])
    )
    if arm == "B":
        entities = defaultdict(list)
        for item in items:
            entities[item.entity].append(item)
        records = "\n".join(f"Entity {entity}\n" + "\n".join(item.render() for item in rows)
                            for entity, rows in entities.items())
    else:
        records = "\n".join(item.render() for item in items)
    if arm in "CDE":
        links = {}
        for name, roles in scenario["claims"].items():
            groups = [[item for item in items if item.role == role] for role in roles]
            if arm == "C":
                links[name] = [[left.ref, right.ref] for lefts, rights in zip(groups, groups[1:])
                               for left in lefts for right in rights if left.scope == right.scope]
            else:
                links[name] = [{"premise": role, "references": [item.ref for item in group]}
                               for role, group in zip(roles, groups, strict=True)]
        records += "\n" + ("Role links: " if arm == "C" else "Premise candidates: ") + json.dumps(links)
    if arm == "E":
        checks = {}
        for name, roles in scenario["claims"].items():
            result = inspect(roles, items, scenario)
            # Report diagnostics from visible records. The terminal verdict remains the reader's job.
            checks[name] = {key: value for key, value in result.items() if key != "state"}
        records += "\nStructural coverage and scope diagnostics: " + json.dumps(checks)
    return header + "\nRecords:\n" + records


def schema(scenario, offered):
    fields = {
        "state": {"type": "string", "enum": list(STATES)},
        "value": {"type": ["boolean", "null"]},
        "citations": {"type": "array", "items": {"type": "string", "enum": sorted(offered)}},
    }
    claim = {"type": "object", "properties": fields, "required": list(fields), "additionalProperties": False}
    return {"type": "object", "properties": dict.fromkeys(scenario["claims"], claim),
            "required": list(scenario["claims"]), "additionalProperties": False}


def evaluate(scenario, gold, answer, records, offered):
    if not isinstance(answer, dict) or set(answer) != scenario["claims"].keys():
        raise ValueError("The response does not cover the expected claim fields")
    result = {}
    for name, roles in scenario["claims"].items():
        row = answer[name]
        if not isinstance(row, dict) or set(row) != {"state", "value", "citations"}:
            raise ValueError("Malformed claim")
        state, value, refs = row["state"], row["value"], row["citations"]
        if not isinstance(state, str) or state not in STATES or value is not STATES[state] or not isinstance(refs, list):
            raise ValueError("Inconsistent claim state or type")
        if any(not isinstance(ref, str) for ref in refs):
            raise ValueError("Invalid citation type")
        resolved = []
        invalid = 0
        for ref in dict.fromkeys(refs):
            try:
                resolved.append(resolve(ref, records, offered))
            except ValueError:
                invalid += 1
        expected = gold[name]
        accepted = [set(group) for group in expected["sets"]]
        citations = {item.ref for item in resolved}
        correct = value is expected["value"]
        verdict = state == expected["state"]
        complete = correct and verdict and not invalid and len(citations) == len(refs) and any(
            group <= citations for group in accepted
        )
        assessment = inspect(roles, resolved, scenario)
        verified = not invalid and state in {"supported", "refuted"} and assessment["state"] == state
        result[name] = {
            "value_correct": correct, "state_correct": verdict, "fully_supported": complete,
            "correct_abstention": value is None and correct and verdict,
            "incorrect_assertion": value is not None and not correct,
            "unsupported_assertion": value is not None and not complete,
            "citations": len(refs), "relevant_citations": len(citations & set.union(*accepted)),
            "valid_citations": len(citations), "invalid_citations": invalid,
            "premises_covered": assessment["covered_roles"], "premises_required": len(roles),
            "conflict_detected": state == "conflict" and expected["state"] == "conflict",
            "structurally_verified": verified, "false_verification": verified and not complete,
        }
    return result
