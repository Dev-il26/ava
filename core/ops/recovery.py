"""Bounded, synthetic native Core 004 recovery. No SQL or filenames from a backup."""
import argparse
import hashlib
import json
import os
import re
import resource
import socket
import stat
import subprocess as sp
import sys
import tempfile
from pathlib import Path

import psycopg
from psycopg import sql

CORE = Path(__file__).resolve().parents[1]
ENV = {k: os.environ[k] for k in ("PATH", "LD_LIBRARY_PATH") if k in os.environ}
LIMIT = 2 * 1024 * 1024
# Dependency order and exact COPY field counts for frozen 004.
TABLES = dict(customers=6, calls=8, appointments=10, approval_requests=9,
              tasks=7, follow_ups=5, audit_history=10, events=6, callback_requests=6,
              confirmation_checks=11, review_items=22, review_history=9,
              review_conflicts=5, transfer_snapshots=6)
SEEDS = ("businesses", "integration_configs", "transfer_units")
SCHEMA = [1, 2, 3, 4]


def require(ok):
    if not ok:
        raise ValueError("refused")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encode(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def run(*args, data=b"", extra=None):
    return sp.run(args, env=ENV | (extra or {}), cwd=CORE, input=data, stdout=sp.PIPE,
                  stderr=sp.DEVNULL, check=True, timeout=45).stdout


def private(path, directory=False):
    require(path.is_absolute() and path.resolve(strict=True) == path)
    s = path.lstat()
    require(s.st_uid == os.geteuid() and stat.S_IMODE(s.st_mode) == (0o700 if directory else 0o600))
    require(stat.S_ISDIR(s.st_mode) if directory else stat.S_ISREG(s.st_mode) and s.st_nlink == 1)
    require(all(not os.path.lexists(p / ".git") and not (p / "PG_VERSION").exists()
                for p in (path.parent, *path.parent.parents)))


def read(path, limit=16384):
    private(path.parent, True)
    private(path)
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW), "rb") as f:
        data = f.read(limit + 1)
    require(0 < len(data) <= limit)
    return data


def unused(path):
    private(path.parent, True)
    require(path.name not in ("", ".", "..") and path == path.resolve()
            and not os.path.lexists(path) and not (path.parent / "pg").exists())


def separate(*folders):
    for i, folder in enumerate(folders):
        for other in folders[:i]:
            require(not folder.is_relative_to(other) and not other.is_relative_to(folder))


def configuration(path):
    raw = read(path)
    require(b"\0" not in raw)
    run("bash", "-ec", 'die(){ exit 1; }; source ops/staging.sh; read_config "$1" full',
        "validate", path)
    require(read(path) == raw)
    return raw, dict(line.split("=", 1) for line in raw.decode("ascii").splitlines())


def envelope(blob):
    require(0 < len(blob) <= LIMIT)
    # Use OpenSSL's decoder. Reject other CMS content types and appended bytes.
    require(run("openssl", "cms", "-cmsout", "-inform", "DER", "-outform", "DER", data=blob) == blob)
    desc = run("openssl", "cms", "-cmsout", "-inform", "DER", "-print", data=blob)
    require(b"contentType: id-smime-ct-authEnvelopedData " in desc and
            b"algorithm: rsaesOaep " in desc and b"algorithm: aes-256-gcm " in desc)


def encrypt(recipient, data):
    cert = read(recipient)
    require(cert.count(b"-----BEGIN ") == 1 and cert.startswith(b"-----BEGIN CERTIFICATE-----"))
    details = run("openssl", "x509", "-noout", "-text", "-checkend", "0", data=cert)
    require(b"Public Key Algorithm: rsaEncryption" in details and
            int(re.search(rb"Public-Key: \((\d+) bit\)", details)[1]) >= 3072)
    require(len(data) <= LIMIT - 8192)
    result = run("openssl", "cms", "-encrypt", "-binary", "-outform", "DER", "-aes-256-gcm",
                 "-recip", recipient, "-keyopt", "rsa_padding_mode:oaep",
                 "-keyopt", "rsa_oaep_md:sha256", data=data)
    envelope(result)
    return result


def decrypt(identity, blob):
    require(read(identity).startswith((b"-----BEGIN PRIVATE KEY-----", b"-----BEGIN RSA PRIVATE KEY-----")))
    envelope(blob)
    # No parsing, publication or database work until successful authenticated exit.
    return run("openssl", "cms", "-decrypt", "-binary", "-inform", "DER", "-inkey", identity,
               "-passin", "pass:", data=blob)


def connect(folder, cfg, database="ava_core"):
    db = psycopg.connect(dbname=database, user="postgres", host="127.0.0.1", port=56437,
                         password=cfg["POSTGRES_PASSWORD"], connect_timeout=4, autocommit=True,
                         options="-c timezone=UTC -c datestyle=ISO,YMD -c statement_timeout=15000")
    require(db.info.server_version // 10000 == 17)
    require(db.execute("SHOW data_directory").fetchone()[0] == str(folder / "pg"))
    require(db.execute("SHOW listen_addresses").fetchone()[0] == "127.0.0.1")
    return db


def snapshot(db, raw):
    require(db.execute("SELECT version FROM schema_migrations ORDER BY version").fetchall()
            == [(v,) for v in SCHEMA])
    require({r[0] for r in db.execute("SELECT tablename FROM pg_tables WHERE schemaname='public'")}
            == set(TABLES) | set(SEEDS) | {"schema_migrations"})
    widths = dict(db.execute("""SELECT table_name,count(*) FROM information_schema.columns
                              WHERE table_schema='public' GROUP BY table_name""").fetchall())
    require(all(widths[k] == n for k,n in TABLES.items()))
    require(not db.execute("SELECT FROM integration_configs WHERE settings <> '{}' LIMIT 1").fetchone())
    data, left = {}, LIMIT
    for name in (*SEEDS, *TABLES):
        rows = []
        with db.cursor().copy(sql.SQL("COPY public.{} TO STDOUT").format(sql.Identifier(name))) as cp:
            for row in cp:
                left -= len(row)
                require(left >= 0)
                rows.append(bytes(row))
        data[name] = b"".join(sorted(rows)).decode("utf-8")
    seeds = {k:data.pop(k) for k in SEEDS}
    return dict(format="ava-core-01B", schema=SCHEMA, config=digest(raw), seeds=digest(encode(seeds)),
                rows=data)


def validate(payload, raw, cfg):
    require(len(payload) <= LIMIT - 8192)
    obj = json.loads(payload)
    require(encode(obj) == payload and set(obj) == {"format","schema","config","seeds","rows"})
    require(obj["format"] == "ava-core-01B" and encode(obj["schema"]) == encode(SCHEMA))
    require(obj["config"] == digest(raw) and re.fullmatch("[a-f0-9]{64}", obj["seeds"]))
    require(set(obj["rows"]) == set(TABLES) and not obj["rows"]["confirmation_checks"])
    require(b"PRIVATE KEY-----" not in payload)
    require(all(v.encode() not in payload for v in cfg.values() if len(v) == 64))
    for name, count in TABLES.items():
        text = obj["rows"][name]
        require(isinstance(text, str) and "\0" not in text and "\r" not in text)
        if text:
            require(text.endswith("\n"))
            for line in text[:-1].split("\n"):
                require(line.startswith(("harbour\t","cedar\t")) and line.count("\t") == count - 1)
    return obj


def backup(a):
    private(a.source, True)
    unused(a.archive)
    separate(a.source, a.recipient.parent, a.archive.parent)
    raw, cfg = configuration(a.source / ".env")
    with connect(a.source, cfg) as db, db.transaction():
        db.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
        data = encode(snapshot(db, raw))
    validate(data, raw, cfg)
    blob = encrypt(a.recipient, data)
    with tempfile.TemporaryDirectory(dir=a.archive.parent) as scratch:
        temp = Path(scratch) / "sealed"
        with temp.open("xb") as out:
            out.write(blob)
            out.flush()
            os.fsync(out.fileno())
        os.link(temp, a.archive)
    print("SHA256", digest(blob))


def load_rows(db, obj, raw):
    # Only trigger-generated projections are suspended, inside this transaction.
    # Keep FK and CHECK constraints active. SQL identifiers are local constants.
    require(snapshot(db,raw)["seeds"] == obj["seeds"])
    projections = ("appointments","callback_requests","review_items")
    for name in projections:
        db.execute(sql.SQL("ALTER TABLE {} DISABLE TRIGGER USER").format(sql.Identifier(name)))
    for name in TABLES:
        with db.cursor().copy(sql.SQL("COPY public.{} FROM STDIN").format(sql.Identifier(name))) as cp:
            cp.write(obj["rows"][name].encode())
    db.execute("SET CONSTRAINTS ALL IMMEDIATE")
    for name in projections:
        db.execute(sql.SQL("ALTER TABLE {} ENABLE TRIGGER USER").format(sql.Identifier(name)))
    db.execute("""SELECT setval(pg_get_serial_sequence('audit_history','seq'),
                  coalesce(max(seq),1),max(seq) IS NOT NULL) FROM audit_history""")
    require(snapshot(db, raw) == obj)


def build(folder, raw, cfg, obj):
    pg = folder / "pg"
    password = cfg["POSTGRES_PASSWORD"]
    run("initdb", "-D", pg, "-U", "postgres", "--auth=scram-sha-256", "--locale=C",
        "--encoding=UTF8", "--pwfile=/dev/stdin", data=password.encode()+b"\n")
    # Recovery never launches the API, restores roles from an archive or contacts n8n.
    ctl = ("pg_ctl","-D",pg,"-w","-t","25")
    try:
        run(*ctl, "-l","/dev/null","-o","-h 127.0.0.1 -p 56437 -c unix_socket_directories='' "
            "-c log_statement=none -c log_min_error_statement=panic -c log_parameter_max_length_on_error=0","start")
        with connect(folder,cfg,"postgres") as db:
            db.execute(sql.SQL("CREATE ROLE ava_runtime LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE "
                               "NOBYPASSRLS PASSWORD {}").format(sql.Literal(cfg["AVA_DB_PASSWORD"])))
            db.execute("CREATE DATABASE ava_core")
            db.execute("REVOKE ALL ON DATABASE ava_core FROM PUBLIC")
            db.execute("GRANT CONNECT ON DATABASE ava_core TO ava_runtime")
        run("bash","-ec",'''die(){ exit 1; }
source ops/staging.sh
sql(){ psql -wXqAt -v ON_ERROR_STOP=1 -h 127.0.0.1 -p 56437 -U postgres -d "$1" "${@:2}"; }
migrate_core''', extra={"PGPASSWORD":password})
        with connect(folder,cfg) as db, db.transaction():
            load_rows(db,obj,raw)
    finally:
        if (pg / "postmaster.pid").exists():
            run(*ctl,"-m","fast","stop")
    (folder / ".env").write_bytes(raw)


def recover(a):
    unused(a.new_set)
    separate(a.new_set.parent,a.archive.parent,a.identity.parent,a.config.parent)
    blob = read(a.archive,LIMIT)
    require(digest(blob) == a.expected_sha256)
    raw, cfg = configuration(a.config)
    obj = validate(decrypt(a.identity,blob),raw,cfg)
    for port in (56437,8000):
        with socket.socket() as probe:
            probe.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
            probe.bind(("127.0.0.1",port))
            probe.listen(1)
    # No staging or target directory is created before the entire preflight.
    with tempfile.TemporaryDirectory(dir=a.new_set.parent, prefix=".recovery-") as tmp:
        folder = Path(tmp)
        build(folder, raw, cfg, obj)
        a.new_set.mkdir(mode=0o700)
        (folder/"pg").rename(a.new_set/"pg")
        (folder/".env").rename(a.new_set/".env")
    print("Recovered private set. Stopped.")


def main():
    os.umask(0o077)
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    os.environ.clear()
    os.environ.update(ENV)
    require(os.geteuid() and sys.platform=="linux")
    require(run("openssl","version").startswith(b"OpenSSL 3.5."))
    parser = argparse.ArgumentParser(allow_abbrev=False)
    actions = parser.add_subparsers(required=True)
    for func, names in [(backup,("source","recipient","archive")),
                        (recover,("archive","config","identity","new-set"))]:
        cmd = actions.add_parser(func.__name__, allow_abbrev=False)
        for name in names:
            cmd.add_argument("--"+name,type=Path,required=True)
        cmd.set_defaults(action=func)
    cmd.add_argument("--expected-sha256",required=True)
    args = parser.parse_args()
    args.action(args)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        import traceback
        steps = [str(t.lineno) for t in traceback.extract_tb(exc.__traceback__) if t.filename == __file__]
        sys.exit("Recovery operation refused. Check trust, permissions, schema and ports. Step " + ".".join(steps))
