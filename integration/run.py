"""One disposable PostgreSQL cluster, two sequential Core modes, one Desk."""

import hashlib
import json
import os
import secrets
import socket
import subprocess as sp
import sys
import tempfile
import time
import traceback
from http.client import HTTPConnection
from pathlib import Path

import psycopg
from psycopg.rows import dict_row

HERE = Path(__file__).resolve().parent
PINS = {
    "core": "010ec5395454150324f025ad10f5126d99a39c06",
    "voice": "543ca0ffc9ead540392c8cf146e7729d78dd9a9c",
    "showing": "a3077bce6309b67158b63986498331798324d590",
}
LOOP = "127.0.0.1"
PORT = 56434


def extract(dest):
    # Always run clean copies. Git objects are used directly without a checkout.
    staged = os.getenv("AVA_PINNED_EXPORT")
    text = (HERE / "sources.sha256").read_text(encoding="ascii")
    assert (
        hashlib.sha256(text.encode()).hexdigest()
        == "b390d0f6f6af7bb68d3eae2308e39f4645ee7f6d0f20869d7465b6303560d18f"
    )
    manifest = text.splitlines()
    for line in manifest:
        digest, rel = line.split("  ")
        name = Path(rel).parts[0]
        assert name in (*PINS, "docs") and ".." not in Path(rel).parts
        pin = PINS["core" if name == "docs" else name]
        if staged:
            data = (Path(staged) / rel).read_bytes()
        else:
            data = sp.check_output(
                ["git", "cat-file", "blob", pin + ":" + rel], cwd=HERE
            )
        assert hashlib.sha256(data).hexdigest() == digest, rel
        target = dest / rel
        target.parent.mkdir(exist_ok=True, parents=True)
        target.write_bytes(data)
    assert len(manifest) == 84
    for line in (dest / "showing/tests/core-blobs.txt").read_text().splitlines():
        path, oid = line.split()
        b = (dest / path).read_bytes()
        assert (
            hashlib.sha1(b"blob " + str(len(b)).encode() + b"\0" + b).hexdigest() == oid
        )


def http(port, path, body=None, headers=None):
    con = HTTPConnection(LOOP, port, timeout=10)
    try:
        hdr = {"Content-Type": "application/json", **(headers or {})}
        if isinstance(body, dict):
            body = json.dumps(body, separators=(",", ":")).encode()
        con.request("GET" if body is None else "POST", path, body=body, headers=hdr)
        res = con.getresponse()
        return res.status, json.loads(res.read())
    finally:
        con.close()


class Lab:
    def __init__(self, root):
        self.root = root
        self.pg = root / "pg"
        self.env = {
            "PATH": os.environ["PATH"],
            "HOME": str(root),
            "TMPDIR": str(root),
            "PYTHONDONTWRITEBYTECODE": "1",
            "LC_ALL": "C.UTF-8",
        }
        self.keys = {
            name: secrets.token_hex(32)
            for name in "PGPASSWORD AVA_DB_PASSWORD N8N_DB_PASSWORD HARBOUR_OWNER HARBOUR_HOOK CEDAR_OWNER CEDAR_HOOK".split()
        }
        self.admin = dict(
            self.env,
            PGUSER="postgres",
            PGHOST=LOOP,
            PGPORT=str(PORT),
            PGDATA=str(self.pg),
            **{
                k: self.keys[k]
                for k in ("PGPASSWORD", "AVA_DB_PASSWORD", "N8N_DB_PASSWORD")
            },
        )
        self.api = self.bridge = None
        self.phase = "setup"
        self.pg_started = False

    def command(self, *args, stdin=None):
        sp.run(
            args,
            check=True,
            env=self.admin,
            stdin=stdin,
            stdout=sp.DEVNULL,
            stderr=sp.DEVNULL,
            timeout=45,
        )

    def sql(self, query, params=(), tenant=None):
        # Short independent connections. The adapters never receive these handles.
        user, secret = (
            ("ava_runtime", "AVA_DB_PASSWORD") if tenant else ("postgres", "PGPASSWORD")
        )
        with psycopg.connect(
            host=LOOP,
            port=PORT,
            dbname="ava_core",
            user=user,
            password=self.keys[secret],
            row_factory=dict_row,
            connect_timeout=4,
        ) as db:
            if tenant:
                db.execute("SELECT set_config('ava.business',%s,true)", (tenant,))
            return db.execute(query, params).fetchall()

    def init(self):
        for port in (PORT, 8000, 8784):
            with socket.socket() as s:
                s.bind((LOOP, port))
        extract(self.root)
        (self.root / "pw").write_text(self.keys["PGPASSWORD"] + "\n")
        self.command(
            "initdb",
            "--encoding=UTF8",
            "--locale=C",
            "--auth=scram-sha-256",
            "-U",
            "postgres",
            "--pwfile=" + str(self.root / "pw"),
        )
        with (self.pg / "postgresql.conf").open("a") as out:
            print(
                "listen_addresses = '127.0.0.1'\nunix_socket_directories = ''\nport =",
                PORT,
                file=out,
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
        # Use the pinned component's UI assembly step only, in the temporary copy.
        folder = self.root / "showing/laboratory"
        sp.run(["node", "build.js"], cwd=folder, env=self.env, check=True, timeout=15)
        env = dict(
            self.env,
            AVA_DISPOSABLE_FIXTURES="yes",
            HARBOUR_HOOK=self.keys["HARBOUR_HOOK"],
            HARBOUR_OWNER=self.keys["HARBOUR_OWNER"],
        )
        self.bridge = self.child(
            folder,
            env,
            "uvicorn",
            "bridge:app",
            "--host",
            LOOP,
            "--port",
            "8784",
            "--no-proxy-headers",
            "--no-access-log",
        )
        self.wait(self.bridge, 8784, "/desk/queue", {"X-AVA-Desk": "lab-v3"})

    @staticmethod
    def child(folder, env, *args):
        return sp.Popen(
            [sys.executable, "-B", "-m", *args],
            cwd=folder,
            env=env,
            stdin=sp.DEVNULL,
            stdout=sp.DEVNULL,
            stderr=sp.DEVNULL,
        )

    @staticmethod
    def wait(proc, port, path, headers=None):
        for _ in range(120):
            assert proc.poll() is None, "child exited"
            try:
                if http(port, path, headers=headers)[0] == 200 and proc.poll() is None:
                    return
            except OSError:
                pass
            time.sleep(0.1)
        raise TimeoutError("local readiness")

    def start_api(self, fixture):
        self.phase = "fixture" if fixture else "normal"
        env = dict(
            self.env,
            AVA_DB_HOST=LOOP,
            AVA_DB_PORT=str(PORT),
            **{
                k: v
                for k, v in self.keys.items()
                if k not in ("N8N_DB_PASSWORD", "PGPASSWORD")
            },
        )
        args = [
            "uvicorn",
            "app.main:app",
            "--host",
            LOOP,
            "--port",
            "8000",
            "--no-access-log",
            "--no-proxy-headers",
        ]
        if fixture:
            env["AVA_DISPOSABLE_FIXTURES"] = "yes"
            args = ["tests.fixture_api"]
        self.api = self.child(self.root / "core", env, *args)
        self.wait(self.api, 8000, "/readyz")
        assert http(8000, "/openapi.json") == (
            200,
            json.loads((self.root / "docs/Ava-Core-v0.2.openapi.json").read_text()),
        )

    @staticmethod
    def stop(p):
        if p and p.poll() is None:
            p.terminate()
            try:
                p.wait(10)
            except sp.TimeoutExpired:
                p.kill()
                p.wait()

    def restart(self):
        self.stop(self.api)
        before = self.sql("SELECT pg_postmaster_start_time() AS started")
        self.command(
            "pg_ctl",
            "-m",
            "fast",
            "-l",
            str(self.root / "postgres.log"),
            "-w",
            "restart",
        )
        assert before != self.sql("SELECT pg_postmaster_start_time() AS started")

    def browser(self, view):
        env = {
            **self.env,
            **{
                k: os.environ[k]
                for k in ("NODE_PATH", "CHROMIUM_PATH")
                if k in os.environ
            },
        }
        # No owner tokens, hook keys, database passwords or worker state sent to JS.
        data = {
            k: view[k]
            for k in (
                "id",
                "approval_id",
                "revision",
                "input_revision",
                "status",
                "listing_ref",
            )
        }
        return sp.check_output(
            ["node", str(HERE / "desk.cjs")],
            env=env,
            input=json.dumps(data),
            text=True,
            stderr=sp.DEVNULL,
            timeout=35,
        ).strip()

    def close(self):
        self.stop(self.bridge)
        self.stop(self.api)
        if self.pg_started and (self.pg / "postmaster.pid").exists():
            self.command("pg_ctl", "-m", "fast", "-w", "stop")


def main():
    if not __debug__ or os.geteuid() == 0:
        raise SystemExit("Use a non-root account with Python assertions enabled")
    os.umask(0o077)
    sys.dont_write_bytecode = True
    for k in tuple(os.environ):
        if k.startswith("PG"):
            del os.environ[k]
    done = set()
    active = "setup"

    def checkpoint(key, summary=None):
        nonlocal active
        active = key
        if summary is not None:
            assert key not in done
            print(f"PASS {key:02} [{lab.phase}] {summary}", flush=True)
            done.add(key)

    try:
        with tempfile.TemporaryDirectory(prefix="ava-combined-") as tmp:
            lab = Lab(Path(tmp))
            try:
                lab.init()
                print(
                    "READY 84 source files verified | PostgreSQL",
                    lab.sql("SHOW server_version")[0]["server_version"].split()[0],
                    "| Python",
                    sys.version.split()[0],
                    "| OpenAPI matched",
                    flush=True,
                )
                sys.path.insert(0, str(lab.root / "voice"))
                from scenario import exercise

                exercise(lab, http, checkpoint)
                active = "completeness"
                assert len(done) == 10
            finally:
                active = "cleanup" if len(done) == 10 else active
                lab.close()
    except Exception as err:
        frame = traceback.extract_tb(err.__traceback__)[-1]
        print(
            "FAIL",
            active,
            type(err).__name__,
            Path(frame.filename).name,
            frame.lineno,
            flush=True,
        )
        print("NOT RUN", sorted(set(range(1, 11)) - done - {active}), flush=True)
        raise SystemExit(1) from None
    print("COMPLETE 10/10 | children stopped and disposable lab removed", flush=True)


if __name__ == "__main__":
    main()
