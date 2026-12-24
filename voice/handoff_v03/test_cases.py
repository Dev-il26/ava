"""Static review of synthetic expectations. No AVA imports or transport."""
import json
import unittest
from datetime import datetime
from pathlib import Path


def unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("duplicate fixture key")
    return dict(pairs)


DATA = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"),
                  object_pairs_hook=unique)
CASES = {c["id"]: c for c in DATA["cases"]}
EXPECTED = {
    "ambiguous-address": ([7, 13], "property_unresolved", ["building", "unit"]),
    "mixed-callback-viewing": ([3], "intent_unresolved", ["priority"]),
    "competing-correction": ([14], "edits_disagree", ["slots"]),
    "repeat-reconnect": ([9], "prior_link_unverified", ["prior_call"]),
    "post-approval-change": ([2], "changed_after_approval", ["listing_ref", "slots"]),
    "unauthorized-source": ([10], "source_out_of_scope", ["unit"]),
}


class FixtureChecks(unittest.TestCase):
    def test_bounded_set(self):
        self.assertEqual(set(DATA), {"format", "synthetic_only", "cases", "invariants"})
        self.assertEqual(DATA["format"], "voice-review-expectations-1")
        self.assertIs(DATA["synthetic_only"], True)
        self.assertEqual(len(DATA["cases"]), 6)
        self.assertEqual(CASES.keys(), EXPECTED.keys())
        for field in ("call", "delivery"):
            self.assertEqual(len({c["source"][field] for c in CASES.values()}), 6)
        self.assertEqual(DATA["invariants"], dict(new_appointments=0, new_callbacks=0,
                         appointment_changes=0, approval_changes=0, source_overwrites=0,
                         customer_confirmations=0))
        self.assertNotRegex(json.dumps(DATA), r'(?i)https?://|@|\+\d|\b\d{7,}|phone|secret|token|transcript')

    def test_preservation_and_scope(self):
        for key, c in CASES.items():
            with self.subTest(case=key):
                roles, reason, fields = EXPECTED[key]
                self.assertEqual(c["roleplays"], roles)
                self.assertEqual(c["disputed"], fields)
                source, current, obs = c["source"], c["current"], c["observations"]
                self.assertEqual(set(source), {"principal", "tenant", "call", "delivery"})
                self.assertEqual(source["tenant"], "harbour")
                allowed = key != "unauthorized-source"
                self.assertEqual(source["principal"], "lab-a" if allowed else "lab-b")
                self.assertEqual("base" in c, key in ("competing-correction", "post-approval-change"))
                self.assertEqual("attempts" in c, key == "repeat-reconnect")
                refs = ["current"] + [v["id"] for v in obs]
                self.assertEqual(len(refs), len(set(refs)))
                paired = ("ambiguous-address", "mixed-callback-viewing", "competing-correction")
                self.assertEqual(len(obs), 2 if key in paired else 1)
                keys = {"id", "source", "roleplays", "disputed", "current", "observations", "expect"}
                self.assertEqual(set(c), keys | ({"base", "attempts"} & set(c)))
                self.assertEqual(source["call"], "lab-%02d" % roles[0] +
                                 ("-return" if key == "repeat-reconnect" else ""))
                self.assertEqual(source["delivery"], ("hold-" if allowed else "deny-") + "%02d" % roles[0])
                self.assertEqual(current["input_revision"], 2 if "base" in c else 1)
                self.assertEqual(c["expect"], dict(outcome="hold" if allowed else "deny",
                                 reason=reason, retain=refs if allowed else [],
                                 new_reviews=int(allowed), confirmed=False))
                self.assertIs(c["expect"]["confirmed"], False)
                self.assertIs(type(c["expect"]["new_reviews"]), int)
                for v in obs:
                    self.assertEqual(set(v), {"id", "input_revision", "fields"})
                    self.assertEqual(set(v["fields"]), set(fields))
                    self.assertEqual(v["input_revision"], current["input_revision"] + int("base" in c))
                for field in fields:
                    self.assertTrue(any(v["fields"][field] != current[field] for v in obs))
                for snapshot in [current] + [v["fields"] for v in obs]:
                    for slot in snapshot.get("slots", []):
                        self.assertTrue(slot.endswith("Z"))
                        self.assertIn(datetime.fromisoformat(slot).minute, (0, 30))

    def test_ambiguous_address(self):
        c = CASES["ambiguous-address"]
        self.assertEqual(c["current"], dict(input_revision=1, listing_ref=None,
                         street="Orchard Loop", building=None, unit=None))
        self.assertEqual([v["fields"] for v in c["observations"]],
                         [dict(building="12", unit="14"), dict(building="1214", unit=None)])

    def test_mixed_callback_viewing(self):
        c = CASES["mixed-callback-viewing"]
        s = c["current"]
        self.assertIs(s["callback"], True)
        self.assertIs(s["viewing"], True)
        self.assertIsNone(s["priority"])
        self.assertEqual(s["listing_ref"], "DEMO-UNIT-5")
        self.assertEqual(s["slots"], ["2032-02-05T16:00:00Z"])
        self.assertEqual({v["fields"]["priority"] for v in c["observations"]}, {"callback", "viewing"})

    def test_competing_correction(self):
        c = CASES["competing-correction"]
        self.assertEqual(c["base"], dict(appointment="lab-item-14", revision=1,
                         approval="lab-review-14", status="pending_approval"))
        a, b = c["observations"]
        self.assertEqual(a["input_revision"], b["input_revision"])
        self.assertEqual(c["current"]["listing_ref"], "DEMO-UNIT-6")
        self.assertEqual(c["current"]["slots"], ["2032-02-06T15:00:00Z"])
        self.assertEqual(a["fields"]["slots"], ["2032-02-07T15:00:00Z"])
        self.assertEqual(b["fields"]["slots"], c["current"]["slots"])

    def test_repeat_reconnect(self):
        c = CASES["repeat-reconnect"]
        self.assertEqual(c["current"], dict(input_revision=1, listing_ref="DEMO-UNIT-7",
                         prior_call=None, intent="check_prior_request"))
        self.assertEqual(c["observations"][0]["fields"]["prior_call"], "lab-09-original")
        self.assertNotEqual(c["observations"][0]["fields"]["prior_call"], c["source"]["call"])
        self.assertEqual(c["attempts"], [
            dict(session=session, delivery=c["source"]["delivery"], event=event)
            for session, event in [("one", "reply_lost_after_commit"),
                                   ("two", "retry_after_restart"), ("two", "duplicate")]
        ])

    def test_post_approval_change(self):
        c = CASES["post-approval-change"]
        self.assertEqual(c["base"], dict(appointment="lab-item-02", revision=1,
                         approval="lab-review-02", status="approved"))
        self.assertEqual(c["current"], dict(input_revision=2, listing_ref="DEMO-UNIT-3",
                         slots=["2032-02-03T19:00:00Z"]))
        self.assertEqual(c["observations"][0]["fields"], dict(listing_ref="DEMO-UNIT-4",
                         slots=["2032-02-04T15:30:00Z"]))

    def test_unauthorized_source(self):
        c = CASES["unauthorized-source"]
        scope = {"lab-a": "harbour", "lab-b": "cedar"}
        self.assertNotEqual(scope[c["source"]["principal"]], c["source"]["tenant"])
        self.assertEqual(c["current"], dict(input_revision=1, listing_ref=None, unit=None))
        self.assertEqual(c["observations"][0]["fields"], dict(unit="B"))
        self.assertEqual(c["expect"]["retain"], [])
        self.assertEqual(c["expect"]["new_reviews"], 0)


if __name__ == "__main__":
    unittest.main()
