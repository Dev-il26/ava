# Core safety candidate | 23 December 2026 ET

Base `foundation/core-v0.1` at `5179ddc`. Native Linux x86-64, Python 3.12.16, PostgreSQL 17.12, FastAPI 0.141.1. All data and authorities were fictional. No Windows, WSL, Docker runtime, n8n, Vapi or third-party provider test is claimed for this change.

| Suite | Result | Scope |
| --- | --- | --- |
| [Unchanged release suite](../core/tests/test_api.py) | 14/14 | Real HTTP and PostgreSQL, separate [fixture ASGI process](../core/tests/fixture_api.py) supplying fictional checks for the original positive confirmation tests. Includes concurrent slot conflict and rollback. |
| [Policy suite](../core/tests/test_gate.py) | 13/13 | Eight adapted P0 cases and five additions. Direct service transactions with synthetic adapters. Missing, stale, expired, future, mismatched, revoked and untrusted evidence, travel, timeout, correction, reschedule, expired or legacy owner decision, stale replay, terminal states and proof isolation. |
| [Normal server](../core/tests/test_safety.py) | 10/10 | Real HTTP and PostgreSQL, zero enrolled providers. Lost reply, duplicate races, conflicting revisions, correction after approval, wrong call/source, shared phone, task reassignment, refresh, cancellation, callback-only persistence, RLS and signed lookup. |
| [Contract probe](../core/tests/contract_probe.py) | 13 routes | Checked runtime equality to the OpenAPI file, synthetic bodies, success schemas and the default provider 409. |
| [Restart](../core/tests/restart.py) | Passed | Restarted API and PostgreSQL. Cancelled state and checksum persisted. Late approval replay failed. Callback and duplicate receipt survived. |

## Reproduce on disposable Linux

As a non-root user with PostgreSQL 17 tools, curl, OpenSSL, Bash and Python with [locked API dependencies](../core/requirements.lock), run `bash core/tests/verify.sh` from the repository root. The schema probe needs jsonschema with format checking. Set SCHEMA_PYTHON to its interpreter if separate. The script requires free loopback ports 8000 and 56434, generates ephemeral secrets, creates a private cluster, applies migration 002 twice, runs each suite, restarts both processes and removes only its temporary lab. No dependency downloads or host reboot. The existing stack's Test/Verify commands exercise the normal safety suite. The original positive confirmation tests require the separate native harness.

## Migration and rollback boundary

1. Use an isolated local copy. Stop old writers first. Keep the original database and secrets separate. Raw backup archives are unencrypted.
2. For an existing v1 copy, run `psql -X -v ON_ERROR_STOP=1 -d ava_core -f core/db/002.sql` as its local schema administrator. Fresh databases require bootstrap and 001 first. The [migration](../core/db/002.sql) is transactional, lock-protected and repeatable. It backfills call snapshots from the last available customer record and sets input_revision to 1. It cannot recover previous overwritten contact data. New tables enforce tenant row policies and grant runtime select and insert only.
3. Use the matching application. Check readiness and reconcile before testing. A legacy approval requires refresh and new approval. A legacy confirmed row is historical simulation only. For rollback, discard the isolated copy and pair the preserved v1 database with its original code. No destructive down migration.

An additional upgrade drill created pending, approved, confirmed and cancelled rows with actual foundation code, applied 002 twice, verified statuses, history lengths and contact backfill, checked unchanged pending and cancelled retries, rejected old positive replays and refreshed the old approval into revision 2. This separate drill used a second disposable cluster.

## Implementation and remaining gaps

- [Command transaction and receipt checks](../core/app/service.py) lock current appointment and approval rows before applying a change or replay. [Inquiry handling](../core/app/inquiries.py) separates call snapshots from shared customer identity. Callback creation and the event receipt share a transaction.
- [Provider policy](../core/app/provider_gate.py) adapts the separate preview. The owner token models a human decision. Individual identity, production provider enrollment, authenticated external reads, real reservation, external cancellation and durable delivery are absent. Proof history records successful simulations only. Declared time limits are local design defaults.
- [HTTP routes](../core/app/main.py), [validation](../core/app/models.py), [signatures](../core/app/security.py) and [schema annotations](../core/app/contract.py) define the wire contract. The callback queue is review-only, limited to the first 100. Combined callback plus viewing and post-confirmation edits require manual reconciliation. Neither downstream adapter was changed.
