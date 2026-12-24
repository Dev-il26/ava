"""Offline policy regressions specific to the new Core contract."""
import tempfile
import unittest
from pathlib import Path
from uuid import uuid4

from adapter import Intake, Rejected, parse
from intake_v02 import Voice
from offline import CONFIG, fixture
from test_adapter import event


class VoicePolicy(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)/"outbox.db"
        self.a = Voice(self.path, **CONFIG)
        self.auth = "Bearer " + CONFIG["bearer"]

    def test_protocol_separation(self):
        with self.assertRaises(Rejected):
            Intake(self.path, **CONFIG)

    def test_no_authority_from_caller(self):
        for extra in (dict(expected_revision=1), dict(approval_id=str(uuid4())),
                      dict(confirmed=True), dict(agent="untrusted")):
            with self.assertRaises(Rejected):
                self.a.receive(self.auth, event(**extra))
        self.assertEqual(self.a.queue(), [])

    def test_ambiguous_conflict_recorded_is_not_success(self):
        self.a.receive(self.auth, event(callback=False))
        def disputed(path, headers, raw):
            if path.endswith("/viewing"):
                return 409, {}
            self.assertTrue(path.endswith("/reconcile"))
            self.assertEqual(set(parse(raw)), {"event_id", "source", "kind", "call_id"})
            return 200, dict(event_recorded=True, appointment_id=str(uuid4()),
                approval_id=str(uuid4()), revision=1, status="pending_approval",
                confirmed=False, input_revision=2)
        self.assertEqual(self.a.drain_one(disputed), "review")
        conflict = self.a.queue()[0]["receipt"]
        self.assertTrue(conflict["disputed"])
        self.a.receive(self.auth,fixture("correction"))
        with self.assertRaises(Rejected):
            self.a.stage_amendment(disputed,"fiction-01",3,1,conflict["approval_id"])

    def test_positive_claim_never_trusted(self):
        self.a.receive(self.auth,fixture("callback"))
        self.assertEqual(self.a.drain_one(lambda *_:(200,dict(business="harbour",
            callback_id=str(uuid4()),duplicate=False,status="pending_review",
            input_revision=1,confirmed=True))),"review")
        self.assertFalse(self.a.queue()[0]["confirmed"])

    def test_uncertain_lookup_never_retargets(self):
        self.a.receive(self.auth, event(callback=False))
        def absent(path,h,b):
            if path.endswith("/reconcile"):
                return 404, {}
            return 200, dict(appointment_id=str(uuid4()), approval_id=str(uuid4()),
                customer_id=str(uuid4()),customer_created=True, business="harbour",
                revision=1, confirmed=False, status="pending_approval",duplicate=False)
        self.assertEqual(self.a.drain_one(absent),"retry")
        self.a.receive(self.auth,fixture("correction"))
        self.assertEqual(self.a.drain_one(absent),"idle")
        self.assertEqual(self.a.queue()[0]["delivery"],"review")

    def test_combined_not_sent(self):
        self.a.receive(self.auth, fixture("view"))
        self.assertEqual(self.a.queue()[0]["delivery"],"review")
        self.assertEqual(self.a.drain_one(lambda *_: self.fail("combined write")),"idle")
