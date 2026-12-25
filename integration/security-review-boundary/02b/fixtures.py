"""Supervisor only. Never imported by the read process."""
import hashlib
import json
import os
import secrets
import sys
from pathlib import Path
from uuid import UUID

import psycopg
from psycopg import sql

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "core"))
from app.models import Callback, Decision, Intake
from app.review_contract import ExceptionIntake
from app.reviews import intake
from app.service import command
from tests import review_lab as lab
from tests.client import unique, viewing
from tests.test_reviews import dispute
from tests.test_safety import callback_data

ROLES = {"alice":"reviewer", "bob":"reviewer", "tri":"triage", "dispatch":"dispatcher",
         "watch":"observer", "admin":"owner", "judge":"adjudicator", "voice":"review_hook",
         "source":"intake_hook", "other":"unknown"}
TOKENS, IDS, REFS = {}, {}, {}
PRIVATE = {"Bearer ", "FICTION-", "example.invalid", "harbour", "cedar", "alice", "bob"}


def database():
    return psycopg.connect(dbname="ava_core", autocommit=True)


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def issue(db, label, actor, tenant="harbour", epoch=1):
    value = TOKENS[label] = secrets.token_hex(32)
    PRIVATE.update([value, digest(value)])
    db.execute("INSERT INTO rr.credential VALUES (%s,%s,%s,%s,%s,true)",
               (digest(value), tenant, actor, ROLES[actor], epoch))


def shift(db, case, actor, expected):
    # Real review row and history trigger. Grant changes require separate fixture SQL.
    result = db.execute("""UPDATE review_items SET status='assigned',assignee=%s,
        actor='alice',action='assign',revision=revision+1,updated_at=clock_timestamp()
        WHERE review_id=%s AND revision=%s RETURNING revision""", (actor, IDS[case], expected))
    assert result.fetchone() == (expected+1,)


def seed(db):
    assert db.execute("SELECT array_agg(version ORDER BY version) FROM schema_migrations").fetchone() == ([1,2,3,4],)
    for i, name in enumerate(("mine","peer","open","held","held_assigned","resolved","cancelled",
                              "closed_hold","outside","stale","foreign","exception","ungranted")):
        tenant = "cedar" if name == "foreign" else "harbour"
        marker = "FICTION-" + unique()
        PRIVATE.add(marker)
        if name in ("exception", "held", "held_assigned"):
            d = dispute()
            d["disputed_fields"][0]["proposed"] = marker
            def submit():
                h = hashlib.sha256(json.dumps(d).encode()).hexdigest()
                return intake(tenant, (ExceptionIntake(**d), h))
            rid = submit()["review_id"]
            if name.startswith("held"):
                d["reason"] = "other"
                assert submit().status_code == 409
        else:
            callback = name in ("open","resolved","outside")
            d = callback_data() if callback else viewing()
            d["buyer"] = dict(full_name=marker, email=marker+"@example.invalid", phone=f"+190555501{i:02d}")
            PRIVATE.add(d["buyer"]["phone"])
            if not callback:
                d.update(listing_ref=marker, agent="agent-"+unique())
                PRIVATE.update([d["agent"], *d["slots"]])
            model = Callback if callback else Intake
            receipt = command(tenant, model(**d), raw=json.dumps(d).encode())
            assert receipt["confirmed"] is False
            PRIVATE.update(v for k,v in receipt.items() if k.endswith("_id"))
            ref = receipt["callback_id" if callback else "appointment_id"]
            rid, = db.execute("SELECT review_id FROM review_items WHERE appointment_id=%s OR callback_id=%s",
                              (ref,ref)).fetchone()
            if name in ("cancelled", "closed_hold"):
                command(tenant, Decision(action="cancel", approval_id=receipt["approval_id"],
                                         event_id=unique()), UUID(ref))
                if name == "closed_hold":
                    d["listing_ref"] = "FICTION-CONFLICT"
                    assert command(tenant, Intake(**d), raw=json.dumps(d).encode()).status_code == 409
                assert db.execute("""SELECT status,resolution,held_at IS NOT NULL FROM review_items
                    WHERE review_id=%s""", (rid,)).fetchone() == ("resolved","source_closed",name=="closed_hold")
        PRIVATE.update([d["event_id"],d["call_id"],str(rid),rid.hex])
        IDS[name] = rid
        if name in ("mine","peer","stale","exception","foreign","ungranted","held_assigned","resolved"):
            # held_assigned deliberately tests a noncanonical assigned + held state.
            shift(db, name, "bob" if name == "peer" else "alice", 2 if name=="held_assigned" else 1)
        if name == "resolved":
            db.execute("""UPDATE review_items SET status='resolved',resolution='handled',
                       action='resolve',revision=revision+1 WHERE review_id=%s""", (rid,))

    for label in [*ROLES, "foreign"]:
        tenant, actor = ("cedar","alice") if label=="foreign" else ("harbour",label)
        db.execute("INSERT INTO rr.principal VALUES (%s,%s,%s,1,true)", (tenant,actor,ROLES[actor]))
        issue(db, label, actor, tenant)
        # Grant rows even to negative controls. A grant alone cannot release a record.
        for name, rid in IDS.items():
            if (label=="foreign") != (name=="foreign"):
                continue
            if name=="outside" or (name=="ungranted" and actor=="alice"):
                continue
            ref, = db.execute("""INSERT INTO rr.scope(tenant,actor,role_name,review_id,review_revision,active)
                SELECT business_id,%s,%s,review_id,revision-%s,true FROM review_items WHERE review_id=%s
                RETURNING opaque_ref""", (actor,ROLES[actor],int(name=="stale"),rid)).fetchone()
            REFS[label,name] = ref.hex


def snapshot(db):
    tables = db.execute("""SELECT schemaname,tablename FROM pg_tables
                         WHERE schemaname IN ('public','rr') ORDER BY 1,2""").fetchall()
    return {t:db.execute(sql.SQL("SELECT to_jsonb(r)::text FROM {} r ORDER BY 1")
                         .format(sql.Identifier(*t))).fetchall() for t in tables}


def prepare(folder):
    lab.run("initdb","--encoding=UTF8","--locale=C","--auth=scram-sha-256","-U","postgres",
            "--pwfile=/dev/stdin",input=(os.environ["PGPASSWORD"]+"\n").encode())
    with (folder/"pg/postgresql.conf").open("a") as f:
        print(f"listen_addresses='127.0.0.1'\nunix_socket_directories=''\nport={lab.PORT}",file=f)
        print("log_min_error_statement=panic\nlog_parameter_max_length_on_error=0",file=f)


def install():
    for step in ("bootstrap","001","002","003","004"):
        lab.migrate(step)
    with (HERE/"fixture.sql").open("rb") as f:
        lab.run("psql","-Xq","-v","ON_ERROR_STOP=1","-d","ava_core",stdin=f)
    with database() as db:
        seed(db)
        assert db.execute("""SELECT NOT rolsuper AND NOT rolbypassrls AND NOT rolcreaterole AND
            NOT pg_has_role('rr_reader','ava_runtime','MEMBER') FROM pg_roles WHERE rolname='rr_reader'
        """).fetchone() == (True,)
        for schema, name in snapshot(db):
            path = schema+"."+name
            assert db.execute("""SELECT NOT has_any_column_privilege('rr_reader',%s,'SELECT,INSERT,UPDATE')
                AND NOT has_table_privilege('rr_reader',%s,'DELETE,TRUNCATE')""",(path,path)).fetchone() == (True,)
    with psycopg.connect(dbname="ava_core",user="rr_reader",password=os.environ["AVA_READ_PASSWORD"]) as conn:
        assert conn.execute("SHOW transaction_read_only").fetchone() == ("on",)
        assert conn.execute("SELECT * FROM rr.visible").fetchall() == []
