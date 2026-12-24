# Core v0.3 private review candidate | 24 December 2026 ET

**14/14 targeted tests passed, zero skipped.** Real loopback HTTP and PostgreSQL. All contacts, reviewers and disputes were fictional. No provider proof or confirmed appointment was created. No external services or charges.

Core base `010ec5395454150324f025ad10f5126d99a39c06`. Stable [contract](Ava-Core-v0.3-review.md) and [OpenAPI supplement](Ava-Core-v0.3-review.openapi.json) at `76d16ee55acb7522507afad9d1036a0188bcfcad`. The first commit contains the contract only. Use the subsequent implementation commit for the server. No change to the six pinned operations or their models.

## Reproduce on a private Linux workstation

Use a non-root environment with Python 3.12 and the existing [Core dependencies](../core/requirements.lock), Toronto timezone data and PostgreSQL 17 tools on PATH. The tested environment used Python 3.12.16, PostgreSQL 17.12, psycopg 3.3.10 and FastAPI 0.141.1. From the candidate root run the following.

```bash
cd core
python -B -m tests.review_lab
```

The [runner](../core/tests/review_lab.py) requires free loopback ports 56437 and 8000. It ignores inherited database settings, generates disposable secrets and uses its own temporary cluster. It creates the v0.2 schema, seeds a viewing and a callback through Core, applies migration 003 twice, runs the normal API, stops both processes, restarts on the same data and checks the queue again. It then stops its children, removes its directory and verifies the ports. No truncate or shared database operation is used.

### Observed output

```text
PASS disabled identity and reused credential rejected
PASS migration 002 to 003 applied twice, one viewing and one callback
PASS 7 review tests and 7 impacted regressions, none skipped
PASS PostgreSQL and API restart, queue, assignment, disputes, history and retry unchanged, zero proofs or confirmed bookings
PASS redacted API fields and API / DB canary scan 195 request records
PASS disposable cluster removed and ports released
```

### Seven review tests

See [test_reviews.py](../core/tests/test_reviews.py). The test runner suppresses assertion payloads. These results describe actual assertions against the server.

| Test | Observed result |
|---|---|
| Contract and roles | All 19 served paths matched the old API and new supplement. Missing, wrong tenant, owner and source credentials denied. Observer write denied. Injected actor, approval and confirmation fields rejected. |
| Tenant boundaries | Same delivery ID in two tenants produced separate reviews. Foreign detail, audit and assignment returned 404. PostgreSQL policies hid foreign rows and rejected foreign audit writes. Runtime history edits, deletes and receipt rewrites denied. |
| Source scope | Wrong signing key, tampering and old timestamp returned 401. Invalid claims and unsupported fields returned 422. Oversize returned 413. No queue change. |
| Retry and disputes | Four concurrent submissions produced one original receipt and three duplicates. Retry after resolution retained identity and state. Changed content or byte order returned 409. Both versions and a missing value survived. No dispute values in summary, metrics or audit. |
| Resolution race | Two different resolutions submitted by the same current assignee produced one 200 and one 409. Reopen cleared assignment. Five ordered audit entries matched actor and action. Callback intake was unchanged. |
| Two reviewers | Alice and Bob raced to claim the same revision. One claim won and the other returned 409. Only the winner could resolve. The other decision was forbidden or stale depending on lock order. Exactly one resolution appeared in history. |
| Booking separation | Resolve and reopen left full appointment detail unchanged. Approval without providers could not confirm. A correction reset ownership on the same review ID. The stale reviewer action and reopening after cancellation returned 409. |

The seven selected existing tests cover signature and owner boundaries, tenant isolation with identical IDs, lost reply and late correction, refresh and terminal cancellation, absence of provider bypass, concurrent callback duplicates and callback authorization. The [runner](../core/tests/review_lab.py) names every selected test.

After restart, all three kinds of outstanding work, the assigned exception, its original disputed fields, its audit and its deduplication receipt matched. Logs contained only the expected API metadata keys. Neither API nor database logs contained the synthetic contact, dispute marker, sampled event and call IDs or any generated credential. This is a targeted canary check. It does not certify arbitrary downstream logging.

## Migration and compatibility

For a separate authorized disposable integration lab, stop the old API and use the existing cluster administrator connection to the isolated ava_core database. Apply [003.sql](../core/db/003.sql) after 001 and 002. The migration takes write locks during backfill and uses a transaction and version guard. It installs tenant policies, history and source triggers. The administrator must have the same privileges used by the lab to read across both tenants during backfill. Use the same temporary cluster across an API restart.

```bash
# From core/ with PGHOST=127.0.0.1 and PGPORT pointing to the private test cluster
psql -X -v ON_ERROR_STOP=1 -d ava_core -f db/003.sql
# Switch to the runtime environment with separate Core and review credentials
python -B -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log --no-proxy-headers
```

Use AVA_DB_HOST=127.0.0.1, AVA_DB_PORT matching the cluster and AVA_DB_PASSWORD for ava_runtime. Retain the four existing tenant owner and intake keys. Generate separate random 32-byte values as lowercase hex for each enabled [review role](Ava-Core-v0.3-review.md). Keep them server-side and restart the API after changing them. Do not pass administrator credentials to the API. Check /readyz and the authenticated queue. On failure keep the lab offline and inspect the migration result. Recreate a disposable v0.2 lab from its own source or a pre-upgrade snapshot for rollback. There is no destructive down migration.

- The legacy path definitions remain intact. Health reports 0.3.0. Readiness requires migration 003 and active review row security. The complete served OpenAPI now includes the supplement, so a v0.2 whole-document equality check will fail by design. Existing v0.2 launches and their fixtures remain pinned separately.
- The new queue owns review state only. Legacy callbacks still show pending_review. Use review_id and review revision for decisions. A status or revision change on a viewing resets active review work or closes terminal work. Manual exceptions have no authority to update a call or appointment. Exact retry is scoped to the tenant and event ID, with a digest of the raw body.
- This candidate has fixed fictional reviewer identities and an unpaginated queue. Reviewer credentials authenticate the trusted backend's individual principal. Browser session binding and end-to-end Showing and Voice integration require separate downstream verification. No browser, adapter, launcher, Windows, production or full v0.2 campaign was exercised. Existing installation scripts do not apply 003 automatically.
