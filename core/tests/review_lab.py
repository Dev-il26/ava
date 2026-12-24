"""Linux, non-root, local dependencies only. Run python -B -m tests.review_lab from core/."""

import json
import os
import secrets
import socket
import subprocess as sp
import sys
import tempfile
import time
import unittest
from contextlib import contextmanager
from http.client import HTTPConnection
from pathlib import Path
from unittest.mock import patch

from app.database import session
from app.models import Callback, Intake
from app.reviews import principals
from app.service import command

from .client import viewing
from .test_reviews import MARKER, callback_data, decide, deliver, dispute, find, review

HOST = "127.0.0.1"
PORT = 56437
ROOT = Path(__file__).resolve().parents[1]


def available(port):
    with socket.socket() as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind((HOST, port))
        s.listen(1)


def run(*args, **kwargs):
    sp.run(args, check=True, stdout=sp.DEVNULL, timeout=45, **kwargs)


def migrate(name):
    with (ROOT / "db" / (name + ".sql")).open("rb") as f:
        run(
            "psql",
            "-Xq",
            "-v",
            "ON_ERROR_STOP=1",
            "-d",
            "postgres" if name == "bootstrap" else "ava_core",
            stdin=f,
        )


@contextmanager
def database(folder):
    run("pg_ctl", "-l", str(folder / "database.log"), "-w", "start")
    try:
        yield
    finally:
        run("pg_ctl", "-m", "fast", "-w", "stop")


@contextmanager
def api(folder):
    available(8000)
    env = {k: v for k, v in os.environ.items() if not k.startswith(("PG", "N8N"))}
    with (folder / "api.log").open("ab") as log:
        proc = sp.Popen(
            [
                sys.executable,
                "-B",
                "-m",
                "uvicorn",
                "app.main:app",
                "--host",
                HOST,
                "--port",
                "8000",
                "--no-access-log",
                "--no-proxy-headers",
                "--log-level",
                "error",
            ],
            env=env,
            stdout=log,
            stderr=log,
            stdin=sp.DEVNULL,
        )
        try:
            for _ in range(160):
                if proc.poll() is not None:
                    raise RuntimeError("API stopped")
                conn = HTTPConnection(HOST, 8000, timeout=2)
                try:
                    conn.request("GET", "/readyz")
                    if conn.getresponse().status == 200:
                        break
                except OSError:
                    pass
                finally:
                    conn.close()
                time.sleep(0.1)
            else:
                raise RuntimeError("Not ready")
            yield
        finally:
            if proc.poll() is None:
                proc.terminate()
                proc.wait(15)


def exercise(folder):
    pw = folder / "bootstrap"
    pw.write_text(os.environ["PGPASSWORD"] + "\n")
    run(
        "initdb",
        "--encoding=UTF8",
        "--locale=C",
        "--auth=scram-sha-256",
        "-U",
        "postgres",
        "--pwfile=" + str(pw),
    )
    pw.unlink()
    with (folder / "pg" / "postgresql.conf").open("a") as config:
        print(
            "listen_addresses='127.0.0.1'\nunix_socket_directories=''\nport =",
            PORT,
            file=config,
        )
        print(
            "log_min_error_statement=panic\nlog_parameter_max_length_on_error=0",
            file=config,
        )
    with database(folder):
        for name in ("bootstrap", "001", "002"):
            migrate(name)
        # Exercise a real v2 to v3 upgrade with prior rows. No shared fixture reset.
        a = command("harbour", Intake(**viewing()))
        b = command("harbour", Callback(**callback_data()))
        for _ in range(2):
            migrate("003")
        with api(folder):
            assert [
                find(x)["kind"] for x in (a["appointment_id"], b["callback_id"])
            ] == ["viewing", "callback"]
            assert len(review()["items"]) == 2
            print(
                "PASS migration 002 to 003 applied twice, one viewing and one callback",
                flush=True,
            )
            loader = unittest.defaultTestLoader
            suite = loader.loadTestsFromNames(
                [
                    "tests.test_reviews.Reviews",
                    "tests.test_api.Acceptance.test_signature_tamper_age_and_owner_boundaries",
                    "tests.test_api.Acceptance.test_isolation_even_with_identical_event_and_call_ids",
                    "tests.test_safety.Safety.test_lost_reply_replay_reconcile_late_correction",
                    "tests.test_safety.Safety.test_owner_replay_refresh_and_cancel_are_terminal",
                    "tests.test_safety.Safety.test_no_provider_or_client_bypass",
                    "tests.test_safety.Safety.test_callback_only_duplicates_no_viewing_or_outbound_work",
                    "tests.test_safety.Safety.test_callback_tenant_rls_and_authentication",
                ]
            )
            results = unittest.TestResult()
            suite.run(results)
            for test, trace in results.errors + results.failures:
                # Only source locations, never assertion payloads or request data.
                print(
                    "FAIL",
                    test.id(),
                    [
                        line.strip().split(", in ")[-1]
                        for line in trace.splitlines()
                        if line.startswith("  File ")
                    ],
                )
            assert (
                results.wasSuccessful()
                and not results.skipped
                and results.testsRun == 14
            )
            print(
                "PASS 7 review tests and 7 impacted regressions, none skipped",
                flush=True,
            )
            d = dispute()
            receipt = deliver(d)
            ref = receipt["review_id"]
            decide(find(ref), "assign", assignee="bob")
            before = review()
            assert {x["kind"] for x in before["items"]} == {
                "viewing",
                "callback",
                "manual_review",
            }
            detail = review("/" + ref)
            history = review("/" + ref + "/audit")
    with database(folder), api(folder):
        assert (
            review() == before
            and review("/" + ref) == detail
            and review("/" + ref + "/audit") == history
        )
        assert deliver(d) == dict(receipt, duplicate=True)
        assert review() == before
        with session("harbour", readonly=True) as db:
            assert not db.execute("SELECT FROM confirmation_checks").fetchall()
            assert not db.execute(
                "SELECT FROM appointments WHERE status='confirmed'"
            ).fetchall()
        print(
            "PASS PostgreSQL and API restart, queue, assignment, disputes, history and retry unchanged, zero proofs or confirmed bookings"
        )
    raw = (folder / "api.log").read_text()
    rows = [json.loads(line) for line in raw.splitlines()]
    assert rows and all(
        set(row) == {"time", "request_id", "method", "route", "status", "ms", "error"}
        and row["status"] < 500
        for row in rows
    )
    logs = raw + (folder / "database.log").read_text()
    for value in [
        *secret_values(),
        MARKER,
        *viewing()["buyer"].values(),
        d["call_id"],
        d["event_id"],
    ]:
        assert value not in logs
    print(
        "PASS redacted API fields and API / DB canary scan",
        len(rows),
        "request records",
    )


def secret_values():
    return [
        v
        for k, v in os.environ.items()
        if k.startswith(("HARBOUR_", "CEDAR_")) or k.endswith("PASSWORD")
    ]


def main():
    if (
        not __debug__
        or os.geteuid() == 0
        or Path.cwd() != ROOT
        or not sys.platform.startswith("linux")
    ):
        raise SystemExit("Use non-root Linux Python with assertions from core/")
    for port in (PORT, 8000):
        available(port)
    with tempfile.TemporaryDirectory(prefix="ava-review-", dir="/tmp") as temp:
        folder = Path(temp)
        env = {
            k: os.environ[k]
            for k in ("PATH", "PYTHONTZPATH", "LD_LIBRARY_PATH")
            if k in os.environ
        }
        env.update(
            PGHOST=HOST,
            PGPORT=str(PORT),
            PGDATA=str(folder / "pg"),
            PGUSER="postgres",
            AVA_DB_HOST=HOST,
            AVA_DB_PORT=str(PORT),
            AVA_DISPOSABLE_FIXTURES="yes",
        )
        for name in ["PGPASSWORD", "AVA_DB_PASSWORD", "N8N_DB_PASSWORD"] + [
            t + "_" + role
            for t in ("HARBOUR", "CEDAR")
            for role in (
                "OWNER",
                "HOOK",
                "REVIEW_ALICE",
                "REVIEW_BOB",
                "REVIEW_OBSERVER",
                "REVIEW_HOOK",
            )
        ]:
            env[name] = secrets.token_hex(32)
        del env["CEDAR_REVIEW_BOB"]
        with patch.dict(os.environ, env, clear=True):
            with patch.dict(os.environ, {"HARBOUR_REVIEW_ALICE": env["HARBOUR_OWNER"]}):
                try:
                    principals()
                except RuntimeError:
                    pass
                else:
                    raise AssertionError("Shared credential accepted")
            assert ("cedar", "bob") not in principals()
            print("PASS disabled identity and reused credential rejected")
            exercise(folder)
    assert not folder.exists()
    for port in (PORT, 8000):
        available(port)
    print("PASS disposable cluster removed and ports released")


if __name__ == "__main__":
    main()
