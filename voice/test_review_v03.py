"""Focused, synthetic outbox failure tests. Never connects to a service."""
import secrets
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

from adapter import Rejected, encode, parse
from review_v03 import ReviewHandoff

CASES = parse((Path(__file__).parent / "handoff_v03/cases.json").read_bytes())["cases"]


class OutboxTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "test.db"
        self.now = 2000000000
        self.source = secrets.token_hex(32)
        self.config = dict(tenant="harbour", principal="lab-a", source_key=self.source,
                           review_hook=secrets.token_hex(32), clock=lambda: self.now)
        self.w = ReviewHandoff(self.path, **self.config)
        self.event = deepcopy({k: CASES[0][k] for k in ("current", "source", "observations", "disputed")})
        self.ref = str(uuid4())

    def submit(self):
        result = self.w.receive("lab-a", "harbour", self.source, encode(self.event))
        self.assertIs(result["confirmed"], False)
        return result["delivery"]

    def echo(self, path, headers, body):
        self.assertEqual(path, "/v1/harbour/webhooks/review")
        self.assertNotIn("authorization", (k.lower() for k in headers))
        return 200, encode(dict(review_id=self.ref, event_id=parse(body)["event_id"],
                                confirmed=False, duplicate=False))

    def test_block_before_parse_and_route_reuse(self):
        with patch("review_v03.parse", side_effect=AssertionError):
            for actor, tenant, secret in (("lab-b", "harbour", self.source),
                                          ("lab-a", "cedar", self.source),
                                          ("lab-a", "harbour", self.config["review_hook"])):
                with self.assertRaisesRegex(Rejected, "unauthorized"):
                    self.w.receive(actor, tenant, secret, b"malformed")
        self.assertEqual(self.w.counts(), {})
        with self.assertRaisesRegex(Rejected, "wrong_route"):
            ReviewHandoff(self.path, **dict(self.config, tenant="cedar"))

    def test_exact_twelve(self):
        extras = deepcopy(self.event["observations"])
        for v in extras:
            v["id"] += "-alternate"
        self.event["observations"].extend(extras)
        self.assertEqual(self.submit(), "queued")
        with self.w._tx() as db:
            body = db.execute("SELECT body FROM outbox").fetchone()[0]
            self.assertEqual(len(parse(body)["disputed_fields"]), 12)

    def test_too_many_or_too_long_retained(self):
        self.event["observations"] = [dict(self.event["observations"][0], id=f"alt-{i}")
                                      for i in range(5)]
        self.assertEqual(self.submit(), "hold_unrepresentable")
        self.event["source"]["delivery"] = "bounded-two"
        self.event["observations"] = self.event["observations"][:1]
        self.event["observations"][0]["fields"]["unit"] = "A" * 161
        self.assertEqual(self.submit(), "hold_unrepresentable")
        w = ReviewHandoff(self.path, **self.config)
        self.assertEqual(w.counts(), {"hold_unrepresentable": 2})
        with w._tx() as db:
            rows = db.execute("SELECT evidence,body FROM outbox ORDER BY rowid").fetchall()
            self.assertEqual(rows[-1][0], encode(self.event))
            self.assertEqual(len(parse(rows[0][0])["observations"]), 5)
            self.assertTrue(all(r[1] is None for r in rows))
        self.assertEqual(w.drain_one(self.echo), "idle")

    def test_uncertain_receipts_do_not_acknowledge(self):
        for i, change in enumerate((dict(confirmed=True), dict(confirmed=0), dict(event_id="other"),
                                    dict(duplicate=1), dict(review_id="bad"), dict(extra=True))):
            self.event["source"]["delivery"] = f"bad-{i}"
            self.submit()

            def bad(*args):
                return 200, encode(dict(parse(self.echo(*args)[1]), **change))

            self.assertEqual(self.w.drain_one(bad), "hold_receipt")
        self.assertEqual(self.w.counts(), {"hold_receipt": 6})

    def test_lease_expiry_fences_late_sender(self):
        self.submit()
        peer = ReviewHandoff(self.path, **self.config)

        def outer(*args):
            self.assertEqual(peer.drain_one(self.echo), "idle")
            self.now += 61
            self.assertEqual(peer.drain_one(self.echo), "acknowledged")
            return 503, b""

        self.assertEqual(self.w.drain_one(outer), "superseded")
        self.assertEqual(peer.counts(), {"acknowledged": 1})

    def test_inflight_dispute_blocks_success(self):
        self.submit()

        def interrupted(*args):
            self.event["observations"][0]["fields"]["unit"] = "CHANGED"
            self.assertEqual(self.submit(), "hold_conflict")
            return self.echo(*args)

        self.assertEqual(self.w.drain_one(interrupted), "superseded")
        self.assertEqual(self.w.counts(), {"hold_conflict": 1})
        self.assertEqual(self.w.drain_one(self.echo), "idle")

    def test_transient_attempts_bounded(self):
        self.submit()
        for attempt in range(8):
            expected = "hold_outage" if attempt == 7 else "retry"
            self.assertEqual(self.w.drain_one(lambda *_: (503, b"")), expected)
            self.now += 300
        self.assertEqual(self.w.drain_one(self.echo), "idle")

    def test_permanent_denial_stops_delivery(self):
        self.submit()
        self.assertEqual(self.w.drain_one(lambda *_: (401, b"")), "hold_unauthorized")
        self.assertEqual(self.submit(), "hold_unauthorized")
        self.assertEqual(self.w.drain_one(self.echo), "idle")


if __name__ == "__main__":
    outcome = unittest.TestResult()
    unittest.defaultTestLoader.loadTestsFromTestCase(OutboxTests).run(outcome)
    for test, _ in outcome.failures + outcome.errors:
        print("FAIL", test.id())
    print("Voice outbox", outcome.testsRun, "run,", len(outcome.errors) + len(outcome.failures),
          "failed,", len(outcome.skipped), "skipped")
    raise SystemExit(int(not outcome.wasSuccessful() or bool(outcome.skipped)))
