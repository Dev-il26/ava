import concurrent.futures
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from adapter import Intake, Rejected, encode, parse
from offline import CONFIG, fixture, FakeCore

AUTH = "Bearer " + CONFIG["bearer"]


def event(name="view", **changes):
    obj = parse(fixture(name))
    obj["message"]["toolCallList"][0]["function"]["arguments"].update(changes)
    return encode(obj)


class Tests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)/"test.sqlite"
        self.now = 1800000000
        self.clock = lambda: self.now
        self.core = FakeCore(self.clock)
        self.restart()

    def restart(self):
        self.a = Intake(self.path, clock=self.clock, **CONFIG)

    def push(self, name="view", **kw):
        return json.loads(self.a.receive(AUTH,event(name,**kw))["results"][0]["result"])

    def row(self):
        return self.a.queue()[0]

    def test_provider(self):
        for token in (None, "", AUTH+" ", "Bearer wrong", CONFIG["hook"]):
            with self.assertRaisesRegex(Rejected,"unauthorized"):
                self.a.receive(token,b"bad json")
        self.assertEqual(self.a.queue(), [])

    def test_wrong_assistant_and_database(self):
        with self.assertRaises(Rejected):
            self.a.receive(AUTH,fixture("view").replace(b"fictional-ava",b"other"))
        with self.assertRaises(Rejected):
            Intake(self.path, **dict(CONFIG,business="cedar"))

    def test_malformed(self):
        for bad in (b'{"message":1,"message":2}',b"{}",b"x"*32769,b"\xff",
                    event(confirmed=True),event(agent="forged"),event(phone="ext12"),
                    event(revision=True),event(email="x"),event(corrections=[{"revision":3}]),
                    event(times=[] ,callback=False),event(listing="https://example.invalid")):
            with self.assertRaises(Rejected):
                self.a.receive(AUTH,bad)
        self.assertEqual(self.a.queue(),[])

    def test_draft_and_order(self):
        self.push("draft")
        self.assertEqual(self.a.drain_one(self.core),"idle")
        self.push()
        self.push("correction")
        self.assertEqual(self.push()["intake"],"duplicate")
        self.assertEqual(self.a.drain_one(self.core),"acknowledged")
        item=parse(next(iter(self.core.records.values()))[0])
        self.assertEqual(item["buyer"],dict(full_name="Morgan Sample",
                        phone="+19055550142",email="sample1478@example.invalid"))
        self.assertEqual(item["listing_ref"],"DEMO-UNIT-4")
        self.assertEqual(item["slots"],["2032-02-04T15:30:00+00:00"])
        self.assertNotIn("callback",item)
        self.assertFalse(self.row()["latest"]["callback"])
        self.assertEqual(self.row()["receipt"]["revision"],1)
        self.assertEqual(self.row()["revision"],3)

    def test_stale_conflict(self):
        self.push("correction")
        self.assertEqual(self.push()["intake"],"stale")
        with self.assertRaisesRegex(Rejected,"revision_conflict"):
            self.push("correction",final=False)
        self.assertEqual(self.row()["revision"],3)

    def test_callback_only(self):
        self.push("callback")
        self.restart()
        self.assertEqual(self.push("callback")["intake"],"duplicate")
        self.assertEqual(len(self.a.queue()),1)
        self.assertEqual(self.row()["delivery"],"callback_review")
        self.assertEqual(self.a.drain_one(self.core),"idle")
        self.assertFalse(self.core.records)

    def test_parallel_replay(self):
        with concurrent.futures.ThreadPoolExecutor(6) as pool:
            results=list(pool.map(lambda _: self.push()["intake"],range(10)))
            sent=list(pool.map(lambda _: self.a.drain_one(self.core),range(6)))
        self.assertEqual(results.count("stored"),1)
        self.assertEqual(sent.count("acknowledged"),1)
        self.assertEqual(len(self.core.records),1)
        self.assertEqual(len(self.a.queue()),1)
        self.assertTrue(self.row()["latest"]["callback"])

    def test_rewrapped_retry(self):
        self.push()
        obj=parse(fixture("view"))
        tool=obj["message"]["toolCallList"][0]
        tool["id"]="new-attempt"
        tool["function"]["arguments"]=json.dumps(tool["function"]["arguments"])
        res=self.a.receive(AUTH,encode(obj))["results"][0]
        self.assertEqual(res["toolCallId"],"new-attempt")
        self.assertEqual(json.loads(res["result"])["intake"],"duplicate")

    def test_time(self):
        for times in [["2032-03-14T02:30:00-05:00"],["2032-07-01T09:00:00-05:00"],
                      ["2032-01-01T09:00"],["2032-01-01T09:15Z"],
                      ["2032-01-01T09:00Z","2032-01-01T04:00-05:00"]]:
            with self.assertRaises(Rejected):
                self.push(times=times)
        self.push(times=["2032-11-07T01:30-04:00","2032-11-07T01:30-05:00"])
        self.assertEqual(len(set(self.row()["latest"]["slots"])),2)

    def test_expired(self):
        self.push(times=["2020-01-01T00:00Z"])
        self.assertEqual(self.a.drain_one(self.core),"review")
        self.assertFalse(self.core.records)

    def test_outage_and_restart(self):
        self.push()
        self.assertEqual(self.a.drain_one(lambda *_:(503,{})),"retry")
        self.restart()
        self.assertEqual(self.a.drain_one(self.core),"idle")
        self.now+=400
        self.assertEqual(self.a.drain_one(self.core),"acknowledged")
        self.assertFalse(self.row()["confirmed"])

    def test_lost_response(self):
        self.push()
        def lose(*args):
            self.core(*args)
            raise TimeoutError()
        self.a.drain_one(lose)
        self.now+=500
        self.restart()
        self.a.drain_one(self.core)
        self.assertTrue(self.row()["receipt"]["duplicate"])
        self.assertEqual(len(self.core.records),1)

    def test_crash_lease(self):
        self.push()
        def crash(*args):
            self.core(*args)
            raise SystemExit()
        with self.assertRaises(SystemExit):
            self.a.drain_one(crash)
        self.restart()
        self.now+=61
        self.assertEqual(self.a.drain_one(self.core),"acknowledged")
        self.assertEqual(len(self.core.records),1)

    def test_correction_during_send(self):
        self.push()
        def race(*args):
            self.push("correction")
            return self.core(*args)
        self.assertEqual(self.a.drain_one(race),"review")
        self.assertEqual(self.row()["sent_revision"],2)
        self.assertEqual(self.row()["revision"],3)
        self.assertTrue(self.row()["receipt"])
        self.assertFalse(self.row()["confirmed"])

    def test_late_correction(self):
        self.push()
        self.a.drain_one(self.core)
        self.push("correction")
        self.assertEqual(self.row()["reason"],"correction_after_attempt")
        self.assertEqual(self.a.drain_one(self.core),"idle")
        self.assertEqual(len(self.core.records),1)

    def test_false_confirmation(self):
        self.push()
        def forged(*args):
            _,data=self.core(*args)
            return 200,dict(data,status="confirmed",revision=2)
        self.assertEqual(self.a.drain_one(forged),"review")
        self.assertFalse(self.push()["confirmed"])
        self.assertEqual(self.row()["showing"],"pending")

    def test_outage_limit(self):
        self.push()
        for _ in range(8):
            self.a.drain_one(lambda *_:(503,{}))
            self.now+=600
        self.assertEqual(self.row()["delivery"],"review")
        self.assertEqual(self.row()["reason"],"http_503")

    def test_conflict_review(self):
        self.push()
        self.assertEqual(self.a.drain_one(lambda *_:(409,{})),"review")
        self.assertEqual(self.row()["reason"],"http_409")

    def test_failed_storage_no_ack(self):
        with sqlite3.connect(self.path) as db:
            db.execute("CREATE TRIGGER stop BEFORE INSERT ON requests BEGIN SELECT RAISE(ABORT,'full'); END")
        with self.assertRaises(sqlite3.Error):
            self.push()
        with sqlite3.connect(self.path) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM history").fetchone()[0],0)

    def test_recover_exhausted_outage(self):
        self.push()
        for _ in range(8):
            self.a.drain_one(lambda *_:(503,{}))
            self.now+=301
        self.restart()
        with self.assertRaises(Rejected):
            self.a.resume_outage("fiction-01",1)
        self.a.resume_outage("fiction-01",2)
        self.assertEqual(self.a.drain_one(self.core),"acknowledged")
        self.assertEqual(len(self.core.records),1)
        self.push("correction")
        with self.assertRaises(Rejected):
            self.a.resume_outage("fiction-01",3)

    def test_incomplete_receipt_no_success(self):
        self.push()
        self.assertEqual(self.a.drain_one(lambda *_:(200,{"success":True})),"review")
        self.assertIsNone(self.row()["receipt"])

    def test_old_receipt_cannot_approve_new_revision(self):
        self.push()
        self.a.drain_one(self.core)
        self.push("correction")
        result=self.push("view")
        self.assertEqual(result["revision"],3)
        self.assertFalse(result["confirmed"])
        self.assertEqual(result["delivery"],"review")
        self.assertEqual(self.row()["latest"]["listing_ref"],"DEMO-UNIT-4")

    def test_same_number_separate_calls(self):
        self.push()
        self.a.receive(AUTH,fixture("view").replace(b"fiction-01",b"fiction-02"))
        self.assertEqual(len(self.a.queue()),2)
        for _ in range(2):
            self.a.drain_one(self.core)
        self.assertEqual(len(self.core.calls),2)
