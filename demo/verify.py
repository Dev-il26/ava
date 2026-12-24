"""Exercise the CLI and browser from scratch, then the uncovered cross-command race."""

import json
import os
import select
import socket
import subprocess as sp
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path
from threading import Barrier

from ava import ADDRESS, HERE, LOOP, PORT, Demo, http
from flows import Journey, fictional, inputs, packet

CLI = [sys.executable, "-B", str(HERE / "ava.py")]


def check(note):
    print("PASS " + note, flush=True)


def call(*args, fail=False):
    p = sp.run([*CLI, *args], stdout=sp.PIPE, text=True, timeout=100)
    assert p.returncode == int(fail)
    data = json.loads(p.stdout)
    if not fail and data["state"] == "ready":
        assert data["confirmed"] is False and data["mode"] == "normal"
    return data


def empty(status):
    assert status["state"] == "ready" and status["scenario"] is None
    assert (
        not any(status["counts"].values())
        and status["voice"] == []
        and status["open"] == 0
    )


def roots():
    return set(Path("/tmp").glob("ava-demo-*"))


def line(p):
    assert select.select([p.stdout], [], [], 80)[0]
    s = p.stdout.readline()
    assert s
    return s.strip()


@contextmanager
def controller():
    assert not ADDRESS.exists()
    before = roots()
    p = sp.Popen([*CLI, "launch"], stdout=sp.PIPE, text=True)
    try:
        started = json.loads(line(p))
        empty(started)
        assert started == call("status")
        yield started
        assert call("shutdown") == {"state": "stopped"}
        assert p.wait(12) == 0
        assert call("status") == call("shutdown") == {"state": "stopped"}
        assert not ADDRESS.exists() and not (roots() - before)
        for port in (PORT, 8000, 8784):
            with socket.socket() as s:
                assert s.connect_ex((LOOP, port)) != 0
    finally:
        if p.poll() is None:
            p.terminate()
            p.wait(45)


def run(name, path=None):
    args = ["--input", str(path)] if path else []
    status = call("run", name, *args)
    assert status["scenario"] == name
    assert status["last_result"]["confirmed"] is False
    return status


def race():
    # No race command or fixture configuration is exported by normal Core.
    with tempfile.TemporaryDirectory(prefix="ava-demo-race-") as tmp:
        d = Demo(Path(tmp))
        try:
            d.init()
            j = Journey(d, http, inputs(d, "correction", packet("correction")))
            j.submit(0, "queued")
            assert d.voice.drain_one(j.send) == "acknowledged"
            approved = j.act(j.read(), "approve")["detail"]
            j.submit(1, "review")
            j.stage(approved)
            gate = Barrier(2)

            def exchange(path, headers, body):
                if path.endswith("/amendment"):
                    gate.wait(6)
                return j.send(path, headers, body)

            def confirm():
                from uuid import uuid4

                cmd = {
                    k: approved[k]
                    for k in ("revision", "input_revision", "approval_id")
                }
                cmd.update(event_id=str(uuid4()), action="confirm")
                gate.wait(6)
                return http(
                    8784,
                    "/desk/appointments/" + approved["id"] + "/actions",
                    cmd,
                    {
                        "X-AVA-Desk": "lab-v3",
                        "Origin": "http://127.0.0.1:8784",
                        "X-Ava-Run": d.epoch,
                        "X-Ava-Control": "fixture-runner",
                    },
                )

            with fictional(d), ThreadPoolExecutor(2) as pool:
                worker = pool.submit(d.voice.drain_one, exchange)
                decision = pool.submit(confirm)
                code, receipt = decision.result()
                disposition = worker.result()
            assert receipt["confirmed"] is False
            (amend,) = [s for op, s in j.trace if op == "amendment"]
            assert sorted([code, amend]) == [200, 409]
            card = j.read()
            assert card["id"] == approved["id"] and card["confirmed"] is False
            if code == 200:
                assert disposition == "review" and card["status"] == "confirmed"
                assert d.counts()["proofs"] == 1 and card["revision"] == 1
                assert j.current()["showing"] == "manual_review"
                j.history(card, ["requested", "approve", "confirm"])
            else:
                assert (
                    disposition == "acknowledged"
                    and card["status"] == "pending_approval"
                )
                assert d.counts()["proofs"] == 0 and card["revision"] == 2
                assert card["approval_id"] != approved["approval_id"]
                j.history(card, ["requested", "approve", "amend"])
            check(
                f"barrier race Desk confirm={code}, signed Voice amendment={amend}, one transition, confirmed=false"
            )
        finally:
            d.close()


def suite():
    os.umask(0o077)
    if ADDRESS.exists():
        raise SystemExit("Shutdown the existing demo first")
    with controller() as started:
        check("launch 1 empty normal, Chromium " + started["browser"])
        (root,) = roots() - initial
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "import.json"

            case = packet("correction")
            file.write_text(case + " ")
            assert "error" in call("run", "correction", "--input", str(file), fail=True)
            empty(call("status"))
            check("modified fixture rejected before writes")
            file.write_text(case)
            corrected = run("correction", file)
            assert (
                corrected["last_result"]["revision"] == 2
                and corrected["last_result"]["status"] == "pending_approval"
            )
            assert call("run", "callback-only", fail=True)["error"] == "reset required"
            check(
                "correction via file, new approval, previous card denied, second scenario refused"
            )
            env = {
                k: os.environ[k]
                for k in (
                    "PATH",
                    "CHROMIUM_PATH",
                    "NODE_PATH",
                    "PLAYWRIGHT_BROWSERS_PATH",
                    "HOME",
                )
                if k in os.environ
            }
            stale = sp.Popen(
                ["node", str(HERE / "stale.cjs"), started["run"]],
                env=env,
                stdin=sp.PIPE,
                stdout=sp.PIPE,
                text=True,
            )
            try:
                assert line(stale) == "loaded"
                new = call("reset")
                empty(new)
                assert new["run"] != started["run"] and not root.exists()
                stale.stdin.write("reset\n")
                stale.stdin.flush()
                stale.stdin.close()
                assert line(stale) == "409 409" and stale.wait(12) == 0
                empty(call("status"))
                check(
                    "new run, old directory removed, stale Chromium cancel and create denied 409, no writes"
                )
            finally:
                if stale.poll() is None:
                    stale.stdin.close()
                    stale.wait(15)
            mixed = run("manual-review-conflict")
            assert mixed["voice"] == ["review"] and mixed["counts"]["events"] == 0
            assert (
                mixed["last_result"]["snapshot_preserved"]
                and mixed["last_result"]["status"] == "revision_conflict"
            )
            check(
                "manual-review-conflict: same revision disputed, original mixed intent preserved, zero calls or writes"
            )
        empty(call("reset"))
        blocked = run("provider-block")
        assert (
            not blocked["counts"]["proofs"]
            and ["confirm", 409] in blocked["last_result"]["checks"]
        )
        check("provider-block default 409 in Desk and browser, zero proofs")
    check(
        "shutdown 1 released all ports, discarded lab and browser, second shutdown harmless"
    )
    with controller() as second:
        assert second["run"] != started["run"]
        check("launch 2 fresh browser, zero events, no previous queue")
        positive = call("run", "clean-fixture", "--step")
        for stage in ("pending_approval", "approved", "simulation_only", "cancelled"):
            if stage != "pending_approval":
                positive = call("next")
            assert (
                positive["last_result"]["status"] == stage
                and positive["last_result"]["confirmed"] is False
            )
            if stage == "pending_approval":
                original = positive["last_result"]["appointment_id"]
            assert positive["last_result"]["appointment_id"] == original
        assert (
            positive["counts"]["proofs"] == 1 and positive["last_result"]["restarted"]
        )
        assert positive["last_result"]["complete"] and positive["mode"] == "normal"
        check(
            "clean-fixture stepped: two proofs + travel, simulation only, confirmed=false, same ID cancelled after PG + API restart"
        )
        empty(call("reset"))
        cb = run("callback-only")
        assert cb["counts"]["callbacks"] == 1 and not cb["counts"]["appointments"]
        assert cb["last_result"]["restarted"] and cb["last_result"]["complete"]
        check(
            "callback-only pending review persisted across PG/API/Voice reopen, no viewing"
        )
    check("shutdown 2 released all ports, no run data retained")
    with socket.socket() as busy:
        busy.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        busy.bind((LOOP, PORT))
        busy.listen(1)
        p = sp.run([*CLI, "launch"], timeout=10, stderr=sp.DEVNULL, stdout=sp.DEVNULL)
        assert p.returncode and not ADDRESS.exists()
        assert busy.getsockname() == (LOOP, PORT)
        check("occupied PG listener refused and left untouched")
    race()
    assert not (roots() - initial)
    check("final cleanup")


if __name__ == "__main__":
    initial = roots()
    suite()
