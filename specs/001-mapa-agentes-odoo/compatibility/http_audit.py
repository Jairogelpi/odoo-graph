import sys
import logging
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, "/opt/odoo")
import odoo.cli
from odoo.fields import Command
from odoo.tests import loader

_log = logging.getLogger("inv00.audit")
original = loader.get_module_test_cases

def tests(module):
    if module.__name__ == "odoo.addons.ai.tests.test_ai_session":
        cls = module.TestAISession
        cls.test_inv00_http_revocation = test_inv00_http_revocation
        cls.test_inv00_partial_effect = test_inv00_partial_effect
        cls.test_inv00_external_effect = test_inv00_external_effect
    elif module.__name__ == "odoo.addons.ai_mcp.tests.test_dynamic_client_registration":
        module.TestDynamicClientRegistration.test_inv00_dcr_read_revoke = test_inv00_dcr_read_revoke
    elif module.__name__ == "odoo.addons.ai_mcp.tests.test_cimd":
        module.TestClientIdMetadataDocument.test_inv00_cimd_read_revoke = test_inv00_cimd_read_revoke
    yield from original(module)

def _action(env, name, code):
    return env["ir.actions.server"].create({
        "name": name,
        "ai_tool_name": name,
        "model_id": env["ir.model"]._get_id("res.partner.category"),
        "state": "code",
        "use_in_ai": True,
        "code": code,
    })

def test_inv00_http_revocation(self):
    technical = self.env
    group = technical.ref("base.group_partner_manager")
    actor = self.user_internal.with_env(technical)
    actor.write({"group_ids": [Command.link(group.id)], "password": actor.login})
    tag = technical["res.partner.category"].create({"name": "INV00 original"})
    tool = technical.ref("ai.ir_actions_server_update_records")
    payload = self.mock_tool_response(tool, {
        "explanation": "Change the synthetic test label",
        "preview_menus": [],
        "updates": [{
            "model_name": tag._name,
            "domain": repr([("id", "=", tag.id)]),
            "changes": [{"field": "name", "value": "INV00 authorized"}],
        }],
    })
    self.env = technical(user=actor)
    session = self._create_ai_session(self.agent.with_env(self.env))
    with self.mock_default_tools(tool), self.mock_callback_completions([payload]):
        self._post_user_message_on_session(session, "Update the synthetic tag")
    self.assertEqual(session.loop_state, "waiting_confirmation")
    self.assertEqual(tag.name, "INV00 original")
    token_before = session.resume_token
    actor.write({"group_ids": [Command.unlink(group.id)]})
    with self.mock_default_tools(tool), self.mock_callback_completions([self.mock_text_response("Result noted")]):
        self._confirm_pending_tool(session)
    result = self._get_tool_result(session, payload[0]["call_id"])
    self.assertFalse(result["success"], result)
    self.assertEqual(tag.name, "INV00 original")
    self.assertEqual(session.loop_state, "ready")
    self.assertNotEqual(session.resume_token, token_before)
    _log.info("INV00_REVOCATION preview=waiting_confirmation actor_revoked=true result_success=false tag_unchanged=true resume_token_consumed=true")

def test_inv00_partial_effect(self):
    Category = self.env["res.partner.category"]
    first = Category.create({"name": "INV00 first before"})
    second = Category.create({"name": "INV00 second before"})
    ok = _action(self.env, "inv00_audit_success",
                 f"env['res.partner.category'].browse({first.id}).write({{'name': 'INV00 first after'}})\nai['result'] = 'updated'")
    failure = _action(self.env, "inv00_audit_write_then_error",
                      f"env['res.partner.category'].browse({second.id}).write({{'name': 'INV00 second after'}})\nraise UserError('Synthetic error after write')")
    session = self._create_ai_session(self.agent)
    call1 = self.mock_tool_response(ok)
    call2 = self.mock_tool_response(failure)
    with self.mock_default_tools(ok | failure), self.mock_callback_completions([call1 + call2, self.mock_text_response("Batch ended")]):
        self._post_user_message_on_session(session, "Operate on test rows")
    self.assertTrue(self._get_tool_result(session, call1[0]["call_id"])["success"])
    self.assertFalse(self._get_tool_result(session, call2[0]["call_id"])["success"])
    self.assertEqual(first.name, "INV00 first after")
    self.assertEqual(second.name, "INV00 second after")
    self.env.cr.execute("SELECT id, name->>'en_US' FROM res_partner_category WHERE id IN %s", [(first.id, second.id)])
    self.assertEqual(dict(self.env.cr.fetchall()), {first.id: "INV00 first after", second.id: "INV00 second after"})
    _log.info("INV00_PARTIAL first_success=true second_success=false both_business_values_written=true postgres_verified=true")

def test_inv00_external_effect(self):
    Category = self.env["res.partner.category"]
    target = Category.create({"name": "INV00 target before"})
    marker = Category.create({"name": "INV00 marker before"})
    external = _action(self.env, "inv00_audit_external", f"""if env['res.partner.category'].browse({marker.id}).name != 'INV00 external signal':
    ai['await_external_result'] = True
else:
    env['res.partner.category'].browse({target.id}).write({{'name': 'INV00 resumed effect'}})
    ai['result'] = 'Signal consumed'
""")
    session = self._create_ai_session(self.agent)
    call = self.mock_tool_response(external)
    with self.mock_default_tools(external), self.mock_callback_completions([call]):
        self._post_user_message_on_session(session, "Wait for synthetic external result")
    self.assertEqual(session.loop_state, "waiting_external_result")
    self.assertEqual(target.name, "INV00 target before")
    token = session.resume_token
    call_id = call[0]["call_id"]
    with self.mock_default_tools(external), self.mock_callback_completions([]):
        self._resume_pending_tool_on_session(session, {"kind": "async", "call_id": call_id + 1})
    self.assertEqual(session.resume_token, token)
    self.assertEqual(target.name, "INV00 target before")
    marker.write({"name": "INV00 external signal"})
    self.assertEqual(target.name, "INV00 target before")
    with self.mock_default_tools(external), self.mock_callback_completions([self.mock_text_response("External result finalized")]):
        self._resume_pending_tool_on_session(session, {"kind": "async", "call_id": call_id})
    self.assertTrue(self._get_tool_result(session, call_id)["success"])
    self.assertEqual(session.loop_state, "ready")
    self.assertEqual(target.name, "INV00 resumed effect")
    _log.info("INV00_EXTERNAL waited=true wrong_call_id_ignored=true marker_alone_no_write=true confirmed_result=true target_written=true")

def _read_revoke(self, client_id):
    import json
    self.authenticate("internal_user", "internal_user")
    self.assertEqual(self._authorize(client_id=client_id).status_code, 200)
    code = self._generate_auth_code(client_id=client_id)
    exchange = self._generate_access_token(code, client_id=client_id)
    self.assertEqual(exchange.status_code, 200)
    token = exchange.json()["access_token"]
    self.authenticate(None, None)
    request = {
        "jsonrpc": "2.0", "id": 1, "method": "tools/call",
        "params": {"name": "ai_tool_get_fields", "arguments": {
            "model_name": "res.currency", "include_description": False,
        }},
    }
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    response = self.url_open("/mcp", data=json.dumps(request), headers=headers)
    self.assertEqual(response.status_code, 200)
    result = response.json()["result"]
    self.assertFalse(result.get("isError"), result)
    self.assertIn("name", result["content"][0]["text"])
    self.assertEqual(self.url_open("/oauth/revoke", data={"token": token}).status_code, 200)
    self.assertEqual(self.url_open("/mcp", data=json.dumps(request), headers=headers).status_code, 401)

def test_inv00_dcr_read_revoke(self):
    self._enable_dcr()
    metadata = self.url_open("/.well-known/oauth-authorization-server/oauth/mcp").json()
    self.assertTrue(metadata["registration_endpoint"].endswith("/oauth/register/mcp"))
    client_id = self._register_client_dynamically()["client_id"]
    _read_revoke(self, client_id)
    _log.info("INV00_DCR discovery=true dynamically_registered=true pkce=true metadata_read=true revoked_denied=true")

def test_inv00_cimd_read_revoke(self):
    from odoo.addons.ai_mcp.tests.test_cimd import CIMD_CLIENT_ID
    self.env["ir.config_parameter"].sudo().set_str("cimd_allowed_urls", CIMD_CLIENT_ID)
    metadata = self.url_open("/.well-known/oauth-authorization-server/oauth/mcp").json()
    self.assertTrue(metadata["client_id_metadata_document_supported"])
    with self._mock_cimd_fetch():
        _read_revoke(self, CIMD_CLIENT_ID)
    _log.info("INV00_CIMD discovery=true metadata_https_fetch_mocked=true pkce=true metadata_read=true revoked_denied=true")

loader.get_module_test_cases = tests
odoo.cli.main()
