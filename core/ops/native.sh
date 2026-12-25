# Loaded only by stack.sh in an allowlisted Linux environment.
[[ $EUID != 0 && $(uname -s) == Linux ]] || die "Non-root Linux required."
[[ $(postgres --version) == *" 17."* && $(pg_ctl --version) == *" 17."* ]] || die "PostgreSQL 17 required."
[[ ${2:-} == /* && ${2:-} != *$'\n'* ]] || die "Supply an absolute staging directory."
dir=$(realpath -m -- "$2")
[[ $dir == "$2" && $dir != / && $dir != "${root%/*}" && $dir != "${root%/*}/"* ]] ||
  die "Use a canonical directory outside the repository."
envfile="$dir/.env"
export PGDATA="$dir/pg" PGUSER=postgres PGPORT=56437 PGHOST=127.0.0.1
if [[ $1 == stage-init ]]; then
  [[ $# == 3 && ( $3 == deny || $3 == harbour ) ]] || die "Select deny or harbour explicitly."
  mkdir -m 700 -- "$dir" 2>/dev/null || die "Need a new staging directory."
fi
[[ -d $dir && $(stat -c '%u:%a' "$dir") == "$EUID:700" ]] || die "Private staging directory required."
exec 9<"$dir"
flock -n 9 || die "Staging set in use."
if [[ $1 == stage-init ]]; then
  provision fresh "$3"
  printf '%s\n' "${config[POSTGRES_PASSWORD]}" |
    initdb -U postgres --pwfile=/dev/stdin --auth=scram-sha-256 --locale=C --encoding=UTF8 >/dev/null 2>&1 ||
    die "Cluster initialization failed. Preserve the directory."
  echo "Initialized private set."
  exit
fi
[[ -d $PGDATA && ! -L $PGDATA && $(stat -c '%u:%a' "$PGDATA") == "$EUID:700" &&
   ! -e $PGDATA/postmaster.pid && $(<"$PGDATA/PG_VERSION") == 17 ]] || die "Need a stopped private PG17 set."
if [[ $1 == stage-provision && $# == 3 ]]; then
  provision legacy "$3"
  echo "Provisioned legacy set."
  exit
fi
[[ $1 == stage-up && $# == 2 ]] || die "Expected stage-init, stage-provision or stage-up."
read_config "$envfile" full
python -B - <<'PYTHON' 2>/dev/null || die "A staging port is unavailable."
import socket
for port in (56437, 8000):
    with socket.socket() as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind(("127.0.0.1", port))
        s.listen(1)
PYTHON
api_pid=
# Override inherited trust rules without modifying the stopped cluster's pg_hba.conf.
hba=$(mktemp /tmp/ava-stage-hba.XXXXXXXX)
shutdown() {
  trap - EXIT
  trap '' INT TERM
  if [[ -n $api_pid ]]; then
    kill -TERM "$api_pid" 2>/dev/null || true
    wait "$api_pid" 2>/dev/null || true
  fi
  if [[ -f $PGDATA/postmaster.pid ]]; then
    pg_ctl -m fast -w stop >/dev/null 2>&1 || die "Check stopped state before retry."
  fi
  rm -f -- "$hba"
}
trap shutdown EXIT
trap 'exit 0' TERM INT
printf '%s\n' 'host all postgres 127.0.0.1/32 scram-sha-256' \
  'host ava_core ava_runtime 127.0.0.1/32 scram-sha-256' >"$hba"
pg_ctl -l /dev/null -o "-c hba_file=$hba -c password_encryption=scram-sha-256 -h 127.0.0.1 -p 56437 -c unix_socket_directories='' -c logging_collector=off -c log_statement=none -c log_min_error_statement=panic -c log_parameter_max_length_on_error=0" -w start 9<&- >/dev/null 2>&1 ||
  die "Private database startup failed."
sql() {
  PGPASSWORD=${config[POSTGRES_PASSWORD]} AVA_DB_PASSWORD=${config[AVA_DB_PASSWORD]} \
    N8N_DB_PASSWORD=${config[N8N_DB_PASSWORD]} psql -wXqAt -v ON_ERROR_STOP=1 -d "$1" "${@:2}"
}
[[ $(sql postgres -c 'SHOW data_directory' 2>/dev/null) == "$PGDATA" ]] || die "Database identity mismatch."
bootstrap_db
migrate_core
(
  export AVA_DB_HOST="$PGHOST" AVA_DB_PORT="$PGPORT"
  unset PGDATA PGUSER PGHOST PGPORT
  for name in AVA_DB_PASSWORD {HARBOUR,CEDAR}_{OWNER,HOOK} "${review_keys[@]}" "${grants[@]}"; do
    export "$name=${config[$name]}"
  done
  exec python -B -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log \
    --no-proxy-headers --no-server-header --log-level error
) 9<&- </dev/null &
api_pid=$!
for ((i=0;i<150;i++)); do
  kill -0 "$api_pid" 2>/dev/null || die "API startup failed."
  if curl -q -fsS --max-time 2 --noproxy '*' http://127.0.0.1:8000/readyz 2>/dev/null |
      grep -qx '{"service":"ava-core","status":"ready"}'; then
    echo "Staging ready on 127.0.0.1:8000"
    wait "$api_pid" || die "API stopped."
    exit
  fi
  sleep .1
done
die "Readiness failed."
