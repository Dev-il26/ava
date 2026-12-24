"""Run only this Voice exercise, with Core's disposable PG and API helpers."""
import hashlib
import json
import os
import secrets
import subprocess
import sys
import tempfile
import time
import traceback
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from pathlib import Path
from threading import Barrier
from unittest.mock import patch

VOICE = Path(__file__).resolve().parent
ROOT = VOICE.parent
sys.path.insert(0, str(ROOT / "core"))
from adapter import Rejected, encode, parse, signed
from review_v03 import ReviewHandoff, _loopback
from app.database import session
from app.review_contract import ExceptionIntake
from tests import review_lab as lab
from tests.client import act, get, opener, send, viewing
from tests.test_reviews import decide, key, review

FIXTURES = VOICE / "handoff_v03" / "cases.json"
CASES = {c["id"]: c for c in parse(FIXTURES.read_bytes())["cases"]}
REASONS = {
    "ambiguous-address": "ambiguous_details",
    "mixed-callback-viewing": "mixed_intent",
    "competing-correction": "revision_conflict",
    "repeat-reconnect": "delivery_uncertain",
    "post-approval-change": "correction_after_attempt",
}


def evidence(case):
    return encode({k: case[k] for k in ("source", "current", "observations", "disputed", "base")
                   if k in case})


def packet(worker):
    with worker._tx() as db:
        row, = db.execute("SELECT * FROM outbox")
        return dict(row)


def domain():
    """Compare full source records, approvals and downstream side effects."""
    result = {}
    for business in ("harbour", "cedar"):
        with session(business, readonly=True) as db:
            for table in ("calls", "appointments", "approval_requests", "events", "customers",
                          "tasks", "follow_ups", "audit_history", "callback_requests",
                          "confirmation_checks"):
                result[business, table] = db.execute(
                    f"SELECT * FROM {table} ORDER BY 1,2").fetchall()
    return result


def inspect_case(case, worker, ref):
    row = packet(worker)
    assert row["evidence"] == evidence(case)
    body = parse(row["body"])
    ExceptionIntake.model_validate(body, strict=True)
    assert body["call_id"] == case["source"]["call"]
    assert body["event_id"] == row["event"] == case["source"]["delivery"]
    assert body["reason"] == REASONS[case["id"]]
    detail = review("/" + ref)
    assert detail["kind"] == "manual_review" and detail["status"] == "open"
    assert all(detail[k] is None for k in ("appointment_id", "callback_id", "buyer", "source_status"))
    for field in ("disputed_fields", "input_revision", "call_id", "reason"):
        assert detail[field] == body[field]
    assert detail["input_revision"] == max(v["input_revision"] for v in case["observations"])
    # Check the original fixture values independently of the adapter.
    entries = iter(detail["disputed_fields"])
    for variant in case["observations"]:
        label = next(entries)
        assert label["field"] == "other"
        assert label["original"].startswith("current r" + str(case["current"]["input_revision"]))
        assert label["proposed"].startswith(variant["id"] + " r" + str(variant["input_revision"]))
        for name in case["disputed"]:
            pair = next(entries)
            assert pair["field"] == {"priority": "intent", "prior_call": "identity",
                                     "building": "other"}.get(name, name)
            for side, values in (("original", case["current"]), ("proposed", variant["fields"])):
                value = values[name]
                if isinstance(value, list):
                    value = ", ".join(value)
                elif name == "building" and value is not None:
                    value = "building " + value
                assert pair[side] == value
    assert next(entries, None) is None
    assert len(review("/" + ref + "/audit")["entries"]) == 1
    return detail


class Checks:
    def __init__(self, folder):
        self.folder = folder
        self.secret = secrets.token_hex(32)
        self.canaries = [self.secret]
        self.wire = []

    def worker(self, name, hook=None):
        return ReviewHandoff(self.folder / name, tenant="harbour", principal="lab-a",
                             source_key=self.secret, review_hook=hook or key("hook"))

    def admit(self, w, case, expected="queued"):
        answer = w.receive("lab-a", "harbour", self.secret, evidence(case))
        assert answer["delivery"] == expected and answer["confirmed"] is False

    def post(self, path, headers, body):
        assert path == "/v1/harbour/webhooks/review"
        assert set(headers) == {"Content-Type", "X-Ava-Timestamp", "X-Ava-Signature"}
        code, raw = _loopback(path, headers, body)
        if code == 200:
            assert parse(raw)["confirmed"] is False
        self.wire.append((headers, body, code, parse(raw)))
        return code, raw

    def seed(self):
        with opener.open("http://127.0.0.1:8000/openapi.json", timeout=5) as r:
            spec = json.load(r)
        contract = json.loads((ROOT / "docs/Ava-Core-v0.3-review.openapi.json").read_bytes())
        for path, ops in contract["paths"].items():
            assert spec["paths"][path] == ops
        for name, schema in contract["components"]["schemas"].items():
            assert spec["components"]["schemas"][name] == schema
        with session("harbour", readonly=True) as db:
            assert db.execute("SELECT max(version) AS v FROM schema_migrations").fetchone()["v"] == 3
        assert not review()["items"]
        for case in CASES.values():
            if "base" not in case:
                continue
            data = dict(viewing(), call_id=case["source"]["call"], source="vapi-adapter",
                        **case["current"])
            result = send(data)
            assert result["confirmed"] is False
            if case["base"]["status"] == "approved":
                result = act(result, "approve")
                assert result["confirmed"] is False
            actual = get(result["appointment_id"])
            assert actual["status"] == case["base"]["status"]
            self.canaries.extend([*data["buyer"].values(), data["event_id"], result["appointment_id"],
                                  result["approval_id"]])
        self.baseline = domain()
        assert len(self.baseline["harbour", "appointments"]) == 2
        self.cards = review()["items"]
        print("PASS migration 003, contract, two synthetic control appointments", flush=True)

    def denied(self):
        case = CASES["unauthorized-source"]
        w = self.worker("denied")
        for principal, tenant, secret, raw in [
            ("lab-b", "harbour", self.secret, evidence(case)),
            ("lab-a", "cedar", self.secret, b"invalid"),
            ("lab-a", "harbour", secrets.token_hex(32), b"invalid"),
            ("lab-a", "harbour", self.secret, evidence(case)),
        ]:
            try:
                w.receive(principal, tenant, secret, raw)
            except Rejected as exc:
                assert str(exc) == "unauthorized"
            else:
                raise AssertionError
        assert w.counts() == {} and w.drain_one() == "idle"
        # Separate HTTP negative controls. No rejected source is forwarded by Voice.
        sample = encode(dict(source="voice", synthetic=True, input_revision=1,
                             call_id=case["source"]["call"], event_id=case["source"]["delivery"],
                             reason="ambiguous_details",
                             disputed_fields=[dict(field="unit", original=None, proposed="B")]))
        for tenant, hook in (("harbour", key("hook", "cedar")), ("cedar", key("hook")),
                             ("harbour", os.environ["HARBOUR_HOOK"])):
            _, headers, _ = signed(tenant, hook, sample, time.time())
            assert _loopback(f"/v1/{tenant}/webhooks/review", headers, sample)[0] == 401
        path = "/v1/harbour/webhooks/review"
        assert _loopback(path, {"Content-Type": "application/json"}, sample)[0] == 401
        _, headers, _ = signed("harbour", key("hook"), sample, time.time())
        assert _loopback(path, headers, b'{"source":"local"}')[0] == 401
        bad_source = encode(dict(parse(sample), source="local"))
        _, headers, _ = signed("harbour", key("hook"), bad_source, time.time())
        assert _loopback(path, headers, bad_source)[0] == 422
        # A valid review secret has no viewing authority, even with a valid command.
        offer = encode(viewing())
        _, headers, _ = signed("harbour", key("hook"), offer, time.time())
        assert _loopback("/v1/harbour/webhooks/viewing", headers, offer)[0] == 401
        assert review()["items"] == self.cards and not review(business="cedar")["items"]
        assert domain() == self.baseline
        print("PASS unauthorized-source, no stored input or reviews, HTTP scope denied", flush=True)

    def first(self):
        self.seed()
        self.denied()
        for name in REASONS:
            if name == "repeat-reconnect":
                continue
            case = CASES[name]
            w = self.worker(name)
            self.admit(w, case)
            self.admit(w, case)
            if name == "mixed-callback-viewing":
                peer = self.worker("parallel")
                self.admit(peer, case)
                barrier = Barrier(2)

                def race(path, h, b):
                    barrier.wait(5)
                    return self.post(path, h, b)

                with ThreadPoolExecutor(2) as pool:
                    assert list(pool.map(lambda v: v.drain_one(race), (w, peer))) == ["acknowledged"] * 2
                assert sorted(t[3]["duplicate"] for t in self.wire[-2:]) == [False, True]
                assert packet(w)["review_id"] == packet(peer)["review_id"]
            else:
                assert w.drain_one(self.post) == "acknowledged"
            w = self.worker(name)
            self.admit(w, case, "acknowledged")
            assert w.drain_one() == "idle"
            ref = packet(w)["review_id"]
            inspect_case(case, w, ref)
            assert domain() == self.baseline
            print("PASS", name, flush=True)
        assert len(review()["items"]) == 6
        case = CASES["repeat-reconnect"]
        w = self.worker("reconnect")
        self.admit(w, case)

        def lost(path, headers, body):
            code, data = self.post(path, headers, body)
            assert code == 200 and parse(data)["duplicate"] is False
            raise TimeoutError

        assert w.drain_one(lost) == "retry"
        self.lost = self.wire[-1]
        self.ref = self.lost[3]["review_id"]
        detail = inspect_case(case, w, self.ref)
        assigned = decide(detail, "assign", assignee="alice")
        resolved = decide(assigned, "resolve", resolution="referred")
        assert resolved["status"] == "resolved"
        self.before = review("?status=all")
        self.history = review("/" + self.ref + "/audit")
        self.detail = review("/" + self.ref)
        assert len(self.history["entries"]) == 3
        print("PASS lost reply after commit, resolved before retry", flush=True)

    def second(self):
        case = CASES["repeat-reconnect"]
        w = self.worker("reconnect")
        self.admit(w, case, "retry")
        time.sleep(max(0, packet(w)["due"] - time.time() + .05))
        assert w.drain_one(self.post) == "acknowledged"
        old, new = self.lost, self.wire[-1]
        assert old[1] == new[1] == packet(w)["body"]
        assert old[0]["X-Ava-Signature"] != new[0]["X-Ava-Signature"]
        assert new[3] == dict(old[3], duplicate=True) and packet(w)["review_id"] == self.ref
        self.admit(w, case, "acknowledged")
        assert w.drain_one() == "idle"
        # A separate recovered copy may also replay the exact committed body.
        peer = self.worker("replay")
        self.admit(peer, case)
        assert peer.drain_one(self.post) == "acknowledged" and self.wire[-1][3] == new[3]
        assert review("/" + self.ref) == self.detail
        assert review("/" + self.ref + "/audit") == self.history
        print("PASS repeat-reconnect, restart, fresh signature, resolved replay unchanged", flush=True)

        original = CASES["competing-correction"]
        changed = deepcopy(original)
        changed["observations"][1]["fields"]["slots"] = ["2032-02-08T15:00:00Z"]
        loser = self.worker("loser")
        self.admit(loser, changed)
        assert loser.drain_one(self.post) == "hold_conflict" and self.wire[-1][2] == 409
        rejected = packet(loser)
        winner = self.worker("competing-correction")
        prior = packet(winner)
        assert rejected["event"] == prior["event"] and rejected["body"] != prior["body"]
        self.admit(winner, changed, "hold_conflict")
        assert packet(winner)["body"] == prior["body"]
        assert packet(winner)["evidence"] == evidence(original)
        with winner._tx() as db:
            assert db.execute("SELECT evidence FROM conflicts").fetchone()[0] == evidence(changed)
        assert self.worker("loser").drain_one() == winner.drain_one() == "idle"
        inspect_case(original, winner, prior["review_id"])
        print("PASS changed body HTTP 409, preserved competing proposals, no replacement event")
        assert review("?status=all") == self.before
        assert not review("?status=all", business="cedar")["items"]
        review("/" + self.ref, business="cedar", expected=404)
        manual = [x for x in self.before["items"] if x["kind"] == "manual_review"]
        assert len(manual) == 5 and len({x["review_id"] for x in manual}) == 5
        assert all(x["confirmed"] is False and x["appointment_id"] is x["callback_id"] is None
                   for x in manual)
        assert all(x in self.before["items"] for x in self.cards)
        assert domain() == self.baseline
        for t in ("harbour", "cedar"):
            assert not self.baseline[t, "confirmation_checks"] and not self.baseline[t, "callback_requests"]
        self.canaries.extend(x["review_id"] for x in self.before["items"])
        print("PASS five distinct manual reviews, zero domain changes, confirmed=false")

    def logs(self):
        raw = (self.folder / "api.log").read_text()
        lines = [json.loads(line) for line in raw.splitlines()]
        assert lines and all(set(row) == {"time", "request_id", "method", "route", "status", "ms", "error"}
                             and row["status"] < 500 for row in lines)
        logs = raw + (self.folder / "database.log").read_text()
        for h, body, _, _ in self.wire:
            assert body.decode() not in logs and "disputed_fields" not in logs
            self.canaries.append(h["X-Ava-Signature"])
            for pair in parse(body)["disputed_fields"]:
                self.canaries.extend(v for v in (pair["original"], pair["proposed"]) if v and len(v) >= 6)
        for c in CASES.values():
            self.canaries.extend([c["source"]["call"], c["source"]["delivery"]])
        # The static seed route ends in the same word as one intent value.
        # Only allow the exact route template, never arbitrary URLs or bodies.
        allowed = {"/v1/{business}/" + suffix for suffix in (
            "webhooks/viewing", "webhooks/review", "reviews", "reviews/{review_id}",
            "reviews/{review_id}/audit", "reviews/{review_id}/actions",
            "appointments/{appointment}", "appointments/{appointment}/actions")}
        assert all(row["route"] in allowed | {"unmatched", "/openapi.json"} for row in lines)
        for row in lines:
            if row["route"] == "/v1/{business}/webhooks/viewing":
                row["route"] = ""
        scrubbed = json.dumps(lines) + (self.folder / "database.log").read_text()
        assert all(s not in scrubbed for s in self.canaries + lab.secret_values())
        print("PASS redacted API and PostgreSQL log checks")


def run(folder):
    pw = folder / "bootstrap"
    pw.write_text(os.environ["PGPASSWORD"] + "\n")
    lab.run("initdb", "--encoding=UTF8", "--locale=C", "--auth=scram-sha-256",
            "-U", "postgres", "--pwfile=" + str(pw))
    pw.unlink()
    with (folder / "pg/postgresql.conf").open("a") as f:
        print(f"listen_addresses='127.0.0.1'\nunix_socket_directories=''\nport={lab.PORT}", file=f)
        print("log_min_error_statement=panic\nlog_parameter_max_length_on_error=0", file=f)
    runner = Checks(folder)
    with lab.database(folder):
        for name in ("bootstrap", "001", "002", "003"):
            lab.migrate(name)
        with lab.api(folder):
            runner.first()
    with lab.database(folder), lab.api(folder):
        runner.second()
    runner.logs()


def main():
    if not __debug__ or os.geteuid() == 0 or not sys.platform.startswith("linux"):
        raise SystemExit("Requires non-root Linux with assertions enabled")
    assert hashlib.sha256(FIXTURES.read_bytes()).hexdigest() == (
        "52f0fb99a7a7e61948c5a0ebbb79a5a16817806d9b13e6b99396c851a5d0ee67")
    assert " 17." in subprocess.check_output(["postgres", "--version"], text=True)
    os.chdir(ROOT / "core")
    for port in (lab.PORT, 8000):
        lab.available(port)
    with tempfile.TemporaryDirectory(prefix="ava-voice-review-", dir="/tmp") as tmp:
        folder = Path(tmp)
        env = {k: os.environ[k] for k in ("PATH", "LD_LIBRARY_PATH", "PYTHONTZPATH") if k in os.environ}
        env.update(PGHOST=lab.HOST, PGPORT=str(lab.PORT), PGDATA=str(folder / "pg"),
                   PGUSER="postgres", AVA_DB_HOST=lab.HOST, AVA_DB_PORT=str(lab.PORT),
                   AVA_DISPOSABLE_FIXTURES="yes")
        for k in ["PGPASSWORD", "AVA_DB_PASSWORD", "N8N_DB_PASSWORD"] + [
            t + "_" + role for t in ("HARBOUR", "CEDAR")
            for role in ("OWNER", "HOOK", "REVIEW_ALICE", "REVIEW_HOOK")
        ]:
            env[k] = secrets.token_hex(32)
        with patch.dict(os.environ, env, clear=True):
            run(folder)
    assert not folder.exists()
    for port in (lab.PORT, 8000):
        lab.available(port)
    print("PASS cluster removed, ports released. Voice 6/6")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("FAIL", type(exc).__name__, [(Path(t.filename).name, t.lineno)
                                          for t in traceback.extract_tb(exc.__traceback__)])
        sys.exit(1)
