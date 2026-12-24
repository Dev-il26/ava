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
from tests.integrity_lab import altered, clear, info, transfer
from app.database import session


def exercise(folder, browser_env):
    def source(name):
        return dict(viewing(), listing_ref=name, slots=["2032-02-03T14:00:00-05:00"])

    initial = source("DEMO-UNIT-3")
    original = send(initial)
    change = correction(initial, original, listing_ref="DEMO-UNIT-4",
                        slots=["2032-02-04T10:30:00-05:00"])
    unknown = send(source("UNMAPPED-UNIT-99"))
    disputed = source("DEMO-HOLD")
    target = send(disputed)
    rid = find(target["appointment_id"])["review_id"]
    closed = send(source("DEMO-CLOSED"))
    act(closed, "cancel")
    manual = dispute()
    mid = deliver(manual)["review_id"]
    cb = callback_data()
    callback = send(cb, path="callback")["callback_id"]
    foreign = send(source("CEDAR-PRIVATE"), "cedar")
    assert len(review("?status=all")["items"]) == 6
    headed = "--headed" in sys.argv
    if headed:
        amend(change)
        send(dict(disputed, listing_ref="PRIVATE-DIVERGENCE"), expected=409)
        deliver(altered(manual), expected=409)
    credentials = {
        "keys": {who: os.environ["HARBOUR_REVIEW_" + who.upper()] for who in
                 (["alice"] if headed else ["alice", "bob", "observer"])},
        "headed": headed,
    }
    if not headed:
        credentials["cedar"] = os.environ["CEDAR_REVIEW_ALICE"]
    read_fd, write_fd = os.pipe()
    browser_env["AVA_ESCALATION_FD"] = str(write_fd)
    p = subprocess.Popen(
        ["node", str(HERE / "check.cjs")], env=browser_env, pass_fds=(write_fd,),
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
    )

    os.close(write_fd)
    escalations = os.fdopen(read_fd)

    def check_escalation():
        signal = json.loads(escalations.readline())
        assert signal["business"] == "harbour" and signal["review_id"] == rid
        current_hold = info(signal["review_id"])
        assert current_hold["integrity"]["held"] and signal["revision"] == current_hold["revision"]
        assert signal["generation"] == current_hold["integrity"]["generation"]

    def wait(marker):
        assert p.stdout.readline().strip() == marker

    def reply():
        print("ready", file=p.stdin, flush=True)

    try:
        print(json.dumps(credentials), file=p.stdin, flush=True)
        if headed:
            assert p.wait() == 0
            return []
        wait("correct")
        amended = amend(change)
        current = find(amended["appointment_id"])
        assert current["appointment_revision"] == 2
        tag = transfer(current)["preview_tag"]
        reply()
        wait("hold")
        send(dict(disputed, listing_ref="PRIVATE-DIVERGENCE"), expected=409)
        first = info(rid)
        assert first["integrity"]["held"] and first["integrity"]["generation"] == 1
        assert find(target["appointment_id"])["review_id"] == rid
        assert get(target["appointment_id"])["listing_ref"] == "DEMO-HOLD"
        act(target, "approve", 409)
        clear(rid, first, 401, actor="alice")
        reply()
        wait("escalated")
        check_escalation()
        send(dict(disputed, listing_ref="PRIVATE-DIVERGENCE-2"), expected=409)
        clear(rid, first, 409)
        second = info(rid)
        assert second["integrity"]["held"] and second["integrity"]["generation"] == 2
        reply()
        wait("adjudicate")
        check_escalation()
        result = clear(rid, second)
        assert result["integrity"]["held"] is False
        assert get(target["appointment_id"])["status"] == "pending_approval"
        act(target, "approve", 409)
        transfer(find(rid), code=409)
        reply()
        wait("refresh")
        refreshed = act(target, "refresh")
        assert refreshed["status"] == "pending_approval" and not refreshed["confirmed"]
        assert refreshed["approval_id"] != target["approval_id"]
        reply()
        wait("manual")
        deliver(altered(manual), expected=409)
        assert find(mid)["status"] == "open" and info(mid)["integrity"]["held"]
        reply()
        wait("clear-manual")
        clear(mid, info(mid))
        assert find(mid)["status"] == "open" and find(mid)["assignee"] is None
        reply()
        wait("finished")
        assert p.wait(20) == 0
    finally:
        escalations.close()
        p.stdin.close()
        if p.poll() is None:
            p.terminate()
            p.wait(10)
    assert find(mid)["resolution"] == "referred"
    assert len(review("?status=all")["items"]) == 6
    assert http("GET", "/callbacks/" + callback)["status"] == "pending_review"
    assert get(original["appointment_id"])["listing_ref"] == "DEMO-UNIT-4"
    assert get(target["appointment_id"])["status"] == "pending_approval"
    for tenant in ("harbour", "cedar"):
        with session(tenant, readonly=True) as db:
            assert not db.execute("SELECT FROM confirmation_checks").fetchall()
            assert not db.execute("SELECT FROM appointments WHERE status='confirmed'").fetchall()
    print("PASS six reviews retained, no source approval, proof or confirmation")
    return [tag, rid, mid, cb["event_id"], initial["call_id"], foreign["appointment_id"],
            unknown["appointment_id"], "changed-private-example", "PRIVATE-DIVERGENCE"]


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
                          AVA_DB_PORT=str(PORT), AVA_DISPOSABLE_FIXTURES="yes",
                          HARBOUR_REVIEW_TRANSFER="alice,bob", HARBOUR_REVIEW_HISTORY="alice")
        names = ["PGPASSWORD", "AVA_DB_PASSWORD", "N8N_DB_PASSWORD"] + [
            tenant + "_" + role for tenant in ("HARBOUR", "CEDAR")
            for role in ("OWNER", "HOOK", "REVIEW_ALICE", "REVIEW_BOB", "REVIEW_OBSERVER", "REVIEW_HOOK", "REVIEW_ADJUDICATOR")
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
            for step in ("bootstrap", "001", "002", "003", "004"):
                migrate(step)
            with api(folder):
                private = exercise(folder, browser_env)
        logs = (folder / "api.log").read_text() + (folder / "database.log").read_text()
        assert all(marker not in logs for marker in private)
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
