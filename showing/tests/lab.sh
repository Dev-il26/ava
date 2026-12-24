#!/usr/bin/env bash
# Disposable, local-only showing + Core harness. No .env or existing database.
set -euo pipefail
umask 077
cd "$(dirname "$0")/../.."
export PYTHONDONTWRITEBYTECODE=1
unset PGHOSTADDR PGSERVICE PGSERVICEFILE PGOPTIONS PGPASSFILE
export PGUSER=postgres PGHOST=127.0.0.1 PGPORT=56434 AVA_DB_HOST=127.0.0.1 AVA_DB_PORT=56434
export AVA_DISPOSABLE_FIXTURES=yes
for dep in python psql initdb pg_ctl node openssl curl; do command -v "$dep" >/dev/null; done
python - <<'PY'
import socket, psycopg, fastapi, uvicorn
for port in (56434,8000,8784):
    with socket.socket() as s: s.bind(('127.0.0.1',port))
PY
python showing/tests/pin.py
node showing/laboratory/build.js
tmp=$(mktemp -d)
export PGDATA="$tmp/pg"
core_pid='' showing_pid=''
stop() {
  if [[ -n "$1" ]]; then kill -TERM "$1" 2>/dev/null || true; wait "$1" || true; fi
}
cleanup(){
  stop "$showing_pid"; stop "$core_pid"
  if [[ -f "$PGDATA/postmaster.pid" ]]; then pg_ctl -m fast -w stop >/dev/null || return 1; fi
  rm -rf -- "$tmp"
}
trap cleanup EXIT
for key in PGPASSWORD AVA_DB_PASSWORD N8N_DB_PASSWORD HARBOUR_OWNER HARBOUR_HOOK CEDAR_OWNER CEDAR_HOOK; do
  printf -v "$key" '%s' "$(openssl rand -hex 32)"; export "${key?}"
done
echo "$PGPASSWORD" > "$tmp/pw"
initdb --encoding=UTF8 --locale=C --auth=scram-sha-256 -U postgres --pwfile="$tmp/pw" >/dev/null
printf '%s\n' "listen_addresses = '127.0.0.1'" "port = 56434" "unix_socket_directories = ''" >>"$PGDATA/postgresql.conf"
pg_ctl -l "$tmp/postgres.log" -w start >/dev/null
psql -Xq -v ON_ERROR_STOP=1 -d postgres <core/db/bootstrap.sql
for f in 001 002; do psql -Xq -v ON_ERROR_STOP=1 -d ava_core <core/db/$f.sql >/dev/null; done
ready(){
  for i in {1..100}; do
    kill -0 "$1" 2>/dev/null || break
    if curl --noproxy '*' -fs "http://127.0.0.1:$2" >/dev/null; then return 0; fi
    sleep 0.1
  done
  echo "Startup failed on $2" >&2; return 1
}
start(){
  (cd core; exec python -m "$@") >"$tmp/api.log" 2>&1 &
  core_pid=$!
  ready "$core_pid" '8000/readyz'
}
start uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log --no-proxy-headers
(cd showing/laboratory; unset PGPASSWORD AVA_DB_PASSWORD N8N_DB_PASSWORD CEDAR_OWNER CEDAR_HOOK
 exec python -m uvicorn bridge:app --host 127.0.0.1 --port 8784 --no-access-log --no-proxy-headers) >"$tmp/desk.log" 2>&1 &
showing_pid=$!
ready "$showing_pid" '8784/'
if [[ "${1:-}" == --interactive ]]; then
  echo "Disposable unconfigured Core. Open http://127.0.0.1:8784/ and press Enter here to discard."
  read -r _
  exit 0
fi
python showing/tests/postgres.py default "$tmp/current.json"
if [[ "${1:-}" == --browser ]]; then
  (unset HARBOUR_OWNER HARBOUR_HOOK CEDAR_OWNER CEDAR_HOOK PGPASSWORD AVA_DB_PASSWORD N8N_DB_PASSWORD
   node showing/tests/connected.js)
fi
stop "$core_pid"; core_pid=''
pg_ctl -m fast -l "$tmp/postgres.log" -w restart >/dev/null
start tests.fixture_api
python showing/tests/postgres.py fixture "$tmp/current.json"
