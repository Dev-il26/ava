import os
import unittest
from concurrent.futures import ThreadPoolExecutor

import psycopg

from app.database import session

from .client import act, get, http, send, unique, viewing


class Acceptance(unittest.TestCase):
    def test_signature_tamper_age_and_owner_boundaries(self):
        d = viewing()
        send(d, secret="wrong", expected=401)
        send(d, secret=os.environ["CEDAR_HOOK"], expected=401)
        send(d, age=400, expected=401)
        send(d, age=-400, expected=401)
        send(d, change=True, expected=401)
        http("GET", "/queue", owner="cedar", expected=401)
        http("GET", "/queue", headers={}, expected=401)
        http("POST", "/webhooks/viewing", d, expected=401)
        send(dict(d, extra="X" * 17000), expected=413)
        self.assertFalse(send(d)["duplicate"])

    def test_contract_fields_and_time(self):
        d = viewing()
        for slots in [
            [],
            ["2035-01-01T10:00:00"],
            ["2000-01-01T10:00:00Z"],
            ["2050-01-01T13:25:00Z"],
            [d["slots"][0]] * 2,
        ]:
            send(dict(d, slots=slots), expected=422)
        send(dict(d, private_notes="forbidden"), expected=422)
        d["buyer"]["email"] = "bad@email"
        send(d, expected=422)
        d["buyer"].pop("email")
        self.assertEqual(send(d)["status"], "pending_approval")

    def test_same_event_different_content_and_call_collision(self):
        d = viewing()
        a = send(d)
        send(dict(d, listing_ref="other"), expected=409)
        send(dict(d, event_id=unique()), expected=409)
        self.assertEqual(len(get(a["appointment_id"])["history"]), 1)

    def test_concurrent_delivery(self):
        d = viewing()
        with ThreadPoolExecutor(max_workers=5) as pool:
            rows = list(pool.map(send, [d] * 5))
        self.assertEqual(len({a["appointment_id"] for a in rows}), 1)
        self.assertEqual(sum(not a["duplicate"] for a in rows), 1)

    def test_isolation_even_with_identical_event_and_call_ids(self):
        d = viewing()
        a = send(d)
        b = send(d, "cedar")
        self.assertNotEqual(a["appointment_id"], b["appointment_id"])
        get(a["appointment_id"], "cedar", 404)
        act(a, "approve", 404, business="cedar")
        self.assertNotEqual(
            get(a["appointment_id"])["customer"]["id"],
            get(b["appointment_id"], "cedar")["customer"]["id"],
        )
        with session("cedar") as db:
            # Intentionally omit tenant predicate to test PostgreSQL itself.
            self.assertFalse(
                db.execute(
                    "SELECT FROM appointments WHERE id=%s", (a["appointment_id"],)
                ).fetchall()
            )
        with (
            self.assertRaises(psycopg.errors.InsufficientPrivilege),
            session("cedar") as db,
        ):
            db.execute(
                "INSERT INTO customers(business_id,full_name,phone) VALUES('harbour','Fake','+19055550123')"
            )

    def test_audit_is_append_only_for_runtime(self):
        with (
            self.assertRaises(psycopg.errors.InsufficientPrivilege),
            session("harbour") as db,
        ):
            db.execute("UPDATE audit_history SET actor='changed' WHERE false")
        with (
            self.assertRaises(psycopg.errors.InsufficientPrivilege),
            session("harbour") as db,
        ):
            db.execute("DELETE FROM events WHERE false")

    def test_revision_and_cancellation(self):
        d = viewing()
        a = send(d)
        act(a, "confirm", 409)
        b = act(a, "counteroffer", starts_at=d["slots"][1])
        self.assertEqual(b["revision"], 2)
        act(a, "approve", 409)
        act(b, "approve")
        act(b, "confirm")
        act(b, "confirm", 409)
        act(b, "cancel")
        act(b, "approve", 409)
        act(b, "confirm", 409)
        final = get(a["appointment_id"])
        self.assertEqual(
            [x["status"] for x in final["approvals"]], ["superseded", "approved"]
        )
        self.assertEqual(final["status"], "cancelled")
        self.assertEqual(final["follow_up"]["status"], "cancelled")

    def test_double_booking_and_rollback(self):
        d = viewing()
        a, b = send(d), send(dict(d, event_id=unique(), call_id=unique()))
        act(a, "approve")
        act(b, "approve")
        act(a, "confirm")
        e = unique()
        act(b, "confirm", 409, event=e)
        self.assertEqual(get(b["appointment_id"])["status"], "approved")
        act(a, "cancel")
        self.assertEqual(act(b, "confirm", event=e)["status"], "confirmed")

    def test_concurrent_confirm_race(self):
        d = viewing()
        rows = [send(d), send(dict(d, event_id=unique(), call_id=unique()))]
        for row in rows:
            act(row, "approve")

        def confirm(row):
            try:
                return act(row, "confirm")["status"]
            except AssertionError as err:
                self.assertEqual(err.args[0][2], 409)
                return "conflict"

        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertCountEqual(pool.map(confirm, rows), ["confirmed", "conflict"])
        self.assertCountEqual(
            [get(r["appointment_id"])["status"] for r in rows],
            ["confirmed", "approved"],
        )

    def test_rollback_duplicate_call_does_not_change_identity(self):
        data = viewing()
        original = send(data)
        data["buyer"]["full_name"] = "Discard This"
        send(dict(data, event_id=unique()), expected=409)
        self.assertEqual(
            get(original["appointment_id"])["customer"]["full_name"], "Jamie Example"
        )

    def test_decline_and_pending_cancel(self):
        for action in ["decline", "cancel"]:
            a = send(viewing())
            act(a, action)
            act(a, "approve", 409)
            self.assertNotIn(
                a["appointment_id"], [i["id"] for i in http("GET", "/queue")]
            )

    def test_overdue_task(self):
        a = send(viewing())
        act(a, "escalate", 409)
        with session("harbour") as db:
            db.execute(
                "UPDATE follow_ups SET due_at=now()-interval '1 minute' WHERE appointment_id=%s",
                (a["appointment_id"],),
            )
        act(a, "escalate")
        self.assertEqual(
            get(a["appointment_id"])["task"]["next_action"], "contact_realtor"
        )
        act(a, "escalate", 409)

    def test_provider_replaceable_and_scoped(self):
        a = send(viewing())

        def ai(biz):
            return next(
                r["provider"]
                for r in http("GET", "/integrations", business=biz)
                if r["kind"] == "ai"
            )

        old = ai("harbour")
        other = ai("cedar")
        target = "short" if old == "template" else "template"
        try:
            http("PUT", "/integrations/ai/" + target)
            self.assertEqual(get(a["appointment_id"])["delivery"]["provider"], target)
            self.assertEqual(ai("cedar"), other)
            http("PUT", "/integrations/ai/live", expected=422)
        finally:
            http("PUT", "/integrations/ai/" + old)

    def test_contact_correction_without_leaking_to_preview(self):
        d = viewing()
        a = send(d)
        c = get(a["appointment_id"])["customer"]
        d["buyer"]["email"] = "correction@example.invalid"
        b = send(dict(d, event_id=unique(), call_id=unique()))
        detail = get(b["appointment_id"])
        self.assertEqual(detail["customer"]["id"], c["id"])
        self.assertEqual(detail["customer"]["email"], d["buyer"]["email"])
        self.assertNotIn(c["phone"], detail["delivery"]["buyer_text"])
        self.assertNotIn("@", detail["delivery"]["buyer_text"])


if __name__ == "__main__":
    unittest.main()
