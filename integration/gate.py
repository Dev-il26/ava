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
from copy import deepcopy
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
if not __debug__ or os.geteuid() == 0 or sys.platform != "linux":
    raise SystemExit("Run as a non-root Linux user with assertions enabled")
if sys.argv[1:] not in ([], ["--benchmark"]):
    raise SystemExit("Optional argument: --benchmark")
BENCH = bool(sys.argv[1:])
manifest = (HERE / "sources.sha256").read_bytes()
assert (
    hashlib.sha256(manifest).hexdigest()
    == "876f8e34869f169a8782e2b6cf7e97a9aa94caca5c5ed4a69ef32d84cbc6e103"
)
for line in manifest.decode().splitlines():
    digest, name = line.split("  ")
    assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest, name

sys.path[:0] = [str(ROOT / "voice"), str(ROOT / "core")]
from adapter import Rejected, encode, parse
from intake_v02 import Voice
from review_v03 import _loopback
from review_lab_v03 import CASES, Checks, domain, evidence, inspect_case, packet
from tests import review_lab as lab
from tests.client import act, get, http
from tests.test_reviews import find, key, review

CASE = CASES["competing-correction"]


def checkpoint(text):
    print("PASS", text, flush=True)


def first(c):
    w = c.worker("exception")
    for tenant, sample in (("cedar", CASE), ("harbour", CASES["unauthorized-source"])):
        try:
            w.receive("lab-a", tenant, c.secret, evidence(sample))
        except Rejected as exc:
            assert str(exc) == "unauthorized"
        else:
            raise AssertionError("Ingress accepted")
    assert not w.counts() and w.drain_one() == "idle"
    denied = c.worker("wrong-key", key("hook", "cedar"))
    c.admit(denied, CASE)
    assert denied.drain_one(c.post) == "hold_unauthorized" and c.wire[-1][2] == 401
    for tenant in ("harbour", "cedar"):
        assert not review("?status=all", business=tenant)["items"]
    assert not any(domain().values())
    checkpoint(
        "wrong source/tenant refused before admission, wrong hook 401, zero Core rows"
    )
    c.admit(w, CASE)

    def lose(path, headers, raw):
        code, reply = c.post(path, headers, raw)
        assert code == 200 and parse(reply)["duplicate"] is False
        raise TimeoutError

    assert w.drain_one(lose) == "retry"
    first_reply = c.wire[-1][3]
    original = inspect_case(CASE, w, first_reply["review_id"])
    assert len(review()["items"]) == 1 and not any(domain().values())
    checkpoint(
        "exception committed once, reply withheld from Voice, both alternatives preserved"
    )
    return original


def replay(c, original):
    w = c.worker("exception")
    c.admit(w, CASE, "retry")
    time.sleep(max(0, packet(w)["due"] - time.time() + 0.1))
    assert w.drain_one(c.post) == "acknowledged"
    old, new = c.wire[-2:]
    assert old[1] == new[1] == packet(w)["body"]
    assert old[0]["X-Ava-Signature"] != new[0]["X-Ava-Signature"]
    assert new[3] == dict(old[3], duplicate=True)
    assert packet(w)["review_id"] == original["review_id"]
    changed = deepcopy(CASE)
    changed["observations"][1]["fields"]["slots"] = ["2032-02-08T15:00:00Z"]
    other = c.worker("divergent")
    c.admit(other, changed)
    assert other.drain_one(c.post) == "hold_conflict" and c.wire[-1][2] == 409
    assert packet(other)["event"] == packet(w)["event"]
    assert packet(c.worker("divergent"))["evidence"] == evidence(changed)
    assert other.drain_one() == "idle"
    assert inspect_case(CASE, w, original["review_id"]) == original
    assert len(review("?status=all")["items"]) == 1 and not any(domain().values())
    checkpoint(
        "PG/API restart and SQLite reopen, fresh signature, identical bytes and ID, divergent 409 held locally"
    )


def history(ref, expected):
    rows = review("/" + ref + "/audit")["entries"]
    assert [(r["actor"], r["action"]) for r in rows] == expected
    assert [r["revision"] for r in rows] == list(range(1, len(rows) + 1))


def connected(c, browser_env, manual):
    cfg = json.loads((ROOT / "voice/fixture-config.json").read_text())
    bearer = secrets.token_hex(32)
    intake = Voice(
        c.folder / "intake", **cfg, bearer=bearer, hook=os.environ["HARBOUR_HOOK"]
    )
    c.canaries.append(bearer)

    def post(path, h, raw):
        assert path.startswith("/v1/harbour/webhooks/") and "Authorization" not in h
        c.canaries.append(h["X-Ava-Signature"])
        status, body = _loopback(path, h, raw)
        result = parse(body)
        assert status == 200 and result["confirmed"] is False
        return status, result

    def push(name, base=None):
        msg = parse((ROOT / "voice/fixtures" / (name + ".json")).read_bytes())
        if name == "view":
            msg["message"]["toolCallList"][0]["function"]["arguments"]["callback"] = (
                False
            )
        cid = msg["message"]["call"]["id"]
        result = intake.receive("Bearer " + bearer, encode(msg))
        outcome = json.loads(result["results"][0]["result"])
        assert outcome["confirmed"] is False
        if base:
            assert outcome["delivery"] == "review"
            intake.stage_amendment(post, cid, 3, base["revision"], base["approval_id"])
        else:
            assert outcome["delivery"] == "queued"
        assert intake.drain_one(post) == "acknowledged"
        current = intake.current(post, cid, outcome["revision"])
        assert current["event_recorded"] and current["confirmed"] is False
        return current

    config = {"alice": key("alice")}
    if not BENCH:
        callback = push("callback")["callback_id"]
        cb = find(callback)["review_id"]
        before = http("GET", "/callbacks/" + callback)
        config.update(
            observer=key("observer"),
            cedar=key("alice", "cedar"),
            cb=cb,
            ref=manual["review_id"],
            pairs=manual["disputed_fields"],
        )
    base = push("view")
    aid = base["appointment_id"]
    assert act(base, "approve")["confirmed"] is False
    ref = find(aid)["review_id"]
    config.update(view=ref, benchmark=BENCH)
    baseline = domain()
    assert len(baseline["harbour", "appointments"]) == 1
    with sp.Popen(
        ["node", str(HERE / "window.cjs")],
        stdin=sp.PIPE,
        stdout=sp.PIPE,
        stderr=sp.PIPE,
        text=True,
        env=browser_env,
    ) as proc:
        try:
            print(json.dumps(config), file=proc.stdin, flush=True)
            assert select.select([proc.stdout], [], [], 50)[0]
            assert proc.stdout.readline().strip() == "amend"
            assert domain() == baseline
            assert find(aid)["assignee"] == "alice" and find(aid)["revision"] == 3
            if not BENCH:
                case = review("/" + manual["review_id"])
                assert case["status"] == "open" and case["assignee"] is None
                assert case["disputed_fields"] == manual["disputed_fields"]
                history(
                    case["review_id"],
                    [
                        ("voice", "created"),
                        ("alice", "assign"),
                        ("alice", "resolve"),
                        ("alice", "reopen"),
                    ],
                )
                assert find(callback)["resolution"] == "handled"
                history(
                    cb, [("core", "created"), ("alice", "assign"), ("alice", "resolve")]
                )
                assert http("GET", "/callbacks/" + callback) == before
                checkpoint(
                    "Showing rendered both proposals, claimed, resolved, reopened; callback resolved, sources unchanged"
                )
            updated = push("correction", base)
            assert (
                updated["appointment_id"] == aid
                and updated["approval_id"] != base["approval_id"]
            )
            card = find(aid)
            assert (
                card["review_id"],
                card["revision"],
                card["appointment_revision"],
            ) == (ref, 4, 2)
            assert card["status"] == "open" and card["assignee"] is None
            assert (
                card["source_status"] == "pending_approval"
                and card["listing_ref"] == "DEMO-UNIT-4"
            )
            assert get(aid)["confirmed"] is False
            after = domain()
            print(card["starts_at"], file=proc.stdin, flush=True)
            proc.stdin.close()
            if BENCH:
                print(
                    "Seeded. Use the managed workspace and mock note tab. Close the workspace to finish.",
                    flush=True,
                )
            proc.wait(timeout=1750 if BENCH else 45)
            assert proc.returncode == 0
            summary = json.loads(proc.stdout.readline())
            assert not proc.stderr.read() and not proc.stdout.read()
            for port in summary["ports"]:
                lab.available(port)
            print(
                "Chromium",
                summary["version"],
                "managed JSON replies",
                summary["replies"],
                flush=True,
            )
        finally:
            if proc.poll() is None:
                proc.terminate()
                proc.wait(10)
            if proc.returncode:
                print("Window failed", proc.stderr.read()[:120], flush=True)
    assert domain() == after and not review("?status=all", business="cedar")["items"]
    assert (
        not after["harbour", "confirmation_checks"]
        and len(after["harbour", "appointments"]) == 1
    )
    assert all(r["status"] != "confirmed" for r in after["harbour", "appointments"])
    if not BENCH:
        assert find(aid) == card
        history(
            ref,
            [
                ("core", "created"),
                ("core", "source_changed"),
                ("alice", "assign"),
                ("core", "source_changed"),
            ],
        )
        assert len(review("?status=all")["items"]) == 3
        checkpoint(
            "observer 403, foreign read/write 404, origin 403, unmanaged 401, browser credentials/storage absent"
        )
        checkpoint(
            "same viewing and review, source r2 review r4 open, stale decision 409, stale Copy zero, current preview = one recorder write"
        )
    checkpoint(
        "source snapshots stable outside explicit amendment, zero proofs, customer confirmed=false"
    )
    for row in after["harbour", "calls"]:
        c.canaries.extend([row["external_id"], *row["contact"].values()])
    c.canaries.extend(x["review_id"] for x in review("?status=all")["items"])
    c.canaries.extend([aid, base["approval_id"], updated["approval_id"], "DEMO-UNIT-"])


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
    with tempfile.TemporaryDirectory(prefix="ava-joint-", dir="/tmp") as tmp:
        folder = Path(tmp)
        os.environ.update(
            PGHOST=lab.HOST,
            PGPORT=str(lab.PORT),
            PGUSER="postgres",
            PGDATA=str(folder / "pg"),
            AVA_DB_HOST=lab.HOST,
            AVA_DB_PORT=str(lab.PORT),
            AVA_DISPOSABLE_FIXTURES="yes",
        )
        for name in ["PGPASSWORD", "AVA_DB_PASSWORD", "N8N_DB_PASSWORD"] + [
            t + "_" + r
            for t in ("HARBOUR", "CEDAR")
            for r in ("OWNER", "HOOK", "REVIEW_HOOK", "REVIEW_ALICE", "REVIEW_OBSERVER")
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
        c = Checks(folder)
        with lab.database(folder):
            for name in ("bootstrap", "001", "002", "003"):
                lab.migrate(name)
            with lab.api(folder):
                if BENCH:
                    connected(c, browser_env, None)
                else:
                    original = first(c)
        if not BENCH:
            with lab.database(folder), lab.api(folder):
                replay(c, original)
                connected(c, browser_env, original)
        raw = (folder / "api.log").read_text()
        rows = [json.loads(line) for line in raw.splitlines()]
        assert rows and all(
            set(r) == {"time", "request_id", "method", "route", "status", "ms", "error"}
            and r["status"] < 500
            for r in rows
        )
        logs = raw + (folder / "database.log").read_text()
        for h, body, _, _ in c.wire:
            c.canaries.extend(
                [
                    h["X-Ava-Signature"],
                    body.decode(),
                    parse(body)["event_id"],
                    parse(body)["call_id"],
                ]
            )
            for d in parse(body)["disputed_fields"]:
                c.canaries.extend([d["original"], d["proposed"]])
        assert all(v not in logs for v in c.canaries + lab.secret_values() if v)
        checkpoint(f"API metadata and API/PG canary scan clean ({len(rows)} requests)")
    assert not folder.exists()
    for port in (lab.PORT, 8000):
        lab.available(port)
    checkpoint(
        "owned cluster, SQLite stores and controller removed, fixed and session ports released"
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
