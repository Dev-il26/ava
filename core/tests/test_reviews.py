"""Only run via tests.review_lab on its own synthetic cluster."""

import json
import os
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier

import psycopg

from app.database import session

from .client import act, get, http, opener, send, unique, viewing
from .test_safety import amend, callback_data, correction

MARKER = "fictional-dispute-private"


def key(actor, business="harbour"):
    return os.environ[(business + "_review_" + actor).upper()]


def headers(actor="alice", business="harbour"):
    return {"Authorization": "Bearer " + key(actor, business)}


def review(path="", actor="alice", data=None, expected=200, business="harbour"):
    result = http(
        "POST" if data is not None else "GET",
        "/reviews" + path,
        data,
        business,
        expected,
        headers(actor, business),
    )
    if expected == 200:
        assert result["confirmed"] is False
    return result


def metrics():
    data = http("GET", "/review-metrics", headers=headers())
    assert data["confirmed"] is False
    return data


def deliver(data, expected=200, business="harbour", secret=None, **kw):
    result = send(
        data, business, expected, secret or key("hook", business), path="review", **kw
    )
    if expected == 200:
        assert result["confirmed"] is False
    return result


def dispute():
    return {
        "source": "voice",
        "synthetic": True,
        "event_id": unique(),
        "call_id": unique(),
        "input_revision": 2,
        "reason": "revision_conflict",
        "disputed_fields": [
            {"field": "unit", "original": "A", "proposed": MARKER},
            {"field": "intent", "original": None, "proposed": "callback"},
        ],
    }


def find(ref):
    (item,) = [
        r
        for r in review("?status=all")["items"]
        if ref in (r["appointment_id"], r["callback_id"], r["review_id"])
    ]
    assert item["confirmed"] is False
    return item


def decide(item, action, actor="alice", expected=200, **fields):
    return review(
        "/" + item["review_id"] + "/actions",
        actor,
        dict(action=action, expected_revision=item["revision"], **fields),
        expected,
    )


class Reviews(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if os.getenv("AVA_DISPOSABLE_FIXTURES") != "yes":
            raise unittest.SkipTest("Isolated lab only")

    def test_contract_and_disabled_roles(self):
        with opener.open("http://127.0.0.1:8000/openapi.json", timeout=4) as response:
            spec = json.load(response)
        root = Path(__file__).resolve().parents[2] / "docs"
        for name in ("v0.2", "v0.3-review"):
            schema = json.loads(
                (root / ("Ava-Core-" + name + ".openapi.json")).read_text()
            )
            for route, ops in schema["paths"].items():
                self.assertEqual(spec["paths"][route], ops)
            for section, parts in schema["components"].items():
                for name_, shape in parts.items():
                    if name_ != "Live":
                        self.assertEqual(spec["components"][section][name_], shape)
        self.assertEqual(len(spec["paths"]), 19)
        self.assertFalse(review(actor="observer")["can_decide"])
        self.assertEqual(review(actor="bob")["reviewer"], "bob")
        for h in ({}, None, headers("hook"), headers("alice", "cedar")):
            for path in ("/reviews", "/review-metrics"):
                http("GET", path, headers=h, expected=401)
        for role in ("alice", "bob", "observer", "hook"):
            http("GET", "/queue", headers=headers(role), expected=401)
        sample = find(deliver(dispute())["review_id"])
        decide(sample, "assign", "observer", 403, assignee="alice")
        decide(sample, "assign", expected=422, assignee="alice", actor_id="bob")
        decide(sample, "approve", expected=422)
        decide(sample, "assign", expected=422, assignee="alice", confirmed=True)
        self.assertEqual(find(sample["review_id"]), sample)

    def test_tenant_boundary_and_audit_rls(self):
        d = dispute()
        one = deliver(d)["review_id"]
        two = deliver(d, business="cedar")["review_id"]
        self.assertNotEqual(one, two)
        self.assertNotIn(one, json.dumps(review("?status=all", business="cedar")))
        for extra in ("", "/audit"):
            review("/" + one + extra, business="cedar", expected=404)
        for ref, status in ((one, 404), (two, 409)):  # Bob disabled in Cedar
            review(
                "/" + ref + "/actions",
                business="cedar",
                expected=status,
                data={"action": "assign", "assignee": "bob", "expected_revision": 1},
            )
        with session("cedar") as db:
            for table in ("review_items", "review_history"):
                self.assertFalse(
                    db.execute(
                        "SELECT FROM " + table + " WHERE review_id=%s", (one,)
                    ).fetchall()
                )
        with (
            self.assertRaises(psycopg.errors.InsufficientPrivilege),
            session("cedar") as db,
        ):
            db.execute(
                """INSERT INTO review_history VALUES
             ('harbour',%s,2,'alice','assign','assigned','alice',NULL,now())""",
                (one,),
            )
        for stmt in (
            "DELETE FROM review_history",
            "UPDATE review_history SET actor='bob'",
            "UPDATE review_items SET event_id='other'",
            "DELETE FROM review_items",
        ):
            with (
                self.assertRaises(psycopg.errors.InsufficientPrivilege),
                session("harbour") as db,
            ):
                db.execute(stmt + " WHERE false")

    def test_intake_auth_scope_invalid_input(self):
        before = metrics()
        d = dispute()
        for other in (key("hook", "cedar"), key("alice"), os.environ["HARBOUR_HOOK"]):
            deliver(d, 401, secret=other)
        deliver(d, 401, age=400)
        deliver(d, 401, change=True)
        send(viewing(), expected=401, secret=key("hook"))
        http("POST", "/webhooks/review", d, headers=headers(), expected=401)
        for change in (
            {"synthetic": False},
            {"synthetic": 1},
            {"business": "cedar"},
            {"source": "fixture"},
            {"disputed_fields": []},
            {"appointment_id": unique()},
            {"proof": True},
            {"input_revision": True},
        ):
            deliver({**d, **change}, 422)
        deliver(dict(d, padding="X" * 17000), 413)
        self.assertEqual(metrics(), before)

    def test_exact_retry_and_preserved_values(self):
        before = metrics()
        d = dispute()
        barrier = Barrier(4)

        def submit(_):
            barrier.wait(5)
            return deliver(d)

        with ThreadPoolExecutor(4) as pool:
            answers = list(pool.map(submit, range(4)))
        self.assertEqual(sum(not a["duplicate"] for a in answers), 1)
        (ref,) = {a["review_id"] for a in answers}
        self.assertTrue(deliver(d)["duplicate"])
        deliver(dict(d, reason="other"), 409)
        deliver(dict(reversed(list(d.items()))), 409)
        self.assertEqual(
            metrics(), {**before, "manual_review": before["manual_review"] + 1}
        )
        detail = review("/" + ref)
        self.assertEqual(detail["disputed_fields"], d["disputed_fields"])
        self.assertEqual(detail["call_id"], d["call_id"])
        self.assertTrue(
            all(detail[k] is None for k in ("buyer", "appointment_id", "callback_id"))
        )
        assigned = decide(detail, "assign", assignee="alice")
        closed = decide(assigned, "resolve", resolution="duplicate")
        self.assertEqual(deliver(d), dict(answers[0], duplicate=True))
        self.assertEqual(find(ref), closed)
        audit = review("/" + ref + "/audit")
        self.assertEqual(
            [e["actor"] for e in audit["entries"]], ["voice", "alice", "alice"]
        )
        redacted = json.dumps([audit, review("?status=all"), metrics()])
        for private in (
            MARKER,
            d["event_id"],
            d["call_id"],
            "disputed_fields",
            "buyer",
        ):
            self.assertNotIn(private, redacted)

    def test_competing_resolution_and_reopen(self):
        before = metrics()
        cb = send(callback_data(), path="callback")["callback_id"]
        source = http("GET", "/callbacks/" + cb)
        item = find(cb)
        ref = item["review_id"]
        self.assertNotEqual(cb, ref)
        self.assertEqual(review("/" + ref)["buyer"], source["buyer"])
        decide(item, "resolve", expected=409, resolution="handled")
        a = decide(item, "assign", assignee="alice")
        decide(item, "assign", expected=409, assignee="bob")
        decide(a, "assign", expected=409, assignee="alice")
        b = decide(a, "assign", assignee="bob")
        decide(b, "resolve", expected=403, resolution="handled")
        self.assertEqual(metrics()["assigned"], before["assigned"] + 1)
        barrier = Barrier(2)

        def compete(result):
            barrier.wait(5)
            try:
                return 200, decide(b, "resolve", "bob", resolution=result)
            except AssertionError as exc:
                self.assertEqual(exc.args[0][2], 409)
                return 409, None

        with ThreadPoolExecutor(2) as pool:
            results = dict(pool.map(compete, ["handled", "referred"]))
        self.assertEqual(set(results), {200, 409})
        self.assertEqual(results[200], find(ref))
        self.assertNotIn(ref, json.dumps(review()))
        self.assertIn(ref, json.dumps(review("?status=resolved")))
        self.assertEqual(metrics()["resolved"], before["resolved"] + 1)
        decide(b, "reopen", expected=409)
        fresh = decide(results[200], "reopen")
        self.assertEqual(
            (fresh["status"], fresh["assignee"], fresh["resolution"]),
            ("open", None, None),
        )
        self.assertEqual(metrics(), {**before, "callback": before["callback"] + 1})
        entries = review("/" + ref + "/audit")["entries"]
        self.assertEqual(
            [(e["actor"], e["action"]) for e in entries],
            [
                ("core", "created"),
                ("alice", "assign"),
                ("alice", "assign"),
                ("bob", "resolve"),
                ("alice", "reopen"),
            ],
        )
        self.assertEqual([e["revision"] for e in entries], [1, 2, 3, 4, 5])
        self.assertEqual(http("GET", "/callbacks/" + cb), source)
        self.assertNotIn(source["buyer"]["phone"], json.dumps(entries))

    def test_two_reviewers_one_claim_and_one_resolution(self):
        item = find(deliver(dispute())["review_id"])

        def race(row, action):
            ready = Barrier(2)

            def send_as(who):
                fields = (
                    {"assignee": who}
                    if action == "assign"
                    else {"resolution": "handled"}
                )
                ready.wait(5)
                try:
                    return who, decide(row, action, who, **fields)
                except AssertionError as exc:
                    return who, exc.args[0][2]

            with ThreadPoolExecutor(2) as pool:
                return dict(pool.map(send_as, ["alice", "bob"]))

        claims = race(item, "assign")
        current = find(item["review_id"])
        winner = current["assignee"]
        other = "bob" if winner == "alice" else "alice"
        self.assertEqual(claims[winner], current)
        self.assertEqual(claims[other], 409)
        decisions = race(current, "resolve")
        self.assertEqual(decisions[winner]["status"], "resolved")
        # If the non-assignee locks first it is forbidden, otherwise stale.
        self.assertIn(decisions[other], (403, 409))
        log = review("/" + current["review_id"] + "/audit")["entries"]
        self.assertEqual(
            [(r["actor"], r["action"]) for r in log],
            [("voice", "created"), (winner, "assign"), (winner, "resolve")],
        )

    def test_review_never_changes_booking(self):
        data = viewing()
        receipt = send(data)
        ref = receipt["appointment_id"]
        item = find(ref)
        self.assertNotEqual(item["review_id"], ref)
        source = get(ref)
        a = decide(item, "assign", assignee="alice")
        resolved = decide(a, "resolve", resolution="handled")
        reopened = decide(resolved, "reopen")
        self.assertEqual(get(ref), source)
        act(receipt, "approve")
        act(receipt, "confirm", 409)
        decide(reopened, "assign", expected=409, assignee="alice")
        approved = find(ref)
        mine = decide(approved, "assign", assignee="alice")
        updated = amend(correction(data, receipt, listing_ref="Unit-B"))
        decide(mine, "resolve", expected=409, resolution="handled")
        new = find(ref)
        self.assertEqual(new["review_id"], item["review_id"])
        self.assertEqual(
            (
                new["status"],
                new["appointment_revision"],
                new["assignee"],
                new["source_status"],
            ),
            ("open", 2, None, "pending_approval"),
        )
        act(updated, "cancel")
        final = find(ref)
        self.assertEqual(final["resolution"], "source_closed")
        decide(final, "reopen", expected=409)
        self.assertNotIn(final["review_id"], json.dumps(review()))
        self.assertEqual(get(ref)["status"], "cancelled")
        self.assertFalse(get(ref)["confirmed"])
        self.assertEqual(
            review("/" + item["review_id"] + "/audit")["entries"][-1]["action"],
            "source_closed",
        )
