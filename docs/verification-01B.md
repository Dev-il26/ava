# AVA-SEC-01B | Native recovery evidence

**TESTED** by Core operations, 24 December 2026 ET. Private synthetic Linux lab. C$0. Pending coordinator review.

| Pin | SHA |
| --- | --- |
| Read-only main rules, version register and readiness brief | `4bbc5f194b3bc559d51e5cafb251796192f172d0` |
| Accepted native [01A contract](staging-01A.md) and [evidence](verification-01A.md) | `00b78607ebb1ba637220ad5e92e2c628e9589c35` |
| [Recovery contract](recovery-01B.md) published before implementation | `49c55cb6ad56611106ad36d759fbfe89fe89c1d9` |

Branch `feature/staging-v0.4-recovery` adds only [recovery.py](../core/ops/recovery.py), [test_recovery.py](../core/ops/test_recovery.py), the contract and this evidence file. No edits to any existing files. No merge, deployment, purchases, external data, provider, device or account actions.

## Reproduce

From this branch root, with the existing native 01A dependencies, Linux procfs and inotify, Bash 5, Python 3.12.16, psycopg 3.3.10, PostgreSQL 17.12 tools and OpenSSL 3.5.10. Use a trusted non-root account, a clock before February 2032 and free loopback ports 56437 and 8000.

```bash
python -B core/ops/test_recovery.py
```

The command generates two temporary RSA-3072 identities and synthetic records, uses real 01A stage-init and stage-up via its lifecycle helpers, runs the new CLI as a child process, checks HTTP and PG state, then disposes of this lab. No previous suite is invoked. No age executable was installed. A standalone OpenSSL preflight round-tripped a probe and rejected a changed GCM tag.

Final command exited 0. **8 grouped passes, 0 failed, 0 skipped.** Initial development run stopped at backup because the validator expected six fields for review_conflicts. Frozen 004 has five. Fixed the local width and added a source-column check against the catalog for every copied table. No frozen SQL change.

```text
PASS native 004 source, held receipt and exact corrected and superseded fields
PASS exclusive authenticated backup, separated credentials, trusted digest and exact read-only snapshot
PASS wrong trusted hash, key, valid but different config, truncation and changed tag rejected
PASS authenticated unknown schema/table, oversized input, unsafe paths, existing set and weak mode refused before staging
PASS new stopped set only, no activation or overwrite
PASS restored restart, exact rows, receipt replay, hold, snapshots, scope and separate authorized adjudication
PASS original still held and logically unchanged, sampled logs, arguments, receipt and ciphertext clean
PASS disposable sets, identities and artifacts removed, both listeners released
```

## What the gate exercised

- A real signed exception, changed delivery and pending showing amended from unit 3 on Feb 3 at 19:00 UTC to unit 4 on Feb 4 at 15:30 UTC, both in 2032. The source held one generation and two work items. Source logical rows matched before and after backup and on a later independent restart.
- An authenticated DER envelope in a fresh private directory. A second backup to the same pathname was refused. The sole stdout receipt was the archive SHA-256. The test retained the trusted digest independently in memory. It checked the decrypted manifest and row data against the source snapshot, including absence of all 18 configured secret values and the private identity.
- Recovery rejected a wrong expected digest, wrong recipient key, individually valid but different config, truncation and a flipped tag. The two damaged archives were checked both with the original digest and with recomputed digests to reach envelope verification. Properly encrypted unsupported schema and unexpected table inputs were refused even with matching digests. Additional refusals covered oversize, symlinked input, symlinked output parent, existing source as target, colocated output and a world-readable identity. Linux inotify observed zero creates or moves into the private destination parent during the negative group. No restore cluster starts before this validation. A second attempt to use the completed target was refused.
- Fresh recovery used local migrations, compared all copied rows and left both ports free. The recovered set then passed two normal starts with distinct postmaster PIDs. Exact held state, original receipt with duplicate=true, unchanged review and appointment IDs, revisions, both authorized snapshots and preview tag matched. Bob saw no prior details. Cedar could neither read nor clear the Harbour item. Reviewer clear and held assignment were denied. Explicit adjudicator retention reopened no source booking and left the review open. The original still had its hold. Customer confirmation stayed false.
- Checked generated credential and synthetic canaries against captured CLI and wrapper output, sampled process arguments, receipt and archive. Ephemeral keys, configs, clusters and negative files were removed. No retained server output from suppressed PG logging, system-wide tracing, memory wiping or crash recovery audit is implied.

## Recovery format and operating limits

Use the [operator commands](recovery-01B.md). Use disjoint private directories, e.g. separate siblings for the source, public certificate, archive, key, protected config copy and the parent of the new set. Source and target may be operated only one at a time. Supply a trusted, current, independently verified RSA certificate in PEM and the matching private PEM key separately at recovery. The package does not establish a CA chain or authenticate the sender. Preserve the expected digest through an independent trusted channel. Never regenerate it from an untrusted archive to bypass rejection.

The ciphertext cap is 2 MiB. Canonical UTF-8 JSON is limited to 2 MiB less 8 KiB. Keys, certificates and config files are capped at 16 KiB each. The encrypted manifest binds exact config bytes, schema ledger, seed digest and fixed data inventory. In-memory plaintext uses PostgreSQL text COPY. Source reads are a repeatable-read, read-only transaction on the selected native database. Keep it quiescent. Source data must be synthetic, free of secrets, with unchanged fixture seeds, empty integration settings and no confirmation proofs.

Fourteen data tables, including the required empty confirmation_checks table, are checked in fixed order. Trusted migrations recreate businesses, integration defaults and transfer unit mappings. Their seed hash must match before import. Local installation timestamps and unused sequence gaps are excluded. The audit identity resumes after its largest restored value. No archive-provided SQL, commands, DDL, object names or file paths run. In a fresh private temporary cluster, the load transaction suspends user projection triggers on three tables to avoid duplicating history. Foreign keys and checks remain active. It restores the triggers and compares the logical contents before commit. Only after successful shutdown does the command create the unused target and move in its data and separately supplied local config. No automatic selection or API startup.

Scope excludes automation data, n8n, Voice outbox, provider state, Docker, OS backups, production and live restores. Normal 01A startup provisions its own empty automation baseline. No automation data is recovered. Local staging data and configuration are plaintext and require protected custody. Trust the local account, executable paths and private directories. Avoid concurrent operators. Interruption during publication can leave a private partial set. Preserve it and the original, review privately and use a different empty destination. No automatic rollback or destructive cleanup of an existing set. Legacy plaintext operations remain disabled. No disaster SLA, offsite retention or business benchmark was tested.
