"""One native recovery gate. Fictional local data. Never runs the 01A suite."""
import ctypes
import json
import os
import re
import secrets
import subprocess as sp
import sys
import tempfile
import traceback
from pathlib import Path

import recovery as r
from test_staging import (running, command, settings, lab, send, viewing, find, deliver, dispute,
                          review, decide, clear, info, transfer, altered, passed, ENV, captured, markers)
from tests.test_safety import correction, amend


def invoke(*args, success=True):
    cmd = [sys.executable, "-B", "ops/recovery.py", *map(str,args)]
    p = sp.run(cmd, env=ENV, capture_output=True, text=True, timeout=70)
    captured.extend([" ".join(cmd),p.stdout,p.stderr])
    if success:
        if p.returncode and (error := re.search(r"Step ([0-9.]+)",p.stderr)):
            print("Recovery stopped at",error[1])
        assert p.returncode == 0 and not p.stderr
    else:
        assert p.returncode != 0 and not p.stdout and p.stderr.startswith("Recovery operation refused.")
    return p.stdout.strip()


def keys(folder, name):
    key, cert = folder/(name+".key"), folder/(name+".crt")
    r.run("openssl","req","-x509","-newkey","rsa:3072","-nodes","-days","1",
          "-subj","/CN=ava-01b-synthetic","-keyout",key,"-out",cert)
    markers.add(key.read_text().splitlines()[1])
    return key, cert


def snap(folder,cfg,raw):
    with r.connect(folder,cfg) as db, db.transaction():
        db.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
        return r.snapshot(db,raw)


def gate(root):
    source = root/"original"
    custody, pub, store, config, dest = [root/name for name in ("keys","public","vault","configs","sets")]
    for d in (custody,pub,store,config,dest):
        d.mkdir()
    key, cert = keys(custody,"recipient")
    cert = cert.rename(pub/"recipient.crt")
    wrong, _ = keys(custody,"wrong")
    archive, saved, target = store/"core.cms", config/"matching.env", dest/"restored"
    command("stage-init",source,"harbour")
    cfg = settings(source)
    raw = (source/".env").read_bytes()
    saved.write_bytes(raw)
    alt = config/"other.env"
    alt.write_bytes(raw.replace(cfg["CEDAR_HOOK"].encode(),secrets.token_hex(32).encode()))
    r.configuration(alt)
    with running(source):
        data = dispute()
        receipt = deliver(data)
        ref = receipt["review_id"]
        deliver(altered(data),expected=409)
        held = info(ref)
        assert held["integrity"]["held"] and held["integrity"]["generation"] == 1
        original = dict(viewing(), listing_ref="DEMO-UNIT-3", slots=["2032-02-03T14:00:00-05:00"])
        first = send(original)
        change = correction(original,first,listing_ref="DEMO-UNIT-4",slots=["2032-02-04T10:30:00-05:00"])
        current = amend(change)
        aid = current["appointment_id"]
        assert aid == first["appointment_id"] and current["confirmed"] is False
        item = find(aid)
        note = transfer(item)
        for field,n,unit,stamp in [("current",2,"4","2032-02-04T15:30:00Z"),
                                    ("prior",1,"3","2032-02-03T19:00:00Z")]:
            assert note[field] == dict(property="DEMO-UNIT-"+unit, unit=unit, unit_status="known",
                                       appointment_revision=n, starts_at=stamp)
        assert note["prior_status"] == "superseded"
        markers.update([aid,ref,data["event_id"],data["call_id"],"DEMO-UNIT-",note["preview_tag"],
                        "PRIVATE KEY-----",r.digest(raw), "POSTGRES_PASSWORD="])
        original_rows = snap(source,cfg,raw)
        assert len(review()["items"]) == 2
        passed("native 004 source, held receipt and exact corrected and superseded fields")
        request = ["backup","--source",source,"--recipient",cert,"--archive",archive]
        line = invoke(*request)
        assert re.fullmatch("SHA256 [0-9a-f]{64}",line)
        trusted = line.split()[1]
        blob = r.read(archive,r.LIMIT)
        assert trusted == r.digest(blob)
        invoke(*request, success=False)
        assert list(store.iterdir()) == [archive] and archive.read_bytes() == blob
        payload = r.decrypt(key,blob)
        assert r.validate(payload,raw,cfg) == original_rows
        assert all(v.encode() not in payload for v in cfg.values() if len(v)==64)
        assert key.read_bytes() not in payload and b"PRIVATE KEY" not in payload
        assert snap(source,cfg,raw) == original_rows
        captured.append(blob.decode("latin1"))
        passed("exclusive authenticated backup, separated credentials, trusted digest and exact read-only snapshot")

    def restore(file=archive, identity=key, env=saved, expected=trusted, new=target, ok=False):
        return invoke("recover","--archive",file,"--identity",identity,"--config",env,
                      "--expected-sha256",expected,"--new-set",new,success=ok)

    # Observe even temporary creation, including directories later removed.
    libc = ctypes.CDLL(None)
    fd = libc.inotify_init1(os.O_NONBLOCK | os.O_CLOEXEC)
    assert fd >= 0 and libc.inotify_add_watch(fd,os.fsencode(dest),0x100 | 0x80) >= 0
    try:
        restore(expected="0"*64)
        restore(identity=wrong)
        restore(env=alt)
        bad = store/"negative.cms"
        for changed in (blob[:-1],blob[:-1]+bytes([blob[-1]^1])):
            bad.write_bytes(changed)
            restore(file=bad)
            restore(file=bad,expected=r.digest(changed))
        passed("wrong trusted hash, key, valid but different config, truncation and changed tag rejected")
        for obj in (dict(original_rows,schema=[1,2,3,4,5]),
                    dict(original_rows,rows={**original_rows["rows"],"unexpected":"SELECT 1"})):
            bad.write_bytes(r.encrypt(cert,r.encode(obj)))
            restore(file=bad,expected=r.digest(bad.read_bytes()))
        bad.write_bytes(b"x"*(r.LIMIT+1))
        restore(file=bad, expected=r.digest(bad.read_bytes()))
        link = store/"link"
        link.symlink_to(archive)
        restore(file=link)
        linked = root/"linked"
        linked.symlink_to(dest,target_is_directory=True)
        restore(new=linked/"unsafe")
        restore(new=source)
        restore(new=store/"unsafe")
        key.chmod(0o644)
        restore()
        key.chmod(0o600)
        assert not list(dest.iterdir())
        try:
            os.read(fd,4096)
        except BlockingIOError:
            pass
        else:
            raise AssertionError("Unexpected recovery creation")
        passed("authenticated unknown schema/table, oversized input, unsafe paths, existing set and weak mode refused before staging")
    finally:
        os.close(fd)
    assert restore(ok=True) == "Recovered private set. Stopped."
    lab.available(56437)
    lab.available(8000)
    assert not (target/"pg/postmaster.pid").exists() and (target/".env").read_bytes()==raw
    assert list(dest.iterdir())==[target]
    restore()
    passed("new stopped set only, no activation or overwrite")
    pids=set()
    for _ in range(2):
        with running(target) as pid:
            pids.add(pid)
            assert snap(target,cfg,raw)==original_rows
            assert deliver(data)==dict(receipt,duplicate=True) and info(ref)==held
            assert find(aid)==item and transfer(item)==note
            bob=transfer(item,"bob")
            assert bob["current"]==note["current"] and bob["prior"] is None
            assert bob["prior_status"]=="unavailable"
            assert not review(business="cedar")["items"]
            review("/"+ref,expected=404,business="cedar")
            clear(ref,held,401,actor="alice")
            clear(ref,held,404,business="cedar")
            decide(find(ref),"assign",expected=409,assignee="alice")
            assert snap(target,cfg,raw)==original_rows
            if len(pids)==2:
                assert clear(ref,held)["integrity"]["held"] is False
                assert find(ref)["status"]=="open" and find(aid)["source_status"]=="pending_approval"
                assert len(review("/"+ref+"/audit")["entries"])==3
    assert len(pids)==2
    passed("restored restart, exact rows, receipt replay, hold, snapshots, scope and separate authorized adjudication")
    with running(source):
        assert snap(source,cfg,raw)==original_rows and info(ref)==held
        assert (source/".env").read_bytes()==raw
    assert all(marker not in text for marker in markers for text in captured)
    passed("original still held and logically unchanged, sampled logs, arguments, receipt and ciphertext clean")


if __name__=="__main__":
    try:
        os.umask(0o077)
        os.environ.clear()
        os.environ.update(ENV)
        for port in (56437,8000):
            lab.available(port)
        with tempfile.TemporaryDirectory(prefix="ava-01b-",dir="/tmp") as tmp:
            gate(Path(tmp))
        assert not Path(tmp).exists()
        for port in (56437,8000):
            lab.available(port)
        passed("disposable sets, identities and artifacts removed, both listeners released")
    except Exception as exc:
        print("FAIL",type(exc).__name__,[(Path(t.filename).name,t.lineno) for t in traceback.extract_tb(exc.__traceback__)])
        sys.exit(1)
