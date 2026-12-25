"""One synthetic PG17 gate. The only seed writes precede the read-only baseline."""
import json
import os
import re
import secrets
import subprocess
import sys
import tempfile
import traceback
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from compare import Blocked, Link, Reviewer, compare, instant

HERE = Path(__file__).resolve().parent
CORE = HERE.parents[1] / "core"
sys.path.insert(0, str(CORE))
from app.database import session
from tests import review_lab as lab
from tests.client import send, viewing
from tests.test_reviews import key
from tests.test_safety import correction

AS_OF = "2032-02-03T12:00:00-05:00"
FIXTURE = json.loads((HERE / "fixture.json").read_bytes())
TABLES = ("businesses customers calls appointments approval_requests tasks follow_ups "
          "integration_configs audit_history events callback_requests confirmation_checks "
          "review_items review_history review_conflicts transfer_units transfer_snapshots").split()


def passed(text):
    print("PASS", text, flush=True)


def rows():
    result = {}
    for tenant in ("harbour","cedar"):
        with session(tenant,readonly=True) as db:
            assert [r["version"] for r in db.execute("SELECT version FROM schema_migrations ORDER BY 1")] == [1,2,3,4]
            for name in TABLES:
                result[tenant,name] = db.execute(f"SELECT * FROM {name} t ORDER BY to_jsonb(t)").fetchall()
    return result


def seed(readers, private):
    def bind(receipt, suffix):
        # Only this supervisor maps synthetic source IDs to actual signed receipts.
        tenant, aid = receipt["business"], receipt["appointment_id"]
        assert receipt["confirmed"] is False
        stub = Link(tenant, "", aid, 0, receipt["revision"], "fictional-change-"+suffix,
                    "fictional-contact-"+suffix, "fictional-showing-"+suffix, "2032-02-03T11:50:00-05:00")
        q = readers[tenant].read(stub, queue=True)
        row, = [r for r in q["items"] if r["appointment_id"] == aid]
        assert q["reviewer"] == "alice" and row["appointment_revision"] == receipt["revision"]
        private.update([aid, row["review_id"], receipt["approval_id"]])
        return replace(stub, review=row["review_id"], review_revision=row["revision"])

    def request(prop):
        req = dict(viewing(),listing_ref=prop,slots=["2032-02-03T14:00:00-05:00"])
        private.update([req["call_id"],req["event_id"],*req["buyer"].values()])
        return req

    source = request("DEMO-UNIT-3")
    first = send(source)
    old = bind(first,"a")
    old_tag = readers["harbour"].read(old)["preview_tag"]
    correction_data = correction(source,first,listing_ref="DEMO-UNIT-4",slots=["2032-02-04T10:30:00-05:00"])
    private.update([old_tag,correction_data["event_id"]])
    main = bind(send(correction_data,path="amendment"),"a")
    assert (main.review,main.appointment)==(old.review,old.appointment)
    conflict = request("DEMO-WITHHELD")
    receipt = send(conflict)
    assert send(dict(conflict,listing_ref="PRIVATE-DISPUTE"),expected=409)["confirmed"] is False
    held = bind(receipt,"b")
    other = bind(send(request("DEMO-UNIT-3"),business="cedar"),"c")
    unknown = bind(send(request("UNMAPPED-UNIT-99")),"d")
    return main, old, old_tag, held, other, unknown


def checks(bindings, readers, private):
    main, old, tag, held, other, unknown = bindings
    alice = readers["harbour"]
    reports = []
    def run(inputs=FIXTURE, link=main, actor=alice, blocked=None, when=AS_OF):
        n = len(actor.trace)
        output = compare(link,actor,inputs,when)
        reports.append(output)
        assert "Customer confirmation: **No**" in output
        if blocked:
            assert output.startswith("# Comparison paused") and blocked in output
            assert not any(x in output for x in ("DEMO-","2032","Current buyer","Superseded","|","Unknown in AVA"))
            assert not any(op!="reviews" for op,_ in actor.trace[n:]) or actor.trace[n:][-1]==("preview",403)
        else:
            assert output.startswith("# Buyer viewing change")
            assert actor.trace[n:] == [("reviews",200),("preview",200),("copy_check",200)]
        return output

    def variant(**changes):
        v = deepcopy(FIXTURE)
        v["crm"][0].update(changes)
        return v

    def linked_to(link):
        v = deepcopy(FIXTURE)
        for source in ("crm","showing"):
            v[source][0].update(tenant=link.tenant,case=link.case,record=getattr(link,source),
                                request_revision=link.request_revision)
        return v

    sample = run()
    assert sample == run()
    assert "| CRM | Matches | **Different** | Matches |" in sample
    assert "| Showing system | **Different** | Matches | **Different** |" in sample
    assert "DEMO-UNIT-4 · Unit 4 · Feb 4, 2032 · 10:30 AM (UTC-05:00)" in sample
    assert "Superseded, do not use" in sample and "DEMO-UNIT-3 · Unit 3 · Feb 3, 2032 · 2:00 PM" in sample
    passed("exact repeat, CRM unit and showing property/time conflicts, current and authorized superseded Toronto fields")

    good = deepcopy(FIXTURE)
    good["crm"][0]["fields"]["unit"]="4"
    good["showing"][0]["fields"]=dict(good["crm"][0]["fields"],time="2032-02-04T10:30:00-05:00")
    assert "fields agree" in run(good) and run(good).count("Matches")==6
    assert instant("2032-11-07T01:30:00-04:00") != instant("2032-11-07T01:30:00-05:00")
    incomplete = variant(fields={"unit":"8","time":"2032-02-04T10:30:00"},checked=["time"])
    assert "| CRM | **Missing** | **Unverified** | **Unverified** |" in run(incomplete)
    un = run(linked_to(unknown),link=unknown)
    assert "Unit unknown" in un and "Unknown in AVA" in un and "Unit 99" not in un
    run({"synthetic":True,"crm":FIXTURE["crm"]},blocked="snapshot missing")
    passed("full match without confirmation, offset equivalence, missing source and fields, unverified and unknown values")

    run(variant(captured_at=main.effective))
    run(variant(captured_at="2032-02-03T11:49:59-05:00"),blocked="stale")
    run(variant(captured_at="2032-02-03T12:00:01-05:00"),blocked="unverified")
    run(variant(captured_at="2032-02-03T11:59:00"),blocked="unverified")
    run(when="2032-02-03T12:12:00-05:00")
    run(when="2032-02-03T12:12:01-05:00",blocked="stale")
    run(variant(request_revision=1),blocked="stale")
    for v in (None,True,3):
        run(variant(request_revision=v),blocked="unverified")
    passed("correction and 15-minute boundaries, stale or future captures and unsupported revision claims blocked")

    for changes in (dict(tenant="cedar"),dict(case="other"),dict(record=None),dict(record="other"),
                    dict(source="showing")):
        run(variant(**changes),blocked="identity unverified")
    ambiguous=deepcopy(FIXTURE)
    ambiguous["crm"]*=2
    run(ambiguous,blocked="ambiguous")
    run(link=replace(main,crm=""),blocked="identity unverified")
    run(link=replace(main,appointment=unknown.appointment),blocked="access")
    passed("ambiguous, missing, crossed and foreign links refused without fuzzy matching")

    run(linked_to(held),link=held,blocked="Integrity hold")
    run(link=old,blocked="latest review")
    run(link=replace(main,request_revision=1),blocked="latest review")
    for link,stale_tag in ((old,None),(main,tag),(held,None)):
        try:
            alice.read(link,stale_tag)
        except Blocked:
            assert alice.trace[-1][1]==409
        else:
            raise AssertionError("Core fence unexpectedly open")
    passed("hold and stale bindings withhold details, direct held/stale preview and obsolete tag returned HTTP 409")

    bob = run(actor=readers["bob"])
    assert "DEMO-UNIT-4" in bob and "Earlier details unavailable" in bob
    assert not any(s in bob for s in ("Superseded","DEMO-UNIT-3","Unit 3","· 2:00 PM"))
    run(actor=readers["observer"],blocked="access")
    run(actor=readers["foreign_key"],blocked="access")
    assert readers["foreign_key"].trace[-1][1]==401
    run(actor=readers["cedar"],blocked="access")
    run(link=replace(main,tenant="cedar"),actor=readers["cedar"],blocked="access")
    run(linked_to(other),link=other,actor=readers["cedar"],blocked="access")
    assert readers["cedar"].trace[-1]==("preview",403)
    passed("Bob current only, read-only observer and foreign credentials refused, Cedar writer without transfer grant denied")
    assert all(marker not in out for marker in private for out in reports)
    return sample,len(reports)


def exercise(folder, env):
    readers = {"harbour":Reviewer("harbour",key("alice")), "cedar":Reviewer("cedar",key("alice","cedar")),
               "bob":Reviewer("harbour",key("bob")), "observer":Reviewer("harbour",key("observer")),
               "foreign_key":Reviewer("harbour",key("alice","cedar"))}
    private = {v for v in env.values() if re.fullmatch("[a-f0-9]{64}",v)}
    private.update(["preview_tag","approval_id","review_id","appointment_id","PRIVATE-DISPUTE","DEMO-WITHHELD",
                    "fictional-contact-","fictional-showing-","fictional-change-","Bearer "])
    with lab.api(folder):
        bindings = seed(readers,private)
        before = rows()
        assert sum(len(before[t,"tasks"]) for t in ("harbour","cedar"))==4
        assert not any(before[t,"confirmation_checks"] for t in ("harbour","cedar"))
        for r in readers.values():
            r.trace.clear()
        with patch.dict(os.environ,{},clear=True):
            sample, count = checks(bindings,readers,private)
        assert rows()==before
        passed("17 source tables per tenant identical, four tasks unchanged, no proof or duplicate work")
    logs=(folder/"api.log").read_text()
    events=[json.loads(x) for x in logs.splitlines()]
    assert all(set(x)=={"time","request_id","method","route","status","ms","error"} and x["status"]<500 for x in events)
    n=sum(len(r.trace) for r in readers.values())
    assert len(events)==n+12  # six signed writes/attempts, five link reads and one pre-change tag
    allowed = {("GET","/v1/{business}/reviews"), ("POST","/v1/{business}/reviews/{review_id}/transfer")}
    assert all((x["method"],x["route"]) in allowed for x in events[-n:])
    # Keep scanning actual identifiers. The fixed path placeholder itself is public schema.
    logs = logs.replace("/v1/{business}/reviews/{review_id}/transfer","<transfer>")
    logs+=(folder/"database.log").read_text()
    assert all(m not in logs for m in private | {"DEMO-UNIT-","UNMAPPED-UNIT","2032-02-04","disputed_fields"})
    passed(f"{count} report evaluations, {n} HTTP reads including direct denials, {len(events)} API records, redaction checks clean")
    return sample


def main():
    if not __debug__ or os.geteuid()==0 or sys.platform!="linux":
        raise SystemExit("Non-root Linux with assertions required")
    assert " 17." in subprocess.check_output(["postgres","--version"],text=True)
    os.chdir(CORE)
    for port in (lab.PORT,8000):
        lab.available(port)
    with tempfile.TemporaryDirectory(prefix="ava-exc01-",dir="/tmp") as tmp:
        folder=Path(tmp)
        env={k:os.environ[k] for k in ("PATH","LD_LIBRARY_PATH","PYTHONTZPATH") if k in os.environ}
        env.update(PGHOST=lab.HOST,PGPORT=str(lab.PORT),PGUSER="postgres",PGDATA=str(folder/"pg"),
                   AVA_DB_HOST=lab.HOST,AVA_DB_PORT=str(lab.PORT),AVA_DISPOSABLE_FIXTURES="yes",
                   HARBOUR_REVIEW_TRANSFER="alice,bob",HARBOUR_REVIEW_HISTORY="alice")
        for k in ["PGPASSWORD","AVA_DB_PASSWORD","N8N_DB_PASSWORD"]+[
            t+"_"+role for t in ("HARBOUR","CEDAR")
            for role in ("OWNER","HOOK","REVIEW_ALICE","REVIEW_BOB","REVIEW_OBSERVER")]:
            env[k]=secrets.token_hex(32)
        with patch.dict(os.environ,env,clear=True):
            lab.run("initdb","--encoding=UTF8","--locale=C","--auth=scram-sha-256","-U","postgres",
                    "--pwfile=/dev/stdin",input=(env["PGPASSWORD"]+"\n").encode())
            with (folder/"pg/postgresql.conf").open("a") as f:
                print(f"listen_addresses='127.0.0.1'\nunix_socket_directories=''\nport={lab.PORT}",file=f)
                print("log_min_error_statement=panic\nlog_parameter_max_length_on_error=0",file=f)
            with lab.database(folder):
                for step in ("bootstrap","001","002","003","004"):
                    lab.migrate(step)
                sample=exercise(folder,env)
    assert not folder.exists()
    for port in (lab.PORT,8000):
        lab.available(port)
    path=HERE/"SAMPLE.md"
    if path.exists():
        assert path.read_bytes()==sample.encode()
    else:
        with path.open("xb") as f:
            f.write(sample.encode())
    passed("temporary cluster removed, both ports released, authorized owner report generated or verified byte for byte")


if __name__=="__main__":
    try:
        main()
    except Exception as exc:
        print("FAIL",type(exc).__name__,[(Path(t.filename).name,t.lineno)
              for t in traceback.extract_tb(exc.__traceback__)])
        sys.exit(1)
