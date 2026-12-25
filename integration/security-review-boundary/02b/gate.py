"""One standalone loopback HTTP gate. No product server or existing suites."""
import hashlib
import json
import os
import secrets
import subprocess as sp
import sys
import tempfile
import time
import traceback
from collections import Counter
from contextlib import contextmanager
from http.client import HTTPConnection
from pathlib import Path
from unittest.mock import patch

from fixtures import (HERE, IDS, PRIVATE, REFS, ROLES, TOKENS, database, digest, install,
                      issue, lab, prepare, shift, snapshot, unique)

M = json.loads((HERE/"routes.json").read_bytes())
PORT = 18062
LIST = "/restricted/reviews"
CMD = [sys.executable, "-B", "-m", "app.restricted_reads"]
COUNTS = Counter()


def call(actor, path=LIST, status=200, method="GET"):
    c = HTTPConnection("127.0.0.1", PORT, timeout=5)
    try:
        headers = {"Authorization":"Bearer "+TOKENS[actor]} if actor else {}
        c.request(method, path, headers=headers)
        r = c.getresponse()
        raw = r.read()
        assert r.status == status and r.getheader("Cache-Control") == "no-store"
        assert not any(r.getheader(k) for k in ("Link","X-Total-Count","Content-Range","ETag","Set-Cookie"))
        assert all(x.encode() not in raw for x in PRIVATE)
        COUNTS[status] += 1
        if status in (404,503):
            assert raw == (b'' if method=="HEAD" else b'{"detail":"Unavailable"}')
        elif status == 400:
            assert raw == b'{"detail":"Invalid query"}'
        else:
            return json.loads(raw)
    finally:
        c.close()


def detail(actor, case, status=200):
    obj = call(actor, LIST+"/"+REFS[actor, case], status)
    if obj:
        assert set(obj) == set(M["fields"]["reviewer.detail"])
        assert obj["opaque_ref"] == REFS[actor,case] and obj["status"] == "assigned"
        assert obj["checks_needed"] == ["human_review"]
        assert obj["sanitized_reason"] == {"viewing":"check_request","manual_review":"review_exception",
                                           "callback":"review_callback"}[obj["category"]]
    return obj


def items(actor, names, query=""):
    data = call(actor, LIST+query)
    assert set(data) == {"items"}
    rows = data["items"]
    assert [x["opaque_ref"] for x in rows] == sorted(REFS[actor,n] for n in names)
    role = ROLES.get(actor,"reviewer")
    for row in rows:
        assert set(row) == set(M["fields"][role+".list"])
        assert row["age_bucket"] in ("under_hour","under_day","older")
        assert row["category"] in ("viewing","manual_review","callback")
        if role=="reviewer":
            assert row["status"]=="assigned" and type(row["revision"]) is int
    return {n:next(x for x in rows if x["opaque_ref"]==REFS[actor,n]) for n in names}


def positive_and_negative():
    mine = items("alice", ["mine","exception"])
    assert detail("alice","mine")["revision"] == mine["mine"]["revision"] == 2
    assert detail("alice","exception")["category"] == "manual_review"
    items("bob", ["peer"])
    items("foreign", ["foreign"])
    assert detail("bob","peer") and detail("foreign","foreign")
    for n in ("peer","open","held","held_assigned","resolved","cancelled","closed_hold","stale"):
        detail("alice", n, 404)
    for ref in (REFS["alice","mine"], REFS["foreign","foreign"], unique(), IDS["mine"].hex, "unknown"):
        call("bob", LIST+"/"+ref, 404)
    call("foreign",LIST+"/"+REFS["alice","mine"],404)
    assert REFS["alice","mine"] != REFS["bob","mine"]
    tri = items("tri", ["open","held"])
    dispatch = items("dispatch",["mine","peer","open","held","held_assigned","exception","ungranted"])
    for group in (tri,dispatch):
        for n,row in group.items():
            assert row["held"] is (n in ("held","held_assigned"))
    for n,row in dispatch.items():
        assert row["assigned"] is (n not in ("open","held"))
    detail("tri","open",404)
    detail("dispatch","mine",404)
    TOKENS["bad"] = secrets.token_hex(32)
    for actor in (None,"bad","watch","admin","judge","voice","source","other"):
        call(actor,status=404)
        call(actor,LIST+"/"+REFS["alice","mine"],404)
    print("ENFORCED reviewer, triage, dispatcher field sets and exact scope, held and terminal exclusions")
    print("ENFORCED peer, opaque guess, tenant, unknown and excluded roles, uniform lookup denial")


def pagination():
    order = sorted(["mine","exception"],key=lambda n:REFS["alice",n])
    for offset in range(3):
        items("alice",order[offset:offset+1],f"?limit=1&offset={offset}")
    items("alice",["mine"],"?category=viewing&limit=1")
    items("alice",[],"?category=viewing&offset=1")
    items("alice",[],"?category=callback")
    for probe in ("count=true","status=all","tenant=cedar","role=dispatcher","profile=legacy",
                  "limit=51","limit=1&limit=2","offset=-1","order=created_at","category=other"):
        call("alice", LIST+"?"+probe,400)
    call(None,LIST+"?count=true",404)
    print("ENFORCED scoped order, pages and category, no totals, unsupported queries rejected")


def disabled():
    raw = (HERE.parent/"policy.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == M["policy_sha256"]
    policy = json.loads(raw)
    frozen = [k.replace(" /"," "+policy["prefix"]+"/") for k in policy["routes"]]
    assert M["disabled"] == frozen+policy["non_record_routes"]
    assert list(M["enabled"]) == ["GET "+LIST,"GET "+LIST+"/{opaque_ref}"]
    for pair in M["disabled"]:
        method, path = pair.split()
        call("alice",path.format(business="harbour",review_id=IDS["mine"],appointment=IDS["peer"],
                                 callback_id=IDS["open"],provider="short"),404,method)
    for path in (LIST,LIST+"/"+REFS["alice","mine"]):
        for method in M["also_deny_on_both_enabled_paths"]:
            call("alice",path,404,method)
    print("DISABLED",len(M["disabled"]),"frozen pairs and",2*len(M["also_deny_on_both_enabled_paths"]),
          "non-GET probes on the two new paths")


@contextmanager
def unchanged(db):
    before = snapshot(db)
    yield
    assert before == snapshot(db)


def transitions(db):
    # All changes here use the supervisor only, between bounded series of reads.
    with db.transaction():
        shift(db,"mine","bob",2)
        db.execute("UPDATE rr.scope SET review_revision=3 WHERE review_id=%s",(IDS["mine"],))
    with unchanged(db):
        items("alice",["exception"])
        detail("alice","mine",404)  # former scope still active and revision-current
        items("bob",["peer","mine"])
        assert detail("bob","mine")["revision"] == 3
    assert db.execute("UPDATE rr.scope SET active=false WHERE actor='bob' AND review_id=%s",
                      (IDS["mine"],)).rowcount == 1
    with unchanged(db):
        items("bob",["peer"])
        detail("bob","mine",404)
        assert db.execute("SELECT revision,assignee FROM review_items WHERE review_id=%s",
                          (IDS["mine"],)).fetchone() == (3,"bob")
    print("ENFORCED former assignee lost access, new grant worked, grant withdrawal at unchanged revision")
    db.execute("UPDATE rr.principal SET active=false WHERE tenant='harbour' AND actor='alice'")
    with unchanged(db):
        call("alice",status=404)
        detail("alice","exception",404)
        items("foreign",["foreign"])
    with db.transaction():
        db.execute("UPDATE rr.principal SET active=true,epoch=2 WHERE tenant='harbour' AND actor='alice'")
        issue(db,"rotated","alice",epoch=2)
    ref = LIST+"/"+REFS["alice","exception"]
    with unchanged(db):
        call("alice",status=404)
        call("alice",ref,404)
        assert call("rotated",ref)["opaque_ref"] == REFS["alice","exception"]
    db.execute("UPDATE rr.credential SET active=false WHERE digest=%s",(digest(TOKENS["rotated"]),))
    with unchanged(db):
        call("rotated",ref,404)
    print("ENFORCED active principal, current credential epoch and credential withdrawal without restart")


@contextmanager
def server(folder):
    env = {k:os.environ[k] for k in ("PATH","LD_LIBRARY_PATH","PYTHONTZPATH","AVA_READ_PASSWORD")
           if k in os.environ}
    with (folder/"http.log").open("wb") as log:
        for bad in (env,dict(env,AVA_READ_PROFILE="other"),
                    dict(env,AVA_READ_PROFILE=M["profile"],AVA_READ_PASSWORD="")):
            result = sp.run(CMD, env=bad, timeout=10, capture_output=True)
            assert result.returncode == 1 and not result.stdout and result.stderr == b"Restricted profile unavailable\n"
            lab.available(PORT)
        print("ENFORCED no launch for missing/unknown profile or missing database credential")
        proc = sp.Popen(CMD, env=dict(env,AVA_READ_PROFILE=M["profile"]), stdin=sp.DEVNULL,
                        stdout=log, stderr=log)
        try:
            for _ in range(100):
                assert proc.poll() is None
                try:
                    call(None,status=404)
                    break
                except ConnectionRefusedError:
                    time.sleep(.05)
            else:
                raise RuntimeError
            yield
        finally:
            if proc.poll() is None:
                proc.terminate()
            proc.wait(10)


def main():
    if not __debug__ or os.geteuid()==0 or sys.platform!="linux":
        raise SystemExit("Use non-root Linux with assertions")
    assert " 17." in sp.check_output(["postgres","--version"],text=True)
    os.chdir(lab.ROOT)
    for p in (PORT, lab.PORT):
        lab.available(p)
    with tempfile.TemporaryDirectory(prefix="ava-02b-", dir="/tmp") as tmp:
        folder = Path(tmp)
        env = {k:os.environ[k] for k in ("PATH","LD_LIBRARY_PATH","PYTHONTZPATH") if k in os.environ}
        env.update(PGHOST=lab.HOST, PGPORT=str(lab.PORT), PGUSER="postgres", PGDATA=str(folder/"pg"),
                   AVA_DB_HOST=lab.HOST, AVA_DB_PORT=str(lab.PORT))
        for k in ("PGPASSWORD","AVA_DB_PASSWORD","N8N_DB_PASSWORD","AVA_READ_PASSWORD"):
            env[k] = secrets.token_hex(32)
            PRIVATE.add(env[k])
        with patch.dict(os.environ,env,clear=True):
            prepare(folder)
            with server(folder):
                with lab.database(folder):
                    install()
                    with database() as db:
                        with unchanged(db):
                            positive_and_negative()
                            pagination()
                            disabled()
                        transitions(db)
                        print("ENFORCED reader privileges and unchanged snapshots across",len(snapshot(db)),"tables")
                call("bob",status=503)
                detail("bob","peer",503)
                print("ENFORCED database offline, no cached listing or detail")
        logs = (folder/"http.log").read_text()+(folder/"database.log").read_text()
        assert not any(x in logs for x in PRIVATE | set(REFS.values()) | set(TOKENS.values()))
    assert not folder.exists()
    for p in (PORT, lab.PORT):
        lab.available(p)
    print("CLEAN canaries, no-store responses, storage removed and ports free",sorted(COUNTS.items()))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("INCOMPLETE",type(exc).__name__,[(Path(t.filename).name,t.lineno)
              for t in traceback.extract_tb(exc.__traceback__)])
        sys.exit(1)
