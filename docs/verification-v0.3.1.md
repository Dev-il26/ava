# AVA-031-CORE | Private integrity and transfer gate

24 December 2026 ET • Core tested • Coordinator acceptance pending • C$0

Parent Core `66dbe3efe370ffd079aca56c4d45282f5fb03c47`. [Contract](Ava-Core-v0.3.1.md) and [OpenAPI](Ava-Core-v0.3.1.openapi.json) checkpoint `208739c722ecf259cb42c1adca5e53e6b78546c9`. Prior review contract `76d16ee55acb7522507afad9d1036a0188bcfcad`. Private main rules and register read at `5e5af8568b124b42eefedd6231d03ca662dd7911` via the GitHub connector. The isolated workspace had no configured origin. Only the accepted Core tree was used for the implementation.

## Reproduce

On non-root Linux use the [Core lock](../core/requirements.lock), Toronto timezone data and PostgreSQL 17 tools on PATH. Leave loopback ports 56437 and 8000 free. The [test runner](../core/tests/integrity_lab.py) uses random temporary credentials and a new SCRAM cluster. No existing DSN or service is needed. Run from the implementation checkout.

```bash
cd core
python -B -m tests.integrity_lab
```

Final command exited 0 on Linux, Python 3.12.16, PostgreSQL 17.12, FastAPI 0.141.1 and psycopg 3.3.10. Real loopback HTTP and PostgreSQL. **13 passed, 0 failed, 0 skipped.** The additional migration, restart, log and cleanup assertions sit outside that count.

```text
PASS populated 003 to 004 twice, no reconstructed history
tests 13 errors 0 failures 0 skips 0
PASS 10 new HTTP tests + 3 impacted regressions [('approve/changed bytes', [409, 409]), ('old clear/new hold', [409, 200]), ('resolve/changed bytes', [200, 409])]
PASS restart + repeat migration, same ID, generation, history and projection, zero proofs/confirmations
PASS API/PG log canaries, 230 HTTP records
PASS disposable storage removed and both ports released
```

## Observed outcomes

| Case | Result |
|---|---|
| Wire parity | All ten pinned review operations and components matched the served schema. 23 total API paths. All seven published examples separately validated against the supplement. |
| Receipt binding | Wrong review, event, original digest or foreign binding returned 404. Wrong roles could neither signal nor clear. A signed notice and the same changed delivery shared one generation. |
| Duplicate and redaction | Three simultaneous byte-reordered requests returned 409 and advanced once. The prior resolution reopened on the same ID. Original retries preserved the receipt. Held detail suppressed disputes and contact. The original returned intact after clearance. |
| Clear race | In the final run a newer conflict won and the old clear received 409. Generation 2 stayed held. Two valid concurrent clears produced one 200 and one 409. An earlier run also observed clear first, followed by a new hold. |
| Resolution race | Resolution committed first. The changed submission returned 409 after reopening the same item, with a final hold audit entry. |
| Approval race | The hold won. Both requests returned 409. The original source stayed pending. Clearing made no approval. |
| Approval first | Separate deterministic case. A previous approval was preserved as history. Its replay, confirmation and transfer failed even after clear. Explicit refresh required a new approval and hid the invalidated prior revision. |
| Stream and terminal safety | A callback collision did not attach to a viewing. A changed callback held its own review. Cancellation while held survived clearance and rejected reopen. |
| Permissioned projection | Alice saw exact current unit 4 and superseded unit 3 at different times. Bob saw current only. Observer, adjudicator, owner, stale tag, wrong revision, injected fields and another assignee could not obtain a valid transfer. A changed amendment held the same viewing. |
| Unknown and isolation | Unmapped unit stayed unknown even when the reference looked parseable. No transfer for callback or exception. Cross-tenant reads failed or returned no rows, and ledger deletes were denied. |
| Three affected regressions | Existing provider bypass refusal, owner replay/refresh/cancellation, and callback competing resolution/reopen passed. |

Migration checks populated schema 003 with a manual review and an existing viewing at revision 2, applied 004 twice, then applied it again after restarting PostgreSQL. The simulation used Core helpers and a synthetic SQL revision transition for the pre-migration state. No previous property or unit was inferred. The original receipt, outstanding queue, hold, audit, duplicate handling and unchanged transfer check survived restarting Core and PostgreSQL. No confirmation check or confirmed appointment existed in either tenant. The log scan checked API metadata shape, absence of 5xx responses and sampled generated credentials, IDs, digest, disputed content, contact, listing and preview markers in API/PG logs. This is a scoped canary check.

## Downstream requirements

1. In a disposable integration lab, apply [004.sql](../core/db/004.sql) once after 003 with the same lab administrator before starting Core. The test runner does this automatically. Readiness checks version 4 and forced tenant isolation. Use the new runner, not the old schema-003 standalone lab or v0.3 whole-document tests. No installer changed.
2. Use independent 64-hex HARBOUR_REVIEW_ADJUDICATOR and CEDAR_REVIEW_ADJUDICATOR secrets on the trusted server only. Unset disables adjudication. The lab sets HARBOUR_REVIEW_TRANSFER=alice,bob and HARBOUR_REVIEW_HISTORY=alice. Other grants default empty. Restart to reload. Keep all credentials, source identifiers, digests and tags off the page. The current property is the exact listing reference. Only synthetic Harbour DEMO-UNIT-3 and DEMO-UNIT-4 have explicit unit mappings. Old rows keep unknown unit. Never derive a unit from text.
3. Voice should signal the same accepted receipt with the exact two wire digests. Core cannot see unreported local discrepancies. The dedicated hook is trusted to attest the mismatch. Invalid envelopes, missing bindings and unavailable comparison bytes require local escalation. Direct changed delivery returns 409. An event from another stream cannot supply a target. Legacy 003 booking events have canonical digests only. Their original raw bytes were never stored.
4. Showing must check the required integrity object and fail closed on missing or stale data. While held only the existing owner cancellation safety path remains available for the booking. A prior approval cannot authorize confirmation. After adjudication a viewing needs an explicit refresh or valid new revision before approval or transfer. Manual reviews stay open for a separate reviewer decision. The backend must compare the fresh copy_check response and visible draft, including current role, selection and revision. The tag is scoped to the user, review and projection. The API cannot revoke a later clipboard write.
5. The legacy delivery schema component is called DeliveryPreview to avoid a name collision. Its response fields are unchanged. The new review supplement explicitly supersedes the old review shapes. No owner or reviewer key grants the separate adjudicator role.

## Failure record and limits

The initial schema assembly revealed the legacy Preview naming collision. The first populated migration failed on pending deferred foreign-key checks. Migration 004 now finishes those checks before enabling policies. A subsequent runner stopped because it expected 11 tests while 12 executed. The count was corrected and one deterministic approval-first case added for the final 13. The final gate had no outstanding test failures.

[Integrity logic](../core/app/integrity.py) uses the existing review row as the serialization point. A later distinct fingerprint increments generation under that lock. Duplicate conflicts stay deduplicated after adjudication. Approval locks the booking then review. Review-only paths never take a booking write lock. These are synthetic role credentials, not production identity verification. Voice, Showing, browser/clipboard, the combined gate, full old suites, production, live providers, Windows, timing and business outcomes were outside this run.
