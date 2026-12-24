"""One private cluster, real adapter deliveries, normal Core, managed Showing."""

import hashlib
import json
import os
import secrets
import select
import subprocess as sp
import sys
import tempfile
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
if not __debug__ or os.geteuid() == 0 or sys.platform != "linux":
    raise SystemExit("Run as a non-root Linux user with assertions enabled")
assert not sys.argv[1:]
manifest = (HERE / "sources.sha256").read_bytes()
assert (
    hashlib.sha256(manifest).hexdigest()
    == "4273f1ad1472fc91792cd4c1f06c13a96f60bbc59ffa666f5becccbbbc33f194"
)
for line in manifest.decode().splitlines():
    digest, name = line.split("  ")
    assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest, name

sys.path[:0] = [str(ROOT / "voice"), str(ROOT / "core")]
from adapter import encode, parse, signed
from integrity_lab_v031 import Gate, sha, passed, lab, packet, domain, session
from test_integrity_v031 import ORIGINAL, EVENT, submit, variant
from tests.client import viewing, send, act, get
from tests.test_reviews import key, review, find, decide, correction, amend
from tests.integrity_lab import info, clear, transfer, notify


def retry(w, g, due, expected):
    prior = g.trace[-1]
    time.sleep(max(0, due - time.time() + .1))
    assert w.drain_one(g.post) == expected
    now = g.trace[-1]
    assert now[0] == prior[0] and now[2] == prior[2]
    assert now[1]["X-Ava-Signature"] != prior[1]["X-Ava-Signature"]


def start(g):
    with session("harbour", readonly=True) as db:
        assert db.execute("SELECT max(version) AS v FROM schema_migrations").fetchone()["v"] == 4
    w = g.worker()
    assert submit(w, g.secret, ORIGINAL) == "queued"
    assert w.drain_one(g.lose) == "retry" and packet(w)["review_id"] is None
    receipt = g.trace[0][4]
    g.ref = receipt["review_id"]
    assert receipt["duplicate"] is False
    g.fields = review("/" + g.ref)["disputed_fields"]
    assert len(g.fields) == 3 and g.fields == parse(g.trace[0][2])["disputed_fields"]
    assert submit(w, g.secret, variant("7")) == "receipt_pending"
    w = g.worker()
    retry(w, g, packet(w)["due"], "notice_pending")
    assert g.trace[-1][4] == dict(receipt, duplicate=True)
    assert packet(w)["review_id"] == g.ref and packet(w)["body"] == g.trace[0][2]
    passed("PG17 migration 004 after 003, lost receipt, identical bytes with fresh signature, same review")
    assert w.drain_one(g.lose) == "notice_pending"
    g.notice = parse(g.trace[-1][2])
    with w._tx() as db:
        entry, = db.execute("SELECT * FROM notices")
        assert entry["evidence"] == encode(variant("7"))
        assert g.notice == dict(kind="review_conflict", event_id=EVENT, review_id=g.ref,
                                accepted_sha256=sha(g.trace[0][2]), conflict_sha256=sha(entry["wire"]))
        g.due = entry["due"]
    g.first_hold = info(g.ref)
    assert g.first_hold["integrity"]["held"] and g.first_hold["integrity"]["generation"] == 1


def resumed(g):
    w = g.worker()
    assert w.status(EVENT)["delivery"] == "notice_pending"
    retry(w, g, g.due, "core_held")
    assert w.status(EVENT)["last_observed"] == info(g.ref) == g.first_hold
    assert submit(w, g.secret, variant("7")) == "core_held" and w.drain_one(g.post) == "idle"
    notify(g.notice, 404, business="cedar")
    review("/" + g.ref, expected=404, business="cedar")
    clear(g.ref, g.first_hold, 401, actor="alice")
    clear(g.ref, g.first_hold, 404, business="cedar")
    assert info(g.ref) == g.first_hold
    passed("lost digest notice, PG/API restart, outbox reopen, same hold, foreign binding/read/clear and reviewer clear denied")


def hidden(ref):
    item = review("/" + ref)
    assert item["integrity"]["held"] and item["call_id"] == "withheld"
    assert not item["disputed_fields"] and item["buyer"] is item["listing_ref"] is item["starts_at"] is None
    decide(item, "assign", expected=409, assignee="alice")
    transfer(item, code=409)


def workflow(g, wait, resume):
    ref, first, w = g.ref, g.first_hold, g.worker()
    def signal(state):
        assert wait() == dict(business="harbour", review_id=ref, revision=state["revision"],
                              generation=state["integrity"]["generation"])
        hidden(ref)

    signal(first)
    assert submit(w, g.secret, variant("8")) == "notice_pending"
    assert w.drain_one(g.post) == "core_held"
    second = info(ref)
    assert second["revision"] == first["revision"] + 1 and second["integrity"]["generation"] == 2
    assert parse(g.trace[-1][2])["conflict_sha256"] != g.notice["conflict_sha256"]
    clear(ref, first, 409)
    assert notify(g.notice) == second
    path, _, raw, _, original = g.trace[0]
    _, h, _ = signed("harbour", key("hook"), raw, time.time())
    assert g.post(path, h, raw)[0] == 200 and g.trace[-1][4] == dict(original, duplicate=True)
    assert info(ref) == second == w.status(EVENT)["last_observed"]
    resume()
    signal(second)
    assert len(review("?status=all")["items"]) == 1 and not any(domain().values())
    passed("Desk held twice, private escalations match both generations, stale clear 409, replays leave generation 2 held")
    cleared = clear(ref, second)
    assert not cleared["integrity"]["held"] and cleared["revision"] == second["revision"] + 1
    item = review("/" + ref)
    assert item["status"] == "open" and item["assignee"] is item["resolution"] is None
    assert item["disputed_fields"] == g.fields and item["revision"] == cleared["revision"]
    assert not any(domain().values())
    resume()
    assert wait() == "resolved"
    result = find(ref)
    assert result["resolution"] == "referred" and result["revision"] == item["revision"] + 2
    audit = review("/" + ref + "/audit")["entries"]
    assert [x["action"] for x in audit] == ["created","integrity_hold","integrity_hold","integrity_clear","assign","resolve"]
    assert [x["actor"] for x in audit[-3:]] == ["adjudicator","alice","alice"]
    assert not any(domain().values())
    passed("retain original only, restored disputes, separate refreshed Alice claim and referral, zero domain writes")

    view = dict(viewing(), listing_ref="DEMO-UNIT-3", slots=["2032-02-03T14:00:00-05:00"])
    original = send(view)
    aid = original["appointment_id"]
    old = find(aid)
    before = domain()
    tag = transfer(old)["preview_tag"]
    resume()
    assert wait() == "correct" and domain() == before
    change = correction(view, original, listing_ref="DEMO-UNIT-4", slots=["2032-02-04T10:30:00-05:00"])
    updated = amend(change)
    after = domain()
    assert updated["appointment_id"] == aid and updated["confirmed"] is original["confirmed"] is False
    current = find(aid)
    rid = current["review_id"]
    assert rid == old["review_id"] and current["appointment_revision"] == 2
    assert current["revision"] > old["revision"]
    transfer(old, tag=tag, code=409)
    alice, bob = transfer(current), transfer(current, "bob")
    assert bob["current"] == alice["current"] and bob["prior_status"] == "unavailable" and bob["prior"] is None
    assert alice["prior_status"] == "superseded" and alice["prior"]["appointment_revision"] == 1
    assert alice["preview_tag"] != bob["preview_tag"]
    transfer(current, "bob", code=409, tag=alice["preview_tag"])
    resume()
    assert wait() == "hold" and domain() == after
    passed("signed correction same IDs, stale copy refused, Alice current and superseded, Bob current only, tag isolation")
    amend(dict(change, listing_ref="PRIVATE-DIVERGENCE"), expected=409)
    hidden(rid)
    transfer(current, tag=alice["preview_tag"], code=409)
    act(updated, "approve", 409)
    resume()
    assert wait() == "blocked"
    assert domain() == after
    assert clear(rid, info(rid))["integrity"]["held"] is False
    act(updated, "approve", 409)
    transfer(find(aid), code=409)
    assert get(aid)["status"] == "pending_approval"
    resume()
    summary = wait()
    assert domain() == after and len(review("?status=all")["items"]) == 2
    assert not review("?status=all", business="cedar")["items"]
    assert len(after["harbour","appointments"]) == 1
    for tenant in ("harbour", "cedar"):
        assert not after[tenant,"confirmation_checks"]
        assert all(x["status"] != "confirmed" for x in after[tenant,"appointments"])
    g.canaries.extend([ref, rid, aid, view["call_id"], view["event_id"], change["event_id"],
                       *view["buyer"].values(), original["approval_id"], updated["approval_id"], tag,
                       alice["preview_tag"], bob["preview_tag"], "PRIVATE-DIVERGENCE", "DEMO-UNIT-",
                       "preview_tag", "accepted_sha256", "conflict_sha256", "disputed_fields"])
    for _, _, body, _, _ in g.trace:
        if "conflict_sha256" in parse(body):
            g.canaries.append(parse(body)["conflict_sha256"])
    passed("held draft refused, approval and transfer still locked after clear, source snapshots stable, no proof or confirmation")
    return summary


def browser(g, env):
    cfg = {"keys":{k:key(k) for k in ("alice","bob","observer")}, "cedar":key("alice","cedar")}
    with sp.Popen(["node", str(HERE / "desk.cjs")], stdin=sp.PIPE, stdout=sp.PIPE,
                  stderr=sp.PIPE, env=env, text=True) as proc:
        def wait():
            assert select.select([proc.stdout], [], [], 30)[0]
            return json.loads(proc.stdout.readline())

        def resume():
            print("ready", file=proc.stdin, flush=True)

        try:
            print(json.dumps(cfg), file=proc.stdin, flush=True)
            result = workflow(g, wait, resume)
            assert proc.wait(15) == 0 and not proc.stderr.read() and not proc.stdout.read()
            assert len(result["ports"]) == 4
            for port in result["ports"]:
                lab.available(port)
            passed(f'Chromium {result["version"]}, {result["replies"]} managed replies confirmed=false, role/tenant/origin and privacy checks')
        finally:
            if proc.poll() is None:
                proc.terminate()
                proc.wait(8)
            if proc.returncode:
                for line in proc.stderr:
                    if line.startswith("FAIL desk ") and line.rstrip().split()[-1].isdigit():
                        print("Desk failure at line", int(line.split()[-1]))


def logs(g):
    raw = (g.folder / "api.log").read_text()
    records = [json.loads(line) for line in raw.splitlines()]
    assert records and all(
        set(r) == {"time", "request_id", "method", "route", "status", "ms", "error"}
        and r["status"] < 500 for r in records)
    data = raw + (g.folder / "database.log").read_text()
    markers = g.canaries + [s for s in lab.secret_values() if len(s) >= 32]
    for f in g.fields:
        markers.extend([f["original"],f["proposed"]])
    assert all(v and v not in data for v in markers)
    passed(f'{len(records)} API metadata records, no 5xx, API/PG log canaries absent')


def main():
    assert " 17." in sp.check_output(["postgres", "--version"], text=True)
    os.chdir(ROOT / "core")
    browser_env = {
        k: os.environ[k]
        for k in (
            "PATH",
            "NODE_PATH",
            "HOME",
            "LD_LIBRARY_PATH",
            "CHROMIUM_PATH",
            "PLAYWRIGHT_BROWSERS_PATH",
            "DISPLAY",
            "XAUTHORITY",
            "XDG_RUNTIME_DIR",
        )
        if k in os.environ
    }
    env = {
        k: os.environ[k]
        for k in ("PATH", "PYTHONTZPATH", "LD_LIBRARY_PATH")
        if k in os.environ
    }
    os.environ.clear()
    os.environ.update(env)
    for port in (lab.PORT, 8000):
        lab.available(port)
    with tempfile.TemporaryDirectory(prefix="ava-gate031-", dir="/tmp") as tmp:
        folder = Path(tmp)
        os.environ.update(
            PGHOST=lab.HOST,
            PGPORT=str(lab.PORT),
            PGUSER="postgres",
            PGDATA=str(folder / "pg"),
            AVA_DB_HOST=lab.HOST,
            AVA_DB_PORT=str(lab.PORT),
            AVA_DISPOSABLE_FIXTURES="yes",
            HARBOUR_REVIEW_TRANSFER="alice,bob", HARBOUR_REVIEW_HISTORY="alice",
        )
        for name in ["PGPASSWORD", "AVA_DB_PASSWORD", "N8N_DB_PASSWORD"] + [
            t + "_" + r
            for t in ("HARBOUR", "CEDAR")
            for r in ("OWNER", "HOOK", "REVIEW_HOOK", "REVIEW_ALICE", "REVIEW_OBSERVER",
                      "REVIEW_BOB", "REVIEW_ADJUDICATOR")
        ]:
            os.environ[name] = secrets.token_hex(32)
        pw = folder / "pw"
        pw.write_text(os.environ["PGPASSWORD"] + "\n")
        lab.run(
            "initdb",
            "--encoding=UTF8",
            "--locale=C",
            "--auth=scram-sha-256",
            "-U",
            "postgres",
            "--pwfile=" + str(pw),
        )
        pw.unlink()
        with (folder / "pg/postgresql.conf").open("a") as f:
            print(
                f"listen_addresses='127.0.0.1'\nunix_socket_directories=''\nport={lab.PORT}",
                file=f,
            )
            print(
                "log_min_error_statement=panic\nlog_parameter_max_length_on_error=0",
                file=f,
            )
        g = Gate(folder)
        with lab.database(folder):
            for migration in ("bootstrap","001","002","003","004"):
                lab.migrate(migration)
            with lab.api(folder):
                start(g)
        with lab.database(folder), lab.api(folder):
            resumed(g)
            browser(g, browser_env)
        logs(g)
    assert not folder.exists()
    for port in (lab.PORT, 8000):
        lab.available(port)
    passed(
        "temporary cluster and outbox removed, fixed and session ports released"
    )


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(
            "FAIL",
            type(exc).__name__,
            [
                (Path(t.filename).name, t.lineno)
                for t in traceback.extract_tb(exc.__traceback__)
            ],
        )
        sys.exit(1)
