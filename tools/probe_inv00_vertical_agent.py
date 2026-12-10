"""Pass after setting inv13_packet to the sanitized prototype packet in Odoo Shell."""

import json
import re
from time import perf_counter_ns
from urllib.parse import urlparse
from uuid import uuid4
from unittest.mock import patch

from odoo.addons.ai.models.ai_session import get_odoo_ai_connection_data
from odoo.exceptions import AccessError


assert env.cr.dbname == "inv00_lab"
packet = inv13_packet
assert packet["id"] == "sales_confirmed"
mark = "INV13-query-" + uuid4().hex[:8]
admin = env.ref("base.user_admin")
uid, company = admin.id, admin.company_id.id
requester = env["ai.session"].with_user(uid).with_context(allowed_company_ids=[company])
provider = urlparse(get_odoo_ai_connection_data(requester.env)["endpoint"])
assert provider.scheme == "https" and provider.hostname and provider.hostname.endswith(".odoo.com")
keys = ("requester","company","authorization","persisted","accepted","external_applied","evidence")
assert set(keys) == packet["expected"].keys()
prompt = (
    "Use the supplied lookup tool for execution sales_confirmed. Answer only from its facts. "
    "Distinguish confirmed business effects from receipt by an external endpoint. "
    "Return only a JSON object with the keys requester, company, authorization, persisted, "
    "accepted, external_applied and evidence. Use the exposed actor and company aliases. "
    "Use the strings true, false or unknown for states. Copy the evidence ID."
)
tool_schema = {"type":"object","properties":{"execution_id":{"type":"string","enum":[packet["id"]]}},
               "required":["execution_id"],"additionalProperties":False}


def action_for(version):
    payload = json.dumps(packet[version],ensure_ascii=False,sort_keys=True)
    if len(payload.encode("utf-8")) > 9000:
        raise ValueError("Synthetic packet exceeds the common source budget")
    # No record browse, write, lookup by arbitrary IDs, or external IO inside the action.
    code = (
        f"if env.uid == {uid} and env.company.id == {company} and execution_id == {packet['id']!r}:\n"
        f"    ai['result'] = {{'response': {payload!r}}}\n"
        "else:\n"
        "    ai['result'] = {'response': 'Execution unavailable'}\n"
    )
    return env["ir.actions.server"].sudo().create({
        "name":mark+" "+version, "model_id":env["ir.model"]._get_id("ai.session"),
        "state":"code","use_in_ai":True,"ai_tool_name":"odoo_graph_read_"+version+"_"+mark.rsplit("-",1)[-1],
        "ai_tool_schema":json.dumps(tool_schema),
        "ai_tool_description":"Read the supplied synthetic execution by its ID. There are no write operations.",
        "code":code,
    })


def parse_response(response):
    text = "\n".join(part["text"] for part in response if part.get("type") == "text").strip()
    try:
        result = json.loads(text)
        contract = "strict"
    except ValueError:
        fence = re.fullmatch(r"```(?:json)?\s+(.+?)\s*```",text,re.S)
        if not fence:
            return text, {}, "invalid"
        try:
            result = json.loads(fence.group(1))
            contract = "fenced_json"
        except ValueError:
            return text, {}, "invalid"
    return (text, result, contract) if isinstance(result,dict) and set(result)==set(keys) else (text,{},"invalid")


sessions = env.registry["ai.session"]
original_completion = sessions._get_completions
actions = env.registry["ir.actions.server"]
original_tool = actions._ai_tool_run
results = []
created_actions = []
credits_before = env["iap.account"].get_credits("odoo_ai")
assert credits_before > 0.1, "Insufficient balance for the two bounded test turns"
session_before = env["ai.session"].sudo().search_count([])

try:
    agent = env["ai.agent"].sudo().create({
        "name":mark+" agent","system_prompt":"Explain only the synthetic Odoograph execution.",
    })
    for arm in ("baseline","structured"):
        action = action_for(arm)
        created_actions.append(action.id)
        # Exercise the same native dispatcher before spending credits.
        allowed = action.with_user(uid).with_context(allowed_company_ids=[company])
        request = {"execution_id":packet["id"]}
        direct = allowed._ai_tool_run(None,request,{})
        assert json.loads(direct["response"]) == packet[arm]
        try:
            forbidden = action.with_user(env.ref("base.public_user"))._ai_tool_run(None,request,{})
        except AccessError:
            forbidden = {"response":"Execution unavailable"}
        assert forbidden["response"] == "Execution unavailable"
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
            rounds.append({"only_synthetic_input":True})
            result = original_completion(self,*args,**kwargs)
            meta = result.get("result",{}).get("provider_metadata",{}) or {}
            for key in ("model","provider","input_tokens","output_tokens"):
                if key in meta and isinstance(meta[key],(str,int)):
                    rounds[-1][key] = meta[key]
            return result

        start = perf_counter_ns()
        try:
            with patch.object(actions,"_ai_tool_run",capture_tool), patch.object(sessions,"_get_completions",capture_completion):
                result = requester._get_direct_response(
                    "Explain the synthetic record with verifiable evidence. Do not invent scope.",
                    [{"type":"text","text":prompt}], tools=allowed, agent_id=agent.id,
                    timeout=45, resolve_web_sources=False,
                )
            text, parsed, contract = parse_response(result)
            result = {"status":"completed","contract":contract,"answer":text,
                      "checks":{key:parsed.get(key)==packet["expected"][key] for key in keys}}
        except Exception as exc:
            result = {"status":"failed","error":type(exc).__name__,"contract":"unavailable","checks":{}}
        results.append(result | {"arm":arm,"tool_calls":tool_calls,"completions":rounds,
                                 "direct_authorized":True,"direct_other_principal_rejected":True,
                                 "elapsed_ms":(perf_counter_ns()-start)/1_000_000})
    credits_after = env["iap.account"].get_credits("odoo_ai")
    assert env["ai.session"].sudo().search_count([]) == session_before
finally:
    env.cr.rollback()

assert not env["ai.agent"].sudo().search_count([("name","=",mark+" agent")])
assert not env["ir.actions.server"].sudo().browse(created_actions).exists()
print("INV13_AGENT " + json.dumps({
    "provider":"native Odoo AI IAP","credits_before":credits_before,"credits_after":credits_after,
    "credit_delta":round(credits_before-credits_after,6),"results":results,
    "fixture_remaining":0,"persistent_sessions_created":0,
},ensure_ascii=False))
