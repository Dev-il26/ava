"""Private disposable integration only. Launch from repository root as a non-root user."""
import json
import os
import secrets
import subprocess
import sys
import tempfile
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
CORE = HERE.parents[1] / "core"
sys.path.insert(0, str(CORE))
from tests.client import act, get, http, send, viewing
from tests.review_lab import api, available, database, migrate, run, PORT
from tests.test_reviews import amend, callback_data, correction, deliver, dispute, find, review
from app.database import session


def exercise(folder, browser_env):
    # Only this test process can seed sources or call owner operations.
    callback = send(callback_data(), path="callback")["callback_id"]
    original = http("GET", "/callbacks/" + callback)
    manual = dispute()
    manual["disputed_fields"] = [
        {"field": "unit", "original": "4A", "proposed": "4B"},
        {"field": "intent", "original": "callback", "proposed": "viewing"},
    ]
    exception = deliver(manual)["review_id"]
    foreign = deliver(dispute(), business="cedar")["review_id"]
    denied = send(dict(viewing(), listing_ref="DEMO-UNIT-2"))
    act(denied, "approve")
    act(denied, "confirm", 409)
    blocked = get(denied["appointment_id"])
    assert blocked["status"] == "approved" and not blocked["confirmed"]
    first = dict(viewing(), listing_ref="DEMO-UNIT-3")
    prior = send(first)
    act(prior, "approve")
    clean = send(dict(viewing(), listing_ref="DEMO-UNIT-1"))
    before = get(clean["appointment_id"])
    row = find(prior["appointment_id"])
    workers = ("alice", "bob", "observer")
    config = {
        "keys": {who: os.environ["HARBOUR_REVIEW_" + who.upper()] for who in workers},
        "foreign": foreign, "exception": exception,
        "callback": find(callback)["review_id"], "correction": row["review_id"],
    }
    assert len(review()["items"]) == 5
    p = subprocess.Popen(
        ["node", str(HERE / "check.cjs")], env=browser_env,
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
    )
    try:
        print(json.dumps(config), file=p.stdin, flush=True)
        assert p.stdout.readline().strip() == "correct"
        assert find(prior["appointment_id"])["assignee"] == "alice"
        change = correction(first, prior, listing_ref="DEMO-UNIT-4", slots=first["slots"][1:])
        updated = amend(change)
        current = find(prior["appointment_id"])
        assert current["review_id"] == row["review_id"]
        assert current["appointment_revision"] == 2 and current["revision"] > row["revision"]
        assert current["status"] == "open" and current["assignee"] is None
        assert current["source_status"] == "pending_approval"
        print("changed", file=p.stdin, flush=True)
        assert p.stdout.readline().strip() == "cancel"
        assert get(clean["appointment_id"]) == before
        assert get(denied["appointment_id"]) == blocked
        assert http("GET", "/callbacks/" + callback) == original
        assert find(callback)["status"] == "open"
        case = review("/" + exception)
        assert case["disputed_fields"] == manual["disputed_fields"]
        assert case["appointment_id"] is None and case["callback_id"] is None
        assert case["resolution"] == "referred"
        assert len(review("?status=all")["items"]) == 5
        act(updated, "cancel")
        assert find(prior["appointment_id"])["resolution"] == "source_closed"
        print("cancelled", file=p.stdin, flush=True)
        assert p.wait(35) == 0
    finally:
        p.stdin.close()
        if p.poll() is None:
            p.terminate()
            p.wait(10)
    with session("harbour", readonly=True) as db:
        assert db.execute("SELECT count(*) FROM appointments").fetchone()["count"] == 3
        assert not db.execute("SELECT FROM confirmation_checks").fetchall()
        assert not db.execute("SELECT FROM appointments WHERE status='confirmed'").fetchall()
    print("PASS unchanged source snapshots, disputed values, three appointments, zero proofs or confirmations")


def main():
    if not __debug__ or os.geteuid() == 0 or sys.platform != "linux":
        raise SystemExit("Non-root Linux lab with assertions required")
    os.chdir(CORE)
    browser_env = {k: os.environ[k] for k in (
        "PATH", "HOME", "LD_LIBRARY_PATH", "CHROMIUM_PATH", "NODE_PATH"
    ) if k in os.environ}
    core_env = {k: os.environ[k] for k in ("PATH", "PYTHONTZPATH", "LD_LIBRARY_PATH") if k in os.environ}
    os.environ.clear()
    os.environ.update(core_env)
    for n in (PORT, 8000):
        available(n)
    with tempfile.TemporaryDirectory(prefix="ava-showing-review-") as temp:
        folder = Path(temp)
        os.environ.update(PGHOST="127.0.0.1", PGPORT=str(PORT), PGUSER="postgres",
                          PGDATA=str(folder / "pg"), AVA_DB_HOST="127.0.0.1",
                          AVA_DB_PORT=str(PORT), AVA_DISPOSABLE_FIXTURES="yes")
        names = ["PGPASSWORD", "AVA_DB_PASSWORD", "N8N_DB_PASSWORD"] + [
            tenant + "_" + role for tenant in ("HARBOUR", "CEDAR")
            for role in ("OWNER", "HOOK", "REVIEW_ALICE", "REVIEW_BOB", "REVIEW_OBSERVER", "REVIEW_HOOK")
        ]
        for k in names:
            os.environ[k] = secrets.token_hex(32)
        pw = folder / "bootstrap"
        pw.write_text(os.environ["PGPASSWORD"] + "\n")
        run("initdb", "--encoding=UTF8", "--locale=C", "--auth=scram-sha-256",
            "-U", "postgres", "--pwfile=" + str(pw))
        pw.unlink()
        with (folder / "pg" / "postgresql.conf").open("a") as f:
            print("listen_addresses='127.0.0.1'\nunix_socket_directories=''\nport =", PORT, file=f)
            print("log_min_error_statement=panic\nlog_parameter_max_length_on_error=0", file=f)
        with database(folder):
            for step in ("bootstrap", "001", "002", "003"):
                migrate(step)
            with api(folder):
                exercise(folder, browser_env)
        logs = (folder / "api.log").read_text() + (folder / "database.log").read_text()
        assert all(os.environ[k] not in logs for k in names)
        assert all(s not in logs for s in ("Jamie Example", "jamie@example.invalid", "+19055550142", "DEMO-UNIT-"))
    for n in (PORT, 8000):
        available(n)
    assert not folder.exists()
    print("PASS log canaries, disposable cluster removed and fixed ports released")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("FAIL", type(exc).__name__, [(Path(x.filename).name,x.lineno)
              for x in traceback.extract_tb(exc.__traceback__)], file=sys.stderr)
        raise SystemExit(1)
