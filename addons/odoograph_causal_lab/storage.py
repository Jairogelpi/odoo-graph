"""Private PostgreSQL journal, markers and loss totals."""

import fcntl
import json
import logging
import os
from pathlib import Path

from psycopg2 import Error
from psycopg2.extras import Json

from odoo.sql_db import PoolError


_logger = logging.getLogger(__name__)
STORAGE_ERRORS = (Error, PoolError)
SPOOL = Path("/var/lib/odoo/odoograph-causal-loss.jsonl")

DDL = """
    CREATE TABLE IF NOT EXISTS odoograph_causal_event (
        id text PRIMARY KEY, execution text NOT NULL, kind text NOT NULL,
        created_at timestamptz NOT NULL DEFAULT now(), payload jsonb NOT NULL
    );
    CREATE INDEX IF NOT EXISTS odoograph_causal_event_run
        ON odoograph_causal_event (execution, created_at);
    CREATE INDEX IF NOT EXISTS odoograph_causal_event_recent
        ON odoograph_causal_event (created_at DESC) WHERE kind = 'origin';
    CREATE TABLE IF NOT EXISTS odoograph_causal_marker (
        id text PRIMARY KEY, execution text NOT NULL,
        created_at timestamptz NOT NULL DEFAULT now(), payload jsonb NOT NULL
    );
    ALTER TABLE odoograph_causal_marker ADD COLUMN IF NOT EXISTS terminal_version_matches boolean;
    CREATE INDEX IF NOT EXISTS odoograph_causal_marker_run
        ON odoograph_causal_marker (execution);
    CREATE TABLE IF NOT EXISTS odoograph_causal_loss (
        id text PRIMARY KEY, execution text NOT NULL, stage text NOT NULL,
        created_at timestamptz NOT NULL DEFAULT now()
    );
    CREATE INDEX IF NOT EXISTS odoograph_causal_loss_run
        ON odoograph_causal_loss (execution);

    CREATE OR REPLACE FUNCTION odoograph_causal_finalize_marker() RETURNS trigger
    LANGUAGE plpgsql SET search_path = pg_catalog, public AS $function$
    DECLARE
        target_table text;
        terminal_version jsonb;
        expected_version jsonb := NEW.payload->'after_version';
    BEGIN
        target_table := CASE NEW.payload->>'model'
            WHEN 'sale.order' THEN 'sale_order'
            WHEN 'purchase.order' THEN 'purchase_order'
            WHEN 'stock.picking' THEN 'stock_picking'
            WHEN 'account.move' THEN 'account_move'
            WHEN 'odoograph.causal.fixture' THEN 'odoograph_causal_fixture'
        END;
        IF target_table IS NULL THEN
            RETURN NULL;
        END IF;
        EXECUTE format(
            'SELECT jsonb_build_array(pg_relation_filenode($2::regclass)::text, xmin::text, ctid::text)
               FROM %I WHERE id = $1', target_table)
            INTO terminal_version USING (NEW.payload->>'record')::int, target_table;
        UPDATE odoograph_causal_marker
           SET terminal_version_matches = CASE
               WHEN NEW.payload->>'verb' = 'unlink' THEN terminal_version IS NULL
               ELSE COALESCE(terminal_version = expected_version, false)
           END
         WHERE id = NEW.id;
        RETURN NULL;
    END
    $function$;
    DROP TRIGGER IF EXISTS odoograph_causal_finalize_marker ON odoograph_causal_marker;
    CREATE CONSTRAINT TRIGGER odoograph_causal_finalize_marker
        AFTER INSERT ON odoograph_causal_marker DEFERRABLE INITIALLY DEFERRED
        FOR EACH ROW EXECUTE FUNCTION odoograph_causal_finalize_marker()
"""


def record_loss(registry, event, stage):
    """Keep a minimal local breadcrumb even when the PostgreSQL journal is unavailable."""
    identifier = event["id"] + ":" + stage
    try:
        with registry.cursor() as cr:
            cr.execute("SET LOCAL statement_timeout = '300ms'")
            cr.execute("""
                INSERT INTO odoograph_causal_loss (id, execution, stage)
                VALUES (%s, %s, %s) ON CONFLICT DO NOTHING
            """, (identifier, event["execution"], stage))
        return
    except STORAGE_ERRORS:
        pass
    try:
        fd = os.open(SPOOL, os.O_APPEND | os.O_CREAT | os.O_WRONLY, 0o600)
        with os.fdopen(fd, "ab") as stream:
            fcntl.flock(stream, fcntl.LOCK_EX)
            line = json.dumps({"id": identifier, "execution": event["execution"], "stage": stage})
            stream.write((line + "\n").encode())
            stream.flush()
            os.fsync(stream.fileno())
    except OSError:
        _logger.warning("Odoograph could not persist a capture loss at %s", stage)


def replay_losses(registry):
    try:
        with SPOOL.open("r+b") as stream:
            fcntl.flock(stream, fcntl.LOCK_EX)
            rows = []
            for line in stream:
                try:
                    row = json.loads(line)
                    rows.append((row["id"], row["execution"], row["stage"]))
                except (KeyError, ValueError, TypeError):
                    _logger.warning("Odoograph found an incomplete loss breadcrumb")
            if not rows:
                return 0
            with registry.cursor() as cr:
                cr.execute("SET LOCAL statement_timeout = '300ms'")
                for row in rows:
                    cr.execute("""
                        INSERT INTO odoograph_causal_loss (id, execution, stage)
                        VALUES (%s, %s, %s) ON CONFLICT DO NOTHING
                    """, row)
            stream.seek(0)
            stream.truncate()
            return len(rows)
    except FileNotFoundError:
        return 0
    except (OSError, *STORAGE_ERRORS):
        return 0


def journal(registry, event):
    try:
        with registry.cursor() as cr:
            cr.execute("SET LOCAL statement_timeout = '300ms'")
            cr.execute("""
                INSERT INTO odoograph_causal_event (id, execution, kind, payload)
                VALUES (%s, %s, %s, %s) ON CONFLICT DO NOTHING
            """, (event["id"], event["execution"], event["kind"], Json(event)))
    except STORAGE_ERRORS:
        record_loss(registry, event, event["kind"])


def prepare(env, event):
    journal(env.registry, event)
    try:
        with env.cr.savepoint(flush=False):
            env.cr.execute("""
                INSERT INTO odoograph_causal_marker (id, execution, payload) VALUES (%s, %s, %s)
            """, (event["id"], event["execution"], Json(event)))
    except STORAGE_ERRORS:
        record_loss(env.registry, event, "marker")
