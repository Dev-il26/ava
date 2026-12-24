"""Disposable Linux regression, real HTTP. No external service or configured DSN."""
import concurrent.futures
import json
import os
import secrets
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from contextlib import contextmanager
from threading import Barrier

import httpx
from adapter import Rejected, encode, parse, signed
from intake_v02 import Voice
from offline import CONFIG, fixture

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "core"
PIN = "010ec5395454150324f025ad10f5126d99a39c06"


def run(*args):
    return subprocess.run(args, check=True, stdout=subprocess.PIPE, text=True).stdout.strip()


@contextmanager
def api(root, positive=False):
    # Reserve one port through startup. No outbound proxy or inherited service settings.
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        url = "http://127.0.0.1:" + str(sock.getsockname()[1])
        bootstrap = """
import socket, sys, uvicorn
from contextlib import nullcontext
from unittest.mock import patch
from app import provider_gate
ctx = nullcontext()
if sys.argv[2] == 'fixture':
    from tests.fixture_api import FixtureRegistry
    ctx = patch.object(provider_gate, 'AUTHORITIES', FixtureRegistry())
with ctx:
    config=uvicorn.Config('app.main:app',access_log=False,proxy_headers=False,log_level='warning')
    uvicorn.Server(config).run(sockets=[socket.socket(fileno=int(sys.argv[1]))])
"""
        with (root/"api.log").open("ab") as log, httpx.Client(
                base_url=url,trust_env=False,timeout=5) as client:
            proc=subprocess.Popen([sys.executable,"-B","-c",bootstrap,str(sock.fileno()),
                "fixture" if positive else "default"],pass_fds=(sock.fileno(),),
                cwd=CORE,stdout=log,stderr=log,
                env={k:v for k,v in os.environ.items() if k not in ("PGPASSWORD","N8N_DB_PASSWORD")})
            try:
                for _ in range(100):
                    if proc.poll() is not None:
                        raise RuntimeError(log.name + ": " + (root/"api.log").read_text()[-500:])
                    try:
                        if client.get("/readyz").status_code==200:
                            break
                    except httpx.TransportError:
                        pass
                    time.sleep(.05)
                else:
                    raise RuntimeError("not ready")
                assert client.get("/healthz").json()["version"]=="0.2.0"
                assert client.get("/openapi.json").json()==json.loads(
                    (ROOT/"docs/Ava-Core-v0.2.openapi.json").read_bytes())
                yield client
            finally:
                proc.terminate()
                proc.wait(timeout=10)


def scenario(root,pg,psql):
    # All owner requests are test controls, never exposed to Voice.
    cfg=dict(CONFIG,hook=os.environ["HARBOUR_HOOK"])
    clock=[int(time.time())]
    def start(name):
        return Voice(root/name,clock=lambda:clock[0],**cfg)
    def push(a,tag="view",cid="demo",**change):
        m=parse(fixture(tag))
        m["message"]["call"]["id"]=cid
        args=m["message"]["toolCallList"][0]["function"]["arguments"]
        args.update(change)
        result=a.receive("Bearer "+cfg["bearer"],encode(m))
        result=json.loads(result["results"][0]["result"])
        assert result["confirmed"] is False
        return result["delivery"]
    def send(path,headers,body):
        assert "Authorization" not in headers
        assert path.startswith("/v1/") and "/webhooks/" in path
        try:
            r=client.post(path,headers=headers,content=body)
            return r.status_code,r.json()
        except httpx.TransportError as e:
            raise OSError from e
    def owner(path,tenant="harbour",**action):
        headers={"Authorization":"Bearer "+os.environ[tenant.upper()+"_OWNER"]}
        uri=f"/v1/{tenant}/"+path
        return (client.post(uri,json=action,headers=headers) if action
                else client.get(uri,headers=headers))
    def act(live,action,event,code=200):
        r=owner("appointments/"+live["appointment_id"]+"/actions",
                approval_id=live["approval_id"],action=action,event_id=event)
        assert r.status_code==code,(action,r.status_code)
        data=r.json()
        if code==200:
            assert data["confirmed"] is False
        return data
    def lose_once(a,kind):
        seen=[]
        def transport(p,h,b):
            status,data=send(p,h,b)
            if p.endswith("/"+kind):
                assert status==200 and data["confirmed"] is False
                if not seen:
                    seen.append((p,h,b,data))
                    raise TimeoutError()
                old,oh,ob,receipt=seen[0]
                assert (p,b)==(old,ob) and h!=oh
                assert data==dict(receipt,duplicate=True)
                seen.append(True)
            return status,data
        assert a.drain_one(transport)=="retry"
        clock[0]+=4
        assert start(a.path.name).drain_one(transport)=="acknowledged"
        assert len(seen)==2
        return seen[0]
    def count(table):
        assert table in {"appointments","calls","callback_requests","events"}
        return int(run(*psql,"-d","ava_core","-Atc","SELECT count(*) FROM "+table))
    def reject(fn):
        try:
            fn()
        except Rejected:
            return
        raise AssertionError("expected review")
    with api(root) as client:
        a=start("a")
        assert push(a,cid="mixed")=="review"
        assert a.drain_one(send)=="idle"
        assert push(a,callback=False)=="queued"
        _,_,first,_=lose_once(a,"viewing")
        assert push(a,callback=False)=="acknowledged"
        assert a.drain_one(send)=="idle" and count("appointments")==1
        base=a.current(send,"demo",2)
        assert base["input_revision"]==2 and base["revision"]==1
        assert base["event_recorded"] and base["confirmed"] is False
        other=start("collision")
        assert push(other,callback=False,listing="DEMO-UNIT-CONFLICT")=="queued"
        assert other.drain_one(send)=="review"
        conflict=other.queue()[0]["receipt"]
        assert conflict["event_recorded"] and conflict["disputed"]
        assert other.drain_one(send)=="idle" and count("appointments")==1
        assert owner("appointments/"+base["appointment_id"]).json()["listing_ref"]=="DEMO-UNIT-3"
        print("PASS same event with different payload held despite event_recorded")
        assert push(a,"callback","cb")=="queued"
        _,_,cb,_=lose_once(a,"callback")
        assert push(a,"callback","cb")=="acknowledged"
        callback=a.current(send,"cb",1)
        assert callback["status"]=="pending_review" and count("callback_requests")==1
        assert count("appointments")==1 and count("calls")==2
        print("PASS combined review, exact viewing and callback retries, duplicate suppression")
        for command in (first,cb):
            lookup={k:parse(command)[k] for k in ("source","event_id","call_id")}
            path,h,b=signed("cedar",os.environ["CEDAR_HOOK"],
                            encode(dict(lookup,kind="reconcile")),clock[0])
            path=path.replace("/viewing","/reconcile")
            assert send(path,h,b)[0]==404
            assert send(path.replace("cedar","harbour"),h,b)[0]==401
        assert owner("callbacks/"+callback["callback_id"],"cedar").status_code==404
        assert owner("appointments/"+base["appointment_id"],"cedar").status_code==404
        print("PASS signed and owner cross-tenant rejection")
        act(base,"approve","human")
        denied=act(base,"confirm","blocked",409)
        assert denied["detail"]["code"]=="provider_verification_required"
        # Split one durable checkpoint into two competing, independently staged snapshots.
        import sqlite3
        with sqlite3.connect(a.path) as src, sqlite3.connect(root/"b") as dst:
            src.backup(dst)
        b=start("b")
        for worker,rev in [(a,3),(b,4)]:
            edits = [{"listing": "DEMO-UNIT-"+str(rev+1), "callback": False}]
            assert push(worker,"correction",revision=rev,corrections=edits)=="review"
            worker.stage_amendment(send,"demo",rev,1,base["approval_id"])
        gate=Barrier(2)
        attempts=[]
        def race(p,h,b):
            if p.endswith("/amendment"):
                gate.wait(5)
            code,data=send(p,h,b)
            if p.endswith("/amendment"):
                attempts.append(code)
            return code,data
        with concurrent.futures.ThreadPoolExecutor(2) as pool:
            outcomes=list(pool.map(lambda w:w.drain_one(race),[a,b]))
        assert sorted(attempts)==[200,409] and sorted(outcomes)==["acknowledged","review"]
        winner,loser=(a,b) if outcomes[0]=="acknowledged" else (b,a)
        winrev=3 if winner is a else 4
        now=winner.current(send,"demo",winrev)
        assert now["status"]=="pending_approval" and now["revision"]==2
        assert now["approval_id"]!=base["approval_id"] and now["input_revision"]==winrev
        assert loser.drain_one(send)=="idle"
        dispute=next(r for r in loser.queue() if r["call_id"]=="demo")
        assert dispute["delivery"]=="review" and dispute["receipt"]["disputed"]
        assert owner("appointments/"+now["appointment_id"]).json()["listing_ref"]=="DEMO-UNIT-"+str(winrev+1)
        reject(lambda:loser.stage_amendment(send,"demo",7-winrev,2,now["approval_id"]))
        act(base,"approve","stale",409)
        assert count("appointments")==1
        print("PASS default gate, concurrent amendments one 200 one 409, stale approval blocked")
        assert push(winner,"view",revision=5,callback=False,email=None)=="review"
        winner.stage_amendment(send,"demo",5,2,now["approval_id"])
        _,_,amend,_=lose_once(winner,"amendment")
        current=winner.current(send,"demo",2)
        assert current["input_revision"]==5 and current["revision"]==3
        assert current["appointment_id"]==base["appointment_id"]
        detail=owner("appointments/"+current["appointment_id"]).json()
        assert detail["customer"]["email"] is None and detail["listing_ref"]=="DEMO-UNIT-3"
        assert detail["call"]["external_id"]=="demo"
        assert count("appointments")==1 and count("events")==5
        print("PASS full amendment, email cleared, fresh receipt replay, single appointment")
    run("pg_ctl","-D",pg,"-m","fast","-w","restart","-l",str(root/"server.log"))
    with api(root,positive=True) as client:
        w=start(winner.path.name)
        assert w.current(send,"cb",1)==callback and count("callback_requests")==1
        assert owner("callbacks/"+callback["callback_id"]).json()["status"]=="pending_review"
        assert w.current(send,"demo",5)==current
        print("PASS API, PostgreSQL and SQLite restart, callback and viewing persisted")
        act(current,"approve","owner3")
        assert act(current,"confirm","simulated")["status"]=="confirmed"
        assert push(w,"view",revision=6,callback=False)=="review"
        reject(lambda:w.stage_amendment(send,"demo",6,3,current["approval_id"]))
        assert w.current(send,"demo",5)["showing"]=="manual_review"
        act(current,"cancel","cancelled")
        assert w.current(send,"demo",2)["showing"]=="cancelled"
        act(current,"confirm","simulated",409)
        assert w.drain_one(send)=="idle" and count("appointments")==1
        reads=[]
        def trace(p,h,b):
            code,data=send(p,h,b)
            reads.append((p.split("/")[-1],code,data.get("status")))
            return code,data
        code, conflict = w._exchange(trace,amend,clock[0])
        assert code == 409 and parse(conflict) == dict(w.current(send,"demo",5), disputed=True)
        assert reads==[("amendment",409,None),("reconcile",200,"cancelled")]
        assert all(r["confirmed"] is False for r in w.queue())
        print("PASS fixture proof confirmed=false, terminal edit held, stale replay 409 then cancelled read")


def main():
    if not __debug__ or os.geteuid()==0:
        raise SystemExit("Requires non-root execution with assertions")

    print("Expected Core base", PIN)
    with tempfile.TemporaryDirectory(prefix="ava-pg-",dir="/tmp") as tmp:
        root=Path(tmp)
        core=CORE
        # Child process only. No inherited DB connection settings or real keys.
        path=os.environ["PATH"]
        import psycopg
        driver=str(Path(psycopg.__file__).resolve().parents[1])
        os.environ.clear()
        with socket.socket() as local:
            local.bind(("127.0.0.1",0))
            port=str(local.getsockname()[1])
        os.environ.update(PATH=path,PYTHONPATH=driver,HOME=tmp,LC_ALL="C",AVA_DB_HOST="127.0.0.1",AVA_DB_PORT=port)
        for key in ("AVA_DB_PASSWORD","N8N_DB_PASSWORD","HARBOUR_OWNER","HARBOUR_HOOK",
                    "CEDAR_OWNER","CEDAR_HOOK"):
            os.environ[key]=secrets.token_hex(32)
        pg=tmp+"/data"
        admin=secrets.token_hex(32)
        pw=root/"ephemeral"
        pw.write_text(admin+"\n")
        run("initdb","-D",pg,"-U","lab","-A","scram-sha-256","--pwfile",str(pw),"--no-locale","-E","UTF8")
        try:
            run("pg_ctl","-D",pg,"-l",tmp+"/server.log","-o",
            f"-c unix_socket_directories= -h 127.0.0.1 -p {port} -c jit=off","-w","start")
        except subprocess.CalledProcessError:
            print((root/"server.log").read_text()[-600:])
            raise
        try:
            os.environ["PGPASSWORD"]=admin
            psql=["psql","-X","-w","-h","127.0.0.1","-p",port,"-U","lab","-v","ON_ERROR_STOP=1"]
            print("Server",run(*psql,"-d","postgres","-Atc","SHOW server_version"))
            for db,sql in [("postgres","bootstrap.sql"),("ava_core","001.sql"),("ava_core","002.sql")]:
                run(*psql,"-d",db,"-f",str(core/"db"/sql))
            scenario(root,pg,psql)
        finally:
            run("pg_ctl","-D",pg,"-m","fast","-w","stop")
    print("PASS private cluster stopped and temporary data removed")

if __name__=="__main__":
    main()
