"""One terminal owns the lab. Other same-user terminals issue short commands."""

import argparse
import hashlib
import json
import os
import secrets
import select
import signal
import socket
import subprocess as sp
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
INTEGRATION = HERE.parent / "integration"
ADDRESS = Path("/tmp") / ("ava-v02-control-" + str(os.getuid()))
CASES = (
    "clean-fixture",
    "provider-block",
    "correction",
    "manual-review-conflict",
    "callback-only",
)
COMBINED = "d9ec7727020d33bfbbc4c1034e6e0c1e81b432e1"
if not __debug__ or os.geteuid() == 0 or sys.platform != "linux":
    raise SystemExit("Use non-root Linux Python with assertions enabled")
sys.dont_write_bytecode = True
for name in list(os.environ):
    if name.startswith("PG"):
        del os.environ[name]
for line in (HERE / "integration.sha256").read_text().splitlines():
    sha, path = line.split()
    if hashlib.sha256((HERE.parent / path).read_bytes()).hexdigest() != sha:
        raise SystemExit("Combined source mismatch")
sys.path.insert(0, str(INTEGRATION))
from run import LOOP, PORT, Lab, extract, http


class Demo(Lab):
    def __init__(self, root, headed=False):
        super().__init__(root)
        self.epoch = secrets.token_hex(12)
        self.headed = headed
        self.browser_process = None
        self.case = None
        self.steps = None
        self.result = {}
        self.marker = root / "showing/laboratory/fixture-active"

    def init(self):
        # The one-shot harness probes with a bare bind. Rapid reset must allow
        # TIME_WAIT while still refusing a live listener on any required port.
        for port in (PORT, 8000, 8784):
            with socket.socket() as probe:
                probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                probe.bind((LOOP, port))
                probe.listen(1)
        extract(self.root)
        pw = self.root / "pw"
        pw.write_text(self.keys["PGPASSWORD"] + "\n")
        self.command(
            "initdb",
            "--encoding=UTF8",
            "--locale=C",
            "--auth=scram-sha-256",
            "-U",
            "postgres",
            "--pwfile=" + str(pw),
        )
        pw.unlink()
        with (self.pg / "postgresql.conf").open("a") as settings:
            print(
                "listen_addresses = '127.0.0.1'\nunix_socket_directories = ''\nport =",
                PORT,
                file=settings,
            )
        self.command("pg_ctl", "-l", str(self.root / "postgres.log"), "-w", "start")
        self.pg_started = True
        for script in ("bootstrap", "001", "002"):
            with (self.root / "core/db" / (script + ".sql")).open("rb") as stream:
                self.command(
                    "psql",
                    "-Xq",
                    "-v",
                    "ON_ERROR_STOP=1",
                    "-d",
                    "postgres" if script == "bootstrap" else "ava_core",
                    stdin=stream,
                )
        self.start_api(False)
        folder = self.root / "showing/laboratory"
        sp.run(["node", "build.js"], cwd=folder, env=self.env, check=True, timeout=15)
        env = dict(
            self.env,
            AVA_DISPOSABLE_FIXTURES="yes",
            HARBOUR_HOOK=self.keys["HARBOUR_HOOK"],
            HARBOUR_OWNER=self.keys["HARBOUR_OWNER"],
            AVA_DESK_EPOCH=self.epoch,
        )
        self.bridge = sp.Popen(
            [sys.executable, "-B", str(HERE / "guard.py")],
            cwd=folder,
            env=env,
            stdin=sp.DEVNULL,
            stdout=sp.DEVNULL,
            stderr=sp.DEVNULL,
        )
        self.wait(
            self.bridge,
            8784,
            "/desk/queue",
            {"X-AVA-Desk": "lab-v3", "X-Ava-Run": self.epoch},
        )
        assert self.phase == "normal"
        self.bearer = secrets.token_hex(32)
        self.cfg = json.loads((self.root / "voice/fixture-config.json").read_text())
        sys.path.insert(0, str(self.root / "voice"))
        from intake_v02 import Voice

        self.voice = Voice(
            self.root / "outbox.sqlite",
            **self.cfg,
            bearer=self.bearer,
            hook=self.keys["HARBOUR_HOOK"],
        )
        folder = self.root / "window"
        folder.mkdir(mode=0o700)
        env = {
            k: os.environ[k]
            for k in ("PATH", "NODE_PATH", "CHROMIUM_PATH", "PLAYWRIGHT_BROWSERS_PATH")
            if k in os.environ
        }
        if self.headed:
            env.update(
                {
                    k: os.environ[k]
                    for k in (
                        "DISPLAY",
                        "XAUTHORITY",
                        "WAYLAND_DISPLAY",
                        "XDG_RUNTIME_DIR",
                    )
                    if k in os.environ
                }
            )
        env.setdefault(
            "PLAYWRIGHT_BROWSERS_PATH", str(Path.home() / ".cache/ms-playwright")
        )
        env.update(HOME=str(folder), TMPDIR=str(folder))
        self.browser_process = sp.Popen(
            [
                "node",
                str(HERE / "browser.cjs"),
                self.epoch,
                "headed" if self.headed else "headless",
            ],
            env=env,
            cwd=folder,
            stdin=sp.PIPE,
            stdout=sp.PIPE,
            stderr=sp.DEVNULL,
            text=True,
        )
        self.version = self.window()["version"]
        assert self.counts() == {
            "appointments": 0,
            "callbacks": 0,
            "events": 0,
            "proofs": 0,
        }
        assert not self.voice.queue()

    def window(self, cmd=None):
        proc = self.browser_process
        if cmd is not None:
            proc.stdin.write(json.dumps(cmd) + "\n")
            proc.stdin.flush()
        if not select.select([proc.stdout], [], [], 22)[0]:
            raise TimeoutError("Browser deadline")
        line = proc.stdout.readline()
        if not line:
            raise RuntimeError("Browser closed or failed its check")
        result = json.loads(line)
        assert result["ready"] is True
        return result

    def show(self, card=None, blocked=False):
        values = (
            {}
            if not card
            else {k: card[k] for k in ("id", "approval_id", "status", "revision")}
        )
        result = self.window(dict(refresh=True, blocked=blocked, **values))
        assert result["clean"]
        return result.get("denial")

    def desk(self, path, body=None, expected=200):
        headers = {
            "X-AVA-Desk": "lab-v3",
            "X-Ava-Run": self.epoch,
            "Origin": "http://127.0.0.1:8784",
        }
        if self.phase == "fixture":
            headers["X-Ava-Control"] = "fixture-runner"
        code, data = http(8784, "/desk/" + path, body, headers)
        assert code == expected and data["confirmed"] is False
        return data

    def counts(self):
        return self.sql("""SELECT (SELECT count(*) FROM appointments) appointments,
              (SELECT count(*) FROM callback_requests) callbacks,
              (SELECT count(*) FROM events) events,
              (SELECT count(*) FROM confirmation_checks) proofs""")[0]

    def status(self):
        assert self.phase == "normal" and not self.marker.exists()
        assert http(8000, "/readyz")[0] == 200
        assert self.window({})["clean"]
        return dict(
            state="ready",
            run=self.epoch,
            mode=self.phase,
            scenario=self.case,
            browser=self.version,
            confirmed=False,
            counts=self.counts(),
            open=len(self.desk("queue")["items"]),
            voice=[r["delivery"] for r in self.voice.queue()],
            last_result=self.result,
        )

    def close(self):
        p = self.browser_process
        if p:
            try:
                p.stdin.close()
                p.wait(6)
            except (sp.TimeoutExpired, OSError):
                self.stop(p)
        super().close()
        path = str(self.root / "voice")
        if path in sys.path:
            sys.path.remove(path)
        for name in ("intake_v02", "adapter"):
            sys.modules.pop(name, None)


def report(value):
    print(json.dumps(value, sort_keys=True), flush=True)


def owned():
    stat = ADDRESS.lstat()
    if (
        not ADDRESS.is_dir()
        or ADDRESS.is_symlink()
        or stat.st_uid != os.getuid()
        or stat.st_mode & 0o077
    ):
        raise PermissionError("Unsafe control directory")
    return stat.st_ino


def control(payload):
    try:
        generation = owned()
    except FileNotFoundError:
        if payload["command"] in ("status", "shutdown"):
            return {"state": "stopped"}
        raise SystemExit("No active AVA demo")
    # Atomically submit a request to the current supervisor only.
    key = secrets.token_hex(16)
    tmp = ADDRESS / (key + ".tmp")
    command = ADDRESS / (key + ".request")
    reply = ADDRESS / (key + ".reply")
    try:
        with tmp.open("x") as stream:
            json.dump(payload, stream)
        if generation != owned():
            raise SystemExit("Run ended")
        tmp.rename(command)
        end = time.monotonic() + 95
        while time.monotonic() < end:
            if reply.is_file():
                return json.loads(reply.read_text())
            if owned() != generation:
                raise SystemExit("Supervisor changed")
            time.sleep(0.05)
        raise SystemExit("Command timeout. Check the foreground launcher.")
    finally:
        for f in (tmp, command, reply):
            f.unlink(missing_ok=True)


def serve(headed):
    from flows import advance, play

    stopping = False

    def halt(*_):
        nonlocal stopping
        stopping = True

    signal.signal(signal.SIGINT, halt)
    signal.signal(signal.SIGTERM, halt)
    try:
        ADDRESS.mkdir(mode=0o700)
    except FileExistsError:
        raise SystemExit(
            "Existing controller directory. Inspect the running demo before recovery."
        )
    temp = lab = None

    def shutdown():
        nonlocal temp, lab
        if lab:
            lab.close()
            lab = None
        if temp:
            temp.cleanup()
            temp = None

    def start():
        nonlocal temp, lab
        shutdown()
        temp = tempfile.TemporaryDirectory(prefix="ava-demo-", dir="/tmp")
        lab = Demo(Path(temp.name), headed)
        lab.init()
        return lab.status()

    failed = False
    try:
        report(start())
        while not stopping:
            if (
                any(
                    p.poll() is not None
                    for p in (lab.api, lab.bridge, lab.browser_process)
                )
                or not (lab.pg / "postmaster.pid").is_file()
            ):
                raise RuntimeError("A demo process stopped")
            file = next(ADDRESS.glob("*.request"), None)
            if file is None:
                time.sleep(0.08)
                continue
            try:
                req = json.loads(file.read_text())
                file.unlink()
                cmd = req["command"]
                if cmd == "status":
                    result = lab.status()
                elif cmd == "shutdown":
                    shutdown()
                    stopping = True
                    result = {"state": "stopped"}
                elif cmd == "reset":
                    result = start()
                elif cmd == "next":
                    if lab.steps is None:
                        result = {"error": "no checkpoint pending"}
                    else:
                        advance(lab)
                        result = lab.status()
                elif cmd == "run" and req["scenario"] in CASES:
                    if lab.case or lab.counts()["events"]:
                        result = {"error": "reset required"}
                    else:
                        try:
                            lab.steps = play(
                                lab, req["scenario"], req.get("input"), http
                            )
                            advance(lab, automatic=not req["step"])
                        except (
                            ValueError,
                            KeyError,
                            TypeError,
                            AttributeError,
                            IndexError,
                        ) as ex:
                            if lab.case:
                                raise
                            result = {
                                "error": "invalid synthetic input",
                                "reason": type(ex).__name__,
                            }
                        else:
                            result = lab.status()
                else:
                    result = {"error": "unknown command"}
            except Exception as ex:
                failed = True
                result = {"error": "lab halted", "reason": type(ex).__name__}
                import traceback

                frame = traceback.extract_tb(ex.__traceback__)[-1]
                result["at"] = Path(frame.filename).name + ":" + str(frame.lineno)
                stopping = True
            report(result)
            reply = file.with_suffix(".reply")
            pending = file.with_suffix(".pending")
            pending.write_text(json.dumps(result))
            pending.rename(reply)
            if stopping:
                for _ in range(50):
                    if not reply.exists():
                        break
                    time.sleep(0.05)
    finally:
        shutdown()
        for f in ADDRESS.iterdir():
            if f.suffix in {".pending", ".reply", ".request", ".tmp"}:
                f.unlink(missing_ok=True)
        ADDRESS.rmdir()
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("launch").add_argument("--headed", action="store_true")
    for name in ("status", "shutdown", "reset", "next"):
        commands.add_parser(name)
    run = commands.add_parser("run")
    run.add_argument("scenario", choices=CASES)
    run.add_argument("--input", type=Path)
    run.add_argument("--step", action="store_true")
    args = parser.parse_args()
    if args.command == "launch":
        serve(args.headed)
    else:
        payload = vars(args)
        if args.command == "run":
            from flows import packet

            try:
                payload["input"] = packet(args.scenario, args.input)
            except (OSError, ValueError, sp.CalledProcessError):
                report({"error": "missing or unverified Voice case"})
                sys.exit(1)
        reply = control(payload)
        report(reply)
        sys.exit(int("error" in reply))
