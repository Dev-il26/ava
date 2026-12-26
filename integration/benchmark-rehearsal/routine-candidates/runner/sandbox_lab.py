"""Non-root disposable PG17/004 and unmodified local Core HTTP service."""
import json
import os
import secrets
import subprocess
import sys
import tempfile
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

import psycopg

from compare import Link, require
from private_lab import PacketReader, exc, lab
from rehearse import slot
from app.inquiries import new_call
from app.models import Intake
from app.service import request_approval

TEAM = "harbour"  # Lab tenancy only. No participant-selectable role or tenant.


def seed(facts, actor, private):
    old, current = facts["prior"], facts["instruction"]
    # Only directory fixtures need admin insert. Never write a transfer snapshot.
    with psycopg.connect(dbname="ava_core") as db:
        for entry in (old, current):
            db.execute("INSERT INTO transfer_units(business_id,listing_ref,unit) VALUES (%s,%s,%s)",
                       (TEAM, entry[-3], entry[-2]))

    # Import the earliest known fixture at revision 2, without creating a revision 1
    # instruction or performing an owner action. Core triggers project the review.
    raw = dict(exc.viewing(), input_revision=int(old[1]), listing_ref=old[-3],
               slots=[slot(old[-1])], event_id=old[0])
    data = Intake.model_validate(raw)
    with exc.session(TEAM) as db:
        call, _, created = new_call(db, TEAM, data)
        require(created and data.input_revision == 2)
        appt = db.execute("""
            INSERT INTO appointments
              (business_id,call_id,listing_ref,agent,starts_at,alternatives,status,revision)
            VALUES (%s,%s,%s,%s,%s,'[]','pending_approval',%s) RETURNING *""",
            (TEAM, call, data.listing_ref, data.agent, data.slots[0], data.input_revision)).fetchone()
        request_approval(db, TEAM, appt)
        db.execute("""INSERT INTO tasks(business_id,appointment_id,owner_ref,next_action,status,due_at)
                      VALUES (%s,%s,%s,'obtain_approval','open',least(now()+interval '30 minutes',%s))""",
                   (TEAM, appt["id"], data.agent, data.slots[0]))
        db.execute("""INSERT INTO follow_ups(business_id,appointment_id,due_at,status)
                      SELECT business_id,appointment_id,due_at,'scheduled' FROM tasks
                      WHERE business_id=%s AND appointment_id=%s""", (TEAM, appt["id"]))

    aid = str(appt["id"])
    prior = dict(appointment_id=aid, revision=appt["revision"], approval_id=str(appt["approval_id"]))
    link = Link(TEAM, "", aid, 0, prior["revision"], facts["link"][0],
                facts["crm"][0], facts["showing"][0], slot(facts["link"][1]))

    def review():
        item, = actor.read(link, queue=True)["items"]
        require(item["appointment_id"] == aid and item["confirmed"] is False)
        require(item["integrity"]["held"] is False and item["source_status"] == "pending_approval")
        return item

    first = review()
    require(first["appointment_revision"] == 2)
    amend = exc.correction(raw, prior, event_id=current[0], input_revision=int(current[1]),
                           listing_ref=current[-3], slots=[slot(current[-1])])
    receipt = exc.send(amend, path="amendment")
    require(receipt["confirmed"] is False and receipt["status"] == "pending_approval")
    require(receipt["revision"] == receipt["input_revision"] == 3 and receipt["appointment_id"] == aid)
    require(receipt["approval_id"] != prior["approval_id"] and receipt["duplicate"] is False)
    last = review()
    require(last["review_id"] == first["review_id"] and last["revision"] > first["revision"])
    require(last["appointment_revision"] == receipt["revision"])
    private.update([aid, last["review_id"], raw["call_id"], raw["agent"], *raw["buyer"].values(),
                    prior["approval_id"], receipt["approval_id"], old[0], current[0], facts["link"][0]])
    return replace(link, review=last["review_id"], review_revision=last["revision"],
                   request_revision=receipt["revision"])


def exercise(folder, facts, operate, env):
    actor = PacketReader(TEAM, exc.key("alice"))
    private = {v for v in env.values() if len(v) == 64}
    private.update(["Bearer ", "preview_tag", "FICT-PROP-", "2032-02-"])
    with lab.api(folder):
        binding = seed(facts, actor, private)
        before = exc.rows()
        assert len(before) == 34 and not before["cedar", "appointments"]
        assert len(before[TEAM, "tasks"]) == len(before[TEAM, "review_items"]) == 1
        assert [x["input_revision"] for x in before[TEAM, "calls"]] == [3]
        assert sorted((x["revision"], x["status"]) for x in before[TEAM, "approval_requests"]) == [
            (2, "superseded"), (3, "pending")]
        assert not any(before[t, "confirmation_checks"] for t in (TEAM, "cedar"))
        actor.trace.clear()
        with patch.dict(os.environ, {}, clear=True):
            status = operate(binding, actor)
        assert exc.rows() == before

    logs = (folder / "api.log").read_text()
    events = [json.loads(line) for line in logs.splitlines()]
    routes = {"reviews": ("GET", "/v1/{business}/reviews"),
              "preview": ("POST", "/v1/{business}/reviews/{review_id}/transfer")}
    routes["copy_check"] = routes["preview"]
    expected = [routes["reviews"], ("POST", "/v1/{business}/webhooks/amendment"), routes["reviews"]]
    expected.extend(routes[op] for op, _ in actor.trace)
    assert [(e["method"], e["route"]) for e in events] == expected
    assert all(e["status"] == 200 and set(e) == {"time","request_id","method","route","status","ms","error"}
               for e in events)
    logs += (folder / "database.log").read_text()
    assert not any(value in logs for value in private)
    ops = " ".join(op for op, _ in actor.trace)
    print("PG17/004 | 2 -> 3 | 34 sets unchanged | no confirmation checks | logs clean |", ops,
          file=sys.stderr)
    return status


# Same private lifecycle as BENCH, with only this one fixture and no old suite.
def run(facts, operate):
    assert " 17." in subprocess.check_output(["postgres", "--version"], text=True)
    os.chdir(exc.CORE)
    for port in (lab.PORT, 8000):
        lab.available(port)
    with tempfile.TemporaryDirectory(prefix="ava-qa01b-", dir="/tmp") as tmp:
        folder = Path(tmp)
        env = {k: os.environ[k] for k in ("PATH", "LD_LIBRARY_PATH", "PYTHONTZPATH") if k in os.environ}
        env.update(PGHOST=lab.HOST, PGPORT=str(lab.PORT), PGUSER="postgres", PGDATA=str(folder/"pg"),
                   AVA_DB_HOST=lab.HOST, AVA_DB_PORT=str(lab.PORT), AVA_DISPOSABLE_FIXTURES="yes",
                   HARBOUR_REVIEW_TRANSFER="alice", HARBOUR_REVIEW_HISTORY="alice")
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
                status = exercise(folder, facts, operate, env)
    assert not folder.exists()
    for port in (lab.PORT, 8000):
        lab.available(port)
    print("Private lab removed and both ports released.", file=sys.stderr)
    return status
