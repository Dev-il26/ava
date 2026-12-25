#!/usr/bin/env bash
# The Windows wrapper starts an isolated local Docker daemon before invoking this file.
set +x
set -Eeuo pipefail
umask 077
cd "$(dirname "$0")/.."
root="$PWD"
die() { echo "Ava: $*" >&2; exit 1; }
action="${1:-status}"
item="${2:-}"
if [[ $action == stage-* ]]; then
  # Only native staging commands enter this clean process. No Compose or active set.
  exec env -i PATH="$PATH" LD_LIBRARY_PATH="${LD_LIBRARY_PATH-}" PYTHONTZPATH="${PYTHONTZPATH-/usr/share/zoneinfo}" \
    bash --noprofile --norc -c '
      set -Eeuo pipefail
      umask 077
      root=$PWD
      die() { echo "Ava: $*" >&2; exit 1; }
      source ops/staging.sh
      source ops/native.sh
    ' ava-stage "$@"
fi
source ops/staging.sh
case "$action" in
  backup|restore) die "Legacy plaintext archives disabled for staging." ;;
esac
home="${AVA_HOME:-$HOME/.local/share/ava-core-01}"
if [[ -f /etc/ava-core-01 ]]; then home=/var/lib/ava-core-01; fi
mkdir -p "$home"/{sets,backups}
if command -v flock >/dev/null; then
  exec 9>"$home/run.lock"
  flock -n 9 || die "Another Ava operation is in progress."
fi
# No remote contexts. Never use credentials from a parent shell in place of the saved set.
unset COMPOSE_FILE COMPOSE_PROJECT_NAME COMPOSE_PROFILES COMPOSE_ENV_FILES DOCKER_CONTEXT DOCKER_HOST
if [[ -f /etc/ava-core-01 ]]; then export DOCKER_HOST=unix:///var/run/docker.sock; fi
endpoint="$(docker context inspect --format '{{.Endpoints.docker.Host}}')"
[[ "$endpoint" == unix://* ]] || die "Select a local Unix socket Docker context."
version="$(docker version --format '{{.Server.Version}}')"
if [[ ! "$version" =~ ^[0-9]+\. || "${version%%.*}" -lt 28 ]]; then die "Docker Engine 28+ required for loopback publishing."; fi
docker compose version >/dev/null
export COMPOSE_PARALLEL_LIMIT=1
active=main
if [[ -f $home/active ]]; then active="$(cat "$home/active")"; fi
select_set() {
  [[ "$1" =~ ^(main|r[0-9]{14}[a-f0-9]{6})$ ]] || die "Invalid data set"
  label="$1"
  project="avacore01$label"
  dir="$home/sets/$label"
  envfile="$dir/.env"
}
select_set "$active"
token() { od -An -N "$1" -tx1 /dev/urandom | tr -d ' \n'; }
new_id() { printf '%s%s' "$(date -u +%Y%m%d%H%M%S)" "$(token 3)"; }
init_main() {
  [[ $label == main ]] || die "Missing recovery set."
  if [[ -f $envfile ]]; then return; fi
  [[ ! -e $dir ]] || die "Existing state is missing keys. Restore from a trusted backup."
  if docker volume inspect "${project}_pgdata" >/dev/null 2>&1; then
    die "Found data without its environment. Restore the original keys."
  fi
  mkdir "$dir"
  provision fresh deny
  touch "$dir/ready"
}
dc() { docker compose -p "$project" -f "$root/compose.yaml" --env-file "$envfile" --profile automation "$@"; }
db() { dc exec -T db "$@"; }
api() { dc exec -T api python -m "$@"; }
sql() { db psql -X -qAt -v ON_ERROR_STOP=1 -U postgres -d "$1" "${@:2}"; }
boot_db() {
  dc config --quiet
  dc up -d --wait --wait-timeout 150 db
  bootstrap_db
}
start_stack() {
  read_config "$envfile" full
  dc stop api
  boot_db
  migrate_core
  # Never start a cached v0.1 application against the migrated database.
  dc build api
  if ! dc up -d --wait --wait-timeout 180 --no-deps api; then
    dc stop api
    die "API readiness failed."
  fi
  if [[ "$1" == full ]]; then
    dc up -d --wait --wait-timeout 420 --no-deps n8n
  fi
  dc ps
}
proof() {
  local output ref first second before after receipt
  before="$(sql postgres -c 'SELECT pg_postmaster_start_time()')"
  output="$(api tests.demo create)"
  printf '%s\n' "$output"
  ref="$(printf '%s\n' "$output" | tail -1 | sed -n 's/.*"appointment_id":"\([a-f0-9-]*\)".*/\1/p')"
  first="$(printf '%s\n' "$output" | tail -1 | sed -n 's/.*"checksum":"\([a-f0-9]*\)".*/\1/p')"
  [[ ${#ref} == 36 && ${#first} == 64 ]] || die "Missing demo receipt"
  printf '%s %s\n' "$ref" "$first" >"$dir/last-proof"
  running="$(dc ps --services --status running)"
  dc stop api n8n
  dc stop db
  dc up -d --wait --wait-timeout 150 db
  dc up -d --wait --wait-timeout 180 --no-deps api
  if grep -qx n8n <<<"$running"; then dc up -d --wait --wait-timeout 420 --no-deps n8n; fi
  after="$(sql postgres -c 'SELECT pg_postmaster_start_time()')"
  [[ -n "$before" && -n "$after" && "$after" != "$before" ]] || die "Database restart was not observed"
  receipt="$(api tests.demo verify "$ref")"
  printf '%s\n' "$receipt"
  second="$(sed -n 's/.*"checksum":"\([a-f0-9]*\)".*/\1/p' <<<"$receipt")"
  [[ "$first" == "$second" ]] || die "Persistence check failed"
  echo "PASS: PostgreSQL restarted and the complete viewing record matched."
}
counts() {
  sql ava_core -c 'SELECT (SELECT count(*) FROM appointments), (SELECT count(*) FROM audit_history), (SELECT count(*) FROM events), (SELECT count(*) FROM customers)'
  sql ava_automation -c "SELECT count(*) FROM information_schema.tables WHERE table_schema='public'"
}
data_image() { dc config --images db | head -1; }
snapshot() {
  local id out img
  id="$(new_id)"
  out="$home/backups/$id.partial"
  mkdir "$out"
  running="$(dc ps --services --status running)"
  grep -qx db <<<"$running" || die "Start Ava before backing up."
  trap 'if grep -qx api <<<"$running"; then dc start api; fi; if grep -qx n8n <<<"$running"; then dc start n8n; fi' EXIT
  dc stop api n8n
  cp "$envfile" "$out/keys.env"
  db pg_dump -U postgres -Fc -d ava_core >"$out/core.dump"
  db pg_dump -U postgres -Fc -d ava_automation >"$out/automation.dump"
  db pg_restore --list <"$out/core.dump" >/dev/null
  db pg_restore --list <"$out/automation.dump" >/dev/null
  counts >"$out/counts"
  if docker volume inspect "${project}_n8ndata" >/dev/null 2>&1; then
    img="$(data_image)"
    docker run --rm --network none --mount "type=volume,src=${project}_n8ndata,dst=/v,readonly" \
      --entrypoint tar "$img" -C /v -cf - . >"$out/n8n.tar"
    tar -tf "$out/n8n.tar" >/dev/null
  else
    : >"$out/n8n.tar"
  fi
  (cd "$out"; sha256sum core.dump automation.dump n8n.tar keys.env counts >CHECKSUMS)
  tar -C "$out" -czf "$home/backups/$id.tgz.partial" core.dump automation.dump n8n.tar keys.env counts CHECKSUMS
  mv "$home/backups/$id.tgz.partial" "$home/backups/$id.tgz"
  rm -f "$out"/{core.dump,automation.dump,n8n.tar,keys.env,counts,CHECKSUMS}
  rmdir "$out"
  printf '%s\n' "$id" >"$home/latest"
  echo "Backup ID $id. Keep this private. Local writers will resume."
}
recover() {
  [[ "$item" =~ ^[0-9]{14}[a-f0-9]{6}$ ]] || die "Supply the exact backup ID"
  archive="$home/backups/$item.tgz"
  [[ -f "$archive" ]] || die "Backup not found"
  select_set "r$(new_id)"
  if docker volume inspect "${project}_pgdata" >/dev/null 2>&1; then die "Volume collision"; fi
  mkdir "$dir"
  out="$dir/restore"
  mkdir "$out"
  tar -C "$out" -xzf "$archive" core.dump automation.dump n8n.tar keys.env counts CHECKSUMS
  (cd "$out"; sha256sum -c CHECKSUMS)
  # Never source shell code from a restore archive.
  [[ $(grep -Ec '^(POSTGRES_PASSWORD|AVA_DB_PASSWORD|N8N_DB_PASSWORD|N8N_ENCRYPTION_KEY|HARBOUR_OWNER|HARBOUR_HOOK|CEDAR_OWNER|CEDAR_HOOK)=[a-f0-9]{64}$' "$out/keys.env") == 8 ]]
  [[ $(wc -l <"$out/keys.env") == 8 && $(cut -d= -f1 "$out/keys.env" | sort -u | wc -l) == 8 ]]
  cp "$out/keys.env" "$envfile"
  trap 'dc stop db || true' EXIT
  boot_db
  db pg_restore --exit-on-error --single-transaction -U postgres -d ava_core <"$out/core.dump"
  db pg_restore --exit-on-error --single-transaction -U postgres -d ava_automation <"$out/automation.dump"
  if [[ -s "$out/n8n.tar" ]]; then
    dc create --no-recreate n8n
    docker run --rm -i --network none --mount "type=volume,src=${project}_n8ndata,dst=/v" \
      --entrypoint tar "$(data_image)" -C /v -xf - <"$out/n8n.tar"
  fi
  [[ "$(counts)" == "$(cat "$out/counts")" ]] || die "Restored row or table counts differ."
  sql ava_core -c "SELECT version FROM schema_migrations ORDER BY version"
  dc stop db
  trap - EXIT
  touch "$dir/ready"
  rm -f "$out"/{core.dump,automation.dump,n8n.tar,keys.env,counts,CHECKSUMS}
  rmdir "$out"
  echo "Restored and checked $label. Active set is unchanged ($active). Activate $label to switch."
}
flowtest() {
  # The signed request expires in five minutes. The workflow contains no long-lived secrets.
  local fixture fid
  running="$(dc ps --services --status running)"
  grep -qx api <<<"$running" || die "Start Ava first."
  trap 'if grep -qx n8n <<<"$running"; then dc start n8n; fi' EXIT
  dc stop n8n
  dc pull --policy missing n8n
  fixture="$(api tests.workflow)"
  fid="$(sed -n 's/^{"id": "\([a-f0-9]*\)".*/\1/p' <<<"$fixture")"
  [[ ${#fid} == 16 ]] || die "Bad workflow ID"
  printf '%s\n' "$fixture" | dc run --rm -T --no-deps --entrypoint /bin/sh n8n -ec \
    'umask 077; cat > /tmp/fixture.json; exec n8n import:workflow --input=/tmp/fixture.json'
  dc run --rm -T --no-deps n8n execute --id="$fid" --rawOutput >/dev/null
  api tests.workflow verify "$fid"
}
case "$action" in
  provision)
    [[ -f $dir/ready && $(stat -c '%u:%a' "$dir") == "$EUID:700" ]] || die "Need private isolated set."
    provision legacy "$item"
    echo "Provisioned staging roles." ;;
  init) init_main; read_config "$envfile" full; dc config --quiet; echo "Configuration valid for $label";;
  restore) recover;;
  activate)
    previous="$active"
    select_set "$item"
    [[ -f $dir/ready && -s $envfile ]] || die "Recovery set is incomplete"
    select_set "$previous"
    if [[ -f $envfile ]]; then dc stop; fi
    printf '%s\n' "$item" >"$home/active.tmp"
    mv "$home/active.tmp" "$home/active"
    echo "Selected $item. Use Start to run it. Rollback set: $previous.";;
  list)
    echo "Active: $active"
    for v in "$home"/sets/*/ready; do if [[ -e "$v" ]]; then basename "$(dirname "$v")"; fi; done
    for v in "$home"/backups/*.tgz; do if [[ -e "$v" ]]; then basename "$v" .tgz; fi; done;;
  *)
    [[ -f $dir/ready && -s $envfile ]] || die "Run Setup or init first."
    case "$action" in
      start|full|rebuild) start_stack "$action";;
      lean) dc stop n8n; start_stack start;;
      status) echo "Active: $label"; dc ps -a; dc ps -q | xargs -r docker stats --no-stream ;;
      stop) dc stop;;
      logs) dc logs --tail 60 api db n8n;;
      backup) snapshot;;
      demo) proof;;
      flowtest) flowtest;;
      test) api unittest -v tests.test_safety;;
      verify) api unittest -v tests.test_safety; proof;;
      inspect) [[ "$item" =~ ^[a-f0-9-]{36}$ ]] || die "Appointment UUID needed"
        dc exec -T api python -c 'import sys,json;from tests.client import get;print(json.dumps(get(sys.argv[1]),indent=2))' "$item";;
      *) die "Unknown operation" ;;
    esac;;
esac
