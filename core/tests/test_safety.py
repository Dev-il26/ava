"""Real HTTP and PostgreSQL against the default app, without any providers."""

import os
import unittest
from concurrent.futures import ThreadPoolExecutor

import psycopg

from app.database import session

from .client import act, get, http, send, unique, viewing


def lookup(d, business="harbour", expected=200):
    return send(
        dict(kind="reconcile", **{k: d[k] for k in ("event_id", "call_id", "source")}),
        business,
        expected,
        path="reconcile",
    )


def correction(d, row, **changes):
    return {
        **d,
        "appointment_id": row["appointment_id"],
        "expected_revision": row["revision"],
        "approval_id": row["approval_id"],
        "event_id": unique(),
        "input_revision": d.get("input_revision", 1) + 1,
        **changes,
    }


def callback_data():
    data = viewing()
    return dict(
        kind="callback",
        **{k: data[k] for k in ("event_id", "call_id", "source", "buyer")},
    )


def amend(data, expected=200):
    return send(data, expected=expected, path="amendment")


class Safety(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if (
            os.getenv("AVA_DISPOSABLE_FIXTURES") != "yes"
            and os.getenv("AVA_DB_HOST") != "db"
        ):
            raise unittest.SkipTest("Requires disposable PostgreSQL")

    def test_lost_reply_replay_reconcile_late_correction(self):
        d = dict(viewing(), input_revision=3)
        send(d)  # discard first reply
        saved = lookup(d)
        self.assertTrue(saved["event_recorded"])
        self.assertEqual(saved["input_revision"], 3)
        self.assertNotIn("buyer", saved)
        self.assertFalse(lookup(dict(d, event_id=unique()))["event_recorded"])
        self.assertEqual(send(d)["appointment_id"], saved["appointment_id"])
        self.assertTrue(send(d)["duplicate"])
        act(saved, "approve")
        send(d, expected=409)
        patch = correction(
            d, saved, buyer=dict(d["buyer"], full_name="Updated Example", email=None)
        )
        amend(patch)
        restored = lookup(patch)
        self.assertEqual(
            (restored["revision"], restored["status"]), (2, "pending_approval")
        )
        self.assertTrue(restored["event_recorded"])
        self.assertTrue(amend(patch)["duplicate"])
        amend(dict(patch, agent="other"), 409)
        act(saved, "confirm", 409)
        detail = get(saved["appointment_id"])
        self.assertIsNone(detail["customer"]["email"])
        self.assertEqual(detail["approvals"][0]["status"], "superseded")
        self.assertEqual(
            [i["action"] for i in detail["history"]], ["requested", "approve", "amend"]
        )

    def test_conflicting_concurrent_late_corrections(self):
        d = viewing()
        a = send(d)

        def submit(i):
            try:
                return amend(correction(d, a, listing_ref="unit-" + str(i)))["revision"]
            except AssertionError as exc:
                self.assertEqual(exc.args[0][2], 409)
                return "conflict"

        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertCountEqual(pool.map(submit, [1, 2]), [2, "conflict"])
        now = lookup(d)
        for n in (1, 2):
            amend(correction(d, now, input_revision=n), 409)
        self.assertEqual(len(get(a["appointment_id"])["history"]), 2)

    def test_stale_revision_wrong_call_or_source_and_foreign_tenant(self):
        d = viewing()
        a = send(d)
        x = correction(d, a)
        for change in [
            dict(call_id=unique()),
            dict(source="local-adapter"),
            dict(expected_revision=2),
        ]:
            amend(dict(x, **change), 409)
        send(x, "cedar", 404, path="amendment")
        lookup(d, "cedar", 404)
        lookup(dict(d, source="local-adapter"), expected=404)
        self.assertEqual(lookup(d)["revision"], 1)

    def test_owner_replay_refresh_and_cancel_are_terminal(self):
        d = viewing()
        a = send(d)
        e = unique()
        act(a, "approve", event=e)
        b = act(a, "refresh")
        self.assertNotEqual(a["approval_id"], b["approval_id"])
        act(a, "approve", 409, event=e)
        act(b, "approve")
        key = unique()
        act(b, "cancel", event=key)
        self.assertTrue(act(b, "cancel", event=key)["duplicate"])
        amend(correction(d, b), 409)
        send(d, expected=409)
        act(b, "refresh", 409)
        self.assertEqual(lookup(d)["status"], "cancelled")

    def test_reassignment_and_slot_change_reset_work(self):
        d = viewing()
        a = send(d)
        act(a, "approve")
        x = correction(
            d, a, slots=d["slots"][1:], listing_ref="new-unit", agent="new-agent"
        )
        b = amend(x)
        row = get(a["appointment_id"])
        self.assertEqual(
            (row["task"]["owner_ref"], row["task"]["next_action"]),
            ("new-agent", "obtain_approval"),
        )
        self.assertEqual((row["listing_ref"], row["alternatives"]), ("new-unit", []))
        self.assertEqual(row["approvals"][-1]["starts_at"], row["starts_at"])
        act(b, "confirm", 409)
        act(a, "approve", 409)
        self.assertFalse(row["confirmed"])

    def test_number_reuse_preserves_approved_snapshot(self):
        d = viewing()
        a = send(d)
        act(a, "approve")
        send(dict(viewing(), buyer=dict(d["buyer"], full_name="Second Example")))
        self.assertEqual(
            get(a["appointment_id"])["customer"]["full_name"], d["buyer"]["full_name"]
        )

    def test_no_provider_or_client_bypass(self):
        d = viewing()
        a = send(d)
        act(a, "approve")
        reply = act(a, "confirm", 409)
        self.assertEqual(
            reply["detail"]["checks"],
            {"listing_side": "unconfigured", "realtor_calendar": "unconfigured"},
        )
        act(a, "confirm", 422, proofs={"calendar": True})
        send(dict(d, confirmed=True), expected=422)
        self.assertFalse(get(a["appointment_id"])["confirmed"])

    def test_callback_only_duplicates_no_viewing_or_outbound_work(self):
        d = callback_data()
        with ThreadPoolExecutor(max_workers=4) as pool:
            receipts = list(pool.map(lambda _: send(d, path="callback"), range(4)))
        self.assertEqual(sum(not x["duplicate"] for x in receipts), 1)
        saved = lookup(d)
        self.assertIsNone(saved["appointment_id"])
        self.assertTrue(saved["event_recorded"])
        self.assertFalse(saved["confirmed"])
        self.assertEqual(saved["status"], "pending_review")
        send(
            dict(d, buyer=dict(d["buyer"], full_name="Changed Example")),
            expected=409,
            path="callback",
        )
        send(dict(viewing(), call_id=d["call_id"]), expected=409)
        send(dict(viewing(), event_id=d["event_id"]), expected=409)
        self.assertEqual(
            http("GET", "/callbacks/" + saved["callback_id"])["buyer"], d["buyer"]
        )
        self.assertIn(
            saved["callback_id"], [c["callback_id"] for c in http("GET", "/callbacks")]
        )

    def test_callback_tenant_rls_and_authentication(self):
        d = callback_data()
        send(d, expected=401, path="callback", secret="wrong")
        send(d, expected=401, path="callback", change=True)
        send(d, expected=422, path="viewing")
        a = send(d, path="callback")
        lookup(d, "cedar", 404)
        b = send(d, business="cedar", path="callback")
        self.assertNotEqual(a["callback_id"], b["callback_id"])
        http("GET", "/callbacks/" + a["callback_id"], business="cedar", expected=404)
        http("GET", "/callbacks", owner="cedar", expected=401)
        with session("cedar") as db:
            self.assertIsNone(
                db.execute(
                    "SELECT id FROM callback_requests WHERE id=%s", (a["callback_id"],)
                ).fetchone()
            )
        with (
            self.assertRaises(psycopg.errors.InsufficientPrivilege),
            session("harbour") as db,
        ):
            db.execute("DELETE FROM callback_requests WHERE false")

    def test_reconcile_is_signed_and_read_only(self):
        d = viewing()
        a = send(d)
        query = dict(
            kind="reconcile",
            source=d["source"],
            call_id=d["call_id"],
            event_id=d["event_id"],
        )
        send(query, expected=401, age=400, path="reconcile")
        send(query, expected=401, change=True, path="reconcile")
        send(query, expected=422, path="callback")
        for _ in range(2):
            self.assertTrue(lookup(d)["event_recorded"])
        self.assertEqual(len(get(a["appointment_id"])["history"]), 1)
