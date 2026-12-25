"""Disposable Core only. Reuse the frozen EXC and Core lab helpers, never their suites."""
import json
import os
import re
import secrets
import subprocess
import sys
import tempfile
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

import gate as exc
from compare import Blocked, Link, Reviewer, require
from gate import lab


class PacketReader(Reviewer):
    def read(self, *args, **kwargs):
        result = super().read(*args, **kwargs)
        if kwargs.get("queue"):
            # This lab fixes the history grant to Harbour Alice only.
            require(self.tenant == "harbour" and result["reviewer"] == "alice")
        return result


def seed(alice, slot, private):
    bindings = {}
    for code, old, previous, new, current in (
        ("elm", "DEMO-UNIT-3", "02-03/14:00", "DEMO-UNIT-4", "02-04/10:30"),
        ("reed", "DEMO-UNIT-4", "02-05/13:00", "DEMO-UNIT-3", "02-06/09:30"),
        ("ash", "DEMO-UNIT-3", "02-09/15:30", "DEMO-UNIT-4", "02-10/11:00"),
        ("pine", "DEMO-UNIT-4", "02-11/10:00", "DEMO-UNIT-3", "02-12/14:30"),
        ("control", "DEMO-UNIT-3", "02-16/14:00", "DEMO-UNIT-4", "02-17/10:30"),
    ):
        request = dict(exc.viewing(), listing_ref=old, slots=[slot(previous)])
        first = exc.send(request)
        amended = exc.correction(request, first, listing_ref=new, slots=[slot(current)])
        receipt = exc.send(amended, path="amendment")
        aid = receipt["appointment_id"]
        assert first["appointment_id"] == aid and receipt["revision"] == 2
        assert first["confirmed"] is receipt["confirmed"] is False
        if code == "control":
            conflict = exc.send(dict(amended, listing_ref="WITHHELD-CONFLICT"), path="amendment", expected=409)
            assert conflict["confirmed"] is False
        # Only the signed receipt identifies the review. No external record IDs here.
        stub = Link("harbour", "", aid, 0, 2, code, "", "", "")
        row, = [r for r in alice.read(stub, queue=True)["items"] if r["appointment_id"] == aid]
        assert row["integrity"]["held"] is (code == "control") and row["appointment_revision"] == 2
        private.update([aid, row["review_id"], first["approval_id"], receipt["approval_id"],
                        request["call_id"], request["event_id"], amended["event_id"], *request["buyer"].values()])
        bindings[code] = replace(stub, review=row["review_id"], review_revision=row["revision"])
    return bindings


def exercise(folder, env, session, packet, slot):
    actors = [PacketReader("harbour", exc.key(name)) for name in ("alice", "bob", "observer")]
    actors.append(PacketReader("harbour", exc.key("alice", "cedar")))
    alice = actors[0]
    private = {v for v in env.values() if re.fullmatch("[a-f0-9]{64}", v)}
    private.update(["Bearer ", "WITHHELD-CONFLICT", "DEMO-UNIT-", "preview_tag", "2032-02-"])
    with lab.api(folder):
        bindings = seed(alice, slot, private)
        held = replace(bindings.pop("control"), case="elm")
        before = exc.rows()
        assert len(before["harbour", "tasks"]) == len(before["harbour", "review_items"]) == 5
        assert not before["cedar", "tasks"] and not before["harbour", "confirmation_checks"]
        alice.trace.clear()
        with patch.dict(os.environ, {}, clear=True):
            # Negative controls use the same pre-display gate. No participant role switch.
            for actor in actors:
                try:
                    packet("elm", held if actor is alice else bindings["elm"], actor)
                except Blocked:
                    assert actor.trace == [("reviews", 401 if actor is actors[-1] else 200)]
                else:
                    raise AssertionError
            session(bindings, alice)
        assert exc.rows() == before
    logs = (folder / "api.log").read_text()
    events = [json.loads(line) for line in logs.splitlines()]
    trace = [op for actor in actors for op, _ in actor.trace]
    assert len(events) == 16 + len(trace)  # 10 seed events, 1 conflict, 5 bindings
    allowed = {("GET", "/v1/{business}/reviews"), ("POST", "/v1/{business}/reviews/{review_id}/transfer")}
    assert all((x["method"], x["route"]) in allowed for x in events[16:])
    assert all(set(x) == {"time","request_id","method","route","status","ms","error"}
               and x["status"] < 500 for x in events)
    logs += (folder / "database.log").read_text()
    assert not any(v in logs for v in private)
    print(f"Checks OK | four access stops | 34 table sets unchanged | 5 tasks | logs clean | "
          f"queues {trace.count('reviews')} previews {trace.count('preview')} tags {trace.count('copy_check')}",
          file=sys.stderr)


def run(session, packet, slot):
    assert " 17." in subprocess.check_output(["postgres", "--version"], text=True)
    os.chdir(exc.CORE)
    for port in (lab.PORT, 8000):
        lab.available(port)
    with tempfile.TemporaryDirectory(prefix="ava-bench01-", dir="/tmp") as tmp:
        folder = Path(tmp)
        env = {k: os.environ[k] for k in ("PATH", "LD_LIBRARY_PATH", "PYTHONTZPATH") if k in os.environ}
        env.update(PGHOST=lab.HOST, PGPORT=str(lab.PORT), PGUSER="postgres", PGDATA=str(folder/"pg"),
                   AVA_DB_HOST=lab.HOST, AVA_DB_PORT=str(lab.PORT), AVA_DISPOSABLE_FIXTURES="yes",
                   HARBOUR_REVIEW_TRANSFER="alice,bob", HARBOUR_REVIEW_HISTORY="alice")
        for k in ["PGPASSWORD", "AVA_DB_PASSWORD", "N8N_DB_PASSWORD"] + [
            t+"_"+role for t in ("HARBOUR", "CEDAR")
            for role in ("OWNER", "HOOK", "REVIEW_ALICE", "REVIEW_BOB", "REVIEW_OBSERVER")]:
            env[k] = secrets.token_hex(32)
        with patch.dict(os.environ, env, clear=True):
            lab.run("initdb", "--encoding=UTF8", "--locale=C", "--auth=scram-sha-256", "-U", "postgres",
                    "--pwfile=/dev/stdin", input=(env["PGPASSWORD"]+"\n").encode())
            with (folder/"pg/postgresql.conf").open("a") as f:
                print(f"listen_addresses='127.0.0.1'\nunix_socket_directories=''\nport={lab.PORT}", file=f)
                print("log_min_error_statement=panic\nlog_parameter_max_length_on_error=0", file=f)
            with lab.database(folder):
                for step in ("bootstrap", "001", "002", "003", "004"):
                    lab.migrate(step)
                exercise(folder, env, session, packet, slot)
    assert not folder.exists()
    for port in (lab.PORT, 8000):
        lab.available(port)
    print("Private lab removed and both ports released.", file=sys.stderr)
