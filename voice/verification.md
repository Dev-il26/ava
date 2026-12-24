# AVA voice integration evidence

Run date 2026-12-23 Toronto. Base `010ec5395454150324f025ad10f5126d99a39c06`. Linux, Python 3.12.16, PostgreSQL 17.12, real loopback HTTP, synthetic data, C$0.

| Final run | Result |
| --- | --- |
| Original P1 tests and historical Core contract probes | 23 + 3 passed |
| Same three signed contract probes against Core v0.2 | 3 passed |
| Additional voice policy tests | 6 passed |
| Integrated PostgreSQL HTTP scenario | 1 passed |

35 test executions, including three repeated against a second Core version, plus one integrated scenario. Zero final failures. This measures the adapter. The upstream Core suite was outside this run.

## Observations from pg_v02.py

- Viewing, callback and amendment each committed before a forced lost reply. Reopened workers retried identical paths and body bytes with renewed signatures. Core returned duplicate receipts. Repeated provider deliveries stayed local.
- The same event ID with different listing data went to review despite event_recorded being true. The original listing survived. Combined intent produced no write.
- A barrier released two amendments against revision one. HTTP results were 200 and 409. The losing worker stopped in review. Core issued a new approval and rejected the old approval with 409. A subsequent full replacement cleared the email and reached Core revision three. One appointment remained.
- After API and PostgreSQL restart and reopening SQLite, the callback retained its ID and pending_review status. One callback row and one viewing survived. Cross-tenant signed reads and owner reads returned 404. A signature for another tenant returned 401.
- Default provider gate rejected confirmation. Fictional proof yielded internal confirmed status with confirmed=false. The next edit stayed in review. After cancellation, replay of a historical amendment returned 409 and a signed lookup returned 200 cancelled. Replaying a historical confirmation also returned 409.

## Remaining boundaries

Core contract sections “Wire contract” and “Correct, retry and reconcile” govern routing and conflict handling. See core/app/inquiries.py for callback_queue, reconcile and apply_snapshot, core/app/provider_gate.py for evidence checks, and core/tests/fixture_api.py for fictional authority. Callback completion and dialing are outside the contract. Live provider authentication, human identity and production transport remain unverified. Keep the integration isolated pending review.
