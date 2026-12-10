"""Pass after setting inv13_packets to the sanitized prototype packets in Odoo Shell."""

import json
import random
import re
from time import perf_counter_ns
from urllib.parse import urlparse
from uuid import uuid4
from unittest.mock import patch

from odoo.addons.ai.models.ai_session import get_odoo_ai_connection_data
from odoo.exceptions import AccessError


assert env.cr.dbname == "inv00_lab"
packets = {row["id"]:row for row in inv13_packets["cases"]}
REPETITIONS, MAX_TURNS, CREDIT_FLOOR = 3, 30, 8.0
ARMS = ("baseline", "structured")
mark = "INV13-query-" + uuid4().hex[:8]
admin = env.ref("base.user_admin")
uid, company = admin.id, admin.company_id.id
requester = env["ai.session"].with_user(uid).with_context(allowed_company_ids=[company])
provider = urlparse(get_odoo_ai_connection_data(requester.env)["endpoint"])
assert provider.scheme == "https" and provider.hostname and provider.hostname.endswith(".odoo.com")
keys = ("requester","company","authorization","persisted","accepted","external_applied","evidence")
STATES = {"authorization","persisted","accepted","external_applied"}
assert all(set(keys) == row["expected"].keys() for row in packets.values())
tool_schema = {"type":"object","properties":{"execution_id":{"type":"string","enum":sorted(packets)}},
               "required":["execution_id"],"additionalProperties":False}


def prompt_for(name):
    return (
        f"Use the supplied lookup tool for execution {name}. Answer only from its facts. "
        "Distinguish confirmed business effects from receipt by an external endpoint. "
        "Return only a JSON object with the keys requester, company, authorization, persisted, "
        "accepted, external_applied and evidence. Use the exposed actor and company aliases. "
        "Use the strings true, false or unknown for states; use unknown when the facts do not "
        "establish a state. Copy the evidence ID."
    )


def action_for(arm):
    payload = {name:json.dumps(row[arm],ensure_ascii=False,sort_keys=True) for name,row in packets.items()}
    if sum(len(text.encode("utf-8")) for text in payload.values()) > 16000:
        raise ValueError("Synthetic packet exceeds the common source budget")
    # No record browse, write, lookup by arbitrary IDs, or external IO inside the action.
    code = (
        f"data = {payload!r}\n"
        f"if env.uid == {uid} and env.company.id == {company} and execution_id in data:\n"
        "    ai['result'] = {'response': data[execution_id]}\n"
        "else:\n"
        "    ai['result'] = {'response': 'Execution unavailable'}\n"
    )
    return env["ir.actions.server"].sudo().create({
        "name":mark+" "+arm, "model_id":env["ir.model"]._get_id("ai.session"),
        "state":"code","use_in_ai":True,"ai_tool_name":"odoo_graph_read_"+arm+"_"+mark.rsplit("-",1)[-1],
        "ai_tool_schema":json.dumps(tool_schema),
        "ai_tool_description":"Read the supplied synthetic execution by its ID. There are no write operations.",
        "code":code,
    })


def parse_response(response):
    text = "\n".join(part["text"] for part in response if part.get("type") == "text").strip()
    for contract, body in (("strict", text), ("fenced_json", None)):
        if body is None:
            fence = re.fullmatch(r"```(?:json)?\s+(.+?)\s*```",text,re.S)
            body = fence.group(1) if fence else None
        try:
            result = json.loads(body) if body is not None else None
        except ValueError:
            continue
        if isinstance(result,dict) and set(result) == set(keys):
            return text, result, contract
    return text, {}, "invalid"


def score(parsed, gold):
    """Correct, overclaim (states a value the gold leaves unknown or contradicts), right abstention, miss."""
    out = {"correct":0,"overclaim":0,"abstained_correctly":0,"missed":0,"wrong_identity":0}
    for key in keys:
        answer, truth = str(parsed.get(key)).lower() if key in parsed else None, gold[key]
        if key not in STATES:
            out["correct" if answer == str(truth).lower() else "wrong_identity"] += 1
        elif answer == truth:
            out["correct"] += 1
            out["abstained_correctly"] += truth == "unknown"
        elif answer in {"true","false"}:
            out["overclaim"] += 1
        else:
            out["missed"] += 1
    return out


sessions = env.registry["ai.session"]
original_completion = sessions._get_completions
actions = env.registry["ir.actions.server"]
original_tool = actions._ai_tool_run
results, created_actions, credit_reads = [], [], []
credits_before = env["iap.account"].get_credits("odoo_ai")
assert credits_before > CREDIT_FLOOR, "Insufficient balance for the bounded test turns"
session_before = env["ai.session"].sudo().search_count([])
order = random.Random(13)
plan = []
for rep in range(REPETITIONS):
    for name in sorted(packets):
        arms = list(ARMS)
        order.shuffle(arms)
        plan.extend((rep, name, arm) for arm in arms)
assert len(plan) <= MAX_TURNS
stopped = None

try:
    agent = env["ai.agent"].sudo().create({
        "name":mark+" agent","system_prompt":"Explain only the synthetic Odoograph execution.",
    })
    tools = {}
    for arm in ARMS:
        action = action_for(arm)
        created_actions.append(action.id)
        allowed = action.with_user(uid).with_context(allowed_company_ids=[company])
        for name, row in packets.items():
            direct = allowed._ai_tool_run(None,{"execution_id":name},{})
            assert json.loads(direct["response"]) == row[arm]
        try:
            forbidden = action.with_user(env.ref("base.public_user"))._ai_tool_run(None,{"execution_id":name},{})
        except AccessError:
            forbidden = {"response":"Execution unavailable"}
        assert forbidden["response"] == "Execution unavailable"
        tools[arm] = allowed

    for turn, (rep, name, arm) in enumerate(plan):
        balance = env["iap.account"].get_credits("odoo_ai")
        credit_reads.append(balance)
        if balance < CREDIT_FLOOR:
            stopped = f"credit floor reached before turn {turn}"
            break
        action = tools[arm]
        tool_calls, rounds = [], []

        def capture_tool(self, record, arguments, state):
            if self.id != action.id:
                raise AssertionError("Unexpected tool in synthetic consultation")
            result = original_tool(self, record, arguments, state)
            tool_calls.append({"requested":arguments.get("execution_id"),
                               "effective_actor_matches":self.env.uid == uid,
                               "company_matches":self.env.company.id == company,
                               "returned_fixture":result.get("response") != "Execution unavailable"})
            return result

        def capture_completion(self, *args, **kwargs):
            if len(rounds) >= 3:
                raise RuntimeError("Consultation reached the registered completion limit")
            rounds.append({})
            result = original_completion(self,*args,**kwargs)
            meta = result.get("result",{}).get("provider_metadata",{}) or {}
            for key in ("model","provider","input_tokens","output_tokens"):
                if key in meta and isinstance(meta[key],(str,int)):
                    rounds[-1][key] = meta[key]
            return result

        start = perf_counter_ns()
        try:
            with patch.object(actions,"_ai_tool_run",capture_tool), patch.object(sessions,"_get_completions",capture_completion):
                response = requester._get_direct_response(
                    "Explain the synthetic record with verifiable evidence. Do not invent scope.",
                    [{"type":"text","text":prompt_for(name)}], tools=action, agent_id=agent.id,
                    timeout=45, resolve_web_sources=False,
                )
            text, parsed, contract = parse_response(response)
            row = {"status":"completed","contract":contract,"answer":parsed or text[:400],
                   "score":score(parsed, packets[name]["expected"])}
        except Exception as exc:
            row = {"status":"failed","error":type(exc).__name__,"contract":"unavailable","score":None}
        results.append(row | {"turn":turn,"repetition":rep,"case":name,"arm":arm,"tool_calls":tool_calls,
                              "selected_requested_case":[call["requested"] for call in tool_calls] == [name],
                              "completions":rounds,"elapsed_ms":(perf_counter_ns()-start)/1_000_000})
    credits_after = env["iap.account"].get_credits("odoo_ai")
    assert env["ai.session"].sudo().search_count([]) == session_before
finally:
    env.cr.rollback()

assert not env["ai.agent"].sudo().search_count([("name","=",mark+" agent")])
assert not env["ir.actions.server"].sudo().browse(created_actions).exists()
print("INV13_AGENT " + json.dumps({
    "provider":"native Odoo AI IAP","credits_before":credits_before,"credits_after":credits_after,
    "credit_delta":round(credits_before-credits_after,6),"credit_reads":credit_reads,"stopped":stopped,
    "planned_turns":len(plan),"results":results,"fixture_remaining":0,"persistent_sessions_created":0,
},ensure_ascii=False))
