from uuid import uuid4

from psycopg2.extras import Json

from odoo import Command
from odoo.exceptions import AccessError
from odoo.tests import TransactionCase, tagged

from odoo.addons.odoograph_causal_lab.origins import FIXTURE
from odoo.addons.odoograph_causal_lab import models as causal_models, origins
from odoo.addons.odoograph_explorer.models import explorer as explorer_models


@tagged("post_install", "-at_install", "odoograph_explorer")
class TestExplorerReadApi(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._database_constants = (origins.DATABASE, causal_models.DATABASE, explorer_models.DATABASE)
        origins.DATABASE = causal_models.DATABASE = explorer_models.DATABASE = cls.env.cr.dbname
        company = cls.env.company
        reader_group = cls.env.ref("odoograph_causal_lab.group_reader")
        internal_group = cls.env.ref("base.group_user")
        cls.second_company = cls.env["res.company"].create({"name": "Explorer isolation company"})
        cls.reader = cls.env["res.users"].create({
            "name": "Explorer test reader",
            "login": "explorer-reader-" + uuid4().hex,
            "company_id": company.id,
            "company_ids": [Command.set([company.id])],
            "group_ids": [Command.set([internal_group.id, reader_group.id])],
        })
        cls.other_reader = cls.env["res.users"].create({
            "name": "Explorer other reader",
            "login": "explorer-other-" + uuid4().hex,
            "company_id": company.id,
            "company_ids": [Command.set([company.id])],
            "group_ids": [Command.set([internal_group.id, reader_group.id])],
        })
        cls.outsider = cls.env["res.users"].create({
            "name": "Explorer test outsider",
            "login": "explorer-outsider-" + uuid4().hex,
            "company_id": company.id,
            "company_ids": [Command.set([company.id])],
            "group_ids": [Command.set([internal_group.id])],
        })

    @classmethod
    def tearDownClass(cls):
        origins.DATABASE, causal_models.DATABASE, explorer_models.DATABASE = cls._database_constants
        super().tearDownClass()

    def _origin(self, user, execution, family="validation"):
        payload = {
            "execution": execution,
            "requester": user.id,
            "execution_actor": user.id,
            "company": user.company_id.id,
            "family": family,
            "session": None,
            "parent_session": None,
        }
        self.env.cr.execute(
            "INSERT INTO odoograph_causal_event (id, execution, kind, payload) VALUES (%s, %s, 'origin', %s)",
            (uuid4().hex, execution, Json(payload)),
        )

    def test_activity_respects_current_allowed_company_scope(self):
        company = self.env.company
        self.reader.write({"company_ids": [Command.set([company.id, self.second_company.id])]})
        first = "explorer-company-a-" + uuid4().hex
        second = "explorer-company-b-" + uuid4().hex
        for execution, company_id in ((first, company.id), (second, self.second_company.id)):
            payload = {"execution": execution, "requester": self.reader.id,
                       "execution_actor": self.reader.id, "company": company_id,
                       "family": "validation", "session": None, "parent_session": None}
            self.env.cr.execute(
                "INSERT INTO odoograph_causal_event (id, execution, kind, payload) VALUES (%s, %s, 'origin', %s)",
                (uuid4().hex, execution, Json(payload)),
            )
        api = self.env["odoograph.explorer"].with_user(self.reader).with_context(
            allowed_company_ids=[company.id])
        items = api.activity(0, 50)["items"]
        ids = {item["id"] for item in items}
        self.assertIn(first, ids)
        self.assertNotIn(second, ids)

    def test_activity_paginates_and_is_scoped_to_requester(self):
        executions = ["explorer-test-" + uuid4().hex for _ in range(2)]
        for execution in executions:
            self._origin(self.reader, execution)
        api = self.env["odoograph.explorer"].with_user(self.reader)
        first = api.activity(0, 1)
        second = api.activity(1, 1)
        self.assertEqual(len(first["items"]), 1)
        self.assertTrue(first["has_more"])
        self.assertEqual(first["next_offset"], 1)
        self.assertEqual(len(second["items"]), 1)
        self.assertFalse(second["has_more"])
        self.assertEqual({first["items"][0]["id"], second["items"][0]["id"]}, set(executions))
        self.assertEqual(self.env["odoograph.explorer"].with_user(self.other_reader).activity(0, 50)["items"], [])

    def test_missing_and_cross_user_execution_return_safe_unknown_shape(self):
        execution = "explorer-hidden-" + uuid4().hex
        self._origin(self.reader, execution)
        api = self.env["odoograph.explorer"].with_user(self.other_reader)
        result = api.execution(execution)
        self.assertFalse(result["observed"])
        self.assertEqual(result["outcome"], "unknown")
        self.assertEqual(result["operations"], [])
        self.assertEqual(result["effects"], [])
        self.assertFalse(result["operations_truncated"])
        self.assertFalse(api.execution("missing-reference")["observed"])

    def test_access_denied_for_user_without_reader_group(self):
        api = self.env["odoograph.explorer"].with_user(self.outsider)
        with self.assertRaises(AccessError):
            api.overview()
        with self.assertRaises(AccessError):
            api.structure_graph("ir.cron")

    def test_resolution_rechecks_current_record_access_and_minimizes_payload(self):
        record = self.env[FIXTURE].create({"name": "synthetic evidence", "company_id": self.env.company.id})
        reference_id = uuid4().hex
        payload = {"kind": "prepared", "requester": self.reader.id, "company": self.env.company.id,
                   "model": FIXTURE, "record": record.id, "fields": ["name"], "verb": "write",
                   "value": "must-not-be-returned"}
        self.env.cr.execute(
            "INSERT INTO odoograph_causal_event (id, execution, kind, payload) VALUES (%s, %s, 'prepared', %s)",
            (reference_id, "explorer-evidence-" + uuid4().hex, Json(payload)),
        )
        reference = "causal:" + reference_id
        api = self.env["odoograph.explorer"].with_user(self.reader)
        result = api.resolve(reference)
        self.assertEqual(result["reference"], reference)
        self.assertEqual(result["model"], FIXTURE)
        self.assertEqual(result["fields"], ["name"])
        self.assertNotIn("value", result)
        self.assertIsNone(self.env["odoograph.explorer"].with_user(self.other_reader).resolve(reference))
        self.assertIsNone(api.resolve("causal:does-not-exist"))

    def test_structure_snapshot_is_paged_and_only_has_provenance(self):
        api = self.env["odoograph.explorer"].with_user(self.reader)
        page = api.structure_graph("", "", 0, 25)
        self.assertEqual(len(page["nodes"]), 25)
        self.assertTrue(page["has_more"])
        self.assertTrue(page["source_sha256"])
        self.assertTrue(all(node["type"] in {"addon", "model", "web_extension"} for node in page["nodes"]))
        neighborhood = api.structure_graph("", "model:ir.cron", 0, 100)
        self.assertEqual(neighborhood["selected"], "model:ir.cron")
        self.assertTrue(neighborhood["edges"])
        self.assertTrue(all(edge["evidence"]["kind"] in {"declared", "registered"}
                            for edge in neighborhood["edges"]))


@tagged("post_install", "-at_install", "odoograph_explorer")
class TestExplorerSettings(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._database_constants = (origins.DATABASE, causal_models.DATABASE, explorer_models.DATABASE)
        origins.DATABASE = causal_models.DATABASE = explorer_models.DATABASE = cls.env.cr.dbname

    @classmethod
    def tearDownClass(cls):
        origins.DATABASE, causal_models.DATABASE, explorer_models.DATABASE = cls._database_constants
        super().tearDownClass()

    def test_read_projection_does_not_change_capture_setting(self):
        params = self.env["ir.config_parameter"].sudo()
        previous = params.get_str("odoograph.causal.policy")
        user = self.env["res.users"].create({
            "name": "Explorer settings reader", "login": "explorer-settings-" + uuid4().hex,
            "company_id": self.env.company.id, "company_ids": [Command.set([self.env.company.id])],
            "group_ids": [Command.set([self.env.ref("base.group_user").id,
                                       self.env.ref("odoograph_causal_lab.group_reader").id])],
        })
        self.env["odoograph.explorer"].with_user(user).overview()
        self.assertEqual(params.get_str("odoograph.causal.policy"), previous)
