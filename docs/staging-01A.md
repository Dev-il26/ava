# AVA-SEC-01A | Private staging install contract

Core operations, December 24, 2026 ET. Contract checkpoint for `feature/staging-v0.4-packaging` from accepted combined `871624e1b51e6f9a826617fdcf85503dd762a7d4`. Synthetic data only. The frozen Core HTTP contract and SQL files stay unchanged. This is a local, single-operator Linux package. No production or Windows use.

## Supported native path

Use a trusted non-root Linux account, Bash, PostgreSQL 17 tools, a Python environment matching the Core lock and Toronto timezone data. Run from the repository root. Choose a new absolute directory outside Git under a private parent. Keep ports 56437 and 8000 free.

```bash
stage="$HOME/.ava-stage-01a"
bash core/ops/stack.sh stage-init "$stage" deny
bash core/ops/stack.sh stage-up "$stage"
```

Initialization creates private configuration and a new local cluster. Start runs bootstrap and the four numbered migrations in order before the normal API. Require exact ledger 1 through 4, forced tenant isolation, a restricted runtime role and a successful loopback GET /readyz. PostgreSQL uses 127.0.0.1:56437 with SCRAM host authentication and no Unix socket. Startup checks the selected data directory before bootstrap. The initial contract specified a private Unix socket, which the Linux lab denied. The API binds 127.0.0.1:8000. Stop the foreground supervisor with Ctrl+C. Repeat stage-up on the same directory to restart. Never initialize over existing state.

## Explicit upgrade

Use only a stopped, isolated synthetic PG17 staging set with private `pg/` and its matching 0600 eight-key legacy `.env` in a 0700 directory. The operator must own both. Never attach to a running service or give this command a live or shared data directory.

```bash
bash core/ops/stack.sh stage-provision "$stage" harbour
bash core/ops/stack.sh stage-up "$stage"
```

Provisioning preserves the original keys and adds separate random credentials for Alice, Bob, observer, signed review intake and adjudicator for each of Harbour and Cedar. Owner and booking hook are separate. Give a trusted Desk host just one reviewer credential. No owner, adjudicator, database, source or file access for a page. The required policy argument is `deny` for no transfer/history or `harbour` for Harbour transfer by Alice and Bob with prior history for Alice alone. Cedar gets neither. Observers cannot write. Only the adjudicator can explicitly retain the original. Clearance grants no approval.

Start validates the complete configuration every time. Reject missing, duplicate or malformed keys and unexpected grants without echoing values. Use a separate bootstrap principal. Apply 001, 002, 003 and 004 explicitly, including on repeat startup. Preserve existing records. Migration 004 snapshots only the current legacy revision with unknown unit. Do not invent earlier snapshots. A failed step must prevent API startup. Each SQL file controls its own transaction. Earlier committed versions can remain. Stop, preserve the set and keys, correct the cause and retry the same start. No down migration, destructive reset, truncation or key regeneration.

**HOLD** on legacy backup and restore. Plaintext archives combine credentials with data and are unsafe. Do not invoke them. Encrypted recovery belongs to AVA-SEC-01B and is outside this assignment. Private local files still contain plaintext. No real records.

## Acceptance command

```bash
python -B core/ops/test_staging.py
```

Use isolated fresh and populated 002/003 sets. Run the actual native entry point twice, check restart, persistence, readiness, authority boundaries, denied requests, redacted failure and cleanup. Report Compose separately. No standalone component suites, prior integrated campaign, providers or human benchmark.

## Operator notes for the tested revision

The entry point also needs Bash 5, coreutils, flock, curl, and `python` on PATH. The test uses procps and readable process metadata for its own children. Use a trusted dedicated account. Keep the set outside any repository, do not print the environment and avoid shell debugging. A local administrator or another process running as that account can read local secrets. The supervisor holds the directory lock. Avoid concurrent tooling. Do not remove a live postmaster PID file or start a second cluster by hand.

The native path supplies a temporary SCRAM rules file allowing the bootstrap account and the Core runtime only on IPv4 loopback. Use the original matching SCRAM passwords on upgrade. The database administrator runs the unchanged SQL files. The API gets its restricted runtime credential, tenant owner and signature verification keys and scoped review settings. It gets no PostgreSQL admin or n8n password. The frozen bootstrap also creates an automation database and role. No automation service runs on this path. This package does not start a Desk, distribute credentials to clients or implement human identity management.

Use `harbour` instead of `deny` at initialization only when the named transfer grants are required. The legacy provision command only accepts an exact eight-key input. No automatic credential repair or rotation. Repeated startup means running stage-up again after a clean stop. If the port is occupied or the key file is missing, stop and locate the correct stopped set. Never reuse a live volume or a real customer cluster. Preserve failed sets privately. There is no authorized recovery from a lost key file in this scope.

## Compose boundary

The existing Compose wrapper shares the validation and migration code. Fresh init creates a deny policy. For a dedicated, stopped synthetic legacy Compose set, the wrapper's `provision deny` or `provision harbour` action extends the existing eight-key file before start. It does not move Docker data into the native format. Compose keeps the existing project and volume naming, so use only an isolated lab with no shared Docker resources. Do not run raw Compose as an installer, print its rendered configuration or use the historical Windows wrapper for this gate. **Compose runtime unverified.** See [results and limits](verification-01A.md).
