"""AVA-031-VOICE only. Disposable PG17, normal Core API, no external services."""
import hashlib
import json
import os
import secrets
import subprocess
import sys
import tempfile
import time
import traceback
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

from adapter import encode, parse, signed
from integrity_v031 import IntegrityHandoff
from review_v03 import _loopback
from test_integrity_v031 import EVENT, ORIGINAL, submit, variant
from review_lab_v03 import ROOT, domain, lab, packet
from tests.client import act, opener, send, viewing
from tests.integrity_lab import clear, info, notify
from tests.test_reviews import decide, key, review
from app.database import session

CHECKS = []


def passed(name):
    CHECKS.append(name)
    print("PASS", name, flush=True)


def sha(data):
    return hashlib.sha256(data).hexdigest()


class Gate:
    def __init__(self, folder):
        self.folder = folder
        self.secret = secrets.token_hex(32)
        self.canaries = [self.secret, EVENT, ORIGINAL["source"]["call"]]
        self.trace = []

    def worker(self, name="original"):
        return IntegrityHandoff(self.folder / name, tenant="harbour", principal="lab-a",
                                source_key=self.secret, review_hook=key("hook"))

    def post(self, path, headers, body):
        assert path in ("/v1/harbour/webhooks/review", "/v1/harbour/webhooks/review-conflict")
        assert set(headers) == {"Content-Type", "X-Ava-Timestamp", "X-Ava-Signature"}
        code, raw = _loopback(path, headers, body)
        assert code in (200, 409) and parse(raw)["confirmed"] is False
        self.trace.append((path, headers, body, code, parse(raw)))
        self.canaries.extend([headers["X-Ava-Signature"], sha(body)])
        return code, raw

    def lose(self, *args):
        code, _ = self.post(*args)
        assert code == 200
        raise TimeoutError

    def first(self):
        with opener.open("http://127.0.0.1:8000/openapi.json", timeout=5) as r:
            spec = json.load(r)
        contract = json.loads((ROOT / "docs/Ava-Core-v0.3.1.openapi.json").read_bytes())
        path = "/v1/{business}/webhooks/review-conflict"
        assert spec["paths"][path] == contract["paths"][path]
        for name in ("ConflictNotice", "HoldState", "Integrity"):
            assert spec["components"]["schemas"][name] == contract["components"]["schemas"][name]
        with session("harbour", readonly=True) as db:
            assert db.execute("SELECT max(version) AS v FROM schema_migrations").fetchone()["v"] == 4
        control = dict(viewing(), source="vapi-adapter", call_id=ORIGINAL["source"]["call"],
                       **ORIGINAL["current"])
        receipt = send(control)
        approved = act(receipt, "approve")
        assert receipt["confirmed"] is approved["confirmed"] is False
        assert approved["status"] == "approved"
        self.canaries.extend([*control["buyer"].values(), control["event_id"],
                              receipt["appointment_id"], receipt["approval_id"]])
        self.before = domain()
        self.card, = review()["items"]
        passed("004, wire contract and approved synthetic control")

        w = self.worker()
        assert submit(w, self.secret, ORIGINAL) == "queued"
        assert w.drain_one(self.lose) == "retry"
        old = self.trace[-1]
        self.ref = old[4]["review_id"]
        self.canaries.append(self.ref)
        assert old[4]["duplicate"] is False and packet(w)["review_id"] is None
        assert submit(w, self.secret, variant("7")) == "receipt_pending"
        w = self.worker()
        time.sleep(max(0, packet(w)["due"] - time.time() + .05))
        assert w.drain_one(self.post) == "notice_pending"
        fresh = self.trace[-1]
        assert old[0] == fresh[0] and old[2] == fresh[2] == packet(w)["body"]
        assert old[1]["X-Ava-Signature"] != fresh[1]["X-Ava-Signature"]
        assert fresh[4] == dict(old[4], duplicate=True) and packet(w)["review_id"] == self.ref
        assert len(self.trace) == 2 and not info(self.ref)["integrity"]["held"]
        passed("lost original receipt, exact retry before notice")

        # A prior resolution must be invalidated on this exact manual review.
        item = review("/" + self.ref)
        self.original_fields = item["disputed_fields"]
        assigned = decide(item, "assign", assignee="alice")
        assert decide(assigned, "resolve", resolution="referred")["status"] == "resolved"
        assert w.drain_one(self.lose) == "notice_pending"
        self.sent = self.trace[-1]
        assert self.sent[0].endswith("/review-conflict")
        self.notice = parse(self.sent[2])
        with w._tx() as db:
            entry, = db.execute("SELECT * FROM notices")
            assert entry["evidence"] == encode(variant("7"))
            assert entry["notice"] == self.sent[2] and entry["wire"] != old[2]
            assert parse(entry["wire"])["disputed_fields"][-2]["proposed"] == "DEMO-UNIT-7"
            assert self.notice == dict(kind="review_conflict", event_id=EVENT, review_id=self.ref,
                                       accepted_sha256=sha(old[2]), conflict_sha256=sha(entry["wire"]))
            self.due = entry["due"]
        assert packet(w)["evidence"] == encode(ORIGINAL)
        assert w.status(EVENT)["last_observed"] is None
        self.held = info(self.ref)
        assert self.held["revision"] == 4 and self.held["integrity"]["generation"] == 1
        assert self.held["integrity"]["held"] is True
        item = review("/" + self.ref)
        assert item["status"] == "open" and item["assignee"] is item["resolution"] is None
        assert item["disputed_fields"] == [] and item["call_id"] == "withheld"
        decide(item, "assign", expected=409, assignee="alice")
        passed("digest-only signal, lost response and same-review hold")

    def second(self):
        w = self.worker()
        assert w.status(EVENT)["delivery"] == "notice_pending"
        time.sleep(max(0, self.due - time.time() + .05))
        assert w.drain_one(self.post) == "core_held"
        replay = self.trace[-1]
        assert self.sent[2] == replay[2] and self.sent[1]["X-Ava-Signature"] != replay[1]["X-Ava-Signature"]
        assert self.held == info(self.ref) == w.status(EVENT)["last_observed"]
        assert submit(w, self.secret, variant("7")) == "core_held"
        assert submit(w, self.secret, ORIGINAL) == "core_held" and w.drain_one(self.post) == "idle"
        assert self.worker().status(EVENT)["last_observed"] == self.held
        passed("PG/API restart, SQLite reopen and idempotent notice retry")

        for changes in (dict(review_id=str(uuid4())), dict(event_id="foreign-event"),
                        dict(accepted_sha256=sha(b"invalid binding"))):
            notify(dict(self.notice, **changes), 404)
        notify(self.notice, 404, business="cedar")
        notify(self.notice, 401, role="alice")
        notify(dict(self.notice, conflict_sha256=self.notice["accepted_sha256"]), 422)
        _, h, raw = signed("harbour", key("hook", "cedar"), self.sent[2], time.time())
        assert _loopback(self.sent[0], h, raw)[0] == 401
        clear(self.ref, self.held, 401, actor="hook")
        assert info(self.ref) == self.held
        passed("wrong binding, equal fingerprints, role and tenant denied")

        # Only the lab's independent adjudicator clears. The Voice class has no bearer.
        cleared = clear(self.ref, self.held)
        assert cleared["integrity"]["held"] is False
        assert w.status(EVENT)["delivery"] == "core_held"  # historical, not current authority
        assert submit(w, self.secret, ORIGINAL) == "core_held"
        assert w.reconcile(EVENT)["last_observed"] is None
        time.sleep(max(0, int(replay[1]["X-Ava-Timestamp"]) + 1.05 - time.time()))
        assert w.drain_one(self.post) == "core_not_held"
        assert self.trace[-1][2] == self.sent[2] and w.status(EVENT)["last_observed"] == cleared
        assert review("/" + self.ref)["disputed_fields"] == self.original_fields
        assert review("/" + self.ref)["status"] == "open"
        passed("adjudicator only, explicit recheck observes false without auto-resolution")

        # Simulate an independent delivery worker unaware of the accepted event.
        peer = self.worker("independent")
        assert submit(peer, self.secret, variant("8")) == "queued"
        assert peer.drain_one(self.post) == "local_escalation"
        other = self.trace[-1]
        assert other[3] == 409 and other[0].endswith("/webhooks/review")
        assert peer.status(EVENT)["last_observed"] is None and peer.drain_one(self.post) == "idle"
        latest = info(self.ref)
        assert latest["integrity"]["held"] and latest["integrity"]["generation"] == 2
        assert latest["revision"] == cleared["revision"] + 1
        clear(self.ref, self.held, 409)
        assert submit(w, self.secret, variant("8")) == "notice_pending"
        assert w.drain_one(self.post) == "core_held"
        assert parse(self.trace[-1][2]) == dict(self.notice, conflict_sha256=sha(other[2]))
        assert info(self.ref) == w.status(EVENT)["last_observed"] == latest
        assert self.worker().status(EVENT)["last_observed"] == latest
        assert notify(self.notice) == latest
        path, headers, raw = signed("harbour", key("hook"), self.trace[0][2], time.time())
        assert self.post(path.removesuffix("viewing") + "review", headers, raw)[0] == 200
        assert self.trace[-1][4]["duplicate"] is True and info(self.ref) == latest
        passed("independent changed delivery 409, matching notice, stale clear and original replay")

        all_items = review("?status=all")["items"]
        assert len(all_items) == 2 and self.card in all_items
        manual, = [row for row in all_items if row["kind"] == "manual_review"]
        assert manual["review_id"] == self.ref and manual["appointment_id"] is manual["callback_id"] is None
        assert manual["confirmed"] is False and manual["integrity"] == latest["integrity"]
        assert not review("?status=all", business="cedar")["items"]
        entries = review("/" + self.ref + "/audit")["entries"]
        assert [a["action"] for a in entries] == [
            "created", "assign", "resolve", "integrity_hold", "integrity_clear", "integrity_hold"]
        assert domain() == self.before and not self.before["harbour", "confirmation_checks"]
        passed("one manual review, two distinct generations, original domain rows unchanged")

    def check_logs(self):
        rows = [json.loads(line) for line in (self.folder / "api.log").read_text().splitlines()]
        assert rows and all(set(r) == {"time","request_id","method","route","status","ms","error"}
                            and r["status"] < 500 for r in rows)
        logs = json.dumps(rows) + (self.folder / "database.log").read_text()
        for _, headers, body, _, _ in self.trace:
            self.canaries.extend([headers["X-Ava-Signature"], sha(body)])
        self.canaries.extend([self.card["review_id"], "DEMO-UNIT-", "disputed_fields",
                              "accepted_sha256", "conflict_sha256", "2032-02-04T15:30:00Z"])
        assert all(value not in logs for value in self.canaries + lab.secret_values())
        passed("redacted API and PG log canaries")


def exercise(folder):
    password = folder / "pw"
    password.write_text(os.environ["PGPASSWORD"] + "\n")
    lab.run("initdb", "--encoding=UTF8", "--locale=C", "--auth=scram-sha-256",
            "-U", "postgres", "--pwfile=" + str(password))
    password.unlink()
    with (folder / "pg/postgresql.conf").open("a") as conf:
        print(f"listen_addresses='127.0.0.1'\nunix_socket_directories=''\nport={lab.PORT}", file=conf)
        print("log_min_error_statement=panic\nlog_parameter_max_length_on_error=0", file=conf)
    gate = Gate(folder)
    with lab.database(folder):
        for name in ("bootstrap", "001", "002", "003", "004"):
            lab.migrate(name)
        with lab.api(folder):
            gate.first()
    with lab.database(folder), lab.api(folder):
        gate.second()
    gate.check_logs()


def main():
    if not __debug__ or os.geteuid() == 0 or sys.platform != "linux":
        raise SystemExit("Requires non-root Linux with assertions")
    assert " 17." in subprocess.check_output(["postgres", "--version"], text=True)
    os.chdir(ROOT / "core")
    for port in (lab.PORT, 8000):
        lab.available(port)
    with tempfile.TemporaryDirectory(prefix="ava-031-voice-", dir="/tmp") as tmp:
        folder = Path(tmp)
        env = {k: os.environ[k] for k in ("PATH", "LD_LIBRARY_PATH", "PYTHONTZPATH") if k in os.environ}
        env.update(PGHOST=lab.HOST, PGPORT=str(lab.PORT), PGDATA=str(folder / "pg"),
                   PGUSER="postgres", AVA_DB_HOST=lab.HOST, AVA_DB_PORT=str(lab.PORT),
                   AVA_DISPOSABLE_FIXTURES="yes")
        for name in ["PGPASSWORD", "AVA_DB_PASSWORD", "N8N_DB_PASSWORD"] + [
            t + "_" + role for t in ("HARBOUR", "CEDAR")
            for role in ("OWNER", "HOOK", "REVIEW_ALICE", "REVIEW_HOOK", "REVIEW_ADJUDICATOR")
        ]:
            env[name] = secrets.token_hex(32)
        with patch.dict(os.environ, env, clear=True):
            exercise(folder)
    assert not folder.exists()
    for port in (lab.PORT, 8000):
        lab.available(port)
    passed("private files removed and ports released")
    assert len(CHECKS) == 10
    print("HTTP and PG17: 10 passed, 0 failed, 0 skipped")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("FAIL", type(exc).__name__, [(Path(t.filename).name, t.lineno)
                                          for t in traceback.extract_tb(exc.__traceback__)])
        sys.exit(1)
