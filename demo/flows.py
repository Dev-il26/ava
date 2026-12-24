"""Only hash-matched synthetic Voice inputs can drive these five scripts."""

import hashlib
import json
import os
import subprocess as sp
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

HERE = Path(__file__).resolve().parent
VOICE_CASES = "f030d4210c2113783dcecb5e6dbd224478507ed8"
DIGESTS = {
    n[:-5]: sha
    for sha, n in (
        line.split() for line in (HERE / "voice.sha256").read_text().splitlines()
    )
}


def packet(name, path=None):
    if name not in DIGESTS:
        raise ValueError("Unknown case")
    if path is None and os.getenv("AVA_DEMO_FIXTURES"):
        path = Path(os.environ["AVA_DEMO_FIXTURES"]) / (name + ".json")
    if path is None:
        data = sp.check_output(
            [
                "git",
                "cat-file",
                "blob",
                VOICE_CASES + ":demo-voice/fixtures/" + name + ".json",
            ],
            cwd=HERE,
        )
    else:
        if not path.is_file() or path.stat().st_size > 65536:
            raise ValueError("Expected a local file up to 64 KiB")
        data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != DIGESTS[name]:
        raise ValueError("Voice scenario hash mismatch")
    return data.decode()


def inputs(lab, scenario, raw):
    from adapter import encode, normalize, parse

    if hashlib.sha256(raw.encode()).hexdigest() != DIGESTS[scenario]:
        raise ValueError("Unknown input")
    spec = parse(raw.encode())
    assert (
        spec["id"] == scenario
        and spec["simulation_only"] is True
        and spec["confirmed"] is False
    )
    records = []
    for step in spec["events"]:
        data = encode(step["envelope"])
        cid, _, rev, item = normalize(data, lab.cfg["assistant"])
        assert cid == spec["call_id"] and item["final"]
        if any(datetime.fromisoformat(t) <= datetime.now(UTC) for t in item["slots"]):
            raise ValueError("Fixture expired")
        records.append((data, cid, rev, item))
    return records


class Journey:
    def __init__(self, lab, http, records):
        self.lab = lab
        self.http = http
        self.records = records
        self.trace = []
        self.writes = []

    def send(self, path, headers, body):
        assert path in {
            "/v1/harbour/webhooks/" + p
            for p in ("viewing", "callback", "amendment", "reconcile")
        }
        assert "authorization" not in {k.lower() for k in headers}
        route = path.split("/")[-1]
        if route != "reconcile":
            self.writes.append((route, json.loads(body)["event_id"]))
        code, data = self.http(8000, path, body, headers)
        self.trace.append([path.split("/")[-1], code])
        if code == 200:
            assert data["confirmed"] is False
        return code, data

    def submit(self, index, delivery):
        result = self.lab.voice.receive(
            "Bearer " + self.lab.bearer, self.records[index][0]
        )
        out = json.loads(result["results"][0]["result"])
        assert (
            out["showing"] == "unverified"
            and out["confirmed"] is False
            and out["delivery"] == delivery
        )

    def current(self, index=0):
        _, cid, rev, _ = self.records[index]
        live = self.lab.voice.current(self.send, cid, rev)
        assert live["event_recorded"] and live["confirmed"] is False
        return live

    def read(self, index=0):
        live = self.current(index)
        view = self.lab.desk("appointments/" + live["appointment_id"])
        assert view["id"] == live["appointment_id"]
        assert all(
            view[k] == live[k]
            for k in ("approval_id", "status", "input_revision", "revision")
        )
        return view

    def act(self, card, action, expected=200, **extra):
        cmd = dict(
            action=action,
            event_id=extra.pop("event_id", str(uuid4())),
            **extra,
            **{k: card[k] for k in ("approval_id", "revision", "input_revision")},
        )
        data = self.lab.desk("appointments/" + card["id"] + "/actions", cmd, expected)
        self.trace.append([action, expected])
        assert (
            data["detail"]["id"] == card["id"] and data["detail"]["confirmed"] is False
        )
        return data

    def stage(self, base):
        _, cid, rev, _ = self.records[1]
        self.lab.voice.stage_amendment(
            self.send, cid, rev, base["revision"], base["approval_id"]
        )

    def history(self, card, expected):
        assert [entry["action"] for entry in card["history"]] == expected
        stored = self.lab.sql(
            "SELECT action FROM audit_history WHERE appointment_id=%s ORDER BY seq",
            (card["id"],),
        )
        assert [r["action"] for r in stored] == expected
        assert self.lab.counts()["appointments"] == 1
        return dict(
            appointment_id=card["id"],
            revision=card["revision"],
            input_revision=card["input_revision"],
            status=card["status"],
            audit=expected,
        )


@contextmanager
def fictional(lab):
    # Only the test fixture process knows how to return positive proofs.
    lab.marker.touch(exist_ok=False)
    lab.stop(lab.api)
    try:
        lab.start_api(True)
        yield
    finally:
        lab.stop(lab.api)
        lab.start_api(False)
        lab.marker.unlink()


def play(lab, scenario, raw, http):
    from adapter import Rejected
    from intake_v02 import Voice

    records = inputs(lab, scenario, raw)
    spec = json.loads(raw)
    lab.case = scenario
    j = Journey(lab, http, records)
    result = {"confirmed": False, "checks": j.trace, "manual_review": False}
    step = spec["events"][0]
    expected = spec["downstream_expect"]
    actions = [a for row in spec["events"] for a in row["downstream_after"]]
    history = ["requested"]

    def desk(card, kind):
        action = actions.pop(0)
        assert action["action"] == kind
        answer = j.act(card, kind, action["http"], event_id=action["event_id"])
        assert answer["detail"]["status"] == action["status"]
        if action["http"] == 200:
            history.append(kind)
        return answer["detail"]

    def deliver(i):
        expectation = spec["events"][i]["voice"]
        assert lab.voice.drain_one(j.send) == expectation["drain"]
        assert j.writes[-1] == (expectation["route"], expectation["event_id"])
        live = j.current(i)
        assert (live["revision"], live["status"], live["input_revision"]) == (
            expectation["revision"],
            expectation["status"],
            records[i][2],
        )
        return live

    def complete(**values):
        assert not actions
        counts = lab.counts()
        assert all(counts[k] == expected[k] for k in ("appointments", "callbacks"))
        if "status" in expected:
            assert values["status"] == expected["status"]
        return {**result, **values, "complete": True}

    def restart():
        lab.restart()
        lab.start_api(False)
        lab.voice = Voice(
            lab.root / "outbox.sqlite",
            **lab.cfg,
            bearer=lab.bearer,
            hook=lab.keys["HARBOUR_HOOK"],
        )

    j.submit(0, step["voice"]["receive"])
    if scenario == "manual-review-conflict":
        assert lab.voice.drain_one(j.send) == "idle"
        before = lab.voice.queue()
        assert before[0]["delivery"] == "review"
        try:
            j.submit(1, "review")
        except Rejected as exc:
            assert str(exc) == "revision_conflict"
        else:
            raise AssertionError("conflict was accepted")
        assert lab.voice.drain_one(j.send) == "idle" and lab.voice.queue() == before
        assert not j.trace and not lab.counts()["events"]
        assert lab.sql("SELECT count(*) AS n FROM calls")[0]["n"] == 0
        lab.show()
        return complete(
            manual_review=True, status="revision_conflict", snapshot_preserved=True
        )
    live = deliver(0)
    if scenario == "callback-only":
        assert live["appointment_id"] is None
        restart()
        assert j.current() == live
        j.submit(0, "acknowledged")
        assert lab.voice.drain_one(j.send) == "idle" and len(j.writes) == 1
        assert lab.sql(
            "SELECT id FROM callback_requests WHERE status='pending_review' AND id=%s",
            (live["callback_id"],),
        )
        lab.show()
        return complete(
            callback_id=live["callback_id"],
            status="pending_review",
            manual_review=True,
            restarted=True,
        )
    base = j.read()
    lab.show(base)
    yield dict(result, **j.history(base, history), complete=False)
    approved = desk(base, "approve")
    assert approved == j.read()
    lab.show(approved)
    yield dict(result, **j.history(approved, history), complete=False)

    if scenario == "provider-block":
        action = actions.pop(0)
        assert action["action"] == "confirm" and action["http"] == 409
        denial = lab.show(approved, blocked=action["event_id"])
        assert denial["error"] == action["error"] and denial["confirmed"] is False
        assert denial["checks"] == {
            "realtor_calendar": "unconfigured",
            "listing_side": "unconfigured",
        }
        j.trace.append(["confirm", 409])
        result["blocked"] = denial["checks"]
        card = j.read()
        assert card == approved and lab.counts()["proofs"] == 0
    elif scenario == "correction":
        j.submit(1, "review")
        assert lab.voice.queue()[0]["reason"] == "correction_after_attempt"
        assert lab.voice.drain_one(j.send) == "idle"
        j.stage(approved)
        deliver(1)
        card = j.read(1)
        assert card["id"] == base["id"] and card["approval_id"] != base["approval_id"]
        assert card["listing_ref"] == records[1][3]["listing_ref"]
        assert datetime.fromisoformat(card["starts_at"]) == datetime.fromisoformat(
            records[1][3]["slots"][0]
        )
        assert desk(approved, "confirm") == card
        rows = lab.sql(
            "SELECT status FROM approval_requests WHERE appointment_id=%s ORDER BY revision",
            (card["id"],),
        )
        assert [r["status"] for r in rows] == expected["approvals"]
        history.append("amend")
        lab.show(card)
    elif scenario == "clean-fixture":
        with fictional(lab):
            card = desk(approved, "confirm")
            assert card == j.read() and j.current()["showing"] == "manual_review"
            (proof,) = lab.sql("SELECT * FROM confirmation_checks")
            assert (
                str(proof["appointment_id"]) == card["id"]
                and str(proof["approval_id"]) == card["approval_id"]
            )
            assert (
                proof["business_id"] == "harbour"
                and proof["revision"] == card["revision"]
            )
            assert (
                proof["agent"] == card["agent"]
                and proof["listing_ref"] == card["listing_ref"]
            )
            assert proof["starts_at"] == datetime.fromisoformat(card["starts_at"])
            assert proof["ends_at"] - proof["starts_at"] == timedelta(minutes=30)
            assert proof["expires_at"] > proof["verified_at"]
            checks = proof["proofs"]
            assert set(checks) == {"realtor_calendar", "listing_side"}
            assert checks["realtor_calendar"]["travel_verified"] is True
            assert (
                checks["realtor_calendar"]["decision"] == "available"
                and checks["listing_side"]["decision"] == "approved"
            )
        assert card == j.read()
        result["simulation_only"] = True
        lab.show(card)
        snapshot = j.history(card, history)
        snapshot["status"] = "simulation_only"
        yield dict(result, **snapshot, complete=False)
        card = desk(card, "cancel")
        restart()
        assert card == j.read() and j.current()["showing"] == "cancelled"
        result["restarted"] = True
        lab.show(card)
    else:
        raise AssertionError("unknown case")
    return complete(**j.history(card, history))


def advance(lab, automatic=False):
    while True:
        try:
            lab.result = next(lab.steps)
        except StopIteration as done:
            lab.result = done.value
            lab.steps = None
            return
        if not automatic:
            return
