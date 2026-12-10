"""Build and query the evidence graph for the INV-00.04 execution scenarios."""

import argparse
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
BUILD = "20.0+e-20261202"


def read(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8-sig"))


def stage(kind, point, **observed):
    return kind, point, observed


def chat_path(case):
    return [
        stage("trigger", "discuss.channel.message_post", request=case["request"], state=case["states"][0]),
        stage("model_request", "ai.session._submit_agent_request", state=case["states"][1],
              source=case["source"], model_response="simulated"),
        stage("callback", "ai.session._process_completion_result", identity=case["callback_context"]),
        stage("tool_preview", "ir.actions.server._ai_tool_run", call_id=1,
              state=case["states"][2], dispatch=case["dispatch"][0], preview=case["preview"]),
        stage("human_confirmation", "ai.session._resume_pending_interaction", response=case["confirmation"],
              permission_revoked_between_preview_and_confirmation=case["case"] == "permission_revoked"),
        stage("tool_execution", "ir.actions.server._ai_tool_run", call_id=1, dispatch=case["dispatch"][1],
              result=case["tool_result"], writes=case["business_writes"], denied=case["denied_writes"]),
        stage("followup", "ai.session._submit_agent_request", state=case["states"][3]),
        stage("session_finish", "ai.session._finish_exchange", state=case["states"][4],
              message_published=case["final_message_published"]),
        stage("database_verification", "PostgreSQL", model=case["related_model"],
              before=case["before"], after=case["database_value_after"]),
    ]


def automation_path(case):
    timed = case["trigger"] == "time_based_job_body"
    path = [
        stage("trigger", "base.automation._cron_process_time_based_actions" if timed else "res.partner.write",
              trigger_model=case["trigger_model"], observed=case["trigger_effect_observed"]),
        stage("rule_dispatch", "base.automation._process", action_state=case["action_state"]),
        stage("model_request", "ir.actions.server._ai_action_run_agent", state=case["states"][0],
              auto_confirm=case["auto_confirm"], automation_session=case["automation_session"],
              requester_matches=case["request_user_matches"], company_matches=case["company_matches"]),
    ]
    if timed:
        path.append(stage("schedule_update", "ai.automation.trigger._advance_next_trigger_date", **case["schedule"]))
    if case.get("callback_denied"):
        path.extend([
            stage("company_revocation", "res.users.write", phase="after dispatch and before callback"),
            stage("callback_denied", "ai.session._process_completion_result",
                  error="AccessError", state_after=case["states"][-1], no_tool_dispatch=not case["dispatch"]),
        ])
    else:
        path.append(stage("callback", "ai.session._process_completion_result",
                          uid_matches=case["request_user_matches"], sudo=case["completion_sudo"], model_response="simulated"))
        results = {
            part["tool_call_id"]: part["success"] for event in case["events"] for part in event["parts"]
            if part["type"] == "tool_result"
        }
        for round_number, dispatch in enumerate(case["dispatch"], 1):
            path.append(stage("tool_execution", "ir.actions.server._ai_tool_run",
                              success=results[dispatch["call_id"]], **dispatch))
            path.append(stage("followup", "ai.session._submit_agent_request", state=case["states"][round_number]))
            path.append(stage("callback", "ai.session._process_completion_result",
                              model_response="simulated", previous_tool_call_id=dispatch["call_id"]))
        path.append(stage("session_finish", "ai.session._finish_exchange",
                          state=case["states"][-1], writes=case["writes"]))
    path.append(stage("database_verification", "PostgreSQL", model=case["target_model"], before=case["before"],
                      after=case["database_value_after"]))
    return path


def direct_path(case):
    if case["case"] == "synchronous_server_action":
        path = [
            stage("trigger", "ir.actions.server.run", state="ai"),
            stage("direct_model_request", "ai.session._get_direct_response",
                  persistent_session_created=case["persistent_session_created"], model_response="simulated"),
            stage("tool_execution", "ir.actions.server._ai_tool_run", call_id=1,
                  dispatch=case["dispatches"][0], result=case["tool_history"][0]),
        ]
    else:
        path = [
            stage("trigger", "_fill_ai_field", field=case["field"]),
            stage("direct_model_request", "get_ai_value → ai.session._get_direct_response",
                  model_response="simulated", persistent_session_created=case["persistent_session_created"]),
            stage("business_write", "res.partner.write", field=case["field"], tool_dispatches=case["tool_dispatches"]),
        ]
    path.append(stage("database_verification", "PostgreSQL", model=case["model"], before=case["before"],
                      after=case["after"], write_uid_matches=case["write_uid_matches"]))
    return path


def worker_path(case):
    path = [
        stage("cron_worker", "odoo.service.server.WorkerCron", pid=case["worker_pid"], job_id=case["job_id"]),
        stage("trigger", "base.automation._cron_process_time_based_actions",
              last_run_utc=case["cron_last_run_utc"], next_slot_utc=case["next_slot_utc"]),
        stage("automation_session", "ir.actions.server._ai_action_run_agent", session_id=case["session_id"],
              cron_context_matches=case["cron_context_matches"], auto_confirm=case["auto_confirm_in_request_context"]),
        stage("native_transport", "IAP JSON-RPC transport over loopback", provider=case["provider"]),
    ]
    for tool in case["tool_results"]:
        path.append(stage("tool_result", "ai.session.event", **tool))
    path.extend([
        stage("session_finish", "ai.session._finish_exchange", state=case["session_state"],
              final_message_published=case["final_message_published"],
              auto_confirm_after_finish=case["auto_confirm_after_finish"]),
        stage("database_verification", "committed record in separate Odoo Shell transaction",
              model=case["model"], before=case["before"], after=case["after"],
              actor_matches=case["job_actor_matches_session_and_write_uid"]),
        stage("disarm", "ir.cron and base.automation", inactive=case["job_disarmed"]),
    ])
    return path


def build():
    chat = read("native-turn.json")
    automation = read("automation-turns.json")
    extra = read("verified-paths.json")
    direct = read("direct-paths.json")
    worker = read("worker-cron.json")
    iap = read("iap-preflight.json")
    sources = [
        (f"chat/{case['case']}", "chat", chat["database"], f"native-turn.json#cases/{case['case']}", chat_path(case))
        for case in chat["cases"]
    ] + [
        (f"automation/{case['case']}", "automation", automation["database"],
         f"automation-turns.json#cases/{case['case']}", automation_path(case))
        for case in automation["cases"]
    ] + [
        (f"direct/{case['case']}", "direct", direct["database"],
         f"direct-paths.json#cases/{case['case']}", direct_path(case))
        for case in direct["cases"]
    ] + [
        ("automation/worker_cron_confirmed", "automation", worker["database"],
         "worker-cron.json", worker_path(worker)),
    ] + [
        (case["id"], case["family"], case["database"], case["evidence"],
         [(step["type"], step["point"], step["observed"]) for step in case["steps"]])
        for case in extra["cases"]
    ]
    result = {
        "odoo_version": BUILD, "order": "logical", "cases": [], "nodes": [], "edges": [],
        "blocked": [] if iap["inv00_lab"]["stateful_confirmation_and_write_verified"] else [
            {"id": "iap/native_live_turn", "status": iap["status"], "evidence": "iap-preflight.json"}
        ],
    }
    for identity, family, database, evidence, steps in sources:
        assert (ROOT / evidence.split("#")[0]).is_file(), evidence
        path = []
        prior_calls = {}
        for order, (kind, point, observed) in enumerate(steps, 1):
            step_id = f"{identity}:{order:02}"
            if path:
                result["edges"].append({
                    "from": path[-1], "to": step_id, "type": "followed_by", "evidence": evidence,
                })
            if "call_id" in observed:
                call_id = observed["call_id"]
                if call_id in prior_calls:
                    result["edges"].append({
                        "from": prior_calls[call_id], "to": step_id, "type": "same_tool_call", "evidence": evidence,
                    })
                prior_calls[call_id] = step_id
            result["nodes"].append({
                "id": step_id, "case": identity, "order": order, "type": kind, "odoo_point": point,
                "observed": observed, "evidence": evidence,
            })
            path.append(step_id)
        assert path, identity
        result["cases"].append({
            "id": identity, "family": family, "database": database, "path": path, "evidence": evidence,
        })
    identities = {node["id"] for node in result["nodes"]}
    assert len(identities) == len(result["nodes"])
    assert all(edge["from"] in identities and edge["to"] in identities for edge in result["edges"])
    (ROOT / "execution-graph.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return result


def summary(graph):
    return {
        "odoo_version": graph["odoo_version"],
        "cases": [case["id"] for case in graph["cases"]],
        "nodes": len(graph["nodes"]), "edges": len(graph["edges"]),
        "blocked": graph["blocked"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["build", "summary", "case"])
    parser.add_argument("identity", nargs="?")
    args = parser.parse_args()
    graph = build() if args.command == "build" else read("execution-graph.json")
    if args.command == "case":
        case = next((case for case in graph["cases"] if case["id"] == args.identity), None)
        if case is None:
            parser.error("Choose one of: " + ", ".join(item["id"] for item in graph["cases"]))
        identities = set(case["path"])
        result = {
            "case": case,
            "nodes": [node for node in graph["nodes"] if node["id"] in identities],
            "edges": [edge for edge in graph["edges"] if edge["from"] in identities],
        }
    else:
        result = summary(graph)
    print(json.dumps(result, indent=2, ensure_ascii=True))


if __name__ == "__main__":
    main()
