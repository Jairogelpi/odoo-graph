"""Use disposable Odoo shell processes and independent SQL observers."""

import json
import os
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

import psycopg2

from odoo import Command, SUPERUSER_ID, api
from odoo.addons.odoograph_causal_lab import evidence, storage
from odoo.addons.odoograph_causal_lab.origins import EPOCH, FIXTURE, POLICY, span
from odoo.sql_db import connection_info_for


assert env.cr.dbname == "inv00_lab"
registry = env.registry


def execute(stage, actor, record):
    original_journal, original_prepare = storage.journal, storage.prepare

    def observe_journal(odb_registry, event):
        if event["kind"] == "attempt" and stage == "before_attempt":
            os._exit(73)
        original_journal(odb_registry, event)
        if event["kind"] == "attempt" and stage == "after_attempt":
            os._exit(73)

    def observe_prepare(odoo_env, event):
        original_prepare(odoo_env, event)
        if stage == "before_commit":
            os._exit(73)

    with patch.object(storage, "journal", observe_journal), patch.object(storage, "prepare", observe_prepare):
        with registry.cursor() as cr:
            user = api.Environment(cr, actor, {})
            with span(user, stage):
                user[FIXTURE].browse(record).write({"name": stage})
                if stage == "after_commit":
                    cr.postcommit.add(lambda: os._exit(73))
                    cr.commit()


def stored_state(epoch, family, record):
    with registry.cursor(readonly=True) as cr:
        cr.execute("SELECT name FROM odoograph_causal_fixture WHERE id=%s", (record,))
        value = cr.fetchone()[0]
        cr.execute("""
            SELECT e.kind, e.payload, m.payload, pg_xact_status((e.payload->>'transaction')::xid8),
                   m.terminal_version_matches
              FROM odoograph_causal_event e LEFT JOIN odoograph_causal_marker m USING (id)
             WHERE e.payload->>'family'=%s AND e.payload->>'epoch'=%s
        """, (family, epoch))
        return value, cr.fetchall()


def run():
    epoch = uuid4().hex
    with registry.cursor() as cr:
        admin = api.Environment(cr, SUPERUSER_ID, {})
        params = admin["ir.config_parameter"]
        previous = {key: params.get_str(key) for key in (POLICY, EPOCH)}
        assert not previous[POLICY], "A causal run is already enrolled"
        company = admin.ref("base.user_admin").company_id
        user = admin["res.users"].create({
            "name": "INV13 causal failure fixture", "login": "inv13-causal-"+epoch,
            "company_id": company.id, "company_ids": [Command.set(company.ids)],
            "group_ids": [Command.set(admin.ref("odoograph_causal_lab.group_reader").ids)],
        })
        actor, partner = user.id, user.partner_id.id
        record = admin[FIXTURE].create({"name": "starting",
                                       "company_id": company.id}).id
        policy = {"enabled": True, "actors": [actor], "targets": {FIXTURE: {"ids": [record], "fields": ["name"]}}}
        params.set_str(POLICY, json.dumps(policy))
        params.set_str(EPOCH, epoch)
    report = {}
    try:
        for stage in ("before_attempt", "after_attempt", "before_commit", "after_commit"):
            script = (f"import runpy; runpy.run_path({__file__!r}, init_globals="
                      f"{{'env': env, 'child_stage': {stage!r}, 'child_actor': {actor}, 'child_record': {record}}})\n")
            output = subprocess.run(
                [sys.executable, "/opt/odoo/setup/odoo", "shell", "-c", "/etc/odoo/odoo.conf", "-d",
                 "inv00_lab", "--no-http", "--workers=0", "--log-level=critical"],
                input=script, text=True, capture_output=True, timeout=30,
            )
            assert output.returncode == 73, (stage, output.returncode, output.stderr[-1200:])
            value, rows = stored_state(epoch, stage, record)
            kinds = [row[0] for row in rows]
            assert len(kinds) == len(set(kinds)) and "origin_outcome" not in kinds
            assert ("attempt" in kinds) == (stage != "before_attempt")
            assert value == ("after_commit" if stage == "after_commit" else "starting")
            prepared = next((row for row in rows if row[0] == "prepared"), None)
            verdict = evidence.reconcile(*(prepared[1:3] if prepared else (None, None)), None,
                                         prepared[3] if prepared else None, prepared[4] if prepared else None)
            expected = {"before_attempt": "unknown", "after_attempt": "unknown",
                        "before_commit": "aborted", "after_commit": "committed"}[stage]
            assert verdict["historical_persistence"] == expected
            report[stage] = {"journal": sorted(kinds), "historical_persistence": expected,
                             "marker": bool(prepared and prepared[2])}

        with registry.cursor() as blocker:
            blocker.execute("LOCK TABLE odoograph_causal_event IN ACCESS EXCLUSIVE MODE")
            with registry.cursor() as cr:
                user = api.Environment(cr, actor, {})
                with span(user, "journal_contention") as scope:
                    execution = scope["event"]["execution"]
                    user[FIXTURE].browse(record).write({"name": "continued"})
        with registry.cursor(readonly=True) as cr:
            cr.execute("SELECT name FROM odoograph_causal_fixture WHERE id=%s", (record,))
            assert cr.fetchone()[0] == "continued"
            cr.execute("SELECT count(*) FROM odoograph_causal_loss WHERE execution=%s", (execution,))
            losses = cr.fetchone()[0]
            cr.execute("SELECT count(*) FROM odoograph_causal_marker WHERE execution=%s", (execution,))
            markers = cr.fetchone()[0]
            cr.execute("SELECT count(*) FROM odoograph_causal_event WHERE execution=%s", (execution,))
            diary = cr.fetchone()[0]
            assert (losses, markers, diary) == (5, 1, 0), (losses, markers, diary)
        report["journal_contention"] = {"business_committed": True, "loss_entries": losses, "marker_only": markers}

        event = {"id": uuid4().hex, "execution": "live-"+uuid4().hex, "kind": "origin"}
        class NoConnection:
            def cursor(self):
                raise psycopg2.OperationalError("Synthetic observer connection interruption")
        storage.journal(NoConnection(), event)
        assert storage.replay_losses(registry) >= 1
        assert storage.replay_losses(registry) == 0
        with registry.cursor(readonly=True) as cr:
            cr.execute("SELECT count(*) FROM odoograph_causal_loss WHERE execution=%s", (event["execution"],))
            assert cr.fetchone()[0] == 1
        report["connection_interruption"] = {"replayed": 1, "duplicates": 0}

        _, previous_rows = stored_state(epoch, "after_commit", record)
        prepared = next(row for row in previous_rows if row[0] == "prepared")
        with registry.cursor(readonly=True) as cr:
            cr.execute("SELECT pg_relation_filenode('odoograph_causal_fixture'::regclass)::text")
            file_before = cr.fetchone()[0]
        _, connection = connection_info_for("inv00_lab")
        conn = psycopg2.connect(**connection)
        try:
            conn.autocommit = True
            with conn.cursor() as cr:
                cr.execute("VACUUM FULL odoograph_causal_fixture")
                cr.execute("""
                    SELECT pg_relation_filenode('odoograph_causal_fixture'::regclass)::text, xmin::text, ctid::text
                      FROM odoograph_causal_fixture WHERE id=%s
                """, (record,))
                version = list(cr.fetchone())
        finally:
            conn.close()
        assert version[0] != file_before
        verdict = evidence.reconcile(prepared[1], prepared[2], {
            "epoch": epoch, "database": "inv00_lab", "model": FIXTURE, "record": record, "version": version,
        }, prepared[3], prepared[4])
        assert verdict["historical_attribution"] == "attributed" and verdict["current_version"] == "continuity_unverified"
        report["physical_rewrite"] = {key: verdict[key] for key in ("historical_attribution", "current_version")}
        print("INV13_CAUSAL_FAILURES " + json.dumps(report, sort_keys=True))
    finally:
        with registry.cursor() as cr:
            admin = api.Environment(cr, SUPERUSER_ID, {})
            params = admin["ir.config_parameter"]
            for key, value in previous.items():
                params.set_str(key, value)
            admin[FIXTURE].browse(record).unlink()
            admin["res.users"].browse(actor).unlink()
            admin["res.partner"].browse(partner).unlink()


if "child_stage" in globals():
    execute(child_stage, child_actor, child_record)
else:
    run()
