#!/usr/bin/env bash
# Native Linux verification only. All DB files and keys live in a new private directory.
set -euo pipefail
umask 077
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1 AVA_DISPOSABLE_FIXTURES=yes
unset PGSERVICE PGSERVICEFILE PGOPTIONS PGHOSTADDR PGPASSFILE
export PGHOST=127.0.0.1 AVA_DB_HOST=127.0.0.1 PGPORT=56434 AVA_DB_PORT=56434 PGUSER=postgres
python - <<'PY'
import socket
for port in (56434,8000):
    with socket.socket() as s:
        s.bind(("127.0.0.1",port))
PY
for dep in python psql initdb pg_ctl curl openssl; do command -v "$dep" >/dev/null; done
tmp=$(mktemp -d)
export PGDATA="$tmp/pg"
pid=''
stop_api() {
    if [[ -n "$pid" ]]; then
        kill -TERM "$pid" 2>/dev/null || true
        wait "$pid" || true
        pid=''
    fi
}
cleanup() {
    stop_api
    if [[ -f "$PGDATA/postmaster.pid" ]]; then
        pg_ctl -m fast -w stop || return 1
    fi
    rm -rf -- "$tmp"
}
trap cleanup EXIT
for key in PGPASSWORD AVA_DB_PASSWORD N8N_DB_PASSWORD HARBOUR_OWNER HARBOUR_HOOK CEDAR_OWNER CEDAR_HOOK; do
    printf -v "$key" '%s' "$(openssl rand -hex 32)"
    export "${key?}"
done
printf '%s\n' "$PGPASSWORD" >"$tmp/password"
initdb --encoding=UTF8 --locale=C --auth=scram-sha-256 -U postgres --pwfile="$tmp/password" >/dev/null
printf "%s\n" "listen_addresses = '127.0.0.1'" "port = 56434" "unix_socket_directories = ''" >>"$PGDATA/postgresql.conf"
pg_ctl -l "$tmp/postgres.log" -w start
psql -Xq -v ON_ERROR_STOP=1 -d postgres <db/bootstrap.sql
for migration in db/001.sql db/002.sql db/002.sql; do
    psql -Xq -v ON_ERROR_STOP=1 -d ava_core <"$migration"
done
start_api() {
    python -m "$@" >"$tmp/api.log" 2>&1 &
    pid=$!
    for ((i=0;i<100;i++)); do
        kill -0 "$pid" 2>/dev/null || break
        if curl --noproxy '*' -fs http://127.0.0.1:8000/readyz >/dev/null; then
            kill -0 "$pid" && return 0
        fi
        sleep 0.1
    done
    echo "Local API did not become ready" >&2
    return 1
}
normal_api() {
    start_api uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log --no-proxy-headers
}
start_api tests.fixture_api
python -m unittest -v tests.test_api
stop_api
python -m unittest -v tests.test_gate
normal_api
python -m unittest -v tests.test_safety
"${SCHEMA_PYTHON:-python}" -m tests.contract_probe
python -m tests.restart create >"$tmp/probe.json"
python -m tests.demo create >"$tmp/demo"
ref=$(tail -1 "$tmp/demo" | python -c 'import json,sys;print(json.load(sys.stdin)["appointment_id"])')
stop_api
pg_ctl -m fast -l "$tmp/postgres.log" -w restart
normal_api
python -m tests.restart verify <"$tmp/probe.json"
python -m tests.demo verify "$ref" >"$tmp/after"
python - "$tmp/demo" "$tmp/after" <<'PY'
import json,sys
from pathlib import Path
a,b=[json.loads(Path(p).read_text().splitlines()[-1]) for p in sys.argv[1:]]
assert a["checksum"]==b["checksum"]
print("PASS cancelled record checksum after API and database restart")
PY
