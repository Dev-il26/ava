# AVA-SEC-01A | Private staging evidence

Core operations, December 24, 2026 ET. **TESTED on native Linux.** Coordinator acceptance pending. C$0. Work stayed in `feature/staging-v0.4-packaging`.

- Parent baseline `871624e1b51e6f9a826617fdcf85503dd762a7d4`, frozen combined v0.3.1.
- Initial contract `83ecc2e5186d4dde52c737de1cc38880e66e2473`. [Final contract](staging-01A.md) records the switch to authenticated loopback. Read rules, register and readiness brief at private main `37d2b26efeb45868c9386f77525bdd492e510664`. No merge.
- [Entry](../core/ops/stack.sh), [native supervisor](../core/ops/native.sh), [shared validation and migration](../core/ops/staging.sh), [Compose environment](../core/compose.yaml), [bounded checks](../core/ops/test_staging.py) and these two documents. No edits to Core API, SQL, Voice, Showing or integration. The frozen integration manifest describes its original baseline, so its old package hashes do not describe these changes. No old campaigns rerun.

## Reproduction and actual results

Linux x86-64, Bash 5.2.37, PostgreSQL 17.12, Python 3.12.16, FastAPI 0.141.1 and psycopg 3.3.10. Existing local tools only. From the repository root in the prepared Python environment with PostgreSQL tools on PATH and loopback ports free, run

```bash
set -e
for f in core/ops/stack.sh core/ops/staging.sh core/ops/native.sh; do bash -n "$f"; done
python -B core/ops/test_staging.py
```

Shell syntax passed. Final native harness exit 0, **7 grouped passes, 0 failed, 0 skipped**. Three private sets, six successful starts, three independent restart checks. An additional intentionally failed SQL startup and rejected config attempts are negative controls. Actual captured checkpoints follow.

```text
PASS fresh private configuration, 18 distinct secrets, existing set and invalid keys/grants refused
PASS fresh 001 through 004 ready, passwordless DB refused, scoped signed intake, reviewer, observer and adjudication denials
PASS fresh restart preserved hold and receipt, authorized retention alone left work open
PASS real read-only SQL failure stopped before API, original populated rows preserved
PASS populated 002 to 004, two ready starts, persistent rows and review, current snapshot only
PASS populated 003 to 004, two ready starts, persistent rows and review, current snapshot only
PASS output, sampled argv and fixture log canaries clean, temporary sets removed, both ports released
```

- Each successful start called the real wrapper, observed the four ordered migration markers and checked the exact ledger, runtime identity, single visible business, loopback PG listener, passwordless connection rejection and HTTP ready response. The wrapper checks forced RLS on 17 tables and denies privileged runtime roles. Distinct postmaster PIDs, identical credential file bytes, clean TERM shutdown and released ports were checked between starts.
- Fresh deny policy refused export. Wrong-tenant and booking-hook signatures returned 401. The correct signed exception created one work item. A foreign review read returned 404. An observer read but could not assign (403). A reviewer assigned and a changed signed retry raised a hold. Reviewer clear returned 401 and foreign adjudicator clear 404. The same receipt and hold survived restart. Explicit authorized clearance left the review open with the separate viewing pending. No confirmation proof was inserted.
- Legacy fixtures used separate PG17 directories with the exact prior SQL sequence through 002 or 003 and eight generated keys. A real pending revision 2 with a superseded approval was seeded through the existing service and fixture SQL. Provisioning preserved all eight keys. Both starts compared six source tables in full, retained the existing 003 review ID or stable 002 backfill ID and exposed only the current snapshot. Alice and Bob saw unit unknown and history unavailable. No old property, unit or time was reconstructed.
- The 002 database was deliberately set read-only for one start. The wrapper returned a fixed migration 001 failure, the API stayed down, and rows were unchanged. Only the disposable fixture setting was reverted. Missing settings, duplicate names, reused secrets, invalid history grants and attempted reinitialization also failed closed.
- The canary check sampled generated secrets, review identifiers, fictional contact/dispute markers and preview tags against captured process output, supervisor/API/postmaster arguments and fixture PG logs. The native supervisor suppresses PG server output. It does not retain a second PG log for inspection. No raw environment, payload or log is stored here. This check excludes transient child-process tracing, a live Desk, OS-wide monitoring and Docker logs.

## Failures and limits

The initial native attempt could not bind a Unix socket in this lab. A diagnostic confirmed an operation-permission error. The final path forces IPv4 loopback, checks the data directory, overrides inherited access rules for the session and disallows passwordless login. A subsequent test reached ready but the sandbox lacked the per-thread procfs children file. Child discovery now uses procps. The targeted run passed after correction and again after enforcing the temporary SCRAM rules. No test cluster, temporary rules file or listener was left running.

**Docker/Compose runtime NOT RUN.** No Docker CLI or socket. A separate static PyYAML 6.0.2 check passed for DB isolation, host bindings, 14 role/grant settings and credential separation. Reproduce that check from the core directory with an existing PyYAML interpreter.

```python
import yaml
v=yaml.safe_load(open("compose.yaml"))
db, api, n8n = (v["services"][k] for k in ["db","api","n8n"])
assert "ports" not in db and db["networks"]==["data"] and v["networks"]["data"]["internal"]
assert api["ports"]==["127.0.0.1:8000:8000"] and n8n["ports"]==["127.0.0.1:5678:5678"]
for tenant in ["HARBOUR","CEDAR"]:
    for role in ["ALICE","BOB","OBSERVER","HOOK","ADJUDICATOR","TRANSFER","HISTORY"]:
        name=tenant+"_REVIEW_"+role
        op="?" if role in ("TRANSFER","HISTORY") else ":?"
        assert api["environment"][name]=="${"+name+op+"missing}"
        assert name not in db["environment"] and name not in n8n["environment"]
assert not {"POSTGRES_PASSWORD","N8N_DB_PASSWORD","N8N_ENCRYPTION_KEY"} & api["environment"].keys()
print("PASS static YAML bindings, DB isolation, 14 review settings and runtime key separation")
```

Static parsing cannot prove Compose interpolation, container startup or a volume upgrade. Baku owns acceptance and any later isolated Docker verification. **Legacy plaintext backup and restore remain on HOLD**, disabled at wrapper dispatch and never invoked. No recovery or encryption implementation, production readiness, human benchmark, external integration, deployment, purchase, device change or reboot.
