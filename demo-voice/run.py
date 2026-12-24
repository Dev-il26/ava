"""Private, in-process Voice exercise. No sockets, user configuration or provider."""
import argparse
import asyncio
import hashlib
import os
import secrets
import sys
import tempfile
import time
import traceback
from datetime import datetime
from pathlib import Path
from unittest.mock import patch
from uuid import NAMESPACE_URL, UUID, uuid5

HERE = Path(__file__).resolve().parent
IDS = ("clean-fixture", "provider-block", "correction", "manual-review-conflict", "callback-only")
PINS = {
    "voice/adapter.py": "00778f9b9edf370080b8b411e7d3446790fddf4d6637dd85e6eae1974b749415",
    "voice/intake_v02.py": "5f3d92aeeb48a2eab9845b6aced724543eebbbdafbfc0737b7fbf12bca5d4316",
    "core/app/__init__.py": "01ba4719c80b6fe911b091a7c05124b64eeece964e09c058ef8f9805daca546b",
    "core/app/config.py": "9478fe67f2b6207c0cbfb00dc28c676d457664b30af78774e4a37712ed659ea6",
    "core/app/security.py": "413b1e0a2676a9cd9549ec8a6f16a1fed048d27cda71ac3682dd8d5d2863a5cb",
    "core/app/models.py": "9000f2590e495e2383f63535754cb8301748b6f09f8f5b0ebee163bf15eea9f6",
}
if not __debug__:
    raise SystemExit("Assertions required. Remove -O.")
for file, digest in PINS.items():
    if hashlib.sha256((HERE.parent / file).read_bytes()).hexdigest() != digest:
        raise SystemExit("Pin mismatch: " + file)
sys.path[:0] = [str(HERE.parent / p) for p in ("voice", "core")]
from adapter import Rejected, encode, parse
from intake_v02 import Voice
from app import models, security
from starlette.requests import Request

MODELS = dict(viewing=models.Intake, callback=models.Callback,
              amendment=models.Amendment, reconcile=models.Reconcile)


async def verify(path, headers, body):
    async def receive():
        return dict(type="http.request", body=body, more_body=False)

    assert set(headers) == {"Content-Type", "X-Ava-Timestamp", "X-Ava-Signature"}
    scope = dict(type="http", method="POST", path=path,
                 headers=[(k.lower().encode(), v.encode()) for k, v in headers.items()])
    assert await security.signed_body("harbour", Request(scope, receive)) == body
    return MODELS[path.split("/")[-1]].model_validate_json(body)


def push(worker, envelope):
    reply = worker.receive("Bearer " + worker.bearer, encode(envelope))["results"]
    tool, = envelope["message"]["toolCallList"]
    result, = reply
    assert result["toolCallId"] == tool["id"]
    msg = parse(result["result"].encode())
    assert msg["confirmed"] is False and msg["showing"] == "unverified"
    assert msg["revision"] == tool["function"]["arguments"]["revision"]
    return msg


def exercise(sid, root):
    case = parse((HERE / "fixtures" / (sid + ".json")).read_bytes())
    cid = case["call_id"]
    assert case["id"] == sid and cid == "demo02-" + sid
    assert case["simulation_only"] is True and case["confirmed"] is False
    now = int(time.time())
    bearer = secrets.token_hex(32)

    def reopen():
        return Voice(root / "voice.sqlite", business="harbour", assistant="fictional-ava",
                     agent="agent-01", bearer=bearer, hook=os.environ["HARBOUR_HOOK"],
                     clock=lambda: now)

    def uid(label):
        return str(uuid5(NAMESPACE_URL, cid + "/" + label))

    def idle(*_):
        raise AssertionError("Unexpected dispatch")

    w = reopen()
    assert not w.queue()
    trace, before, previous_id = [], None, None
    assert len(case["events"]) == (2 if sid in ("correction", "manual-review-conflict") else 1)
    for step in case["events"]:
        env, exp = step["envelope"], step["voice"]
        args = env["message"]["toolCallList"][0]["function"]["arguments"]
        rev, route, eid = args["revision"], exp["route"], exp["event_id"]
        assert env["message"]["call"]["id"] == cid
        snapshot = w.queue()
        try:
            msg = push(w, env)
        except Rejected as exc:
            assert str(exc) == exp["receive"] == "revision_conflict"
            assert route is eid is None and not trace and snapshot[0]["delivery"] == "review"
            assert reopen().queue() == snapshot and w.drain_one(idle) == exp["drain"] == "idle"
            continue
        assert msg["intake"] == "stored" and msg["delivery"] == exp["receive"]
        row, = w.queue()
        assert row["confirmed"] is False and row["call_id"] == cid
        if route is None:
            assert row["delivery"] == "review" and not row["attempts"] and eid is None
            assert w.drain_one(idle) == exp["drain"] == "idle" and not trace
            assert reopen().queue() == [row]
            continue

        # Scripted replies only. No domain store, approval engine or provider.
        cb = route == "callback"
        record = dict(event_recorded=True, confirmed=False, status=exp["status"],
                      input_revision=rev, revision=exp["revision"],
                      appointment_id=None if cb else uid("appointment"),
                      approval_id=None if cb else uid("approval" + str(rev)),
                      callback_id=uid("callback") if cb else None)
        lost = []

        def send(path, headers, body):
            op = path.split("/")[-1]
            assert path == "/v1/harbour/webhooks/" + op
            cmd = asyncio.run(verify(path, headers, body))
            assert cmd.call_id == cid and cmd.source == "vapi-adapter"
            assert cmd.event_id == (previous_id if staging else eid)
            trace.append(op)
            if op == "reconcile":
                return 200, (before if staging else record).copy()
            assert not staging
            assert op == route and cmd.input_revision == rev
            assert cmd.buyer.full_name == args["name"]
            assert cmd.buyer.phone == "+1" + "".join(filter(str.isdigit, args["phone"]))
            if not cb:
                assert cmd.agent == "agent-01" and cmd.listing_ref == args["listing"]
                assert cmd.slots == list(map(datetime.fromisoformat, args["times"]))
            if op == "amendment":
                assert cmd.expected_revision == before["revision"]
                assert str(cmd.approval_id) == before["approval_id"] != record["approval_id"]
                assert str(cmd.appointment_id) == before["appointment_id"] == record["appointment_id"]
            reply = {k: v for k, v in record.items() if v is not None and k != "event_recorded"}
            if op == "viewing":
                reply.pop("input_revision")
                reply.update(customer_created=True, customer_id=uid("customer"))
            if sid == "correction" and op == "viewing":
                if not lost:
                    lost.append((body, headers["X-Ava-Signature"]))
                    raise TimeoutError("Synthetic lost reply")
                assert lost[0][0] == body and lost[0][1] != headers["X-Ava-Signature"]
            return 200, dict(reply, business="harbour", duplicate=bool(lost))

        staging = route == "amendment"
        if staging:
            assert row["reason"] == "correction_after_attempt" and w.drain_one(idle) == "idle"
            assert exp["stage"] == "reviewed_amendment" and before["status"] == "approved"
            assert before["revision"] == exp["base_revision"]
            n = len(trace)
            w.stage_amendment(send, cid, rev, exp["base_revision"], before["approval_id"])
            assert trace[n:] == ["reconcile"]
            staging = False
        if sid == "correction" and route == "viewing":
            assert w.drain_one(send) == "retry"
            w = reopen()
            now = w.queue()[0]["next_check"]
        assert w.drain_one(send) == exp["drain"] == "acknowledged"
        w = reopen()
        ack, = w.queue()
        assert ack["confirmed"] is False and ack["receipt"]["confirmed"] is False
        assert ack["receipt"]["duplicate"] is bool(lost)
        assert push(w, env)["intake"] == "duplicate" and w.drain_one(idle) == "idle"
        live = w.current(send, cid, rev)
        assert live["confirmed"] is False and all(live[k] == v for k, v in record.items())
        if cb:
            assert live["showing"] == "callback_review" and live["appointment_id"] is None
        # Project scripted readbacks only. No Desk action is executed here.
        for action in step["downstream_after"]:
            UUID(action["event_id"])
            models.Decision(action=action["action"], event_id=action["event_id"],
                            approval_id=record["approval_id"])
            record["status"] = action["status"]
            live = w.current(send, cid, rev)
            assert live["confirmed"] is False and live["status"] == record["status"]
            if live["status"] == "confirmed":
                assert live["showing"] == "manual_review"
        before, previous_id = record, eid
    if before is not None:
        assert before["status"] == case["downstream_expect"]["status"]
    return trace


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenario", choices=IDS, nargs="?")
    choice = parser.parse_args().scenario
    cases = [choice] if choice else IDS
    print("SIMULATION ONLY | signed Voice + Core validation | scripted receipts")
    failed = 0
    for sid in cases:
        keys = {t + "_" + role: secrets.token_hex(32)
                for t in ("HARBOUR", "CEDAR") for role in ("OWNER", "HOOK")}
        try:
            with tempfile.TemporaryDirectory() as root, patch.dict(os.environ, keys, clear=True):
                security.businesses.cache_clear()
                trace = exercise(sid, Path(root))
            print(f"PASS {sid} | signed={len(trace)} write_attempts={len(trace)-trace.count('reconcile')} "
                  f"reads={trace.count('reconcile')} confirmed=false")
        except Exception as exc:
            failed += 1
            print(f"FAIL {sid} | {type(exc).__name__} line {traceback.extract_tb(exc.__traceback__)[-1].lineno}")
        finally:
            security.businesses.cache_clear()
    print(f"Voice: {len(cases)-failed} passed, {failed} failed, {len(IDS)-len(cases)} not run")
    print("NOT RUN here: Core writes, PostgreSQL, Desk, provider checks, live traffic")
    return int(bool(failed))


if __name__ == "__main__":
    sys.exit(main())
