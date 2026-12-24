"""Only the v0.3.1 integrity path. No real service, data or credentials."""
import hashlib
import secrets
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from uuid import uuid4

from adapter import Rejected, encode, parse
from integrity_v031 import IntegrityHandoff
from review_v03 import ReviewHandoff, _body

CASES = parse((Path(__file__).parent / "handoff_v03/cases.json").read_bytes())["cases"]
ORIGINAL = {k: CASES[4][k] for k in ("source", "current", "observations", "disputed", "base")}
EVENT = ORIGINAL["source"]["delivery"]


def variant(unit):
    event = deepcopy(ORIGINAL)
    event["observations"][0]["fields"]["listing_ref"] = "DEMO-UNIT-" + unit
    return event


def submit(w, key, event):
    result = w.receive("lab-a", "harbour", key, encode(event))
    assert result["confirmed"] is False
    return result["delivery"]


def held():
    return dict(confirmed=False, revision=2,
                integrity=dict(held=True, generation=1, reason="delivery_mismatch",
                               raised_at="2026-12-24T19:00:00Z"))


class Local(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.key = secrets.token_hex(32)
        self.now = 2000000000
        self.ref = str(uuid4())
        self.cfg = dict(path=Path(folder.name) / "private", tenant="harbour", principal="lab-a",
                        source_key=self.key, review_hook=secrets.token_hex(32), clock=lambda: self.now)
        self.w = IntegrityHandoff(**self.cfg)

    def accept(self, *args):
        return 200, encode(dict(event_id=EVENT, review_id=self.ref, confirmed=False, duplicate=False))

    def seed(self):
        assert submit(self.w, self.key, ORIGINAL) == "queued"
        assert self.w.drain_one(self.accept) == "acknowledged"

    def test_unknown_wire_never_substitutes_evidence_digest(self):
        self.seed()
        same_wire = deepcopy(ORIGINAL)
        same_wire["base"]["approval"] = "different-local-label"
        for event in (same_wire, variant("x" * 180)):
            assert submit(self.w, self.key, event) == "local_escalation"
        w = IntegrityHandoff(**self.cfg)
        assert w.status(EVENT)["last_observed"] is None
        assert w.drain_one(self.fail) == "idle"
        with w._tx() as db:
            assert db.execute("SELECT count(*) FROM notices WHERE notice IS NULL").fetchone()[0] == 2

    def test_unsent_and_legacy_discrepancies_do_not_create_reviews(self):
        old = ReviewHandoff(**self.cfg)
        submit(old, self.key, ORIGINAL)
        submit(old, self.key, variant("5"))
        w = IntegrityHandoff(**self.cfg)
        assert submit(w, self.key, variant("6")) == "local_escalation"
        assert w.drain_one(self.fail) == "idle"

    def test_authentication_and_scope_before_input(self):
        with self.assertRaisesRegex(Rejected, "unauthorized"):
            self.w.receive("lab-a", "cedar", self.key, b"invalid")
        with self.assertRaisesRegex(Rejected, "unauthorized"):
            self.w.receive("lab-a", "harbour", self.cfg["review_hook"], b"invalid")
        assert not self.w.counts()

    def test_conflict_during_original_and_late_lease(self):
        submit(self.w, self.key, ORIGINAL)

        def first(*args):
            assert submit(self.w, self.key, variant("7")) == "receipt_pending"
            return self.accept()

        assert self.w.drain_one(first) == "notice_pending"

        def late(path, headers, raw):
            peer = IntegrityHandoff(**self.cfg)
            assert peer.drain_one(self.fail) == "idle"
            self.now += 61
            assert peer.drain_one(lambda *_: (200, encode(held()))) == "core_held"
            return 503, b""

        assert self.w.drain_one(late) == "superseded"
        assert self.w.status(EVENT)["last_observed"] == held()

    def test_invalid_or_unauthorized_reply_never_implies_clear(self):
        self.seed()
        for n, reply in enumerate([(200, encode(dict(held(), confirmed=True))),
                                   (200, encode(dict(held(), revision=1))),
                                   (200, self.accept()[1]), (401, b""), (404, b"")]):
            submit(self.w, self.key, variant(str(n + 5)))
            assert self.w.drain_one(lambda *_: reply) == "local_escalation"
            assert self.w.status(EVENT)["last_observed"] is None
        assert self.w.drain_one(self.fail) == "idle"

    def test_retry_signal_exact_even_after_newer_input(self):
        self.seed()
        submit(self.w, self.key, variant("7"))
        calls = []

        def lost(path, headers, raw):
            calls.append(raw)
            raise TimeoutError

        assert self.w.drain_one(lost) == "notice_pending"
        submit(self.w, self.key, variant("8"))
        self.now += 3

        def retry(path, headers, raw):
            assert raw == calls[0]
            assert parse(raw)["conflict_sha256"] == hashlib.sha256(_body(variant("7"))).hexdigest()
            return 200, encode(held())

        assert self.w.drain_one(retry) == "notice_pending"
        assert self.w.status(EVENT)["last_observed"] is None


if __name__ == "__main__":
    import sys
    if not __debug__:
        sys.exit("Assertions required")
    result = unittest.TestResult()
    unittest.defaultTestLoader.loadTestsFromTestCase(Local).run(result)
    for test, _ in result.errors + result.failures:
        print("FAIL", test.id())
    print("Outbox", result.testsRun, "run,", len(result.errors + result.failures),
          "failed,", len(result.skipped), "skipped")
    sys.exit(int(not result.wasSuccessful() or bool(result.skipped)))
