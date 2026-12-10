import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread

from odoo import api, SUPERUSER_ID
from odoo.fields import Command

if not env.cr.dbname.startswith("inv00_audit_"):
    raise RuntimeError("Run only in a dedicated inv00_audit_ database.")

receipts = []

class Receiver(BaseHTTPRequestHandler):
    def do_POST(self):
        message = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        status = 503 if self.path == "/reject" else 200
        receipts.append((self.path, status, message))
        self.send_response(status)
        self.end_headers()

    def log_message(self, *_):
        pass

server = HTTPServer(("127.0.0.1", 0), Receiver)
worker = Thread(target=server.serve_forever, daemon=True)
worker.start()

def independently_observed(record_id):
    with env.registry.cursor(readonly=True) as cursor:
        independent = api.Environment(cursor, SUPERUSER_ID, {})
        return independent["res.partner.category"].browse(record_id).name

try:
    Category = env["res.partner.category"]
    record = Category.create({"name": "INV00 baseline"})
    model_id = env["ir.model"]._get_id(record._name)
    field = env["ir.model.fields"]._get(record._name, "name")
    actions = env["ir.actions.server"]
    fixtures = {}
    for path in ("/accept", "/reject"):
        fixtures[path] = actions.create({
            "name": "INV00 webhook " + path,
            "model_id": model_id,
            "ai_tool_name": "inv00_audit_webhook_" + path[1:],
            "use_in_ai": True,
            "state": "webhook",
            "webhook_url": f"http://127.0.0.1:{server.server_port}{path}",
            "webhook_field_ids": [Command.set(field.ids)],
        })
    env.cr.commit()

    evidence = []
    for path, value, should_commit in [
        ("/accept", "INV00 rolled back", False),
        ("/accept", "INV00 committed delivery", True),
        ("/reject", "INV00 committed despite HTTP failure", True),
    ]:
        baseline = independently_observed(record.id)
        record.name = value
        action = fixtures[path].with_context(active_id=record.id, active_ids=record.ids, active_model=record._name)
        receipts_before = len(receipts)
        action._ai_tool_run(record, {}, {"tool_request_confirmed": True})
        assert len(receipts) == receipts_before
        assert independently_observed(record.id) == baseline
        if should_commit:
            env.cr.commit()
            assert len(receipts) == receipts_before + 1
            received_path, status, data = receipts[-1]
            assert received_path == path and status == (503 if path == "/reject" else 200)
            assert data["_id"] == record.id and data["_model"] == record._name and data["name"] == value
            assert independently_observed(record.id) == value
        else:
            env.cr.rollback()
            assert len(receipts) == receipts_before
            assert independently_observed(record.id) == baseline
            status = None
        evidence.append({
            "transaction": "commit" if should_commit else "rollback",
            "receiver_status": status,
            "delivered_after_transaction": len(receipts) > receipts_before,
            "postgres_value": independently_observed(record.id),
        })
    print("INV00_WEBHOOK " + json.dumps(evidence))
finally:
    server.shutdown()
    server.server_close()
    env.cr.rollback()
