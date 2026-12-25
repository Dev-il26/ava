"""AVA-SEC-01A. Only temporary private PG17 sets. No Docker or legacy archive calls."""
import json
import os
import secrets
import select
import subprocess as sp
import sys
import tempfile
import traceback
from contextlib import contextmanager
from pathlib import Path

if not __debug__ or os.geteuid() == 0 or sys.platform != "linux":
    raise SystemExit("Use non-root Linux with assertions enabled")
CORE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CORE))
os.chdir(CORE)
from tests import review_lab as lab
from tests.client import opener, send, viewing
from tests.test_reviews import key, find, deliver, dispute, review, decide
from tests.integrity_lab import clear, info, transfer, altered, seed_view, Intake, session

ENTRY = ["bash", "ops/stack.sh"]
ENV = {k: os.environ[k] for k in ("PATH", "LD_LIBRARY_PATH", "PYTHONTZPATH", "HOME") if k in os.environ}
LEGACY = ("POSTGRES_PASSWORD AVA_DB_PASSWORD N8N_DB_PASSWORD N8N_ENCRYPTION_KEY "
          "HARBOUR_OWNER HARBOUR_HOOK CEDAR_OWNER CEDAR_HOOK").split()
markers = {"fictional-dispute-private", "changed-private-example", "Jamie Example", "example.invalid"}
captured = []


def passed(message):
    print("PASS", message, flush=True)


def settings(folder):
    path = folder / ".env"
    assert path.stat().st_mode & 0o777 == 0o600
    assert folder.stat().st_mode & 0o777 == 0o700
    cfg = dict(line.split("=", 1) for line in path.read_text().splitlines())
    keys = [v for k,v in cfg.items() if not k.endswith(("_HISTORY","_TRANSFER"))]
    assert len(cfg) == 22 and len(keys) == len(set(keys)) == 18
    assert not set(keys).intersection(markers)
    markers.update(keys)
    os.environ.update(cfg)
    return cfg


def command(action, folder, *args, failure=None):
    result = sp.run([*ENTRY, action, folder, *args], env=ENV, stdout=sp.PIPE,
                    stderr=sp.STDOUT, text=True, timeout=35)
    captured.append(result.stdout)
    if failure:
        assert result.returncode and failure in result.stdout and "Staging ready" not in result.stdout
        lab.available(8000)
        assert not (folder / "pg/postmaster.pid").exists()
    else:
        assert result.returncode == 0


@contextmanager
def running(folder):
    lab.available(8000)
    saved = (folder / ".env").read_bytes()
    with sp.Popen([*ENTRY,"stage-up",folder], env=ENV, stdout=sp.PIPE, stderr=sp.STDOUT,
                  bufsize=0, start_new_session=True) as p:
        try:
            for phase in ["Checked migration %03d" % n for n in range(1,5)] + ["Staging ready"]:
                assert select.select([p.stdout], [], [], 35)[0]
                line = p.stdout.readline().decode()
                captured.append(line)
                if not line.startswith(phase):
                    print("Stopped before", phase, line.strip() if line.startswith("Ava: ") and len(line) < 60 else "unexpected output")
                assert line.startswith(phase)
            with opener.open("http://127.0.0.1:8000/readyz", timeout=3) as reply:
                assert json.load(reply) == {"service":"ava-core","status":"ready"}
            pidfile = folder / "pg/postmaster.pid"
            lines = pidfile.read_text().splitlines()
            os.environ.update(AVA_DB_HOST="127.0.0.1", AVA_DB_PORT="56437")
            denied = sp.run(["psql","-wXq","-h","127.0.0.1","-p","56437","-U","ava_runtime",
                             "-d","ava_core","-c","SELECT 1"],env={"PATH": ENV["PATH"], "PGPASSFILE":"/dev/null",
                             "LD_LIBRARY_PATH":ENV.get("LD_LIBRARY_PATH",""),"LC_ALL":"C"},
                            capture_output=True, text=True, timeout=5)
            assert denied.returncode and "no password supplied" in denied.stderr
            with session("harbour", readonly=True) as db:
                assert db.execute("SHOW listen_addresses").fetchone()["listen_addresses"] == "127.0.0.1"
                assert db.execute("SELECT current_user AS u").fetchone()["u"] == "ava_runtime"
                assert [r["version"] for r in db.execute("SELECT version FROM schema_migrations ORDER BY 1")] == [1,2,3,4]
                assert db.execute("SELECT count(*) AS n FROM businesses").fetchone()["n"] == 1
                assert not db.execute("SELECT FROM confirmation_checks").fetchall()
            children = sp.check_output(["ps", "-o", "pid=", "--ppid", str(p.pid)], text=True).split()
            assert len(children) == 1
            environ = Path(f"/proc/{children[0]}/environ").read_bytes()
            assert b"AVA_DB_PASSWORD=" in environ and b"POSTGRES_PASSWORD=" not in environ and b"N8N_" not in environ
            for pid in [p.pid, lines[0], *children]:
                captured.append(Path(f"/proc/{pid}/cmdline").read_bytes().decode())
            yield lines[0]
        finally:
            if p.poll() is None:
                p.terminate()
            output, _ = p.communicate(timeout=25)
            captured.append(output.decode())
        assert p.returncode == 0 and not pidfile.exists()
        lab.available(56437)
    lab.available(8000)
    assert saved == (folder / ".env").read_bytes()


def fresh(folder):
    command("stage-init", folder, "deny")
    cfg = settings(folder)
    command("stage-init", folder, "deny", failure="new staging directory")
    path = folder / ".env"
    saved = path.read_text()
    for invalid, reason in [
        (saved.replace(cfg["CEDAR_HOOK"], cfg["HARBOUR_OWNER"]), "Duplicate credential"),
        (saved + saved.splitlines()[0]+"\n", "duplicate setting"),
        ("\n".join(saved.splitlines()[1:])+"\n", "Missing required"),
        (saved.replace("CEDAR_REVIEW_HISTORY=", "CEDAR_REVIEW_HISTORY=alice"), "Invalid staging grants"),
    ]:
        path.write_text(invalid)
        command("stage-up", folder, failure=reason)
    path.write_text(saved)
    passed("fresh private configuration, 18 distinct secrets, existing set and invalid keys/grants refused")
    with running(folder) as first:
        view = send(viewing())
        assert view["confirmed"] is False
        transfer(find(view["appointment_id"]), code=403)
        data = dispute()
        deliver(data, secret=key("hook","cedar"), expected=401)
        deliver(data, secret=cfg["HARBOUR_HOOK"], expected=401)
        assert len(review()["items"]) == 1
        rid = deliver(data)["review_id"]
        markers.update([rid, data["event_id"], data["call_id"]])
        review("/"+rid, business="cedar", expected=404)
        review(actor="adjudicator", expected=401)
        review(actor="hook", expected=401)
        assert review(actor="observer")["can_decide"] is False
        decide(find(rid), "assign", actor="observer", expected=403, assignee="alice")
        assert decide(find(rid), "assign", assignee="alice")["assignee"] == "alice"
        deliver(altered(data), expected=409)
        state = info(rid)
        assert state["integrity"]["held"]
        clear(rid, state, 401, actor="alice")
        clear(rid, state, 404, business="cedar")
        assert state == info(rid)
    passed("fresh 001 through 004 ready, passwordless DB refused, scoped signed intake, reviewer, observer and adjudication denials")
    with running(folder) as second:
        assert second != first and info(rid) == state and deliver(data)["review_id"] == rid
        assert not clear(rid, state)["integrity"]["held"]
        assert find(rid)["status"] == "open" and find(view["appointment_id"])["source_status"] == "pending_approval"
        assert not review(business="cedar")["items"]
    passed("fresh restart preserved hold and receipt, authorized retention alone left work open")


def seed(folder, version):
    folder.mkdir(mode=0o700)
    old = {k:secrets.token_hex(32) for k in LEGACY}
    (folder / ".env").write_text("".join(f"{k}={v}\n" for k,v in old.items()))
    os.environ.update(old, PGDATA=str(folder/"pg"), PGHOST="127.0.0.1", PGPORT="56437",
                      PGUSER="postgres", PGPASSWORD=old["POSTGRES_PASSWORD"],
                      AVA_DB_HOST="127.0.0.1", AVA_DB_PORT="56437")
    lab.run("initdb","-U","postgres","--locale=C","--encoding=UTF8","--auth=scram-sha-256",
            "--pwfile=/dev/stdin",input=(os.environ["PGPASSWORD"]+"\n").encode())
    with (folder / "pg/postgresql.conf").open("a") as f:
        print(f"listen_addresses='127.0.0.1'\nport=56437\nunix_socket_directories=''\nlog_min_error_statement=panic",file=f)
    with lab.database(folder):
        for step in ["bootstrap","001","002","003"][:version+1]:
            lab.migrate(step)
        with session("harbour") as db:
            row = seed_view(db,"harbour",Intake(**viewing()))
            aid = row["id"]
            db.execute("UPDATE approval_requests SET status='superseded' WHERE appointment_id=%s",(aid,))
            db.execute("UPDATE appointments SET revision=2,listing_ref='DEMO-UNIT-4' WHERE id=%s",(aid,))
            db.execute("""INSERT INTO approval_requests(business_id,appointment_id,revision,starts_at,status)
                          VALUES ('harbour',%s,2,%s,'pending')""",(aid,row["starts_at"]))
            prior = snapshot(db)
            ref = str(db.execute("SELECT review_id FROM review_items").fetchone()["review_id"]) if version==3 else None
        if version == 2:
            readonly("on")
    command("stage-provision", folder, "harbour")
    cfg = settings(folder)
    assert old.items() <= cfg.items()
    assert cfg["HARBOUR_REVIEW_TRANSFER"] == "alice,bob" and cfg["HARBOUR_REVIEW_HISTORY"] == "alice"
    if version == 2:
        command("stage-up",folder,failure="Migration 001 failed")
        with lab.database(folder):
            readonly("off")
            with session("harbour", readonly=True) as db:
                assert snapshot(db) == prior
        passed("real read-only SQL failure stopped before API, original populated rows preserved")
    captured.append((folder / "database.log").read_text())
    return str(aid), ref, prior


def readonly(value):
    lab.run("psql","-wXq","-v","ON_ERROR_STOP=1","-d","postgres","-c",
            "ALTER DATABASE ava_core SET default_transaction_read_only="+value)


def snapshot(db):
    return {table:db.execute("SELECT * FROM "+table+" ORDER BY 1,2").fetchall()
            for table in ("customers","calls","appointments","approval_requests","tasks","follow_ups")}


def upgrade(folder, version):
    aid, ref, prior = seed(folder,version)
    pids = set()
    for _ in range(2):
        with running(folder) as pid:
            pids.add(pid)
            item = find(aid)
            ref = ref or item["review_id"]
            assert ref == item["review_id"] and len(review()["items"]) == 1
            for who in ("alice","bob"):
                result = transfer(item, who)
                assert result["prior"] is None and result["prior_status"] == "unavailable"
                assert result["current"]["unit_status"] == "unknown"
                assert result["current"]["appointment_revision"] == 2
                markers.add(result["preview_tag"])
            with session("harbour", readonly=True) as db:
                assert snapshot(db) == prior
                assert db.execute("SELECT revision,unit FROM transfer_snapshots").fetchall() == [{"revision":2,"unit":None}]
    assert len(pids) == 2
    passed(f"populated {version:03} to 004, two ready starts, persistent rows and review, current snapshot only")


def main():
    os.umask(0o077)
    os.environ.clear()
    os.environ.update(ENV)
    lab.available(8000)
    lab.available(56437)
    with tempfile.TemporaryDirectory(prefix="ava-01a-",dir="/tmp") as tmp:
        root = Path(tmp)
        fresh(root/"fresh")
        for version in (2,3):
            upgrade(root/str(version),version)
        assert all(marker not in text for marker in markers for text in captured)
    assert not root.exists()
    lab.available(8000)
    passed("output, sampled argv and fixture log canaries clean, temporary sets removed, both ports released")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("FAIL",type(exc).__name__,[(Path(t.filename).name,t.lineno) for t in traceback.extract_tb(exc.__traceback__)])
        sys.exit(1)
