"""Synthetic, in-process policy fixtures. Run only in the dedicated test database."""

import os
import unittest
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from unittest.mock import patch
from uuid import uuid4

from fastapi import HTTPException

from app import provider_gate as gate
from app.database import session
from app.models import Amendment, Decision, Intake
from app.service import command, detail
from tests.client import unique, viewing


class ConfirmationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if (
            os.environ.get("AVA_DISPOSABLE_FIXTURES") != "yes"
            or os.environ.get("AVA_DB_HOST") != "127.0.0.1"
        ):
            raise unittest.SkipTest("Disposable loopback PostgreSQL required")

    def setUp(self):
        active = patch.dict(gate.AUTHORITIES, {}, clear=True)
        active.start()
        self.addCleanup(active.stop)
        self.data = viewing()
        self.record = command("harbour", Intake.model_validate(self.data))
        self.appt = self.record["appointment_id"]
        self.apply("approve")
        self.binding = self.current_binding()
        self.facts = {}
        for role, scope in [
            ("realtor_calendar", self.binding.realtor),
            ("listing_side", self.binding.listing_ref),
        ]:
            now = datetime.now(UTC)
            self.facts[role] = gate.Evidence(
                role,
                role + "-account",
                "synthetic-" + unique(),
                self.binding,
                gate.EXPECTED[role],
                now,
                now + timedelta(minutes=2),
                travel_verified=True,
            )
            gate.AUTHORITIES[("harbour", role, scope)] = gate.Authority(
                role + "-account", lambda _, r=role: self.facts[r]
            )

    def current_binding(self):
        d = detail("harbour", self.appt)
        d["approval_id"] = d["approvals"][-1]["id"]
        return gate.Binding.locked("harbour", d)

    def apply(self, action, event=None, approval=None, **extra):
        return command(
            "harbour",
            Decision.model_validate(
                dict(
                    event_id=event or unique(),
                    action=action,
                    approval_id=approval or self.record["approval_id"],
                    **extra,
                )
            ),
            self.appt,
        )

    def rejected(self, action="confirm", **kwargs):
        with self.assertRaises(HTTPException) as exc:
            self.apply(action, **kwargs)
        self.assertEqual(exc.exception.status_code, 409)
        return exc.exception.detail

    def test_fail_closed_without_providers(self):
        gate.AUTHORITIES.clear()
        self.assertEqual(set(self.rejected()["checks"].values()), {"unconfigured"})
        self.assertEqual(detail("harbour", self.appt)["status"], "approved")

    def test_both_required(self):
        for role in gate.EXPECTED:
            with patch.dict(self.facts, {role: None}):
                self.assertEqual(self.rejected()["checks"][role], "missing")

    def test_wrong_business_property_agent_approval_booking_revision_or_period(self):
        b = self.binding
        for field, val in dict(
            business="cedar",
            listing_ref="UNIT-99",
            realtor="other",
            appointment=uuid4(),
            approval=uuid4(),
            revision=b.revision + 1,
            start=b.start + timedelta(hours=1),
            end=b.end + timedelta(minutes=30),
        ).items():
            for role in gate.EXPECTED:
                with (
                    self.subTest(role=role, field=field),
                    patch.dict(
                        self.facts,
                        {
                            role: replace(
                                self.facts[role], binding=replace(b, **{field: val})
                            )
                        },
                    ),
                ):
                    self.assertEqual(self.rejected()["checks"][role], "mismatch")

    def test_untrusted_and_negative_decisions(self):
        for role in gate.EXPECTED:
            for change in (
                dict(account="other"),
                dict(verification_id=""),
                dict(decision="revoked"),
                dict(decision="denied"),
                dict(decision="pending"),
                dict(decision="busy"),
                dict(decision="claimed"),
                dict(
                    role="listing_side"
                    if role == "realtor_calendar"
                    else "realtor_calendar"
                ),
            ):
                with (
                    self.subTest(role=role, change=change),
                    patch.dict(self.facts, {role: replace(self.facts[role], **change)}),
                ):
                    self.rejected()

    def test_expired_or_future_dated(self):
        for role in gate.EXPECTED:
            for delta in (-10, 10):
                t = datetime.now(UTC) + timedelta(minutes=delta)
                with patch.dict(
                    self.facts,
                    {
                        role: replace(
                            self.facts[role],
                            checked_at=t,
                            valid_until=t + timedelta(minutes=1),
                        )
                    },
                ):
                    self.assertIn(
                        self.rejected()["checks"][role], {"expired", "invalid_time"}
                    )

    def test_provider_timeout_and_retry(self):
        k = ("harbour", "listing_side", self.binding.listing_ref)

        def timeout(_):
            raise TimeoutError

        event = unique()
        with patch.dict(
            gate.AUTHORITIES, {k: gate.Authority("listing_side-account", timeout)}
        ):
            self.assertEqual(
                self.rejected(event=event)["checks"]["listing_side"], "unavailable"
            )
        self.assertEqual(self.apply("confirm", event=event)["status"], "confirmed")

    def test_counteroffer_requires_two_fresh_checks(self):
        old = self.record["approval_id"]
        self.record = self.apply("counteroffer", starts_at=self.data["slots"][1])
        self.rejected("approve", approval=old)
        self.apply("approve")
        self.assertEqual(set(self.rejected()["checks"].values()), {"mismatch"})
        self.facts["realtor_calendar"] = replace(
            self.facts["realtor_calendar"],
            binding=self.current_binding(),
            checked_at=datetime.now(UTC),
        )
        self.assertEqual(self.rejected()["checks"]["listing_side"], "mismatch")
        self.facts["listing_side"] = replace(
            self.facts["listing_side"],
            binding=self.current_binding(),
            checked_at=datetime.now(UTC),
        )
        self.assertEqual(self.apply("confirm")["status"], "confirmed")

    def test_cancellation_and_stale_success_receipts(self):
        eid = unique()
        self.apply("confirm", event=eid)
        self.assertTrue(self.apply("confirm", event=eid)["duplicate"])
        cancel = unique()
        self.apply("cancel", event=cancel)
        self.assertTrue(self.apply("cancel", event=cancel)["duplicate"])
        self.rejected("approve")
        self.rejected("confirm")
        self.rejected("confirm", event=eid)
        self.rejected("counteroffer", starts_at=self.data["slots"][1])
        row = detail("harbour", self.appt)
        self.assertEqual(row["status"], "cancelled")
        self.assertEqual(len(row["history"]), 4)

    def test_travel_and_malformed_checks(self):
        role = "realtor_calendar"
        for change in (
            dict(travel_verified=False),
            dict(checked_at=None),
            dict(verification_id=None),
        ):
            with patch.dict(self.facts, {role: replace(self.facts[role], **change)}):
                self.rejected()

    def test_old_owner_or_legacy_approval_cannot_confirm(self):
        for change in [
            "decided_at=now()-interval '31 minutes'",
            "source='local_owner'",
        ]:
            with session("harbour") as db:
                db.execute(
                    "UPDATE approval_requests SET " + change + " WHERE id=%s",
                    (self.record["approval_id"],),
                )
            self.rejected()

    def test_stale_proof_before_approval_and_expired_replay(self):
        role = "listing_side"
        with patch.dict(
            self.facts,
            {
                role: replace(
                    self.facts[role],
                    checked_at=datetime.now(UTC) - timedelta(minutes=1),
                )
            },
        ):
            self.assertEqual(self.rejected()["checks"][role], "stale")
        event = unique()
        self.assertFalse(self.apply("confirm", event=event)["confirmed"])
        with patch.dict(
            self.facts, {role: replace(self.facts[role], decision="revoked")}
        ):
            self.rejected(event=event)
        later = datetime.now(UTC) + timedelta(minutes=3)
        fresh = {
            k: replace(v, checked_at=later, valid_until=later + timedelta(minutes=2))
            for k, v in self.facts.items()
        }
        with (
            patch.object(gate, "utc_now", return_value=later),
            patch.dict(self.facts, fresh),
        ):
            self.assertEqual(self.rejected(event=event), "Verification expired")
        with session("cedar") as db:
            self.assertFalse(
                db.execute(
                    "SELECT FROM confirmation_checks WHERE approval_id=%s",
                    (self.record["approval_id"],),
                ).fetchall()
            )
        with session("harbour") as db:
            self.assertEqual(
                len(
                    db.execute(
                        "SELECT FROM confirmation_checks WHERE approval_id=%s",
                        (self.record["approval_id"],),
                    ).fetchall()
                ),
                1,
            )
        self.assertNotIn(
            "confirmed", detail("harbour", self.appt)["delivery"]["buyer_text"]
        )

    def test_late_amendment_invalidates_both_providers(self):
        x = Amendment.model_validate(
            dict(
                self.data,
                event_id=unique(),
                appointment_id=self.appt,
                approval_id=self.record["approval_id"],
                expected_revision=1,
                input_revision=2,
                buyer=dict(self.data["buyer"], full_name="Corrected Example"),
            )
        )
        self.record = command("harbour", x)
        self.apply("approve")
        self.assertEqual(set(self.rejected()["checks"].values()), {"mismatch"})

    def test_confirmed_correction_requires_manual_reconciliation(self):
        self.apply("confirm")
        edit = Amendment.model_validate(
            dict(
                self.data,
                event_id=unique(),
                appointment_id=self.appt,
                approval_id=self.record["approval_id"],
                expected_revision=1,
                input_revision=2,
                listing_ref="other-property",
            )
        )
        with self.assertRaises(HTTPException) as err:
            command("harbour", edit)
        self.assertEqual(err.exception.status_code, 409)
        row = detail("harbour", self.appt)
        self.assertEqual(row["listing_ref"], self.data["listing_ref"])
        self.assertFalse(row["confirmed"])


if __name__ == "__main__":
    unittest.main()
