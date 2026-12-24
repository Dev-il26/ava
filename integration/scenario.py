"""Acceptance checks across the pinned Voice, Core and Showing Desk."""

import hashlib
import json
import secrets
import sqlite3
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from threading import Barrier
from uuid import uuid4

from adapter import Rejected, encode, parse, signed
from intake_v02 import Voice
from offline import CONFIG, fixture

CALL = "lab-view"
CB = "lab-callback"
H = "harbour"
C = "cedar"


def tag(value):
    return hashlib.sha256(str(value).encode()).hexdigest()[:12]


def exercise(lab, http, gate):
    sql = lab.sql
    bearer = secrets.token_hex(32)

    def worker(name, tenant=H):
        return Voice(
            lab.root / name,
            **dict(
                CONFIG,
                bearer=bearer,
                business=tenant,
                hook=lab.keys[tenant.upper() + "_HOOK"],
            ),
        )

    def push(w, kind="view", cid=CALL, **updates):
        msg = parse(fixture(kind))
        msg["message"]["call"]["id"] = cid
        tool = msg["message"]["toolCallList"][0]
        tool["id"] = str(uuid4())
        tool["function"]["arguments"].update(updates)
        response = w.receive("Bearer " + bearer, encode(msg))
        data = json.loads(response["results"][0]["result"])
        assert data["confirmed"] is False and data["showing"] == "unverified"
        return data["delivery"]

    def send(path, headers, body):
        assert path.startswith(("/v1/harbour/webhooks/", "/v1/cedar/webhooks/"))
        assert not any(k.lower() == "authorization" for k in headers)
        return http(8000, path, body, headers)

    def owner(path, body=None, tenant=H, expected=200, credential=None):
        key = lab.keys[(credential or tenant).upper() + "_OWNER"]
        status, data = http(
            8000, "/v1/" + tenant + "/" + path, body, {"Authorization": "Bearer " + key}
        )
        assert status == expected
        if status == 200:
            assert data["confirmed"] is False
        return data

    def desk(path, body=None, expected=200):
        status, data = http(
            8784,
            "/desk/" + path,
            body,
            {"X-AVA-Desk": "lab-v3", "Origin": "http://127.0.0.1:8784"},
        )
        assert status == expected and data["confirmed"] is False
        return data

    def action(view, kind, expected=200, event=None):
        body = {k: view[k] for k in ("approval_id", "revision", "input_revision")}
        return desk(
            "appointments/" + view["id"] + "/actions",
            dict(body, event_id=event or str(uuid4()), action=kind),
            expected,
        )

    def count(table):
        assert table in (
            "appointments",
            "confirmation_checks",
            "events",
            "calls",
            "callback_requests",
            "audit_history",
        )
        return sql(
            "SELECT count(*) AS n FROM " + table + " WHERE business_id='harbour'"
        )[0]["n"]

    def verify(w, rev, state):
        remote = w.current(send, CALL, 2)
        assert remote["event_recorded"] and remote["confirmed"] is False
        assert remote["appointment_id"] == aid and remote["status"] == state
        raw = owner("appointments/" + aid)
        view = desk("appointments/" + aid)
        assert (
            raw["call"]["external_id"] == CALL
            and raw["call"]["source"] == "vapi-adapter"
        )
        assert raw["id"] == view["id"] == aid
        assert raw["revision"] == remote["revision"] == view["revision"] == rev
        assert (
            raw["call"]["input_revision"]
            == remote["input_revision"]
            == view["input_revision"]
        )
        assert (
            raw["approvals"][-1]["id"] == remote["approval_id"] == view["approval_id"]
        )
        assert raw["status"] == view["status"] == state
        assert all(view[k] == raw[k] for k in ("agent", "listing_ref", "starts_at"))
        rows = sql(
            """SELECT a.id,a.listing_ref,a.agent,a.starts_at,a.revision,a.status,
                   k.input_revision,r.id AS approval_id FROM appointments a
                   JOIN calls k ON (k.business_id,k.id)=(a.business_id,a.call_id)
                   JOIN approval_requests r ON (a.business_id,a.id,a.revision,a.starts_at)=
                   (r.business_id,r.appointment_id,r.revision,r.starts_at)
                   WHERE a.business_id='harbour' AND k.external_id=%s""",
            (CALL,),
        )
        (row,) = rows
        assert str(row["id"]) == aid and str(row["approval_id"]) == view["approval_id"]
        assert row["starts_at"] == datetime.fromisoformat(view["starts_at"])
        assert all(
            row[k] == view[k]
            for k in ("agent", "listing_ref", "status", "revision", "input_revision")
        )
        queued = [i["id"] for i in desk("queue")["items"]]
        assert queued == ([aid] if state in ("pending_approval", "approved") else [])
        assert count("appointments") == 1
        return view

    def isolation():
        owner("appointments/" + aid, tenant=C, expected=404)
        owner("appointments/" + aid, credential=C, expected=401)
        owner(
            "appointments/" + aid + "/actions",
            dict(
                approval_id=first["approval_id"], event_id=str(uuid4()), action="cancel"
            ),
            tenant=C,
            expected=404,
        )
        assert not sql("SELECT id FROM appointments WHERE id=%s", (aid,), tenant=C)
        assert not sql(
            "SELECT approval_id FROM confirmation_checks WHERE appointment_id=%s",
            (aid,),
            tenant=C,
        )
        probe = encode(
            dict(
                kind="reconcile",
                call_id=CALL,
                event_id="vapi:" + CALL,
                source="vapi-adapter",
            )
        )
        path, h, b = signed(C, lab.keys["CEDAR_HOOK"], probe, time.time())
        path = path.replace("viewing", "reconcile")
        assert send(path, h, b)[0] == 404 and send(path.replace(C, H), h, b)[0] == 401
        edit = encode(
            dict(
                parse(b1),
                event_id="denied-edit",
                appointment_id=aid,
                expected_revision=1,
                approval_id=first["approval_id"],
                input_revision=99,
            )
        )
        url, headers, raw = signed(C, lab.keys["CEDAR_HOOK"], edit, time.time())
        url = url.replace("/viewing", "/amendment")
        assert send(url, headers, raw)[0] == 404
        assert send(url.replace(C, H), headers, raw)[0] == 401
        assert not sql("SELECT FROM events WHERE event_id='denied-edit'")
        # The bridge must not accept tenant selection, even with valid card fields.
        card = desk("appointments/" + aid)
        attempt = dict(
            event_id=str(uuid4()),
            action="cancel",
            tenant=C,
            **{k: card[k] for k in ("revision", "approval_id", "input_revision")},
        )
        desk("appointments/" + aid + "/actions", attempt, 422)
        assert (
            http(
                8784,
                "/desk/queue",
                headers={"Origin": "http://localhost:8784", "X-AVA-Desk": "lab-v3"},
            )[0]
            == 403
        )

    gate(2)
    w = worker("primary.db")
    assert push(w, cid="mixed") == "review" and w.drain_one(send) == "idle"
    assert count("events") == 0
    assert push(w, callback=False) == "queued"
    attempts = []

    def lost(p, h, b):
        code, data = send(p, h, b)
        if p.endswith("/viewing"):
            assert code == 200 and data["confirmed"] is False
            attempts.append((p, h, b, data))
            if len(attempts) == 1:
                raise TimeoutError("Discarded committed reply")
        return code, data

    assert w.drain_one(lost) == "retry" and count("appointments") == 1
    due = next(x["next_check"] for x in w.queue() if x["call_id"] == CALL)
    time.sleep(max(0, due - time.time() + 0.1))
    w = worker("primary.db")
    assert w.drain_one(lost) == "acknowledged"
    (p1, h1, b1, first), (p2, h2, b2, again) = attempts
    aid = first["appointment_id"]
    assert (p1, b1) == (p2, b2) and h1["X-Ava-Signature"] != h2["X-Ava-Signature"]
    assert first["duplicate"] is False and again == dict(first, duplicate=True)
    assert push(w, callback=False) == "acknowledged" and w.drain_one(send) == "idle"
    assert count("appointments") == count("events") == count("audit_history") == 1
    assert len(sql("SELECT FROM appointments")) == 1
    gate(
        2,
        f"discarded reply, exact body, fresh signature, duplicate=true, one appointment A={tag(aid)}",
    )
    gate(1)
    a = verify(w, 1, "pending_approval")
    assert a["input_revision"] == 2 and first["approval_id"] == a["approval_id"]
    version = lab.browser(a)
    gate(
        1,
        f"Chromium {version} queue and rendered card matched Voice, Desk, Core and SQL A={tag(aid)} r1 approval={tag(a['approval_id'])}",
    )
    gate(10)
    isolation()
    gate(3)
    assert action(a, "approve")["detail"]["status"] == "approved"
    assert push(w, "correction") == "review"
    w.stage_amendment(send, CALL, 3, 1, a["approval_id"])
    assert w.drain_one(send) == "acknowledged"
    b = verify(w, 2, "pending_approval")
    assert b["input_revision"] == 3 and b["approval_id"] != a["approval_id"]
    assert b["listing_ref"] == "DEMO-UNIT-4" and b["starts_at"] != a["starts_at"]
    assert action(a, "confirm", 409)["detail"] == b
    assert [v["status"] for v in owner("appointments/" + aid)["approvals"]] == [
        "superseded",
        "pending",
    ]
    gate(
        3,
        f"approved r1 -> r2 input 3 same A, changed property/time, superseded approval, stale card 409, new approval={tag(b['approval_id'])}",
    )
    gate(4)
    with sqlite3.connect(w.path) as src, sqlite3.connect(lab.root / "peer") as dst:
        src.backup(dst)
    contenders = [w, worker("peer")]
    for i, v in enumerate(contenders, 4):
        assert (
            push(v, revision=i, callback=False, listing="DEMO-UNIT-" + str(i + 2))
            == "review"
        )
        v.stage_amendment(send, CALL, i, 2, b["approval_id"])
    barrier = Barrier(2)
    race_results = []

    def race(p, h, body):
        if p.endswith("/amendment"):
            barrier.wait(5)
        status, data = send(p, h, body)
        if p.endswith("/amendment"):
            race_results.append((status, body))
        return status, data

    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(lambda v: v.drain_one(race), contenders))
    assert sorted(x[0] for x in race_results) == [200, 409] and sorted(results) == [
        "acknowledged",
        "review",
    ]
    winner = results.index("acknowledged")
    w, loser = contenders[winner], contenders[1 - winner]
    assert next(x for x in loser.queue() if x["call_id"] == CALL)["receipt"]["disputed"]
    assert loser.drain_one(send) == "idle"
    latest = verify(w, 3, "pending_approval")
    assert latest["input_revision"] == winner + 4 and latest[
        "listing_ref"
    ] == "DEMO-UNIT-" + str(winner + 6)
    assert latest["approval_id"] != b["approval_id"] and count("audit_history") == 4
    gate(
        4,
        f"simultaneous full Voice amendments at r2: 200 + 409, loser held for review, one r3 input {winner + 4} approval={tag(latest['approval_id'])}",
    )
    gate(5)
    approved = action(latest, "approve")["detail"]
    assert approved["status"] == "approved" and approved["owner_deadline"]
    # Controlled temporal fixture. This is the only direct domain write by the test.
    changed = sql(
        """UPDATE approval_requests SET decided_at=clock_timestamp()-interval '31 minutes'
        WHERE business_id='harbour' AND id=%s AND appointment_id=%s AND revision=3
        AND status='approved' RETURNING id""",
        (approved["approval_id"], aid),
    )
    assert len(changed) == 1
    expired = action(approved, "confirm", 409)
    assert expired["reason"] == "Approval expired" and count("confirmation_checks") == 0
    assert datetime.fromisoformat(expired["detail"]["owner_deadline"]) < datetime.now(
        UTC
    )
    fresh = action(approved, "refresh")["detail"]
    assert fresh == verify(w, 4, "pending_approval")
    assert (
        fresh["approval_id"] != approved["approval_id"]
        and fresh["starts_at"] == approved["starts_at"]
    )
    assert action(approved, "approve", 409)["detail"] == fresh
    final = action(fresh, "approve")["detail"]
    assert final == verify(w, 4, "approved")
    assert datetime.fromisoformat(final["owner_deadline"]) > datetime.now(UTC)
    gate(
        5,
        f"aged owner decision blocked 409, refresh same time r4 approval={tag(final['approval_id'])}, new owner approval",
    )
    gate(6)
    n = count("audit_history")
    denied = action(final, "confirm", 409)
    assert denied["error"] == "provider_verification_required"
    assert denied["checks"] == {
        "realtor_calendar": "unconfigured",
        "listing_side": "unconfigured",
    }
    assert (
        denied["detail"] == final
        and count("confirmation_checks") == 0
        and count("audit_history") == n
    )
    gate(
        6,
        "Desk HTTP 409, both provider roles unconfigured, no proof or confirmation audit",
    )
    gate(9)
    assert push(w, "callback", CB) == "queued" and w.drain_one(send) == "acknowledged"
    cb = w.current(send, CB, 1)
    assert (
        cb["status"] == "pending_review"
        and cb["appointment_id"] is None
        and cb["confirmed"] is False
    )
    cbid = cb["callback_id"]
    assert owner("callbacks/" + cbid)["call_id"] == CB
    assert (
        count("callback_requests") == 1
        and count("appointments") == 1
        and count("calls") == 2
    )
    assert [v["id"] for v in desk("queue")["items"]] == [aid]
    print(
        "CHECKPOINT callback queued, combined intent held locally, waiting for restart",
        flush=True,
    )
    gate(10)
    # Same external callback and event IDs are accepted under a different tenant.
    cedar = worker("cedar.db", C)
    assert (
        push(cedar, "callback", CB) == "queued"
        and cedar.drain_one(send) == "acknowledged"
    )
    other = cedar.current(send, CB, 1)
    assert other["callback_id"] != cbid

    def boundaries():
        isolation()
        owner("callbacks/" + cbid, tenant=C, expected=404)
        owner("callbacks/" + other["callback_id"], expected=404)
        assert not sql("SELECT FROM callback_requests WHERE id=%s", (cbid,), tenant=C)
        assert not sql(
            "SELECT FROM callback_requests WHERE id=%s",
            (other["callback_id"],),
            tenant=H,
        )
        assert worker("cedar.db", C).current(send, CB, 1) == other
        assert not sql(
            "SELECT FROM audit_history WHERE appointment_id=%s", (aid,), tenant=C
        )

    boundaries()
    gate(7)
    lab.stop(lab.api)
    lab.start_api(True)
    assert final == verify(w, 4, "approved")
    event = str(uuid4())
    successful = action(final, "confirm", event=event)
    assert not successful["duplicate"] and successful["confirmed"] is False
    simulated = verify(w, 4, "confirmed")
    assert successful["detail"] == simulated and lab.browser(simulated) == version
    assert action(final, "confirm", event=event)["duplicate"] is True
    assert w.current(send, CALL, 2)["showing"] == "manual_review"
    assert count("confirmation_checks") == 1
    (proof,) = sql(
        "SELECT * FROM confirmation_checks WHERE business_id='harbour' AND appointment_id=%s",
        (aid,),
    )
    assert str(proof["approval_id"]) == final["approval_id"] and proof["revision"] == 4
    assert (
        proof["agent"] == final["agent"]
        and proof["listing_ref"] == final["listing_ref"]
    )
    assert proof["starts_at"] == datetime.fromisoformat(final["starts_at"])
    assert proof["ends_at"] - proof["starts_at"] == timedelta(minutes=30)
    assert (
        proof["verified_at"]
        < proof["expires_at"]
        <= datetime.fromisoformat(final["owner_deadline"])
    )
    assert set(proof["proofs"]) == {"realtor_calendar", "listing_side"}
    assert proof["proofs"]["realtor_calendar"]["travel_verified"] is True
    for role, decision in [
        ("realtor_calendar", "available"),
        ("listing_side", "approved"),
    ]:
        r = proof["proofs"][role]
        assert (
            r["account"] == "fictional-" + role
            and r["verification_id"]
            and r["decision"] == decision
        )
        assert (
            datetime.fromisoformat(r["checked_at"])
            <= proof["verified_at"]
            < proof["expires_at"]
            <= datetime.fromisoformat(r["valid_until"])
        )
    assert push(w, revision=6, callback=False, listing="DEMO-UNIT-10") == "review"
    try:
        w.stage_amendment(send, CALL, 6, 4, final["approval_id"])
    except Rejected:
        pass
    else:
        raise AssertionError("Unreviewed post-simulation edit")
    assert w.drain_one(send) == "idle"
    assert {x["call_id"] for x in w.queue() if x["delivery"] == "review"} == {
        "mixed",
        CALL,
    }
    illegal = {
        "selection": {
            "day": "2032-02-06",
            "start": "14:00",
            "listing": "FIC-HAM-100",
            "realtor": "r1",
            "buyer": "b1",
        },
        "event_id": str(uuid4()),
        **{k: final[k] for k in ("approval_id", "revision", "input_revision")},
    }
    assert (
        desk("appointments/" + aid + "/amendment", illegal, 409)["detail"] == simulated
    )
    assert simulated == verify(w, 4, "confirmed")
    gate(
        7,
        f"r4 approval={tag(final['approval_id'])} two matching proofs + travel, simulation only in Chromium, confirmed=false, later correction held",
    )
    gate(10)
    boundaries()
    gate(8)
    cancelled = action(simulated, "cancel")["detail"]
    assert cancelled == verify(w, 4, "cancelled")
    historic = owner("appointments/" + aid)
    n = count("audit_history")
    assert [r["action"] for r in historic["history"]] == [
        "requested",
        "approve",
        "amend",
        "amend",
        "approve",
        "refresh",
        "approve",
        "confirm",
        "cancel",
    ]
    lab.restart()
    lab.start_api(False)
    w = worker(w.path.name)
    assert cancelled == verify(w, 4, "cancelled") and lab.browser(cancelled) == version
    assert {x["call_id"] for x in w.queue() if x["delivery"] == "review"} == {
        "mixed",
        CALL,
    }
    assert action(final, "confirm", 409, event)["detail"] == cancelled
    assert action(final, "approve", 409)["detail"] == cancelled
    assert owner("appointments/" + aid) == historic
    trace = []

    def replay(p, h, body):
        status, data = send(p, h, body)
        trace.append((p.rsplit("/", 1)[1], status))
        return status, data

    code, data = w._exchange(replay, b1, int(time.time()))
    assert (
        code == 409
        and parse(data)["showing"] == "cancelled"
        and parse(data)["confirmed"] is False
    )
    assert trace == [("viewing", 409), ("reconcile", 200)]
    assert (
        count("audit_history") == n == 9
        and count("appointments") == count("confirmation_checks") == 1
    )
    gate(
        8,
        f"A={tag(aid)} r4 cancelled survived API + PostgreSQL restart, stale confirmation and intake 409, signed reread cancelled, 9 audit rows unchanged",
    )
    gate(9)
    assert w.current(send, CB, 1) == cb
    assert push(w, "callback", CB) == "acknowledged" and w.drain_one(send) == "idle"
    assert owner("callbacks/" + cbid)["status"] == "pending_review"
    assert count("callback_requests") == 1 and count("appointments") == 1
    assert (
        sql(
            """SELECT a.id FROM callback_requests q JOIN appointments a
            ON (q.business_id,q.call_id)=(a.business_id,a.call_id) WHERE q.id=%s""",
            (cbid,),
        )
        == []
    )
    assert not sql("SELECT FROM calls WHERE external_id='mixed'")
    gate(
        9,
        f"callback={tag(cbid)} pending_review persisted after reopening Voice and restarting PG/API, no linked appointment, mixed request review only",
    )
    gate(10)
    boundaries()
    gate(
        10,
        "tenant read/write probes 401/404, Desk tenant override 422 and origin 403, runtime RLS isolated, callback IDs distinct across normal/fixture/restart",
    )
