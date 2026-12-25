# Shared by the isolated native and Compose entry points. Never source a data file.
legacy=(POSTGRES_PASSWORD AVA_DB_PASSWORD N8N_DB_PASSWORD N8N_ENCRYPTION_KEY
        HARBOUR_OWNER HARBOUR_HOOK CEDAR_OWNER CEDAR_HOOK)
review_keys=({HARBOUR,CEDAR}_REVIEW_{ALICE,BOB,OBSERVER,HOOK,ADJUDICATOR})
grants=({HARBOUR,CEDAR}_REVIEW_{TRANSFER,HISTORY})
unset "${legacy[@]}" "${review_keys[@]}" "${grants[@]}"
declare -A config=()

read_config() {
  local file=$1 kind=$2 line name value
  local -A allowed=() used=()
  [[ -f $file && ! -L $file && $(stat -c '%u:%a:%h' "$file") == "$EUID:600:1" ]] ||
    die "Missing or unsafe staging configuration."
  for name in "${legacy[@]}"; do allowed[$name]=secret; done
  if [[ $kind == full ]]; then
    for name in "${review_keys[@]}"; do allowed[$name]=secret; done
    for name in "${grants[@]}"; do allowed[$name]=grant; done
  fi
  config=()
  while IFS= read -r line || [[ -n $line ]]; do
    [[ $line =~ ^([A-Z0-9_]+)=([a-z0-9,]*)$ ]] || die "Malformed configuration."
    name=${BASH_REMATCH[1]}
    value=${BASH_REMATCH[2]}
    [[ -v allowed[$name] && ! -v config[$name] ]] || die "Unknown or duplicate setting."
    if [[ ${allowed[$name]} == secret ]]; then
      [[ $value =~ ^[0-9a-f]{64}$ ]] || die "Malformed credential."
      [[ ! -v used[$value] ]] || die "Duplicate credential."
      used[$value]=1
    fi
    config[$name]=$value
  done <"$file"
  (( ${#config[@]} == ${#allowed[@]} )) || die "Missing required setting."
  if [[ $kind == full ]]; then
    case "${config[HARBOUR_REVIEW_TRANSFER]}:${config[HARBOUR_REVIEW_HISTORY]}:${config[CEDAR_REVIEW_TRANSFER]}:${config[CEDAR_REVIEW_HISTORY]}" in
      :::|alice,bob:alice::) ;;
      *) die "Invalid staging grants." ;;
    esac
  fi
}

provision() {
  local mode=$1 policy=$2 tmp name
  local names=("${review_keys[@]}")
  [[ $policy == deny || $policy == harbour ]] || die "Select deny or harbour explicitly."
  if [[ $mode == legacy ]]; then
    read_config "$envfile" legacy
  else
    [[ ! -e $envfile && ! -L $envfile ]] || die "Configuration already exists."
    names+=("${legacy[@]}")
  fi
  tmp=$(mktemp "$dir/.env.tmp.XXXXXXXX")
  for name in "${names[@]}"; do
    config[$name]=$(od -An -N32 -tx1 /dev/urandom | tr -d ' \n')
  done
  for name in "${grants[@]}"; do config[$name]=''; done
  if [[ $policy == harbour ]]; then
    config[HARBOUR_REVIEW_TRANSFER]=alice,bob
    config[HARBOUR_REVIEW_HISTORY]=alice
  fi
  for name in "${legacy[@]}" "${review_keys[@]}" "${grants[@]}"; do
    printf '%s=%s\n' "$name" "${config[$name]}"
  done >"$tmp"
  read_config "$tmp" full
  mv -T "$tmp" "$envfile"
}

# sql runs psql -XqAt ON_ERROR_STOP as bootstrap admin, never as the API.
bootstrap_db() {
  sql postgres <db/bootstrap.sql >/dev/null 2>&1 || die "Bootstrap failed. API stopped."
}

migrate_core() {
  local step ledger
  ledger=$(sql ava_core -c "SELECT to_regclass('public.schema_migrations') IS NULL" 2>/dev/null) ||
    die "Cannot inspect schema."
  if [[ $ledger == f ]]; then
    ledger=$(sql ava_core -c "SELECT string_agg(version::text,',' ORDER BY version) FROM schema_migrations" 2>/dev/null) ||
      die "Cannot read migration ledger."
    case "$ledger" in 1|1,2|1,2,3|1,2,3,4) ;; *) die "Unexpected migration ledger." ;; esac
  elif [[ $ledger != t ]]; then die "Cannot identify schema."; fi
  for step in 001 002 003 004; do
    sql ava_core <"db/$step.sql" >/dev/null 2>&1 || die "Migration $step failed. API stopped."
    echo "Checked migration $step"
  done
  local result
  result=$(sql ava_core 2>/dev/null <<'SQL'
SELECT (SELECT array_agg(version ORDER BY version) FROM schema_migrations) = ARRAY[1,2,3,4]
 AND (SELECT rolcanlogin AND NOT (rolsuper OR rolbypassrls OR rolcreatedb OR rolcreaterole OR rolreplication)
      AND NOT EXISTS (SELECT FROM pg_auth_members WHERE member=r.oid)
      AND NOT has_database_privilege(r.oid,current_database(),'CREATE')
      AND NOT has_schema_privilege(r.oid,'public','CREATE')
      FROM pg_roles r WHERE rolname='ava_runtime')
 AND (SELECT count(*)=17 AND bool_and(relrowsecurity AND relforcerowsecurity
           AND relowner<>'ava_runtime'::regrole)
      FROM pg_class WHERE relnamespace='public'::regnamespace AND relkind='r'
       AND relname IN ('businesses','customers','calls','appointments','approval_requests',
          'tasks','follow_ups','integration_configs','audit_history','events','callback_requests',
          'confirmation_checks','review_items','review_history','review_conflicts','transfer_units','transfer_snapshots'));
SQL
  ) || die "Isolation check failed."
  [[ $result == t ]] || die "Unexpected schema or runtime permissions. API stopped."
}
