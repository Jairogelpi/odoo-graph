"""Loopback-only scripted IAP responses for the INV-00.04 worker experiments."""

import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json


PORT = 18084
WORKER_VALUE = "INV00 worker verified"
FIELD_VALUE = "INV00 AI field verified"
SYNC_TOOL = "inv00_sync_rename"


def reply(params, skill_id):
    results = {
        part.get("tool_name") for message in params.get("messages", [])
        for part in message.get("content", []) if part.get("type") == "tool_result"
    }
    offered = {tool["name"] for tool in (params.get("tools") or [])}
    usage = params.get("usage")
    if usage == "ai_field" and not offered:
        content = [{"type": "text", "text": json.dumps({"value": FIELD_VALUE, "could_not_resolve": False,
                                                       "unresolved_cause": None})}]
    elif usage == "ai_action" and SYNC_TOOL in offered:
        content = (
            [{"type": "text", "text": "INV00 synchronous action finished"}] if SYNC_TOOL in results
            else [{"type": "tool_call", "name": SYNC_TOOL, "args": {}, "call_id": 1}]
        )
    elif "ai_tool_load_skills" in offered and "ai_tool_load_skills" not in results:
        content = [{"type": "tool_call", "name": "ai_tool_load_skills",
                    "args": {"skill_ids": [skill_id], "tool_status": "Loading laboratory skill"}, "call_id": 1}]
    elif "ai_tool_update_records" in offered and "ai_tool_update_records" not in results:
        content = [{
            "type": "tool_call", "name": "ai_tool_update_records", "call_id": 2,
            "args": {"explanation": "Synthetic worker effect", "preview_menus": [], "tool_status": "Writing laboratory category",
                     "updates": [{"model_name": "res.partner.category",
                                  "domain": "[('name', '=', 'INV00 worker original')]",
                                  "changes": [{"field": "name", "value": WORKER_VALUE}]}]},
        }]
    elif "ai_tool_update_records" in results:
        content = [{"type": "text", "text": "INV00 worker finished"}]
    else:
        raise ValueError("Unexpected test request")
    print(json.dumps({"usage": usage, "offered": sorted(offered), "prior_tool_results": sorted(results),
                      "response_kind": content[0]["type"], "selected_tool": content[0].get("name")}), flush=True)
    return {"status": "success", "result": {"role": "assistant", "provider_metadata": {}, "content": content}}


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path != "/api/odoo_ai/1/get_completions_sync":
            self.send_error(404)
            return
        try:
            length = int(self.headers["Content-Length"])
            if not 0 < length < 1_000_000:
                raise ValueError("Invalid request length")
            request = json.loads(self.rfile.read(length))
            body = json.dumps({"jsonrpc": "2.0", "id": request["id"],
                               "result": reply(request["params"], self.server.skill_id)}).encode()
        except (ValueError, KeyError, TypeError):
            self.send_error(400)
            return
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_):
        pass


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("skill_id", type=int)
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", PORT), Handler) as server:
        server.skill_id = args.skill_id
        print("INV00_WORKER_SIMULATOR_READY", flush=True)
        server.serve_forever()
