"""AVA-031-CORE bounded real HTTP gate. No external DSN or pre-existing cluster."""

import hashlib
import json
import os
import secrets
import subprocess as sp
import sys
import tempfile
import traceback
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier
from unittest.mock import patch

import psycopg

from app.database import session
from app.models import Intake
from app.review_contract import ExceptionIntake
from app.reviews import intake as receive
from app.service import intake as seed_view

from . import review_lab as lab
from .client import act, get, http, opener, send, unique, viewing
from .test_reviews import MARKER, decide, deliver, dispute, find, key, review
from .test_safety import amend, callback_data, correction

SECRET_VALUE = "changed-private-example"
traces = []


def digest(body):
    return hashlib.sha256(json.dumps(body, separators=(",", ":")).encode()).hexdigest()


def signal(d, ref, changed):
    return dict(
        kind="review_conflict",
        event_id=d["event_id"],
        review_id=ref,
        accepted_sha256=digest(d),
        conflict_sha256=digest(changed),
    )


def notify(data, code=200, business="harbour", role="hook"):
    result = send(
        data, business, code, secret=key(role, business), path="review-conflict"
    )
    if code == 200:
        assert result["confirmed"] is False
    return result


def info(ref):
    return review("/" + ref + "/integrity", "adjudicator")


def clear(ref, row, code=200, actor="adjudicator", business="harbour"):
    return review(
        "/" + ref + "/integrity/clear",
        actor,
        dict(
            action="retain_original",
            expected_revision=row["revision"],
            expected_generation=row["integrity"]["generation"],
        ),
        code,
        business,
    )


def transfer(row, actor="alice", code=200, tag=None, business="harbour", **changes):
    body = dict(
        action="preview",
        expected_revision=row["revision"],
        expected_appointment_revision=row["appointment_revision"] or 1,
    )
    if tag is not None:
        body.update(action="copy_check", preview_tag=tag)
    return review(
        "/" + row["review_id"] + "/transfer", actor, {**body, **changes}, code, business
    )


def race(*requests):
    gate = Barrier(len(requests))

    def result(fn):
        gate.wait(5)
        try:
            fn()
            return 200
        except AssertionError as exc:
            if isinstance(exc.args[0], tuple) and exc.args[0][2] == 409:
                return 409
            raise

    with ThreadPoolExecutor(len(requests)) as pool:
        return list(pool.map(result, requests))


def history(ref):
    return review("/" + ref + "/audit")["entries"]


def altered(d):
    return dict(
        d, disputed_fields=[dict(field="intent", original=None, proposed=SECRET_VALUE)]
    )


class IntegrityCases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if os.getenv("AVA_DISPOSABLE_FIXTURES") != "yes":
            raise unittest.SkipTest("Disposable only")

    def test_contract(self):
        path = lab.ROOT.parent / "docs/Ava-Core-v0.3.1.openapi.json"
        doc = json.loads(path.read_bytes())
        with opener.open("http://127.0.0.1:8000/openapi.json", timeout=5) as r:
            live = json.load(r)
        assert live["info"]["version"] == "0.3.1" and len(live["paths"]) == 23
        assert all(live["paths"][k] == v for k, v in doc["paths"].items())
        for section, defs in doc["components"].items():
            assert all(live["components"][section][k] == v for k, v in defs.items())

    def test_bound_notice_and_role_isolation(self):
        d = dispute()
        rid = deliver(d)["review_id"]
        other = deliver(dispute())["review_id"]
        foreign = deliver(d, business="cedar")["review_id"]
        notice = signal(d, rid, altered(d))
        for changes in [
            dict(review_id=other),
            dict(review_id=foreign),
            dict(event_id=unique()),
            dict(accepted_sha256=digest({})),
        ]:
            notify(dict(notice, **changes), 404)
        notify(notice, 404, "cedar")
        notify(dict(notice, conflict_sha256=digest(d)), 422)
        notify(dict(notice, actor="alice"), 422)
        notify(notice, 401, role="alice")
        send(notice, expected=401, path="review-conflict")
        assert (
            not info(rid)["integrity"]["held"] and not info(other)["integrity"]["held"]
        )
        state = notify(notice)
        assert (
            state == info(rid)
            and state["revision"] == 2
            and state["integrity"]["generation"] == 1
        )
        assert (
            state["integrity"]["reason"] == "delivery_mismatch"
            and state["integrity"]["raised_at"]
        )
        assert not review("/" + foreign, business="cedar")["integrity"]["held"]
        for who in ("alice", "bob", "observer", "hook"):
            clear(rid, state, 401, who)
        clear(rid, state, 404, business="cedar")
        http("POST", "/reviews/" + rid + "/integrity/clear", {}, expected=401)
        review(actor="adjudicator", expected=401)
        assert notify(notice) == state
        deliver(altered(d), 409)
        assert info(rid) == state
        assert clear(rid, state)["integrity"]["held"] is False
        clear(rid, state, 409)
        assert not notify(notice)["integrity"]["held"]
        assert deliver(d)["duplicate"] and len(history(rid)) == 3

    def test_exact_bytes_and_no_payload_disclosure(self):
        d = dispute()
        saved = deliver(d)
        rid = saved["review_id"]
        initial = find(rid)
        assigned = decide(initial, "assign", assignee="alice")
        done = decide(assigned, "resolve", resolution="handled")
        reordered = dict(reversed(list(d.items())))
        assert race(*[lambda: deliver(reordered) for _ in range(3)]) == [409] * 3
        held = find(rid)
        assert (
            held["revision"] == done["revision"] + 1
            and held["integrity"]["generation"] == 1
        )
        assert held["status"] == "open" and held["assignee"] is None
        decide(held, "assign", assignee="alice", expected=409)
        decide(held, "resolve", resolution="handled", expected=409)
        assert deliver(d) == dict(saved, duplicate=True)
        error = deliver(altered(d), 409)
        current = review("/" + rid)
        assert (
            current["integrity"]["generation"] == 2 and not current["disputed_fields"]
        )
        assert current["buyer"] is None and current["call_id"] == "withheld"
        redacted = json.dumps([current, history(rid), error, review()])
        for private in (SECRET_VALUE, MARKER, digest(d), d["event_id"], d["call_id"]):
            assert private not in redacted
        clear(rid, held, 409)
        assert info(rid)["integrity"]["held"]
        clear(rid, current)
        assert review("/" + rid)["disputed_fields"] == d["disputed_fields"]
        assert find(rid)["status"] == "open"
        assert [r["actor"] for r in history(rid)][-3:] == [
            "voice",
            "voice",
            "adjudicator",
        ]

    def test_clear_vs_new_hold(self):
        d = dispute()
        rid = deliver(d)["review_id"]
        first = notify(signal(d, rid, altered(d)))
        later = signal(d, rid, dict(d, reason="other"))
        result = race(lambda: clear(rid, first), lambda: notify(later))
        assert result in ([409, 200], [200, 200])
        now = info(rid)
        assert now["integrity"]["generation"] == 2 and now["integrity"]["held"]
        assert now["revision"] == first["revision"] + 1 + (result[0] == 200)
        assert history(rid)[-1]["action"] == "integrity_hold"
        clear(rid, first, 409)
        assert notify(later) == now
        assert sorted(race(lambda: clear(rid, now), lambda: clear(rid, now))) == [
            200,
            409,
        ]
        assert not info(rid)["integrity"]["held"]
        traces.append(("old clear/new hold", result))

    def test_resolution_vs_conflict(self):
        d = dispute()
        rid = deliver(d)["review_id"]
        assigned = decide(find(rid), "assign", assignee="alice")
        result = race(
            lambda: decide(assigned, "resolve", resolution="handled"),
            lambda: deliver(altered(d)),
        )
        assert result in ([200, 409], [409, 409])
        final = find(rid)
        assert final["integrity"]["held"] and final["status"] == "open"
        assert history(rid)[-1]["action"] == "integrity_hold"
        assert len(history(rid)) == 3 + (result[0] == 200)
        assert deliver(d)["review_id"] == rid
        traces.append(("resolve/changed bytes", result))

    def test_approval_vs_conflict_and_clear(self):
        d = viewing()
        a = send(d)
        rid = find(a["appointment_id"])["review_id"]
        preview = transfer(find(rid))
        clash = dict(d, listing_ref="DIFFERENT")
        event = unique()
        result = race(lambda: act(a, "approve", event=event), lambda: send(clash))
        assert result in ([200, 409], [409, 409])
        item = find(rid)
        assert item["integrity"]["held"] and item["listing_ref"] is None
        assert history(rid)[-1]["action"] == "integrity_hold"
        source = get(a["appointment_id"])
        assert source["listing_ref"] == d["listing_ref"] and not source["confirmed"]
        assert source["status"] == (
            "approved" if result[0] == 200 else "pending_approval"
        )
        act(a, "approve", 409, event=event)
        act(a, "confirm", 409)
        act(a, "refresh", 409)
        transfer(item, code=409)
        transfer(item, code=409, tag=preview["preview_tag"])
        clear(rid, item)
        assert get(a["appointment_id"]) == source
        act(a, "approve", 409)
        act(a, "confirm", 409)
        fresh = act(a, "refresh")
        assert (
            fresh["approval_id"] != a["approval_id"]
            and fresh["status"] == "pending_approval"
        )
        assert not act(fresh, "approve")["confirmed"]
        act(fresh, "confirm", 409)
        traces.append(("approve/changed bytes", result))

    def test_approval_first_and_preview_fence(self):
        d = dict(viewing(), listing_ref="DEMO-UNIT-3")
        a = send(d)
        approval_event = unique()
        act(a, "approve", event=approval_event)
        previous = get(a["appointment_id"])
        row = find(a["appointment_id"])
        draft = transfer(row)
        send(dict(d, listing_ref="Changed"), expected=409)
        held = find(row["review_id"])
        assert held["integrity"]["held"]
        act(a, "approve", 409, event=approval_event)
        act(a, "confirm", 409)
        clear(row["review_id"], held)
        assert get(a["appointment_id"]) == previous
        act(a, "approve", 409, event=approval_event)
        act(a, "confirm", 409)
        transfer(row, code=409, tag=draft["preview_tag"])
        transfer(find(row["review_id"]), code=409)
        new = act(a, "refresh")
        assert new["status"] == "pending_approval"
        safe = transfer(find(row["review_id"]))
        assert safe["prior_status"] == "unavailable" and safe["prior"] is None
        assert safe["current"]["appointment_revision"] == 2
        assert not get(a["appointment_id"])["confirmed"]

    def test_booking_identity_and_terminal(self):
        d = viewing()
        a = send(d)
        rid = find(a["appointment_id"])["review_id"]
        send(
            dict(callback_data(), event_id=d["event_id"]), expected=409, path="callback"
        )
        assert not info(rid)["integrity"]["held"]
        assert send(dict(reversed(list(d.items()))), expected=409)["confirmed"] is False
        assert send(d) == dict(a, duplicate=True)
        act(a, "approve", 409)
        act(a, "cancel")
        closed = find(rid)
        assert closed["status"] == "resolved" and closed["integrity"]["held"]
        clear(rid, closed)
        decide(find(rid), "reopen", expected=409)
        assert get(a["appointment_id"])["status"] == "cancelled"
        cb = callback_data()
        receipt = send(cb, path="callback")
        row = find(receipt["callback_id"])
        send(dict(cb, call_id=unique()), expected=409, path="callback")
        assert find(receipt["callback_id"])["integrity"]["held"]
        assert review("/" + row["review_id"])["buyer"] is None
        assert send(cb, path="callback")["duplicate"]

    def test_permissioned_history_and_stale_preview(self):
        d = dict(viewing(), listing_ref="DEMO-UNIT-3")
        a = send(d)
        old = find(a["appointment_id"])
        original = transfer(old)
        assert original["prior"] is None and original["prior_status"] == "unavailable"
        assert original["current"]["unit"] == "3"
        request = correction(d, a, listing_ref="DEMO-UNIT-4", slots=d["slots"][1:])
        amended = amend(request)
        new = find(a["appointment_id"])
        assert new["review_id"] == old["review_id"]
        transfer(old, code=409, tag=original["preview_tag"])
        transfer(new, code=409, tag=original["preview_tag"])
        transfer(new, code=409, expected_appointment_revision=1)
        snapshot = transfer(new)
        assert snapshot["simulation_only"] and snapshot["prior_status"] == "superseded"
        assert (
            snapshot["prior"] == original["current"]
            and snapshot["current"]["unit"] == "4"
        )
        assert snapshot["current"]["starts_at"] != original["current"]["starts_at"]
        assert snapshot["current"]["property"] == "DEMO-UNIT-4"
        assert transfer(new, tag=snapshot["preview_tag"]) == snapshot
        bob = transfer(new, "bob")
        assert bob["prior"] is None and "DEMO-UNIT-3" not in json.dumps(bob)
        transfer(new, "bob", 409, tag=snapshot["preview_tag"])
        transfer(new, "observer", 403)
        transfer(new, "adjudicator", 401)
        http("POST", "/reviews/" + new["review_id"] + "/transfer", {}, expected=401)
        transfer(new, code=403, business="cedar")
        transfer(new, code=422, property="forged")
        assert not review("/" + new["review_id"], "observer")["listing_ref"]
        assert all(
            k not in json.dumps(snapshot)
            for k in (
                "buyer",
                "phone",
                "email",
                "proof",
                "call_id",
                "review_id",
                "appointment_id",
                new["review_id"],
            )
        )
        assigned = decide(new, "assign", assignee="bob")
        transfer(new, code=409, tag=snapshot["preview_tag"])
        transfer(assigned, code=409)
        amend(dict(request, listing_ref="OTHER"), 409)
        held = find(new["review_id"])
        assert held["integrity"]["held"]
        transfer(held, "bob", 409)
        assert get(amended["appointment_id"])["listing_ref"] == "DEMO-UNIT-4"

    def test_unknown_unit_and_isolation(self):
        d = dict(viewing(), listing_ref="UNMAPPED-UNIT-99")
        item = find(send(d)["appointment_id"])
        now = transfer(item)
        assert (
            now["current"]["unit"] is None
            and now["current"]["unit_status"] == "unknown"
        )
        assert transfer(item, tag=now["preview_tag"]) == now
        foreign = send(d, "cedar")
        other = review(business="cedar")["items"]
        target = next(
            x for x in other if x["appointment_id"] == foreign["appointment_id"]
        )
        assert target["listing_ref"] is None and target["starts_at"] is None
        transfer(target, code=404)
        callback = find(send(callback_data(), path="callback")["callback_id"])
        transfer(callback, code=409)
        manual = find(deliver(dispute())["review_id"])
        transfer(manual, code=409)
        with session("cedar", readonly=True) as db:
            for table in ("review_conflicts", "transfer_units", "transfer_snapshots"):
                assert not db.execute(
                    "SELECT FROM " + table + " WHERE business_id='harbour'"
                ).fetchall()
        for table in ("review_conflicts", "transfer_snapshots", "transfer_units"):
            with (
                self.assertRaises(psycopg.errors.InsufficientPrivilege),
                session("harbour") as db,
            ):
                db.execute("DELETE FROM " + table + " WHERE false")


def populated():
    d = dispute()
    receipt = receive("harbour", (ExceptionIntake.model_validate(d), digest(d)))
    with session("harbour") as db:
        a = seed_view(db, "harbour", Intake(**viewing()))
        # Emulate an old approved-slot replacement whose previous property
        # and unit were never retained by schema 003.
        db.execute(
            "UPDATE approval_requests SET status='superseded' WHERE appointment_id=%s",
            (a["id"],),
        )
        db.execute(
            "UPDATE appointments SET revision=2,listing_ref='DEMO-UNIT-4' WHERE id=%s",
            (a["id"],),
        )
        db.execute(
            """INSERT INTO approval_requests(business_id,appointment_id,revision,starts_at,status)
          VALUES('harbour',%s,2,%s,'pending')""",
            (a["id"], a["starts_at"]),
        )
    return d, str(receipt["review_id"]), str(a["id"])


def gate(folder):
    pw = folder / "pw"
    pw.write_text(os.environ["PGPASSWORD"] + "\n")
    lab.run(
        "initdb",
        "--encoding=UTF8",
        "--locale=C",
        "--auth=scram-sha-256",
        "-U",
        "postgres",
        "--pwfile=" + str(pw),
    )
    pw.unlink()
    with (folder / "pg/postgresql.conf").open("a") as config:
        print(
            f"listen_addresses='127.0.0.1'\nunix_socket_directories=''\nport={lab.PORT}",
            file=config,
        )
        print(
            "log_min_error_statement=panic\nlog_parameter_max_length_on_error=0",
            file=config,
        )
    with lab.database(folder):
        for name in ("bootstrap", "001", "002", "003"):
            lab.migrate(name)
        d, rid, aid = populated()
        lab.migrate("004")
        lab.migrate("004")
        with lab.api(folder):
            assert len(review()["items"]) == 2
            assert deliver(d)["review_id"] == rid
            item = find(aid)
            before = transfer(item)
            assert before["prior_status"] == "unavailable" and before["prior"] is None
            assert before["current"]["unit_status"] == "unknown"
            print("PASS populated 003 to 004 twice, no reconstructed history")
            tests = unittest.defaultTestLoader.loadTestsFromNames(
                [
                    "tests.test_safety.Safety.test_no_provider_or_client_bypass",
                    "tests.test_safety.Safety.test_owner_replay_refresh_and_cancel_are_terminal",
                    "tests.test_reviews.Reviews.test_competing_resolution_and_reopen",
                ]
            )
            tests.addTests(
                unittest.defaultTestLoader.loadTestsFromTestCase(IntegrityCases)
            )
            result = unittest.TestResult()
            tests.run(result)
            for test, trace in result.errors + result.failures:
                print(
                    "FAIL",
                    test.id(),
                    [
                        s.strip().split('", line ')[-1]
                        for s in trace.splitlines()
                        if s.startswith("  File ")
                    ],
                    trace.splitlines()[-1].split(":")[0][:24],
                )
            print(
                "tests",
                result.testsRun,
                "errors",
                len(result.errors),
                "failures",
                len(result.failures),
                "skips",
                len(result.skipped),
            )
            assert (
                result.wasSuccessful() and not result.skipped and result.testsRun == 13
            )
            print("PASS 10 new HTTP tests + 3 impacted regressions", traces)
            changed = altered(d)
            deliver(changed, 409)
            stable = info(rid)
            assert stable["integrity"]["held"]
            queue = review("?status=all")
            audit = history(rid)
    with lab.database(folder):
        lab.migrate("004")
        with lab.api(folder):
            assert review("?status=all") == queue
            assert deliver(d)["duplicate"] and deliver(d)["review_id"] == rid
            deliver(changed, 409)
            assert notify(signal(d, rid, changed)) == stable and history(rid) == audit
            assert transfer(item, tag=before["preview_tag"]) == before
            clear(rid, stable)
            deliver(changed, 409)
            assert not info(rid)["integrity"]["held"]
            for business in ("harbour", "cedar"):
                with session(business, readonly=True) as db:
                    assert not db.execute("SELECT FROM confirmation_checks").fetchall()
                    assert not db.execute(
                        "SELECT FROM appointments WHERE status='confirmed'"
                    ).fetchall()
            print(
                "PASS restart + repeat migration, same ID, generation, history and projection, zero proofs/confirmations"
            )
    api = (folder / "api.log").read_text()
    logs = api + (folder / "database.log").read_text()
    rows = [json.loads(line) for line in api.splitlines()]
    assert rows and all(
        set(row) == {"time", "request_id", "method", "route", "status", "ms", "error"}
        and row["status"] < 500
        for row in rows
    )
    markers = [
        SECRET_VALUE,
        MARKER,
        rid,
        aid,
        digest(d),
        digest(changed),
        d["event_id"],
        d["call_id"],
        before["preview_tag"],
        "DEMO-UNIT-",
        *viewing()["buyer"].values(),
    ]
    markers.extend(v for v in lab.secret_values() if len(v) >= 32)
    assert not any(value in logs for value in markers)
    print("PASS API/PG log canaries,", len(rows), "HTTP records")


def main():
    if (
        not __debug__
        or os.geteuid() == 0
        or sys.platform != "linux"
        or Path.cwd() != lab.ROOT
    ):
        raise SystemExit("Non-root Linux with assertions enabled, from core/")
    assert " 17." in sp.check_output(["postgres", "--version"], text=True)
    for port in (8000, lab.PORT):
        lab.available(port)
    with tempfile.TemporaryDirectory(prefix="ava-031-", dir="/tmp") as tmp:
        folder = Path(tmp)
        env = {
            k: os.environ[k]
            for k in ("PATH", "PYTHONTZPATH", "LD_LIBRARY_PATH")
            if k in os.environ
        }
        env.update(
            PGHOST=lab.HOST,
            PGPORT=str(lab.PORT),
            PGUSER="postgres",
            PGDATA=str(folder / "pg"),
            AVA_DB_HOST=lab.HOST,
            AVA_DB_PORT=str(lab.PORT),
            AVA_DISPOSABLE_FIXTURES="yes",
            HARBOUR_REVIEW_TRANSFER="alice,bob",
            HARBOUR_REVIEW_HISTORY="alice",
        )
        for name in ["PGPASSWORD", "AVA_DB_PASSWORD", "N8N_DB_PASSWORD"] + [
            t + "_" + r
            for t in ("HARBOUR", "CEDAR")
            for r in (
                "OWNER",
                "HOOK",
                "REVIEW_HOOK",
                "REVIEW_ALICE",
                "REVIEW_BOB",
                "REVIEW_OBSERVER",
                "REVIEW_ADJUDICATOR",
            )
        ]:
            env[name] = secrets.token_hex(32)
        with patch.dict(os.environ, env, clear=True):
            gate(folder)
    assert not folder.exists()
    for port in (8000, lab.PORT):
        lab.available(port)
    print("PASS disposable storage removed and both ports released")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(
            "STOP",
            type(exc).__name__,
            [
                (Path(t.filename).name, t.lineno)
                for t in traceback.extract_tb(exc.__traceback__)
            ],
        )
        sys.exit(1)
