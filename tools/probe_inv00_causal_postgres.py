"""Verify crash recovery in an isolated disposable PostgreSQL container."""

import ast
import json
from pathlib import Path
import subprocess
from time import perf_counter, sleep
from uuid import uuid4


ROOT = Path(__file__).resolve().parents[1]
module = ast.parse((ROOT / "addons/odoograph_causal_lab/storage.py").read_text(encoding="utf-8"))
DDL = next(ast.literal_eval(node.value) for node in module.body if isinstance(node, ast.Assign)
           and any(isinstance(target, ast.Name) and target.id == "DDL" for target in node.targets))


def docker(*command, check=True, **kwargs):
    return subprocess.run(["docker", *command], check=check, text=True, capture_output=True, timeout=30, **kwargs)


def main():
    name = "odoograph-causal-pg-" + uuid4().hex[:12]
    query = ["docker", "exec", "-i", name, "psql", "-v", "ON_ERROR_STOP=1", "-U", "postgres", "-Atq"]

    def sql(script, check=True):
        return subprocess.run(query, input=script, text=True, check=check, capture_output=True, timeout=10)

    def ready():
        deadline = perf_counter() + 30
        while perf_counter() < deadline:
            if docker("exec", name, "pg_isready", "-U", "postgres", check=False).returncode == 0:
                # The entrypoint also starts a short-lived initialization server.
                result = docker("exec", name, "cat", "/proc/1/comm", check=False)
                if result.returncode == 0 and result.stdout.strip() == "postgres":
                    return
            sleep(0.5)
        raise RuntimeError("Disposable database did not start")

    docker("run", "-d", "--network", "none", "--name", name,
           "--env", "POSTGRES_HOST_AUTH_METHOD=trust", "pgvector/pgvector:pg17")
    client = None
    try:
        ready()
        sql(DDL + """;
            CREATE TABLE odoograph_causal_fixture (id int PRIMARY KEY, note text NOT NULL);
            INSERT INTO odoograph_causal_fixture VALUES (1, 'initial'), (2, 'initial');
            INSERT INTO odoograph_causal_event (id, execution, kind, payload)
            VALUES ('one', 'committed', 'prepared', '{}'), ('two', 'interrupted', 'prepared', '{}');
            BEGIN;
            UPDATE odoograph_causal_fixture SET note='confirmed' WHERE id=1;
            INSERT INTO odoograph_causal_marker (id, execution, payload)
            SELECT 'one', 'committed', jsonb_build_object(
                'model', 'odoograph.causal.fixture', 'record', id, 'verb', 'write',
                'after_version', jsonb_build_array(pg_relation_filenode('odoograph_causal_fixture'::regclass)::text,
                                                   xmin::text, ctid::text))
              FROM odoograph_causal_fixture WHERE id=1;
            COMMIT;
        """)
        client = subprocess.Popen(query, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                                  stderr=subprocess.DEVNULL, text=True)
        client.stdin.write("""
            BEGIN;
            UPDATE odoograph_causal_fixture SET note='uncommitted' WHERE id=2;
            INSERT INTO odoograph_causal_marker (id, execution, payload)
            SELECT 'two', 'interrupted', jsonb_build_object(
                'model', 'odoograph.causal.fixture', 'record', id, 'verb', 'write',
                'after_version', jsonb_build_array(pg_relation_filenode('odoograph_causal_fixture'::regclass)::text,
                                                   xmin::text, ctid::text))
              FROM odoograph_causal_fixture WHERE id=2;
            SELECT pg_sleep(60);
            COMMIT;
        """)
        client.stdin.close()
        deadline = perf_counter()+15
        while perf_counter() < deadline:
            if sql("SELECT count(*) FROM pg_stat_activity WHERE wait_event='PgSleep';").stdout.strip() == "1":
                break
            sleep(0.25)
        else:
            raise RuntimeError("The interrupted transaction never reached its checkpoint")
        docker("kill", "--signal", "KILL", name)
        client.wait(timeout=10)
        assert client.returncode != 0
        docker("start", name)
        ready()
        report = sql("""
            SELECT json_build_object(
                'committed_effect', (SELECT note='confirmed' FROM odoograph_causal_fixture WHERE id=1),
                'aborted_effect', (SELECT note='initial' FROM odoograph_causal_fixture WHERE id=2),
                'journal', (SELECT count(*) FROM odoograph_causal_event),
                'markers', (SELECT count(*) FROM odoograph_causal_marker WHERE terminal_version_matches),
                'duplicates', (SELECT count(*)-count(DISTINCT id) FROM odoograph_causal_event));
        """)
        state = json.loads(report.stdout.strip())
        assert state == {"committed_effect": True, "aborted_effect": True, "journal": 2, "markers": 1, "duplicates": 0}
        print("INV13_CAUSAL_POSTGRES " + json.dumps(state, sort_keys=True))
    finally:
        if client and client.poll() is None:
            client.kill()
            client.wait(timeout=10)
        docker("rm", "--force", "--volumes", name)


if __name__ == "__main__":
    main()
