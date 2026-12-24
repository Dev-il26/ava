# AVA-031-CORE | Private v0.3.1 contract

[Review OpenAPI](Ava-Core-v0.3.1.openapi.json) supersedes the [v0.3 review supplement](Ava-Core-v0.3-review.md). Parent Core 66dbe3efe370ffd079aca56c4d45282f5fb03c47. Apply db/004.sql after 003 while Core is stopped, then restart. Requires both the hold ledger and transfer snapshots. No automatic installer change. Synthetic loopback only. Every example uses /v1/{business} under the same trusted backend boundary. Never accept tenant, actor, review identifiers, authority or transfer data from a page. Use server-side references mapped to the authenticated session. No keys, event IDs, internal IDs, fingerprints or preview tags in browser content, notes or logs.

## P0 | Same-review hold

Voice keeps the [existing signature and receipt](Ava-Core-v0.3-review.md). A valid signed POST /webhooks/review with a known tenant event and different bytes commits a hold on the original review and returns 409 with a generic error. Exact original bytes still return 200, same receipt and duplicate=true. No payload replacement, inferred appointment link or second queue. The original call label is never an authority. Do not send a disputed payload just to raise a hold.

For a local discrepancy after acceptance use **POST /webhooks/review-conflict**. Use the tenant REVIEW_HOOK, X-Ava-Timestamp and X-Ava-Signature as for /webhooks/review. Use the original receipt pair and lowercase SHA-256 of each exact wire body. The changed digest must differ. This endpoint cannot create a review, target a booking, accept raw disputes or bind by call ID. If the receipt was lost, redeliver the exact original first. If no reliable wire comparison exists, retain the evidence locally and escalate without inventing a digest. Example wire format with illustrative hashes follows.

```json
{"kind":"review_conflict","event_id":"demo-hold-1","review_id":"11111111-1111-4111-8111-111111111111","accepted_sha256":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","conflict_sha256":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"}
```

HTTP 200 returns the current state. A missing or mismatched binding returns 404. Invalid credentials return 401. Equal hashes return 422. Each new divergent digest advances the review revision and hold generation once. The same divergent bytes or notice retry never advance again, even after clearance. A previously adjudicated retry can return held=false. Read the state, never infer clearance from a duplicate receipt.

```json
{"revision":2,"integrity":{"held":true,"generation":1,"reason":"delivery_mismatch","raised_at":"2026-12-24T19:10:00Z"},"confirmed":false}
```

Review queue, detail and action items add the required integrity object. Initially generation=0. While held show a blocking warning and escalate. Disputed fields are empty and source contact, listing and time are suppressed. All reviewer actions and transfer requests are blocked. A fresh conflict invalidates a prior resolution and reopens the same nonterminal item unassigned. Terminal sources stay closed. Audit entries use integrity_hold or integrity_clear with fixed actor, revision and time. Never expose the divergent evidence. An absent or inconsistent integrity check must disable actions and copying.

A separate server-only adjudicator uses HARBOUR_REVIEW_ADJUDICATOR or CEDAR_REVIEW_ADJUDICATOR, a unique random 64-character lowercase hex bearer. No default. GET /reviews/{review_id}/integrity returns the state above. POST /reviews/{review_id}/integrity/clear accepts only an explicit decision to retain the original. Reviewers, owners and sources cannot clear. No general queue or transfer grant accompanies this key.

```json
{"action":"retain_original","expected_revision":2,"expected_generation":1}
```
```json
{"revision":3,"integrity":{"held":false,"generation":1,"reason":null,"raised_at":null},"confirmed":false}
```

Stale or already-cleared decisions return 409. A later distinct conflict stays held regardless of which transaction locks first. Clearance only lifts quarantine. No approval, restoration of a prior resolution or customer confirmation. The accepted signed viewing, amendment and callback streams also hold their own existing review on a valid same-route changed delivery. Use their normal tenant HOOK. Legacy 003 booking receipts only contain a canonical digest, so byte-order differences alone are unverifiable for those receipts. Historical booking receipts keep their stale-state 409 rule. Never cross-link an exception and a viewing.

## P1 | Restricted current transfer

POST /reviews/{review_id}/transfer accepts only an individual reviewer bearer. Configure HARBOUR_REVIEW_TRANSFER as an explicit comma-separated subset of alice,bob and HARBOUR_REVIEW_HISTORY as a subset of that grant. Use CEDAR equivalents independently. Both default empty. The observer, source, owner and adjudicator have no transfer grant. Only a current outstanding viewing that is unassigned or assigned to that writer qualifies. Other kinds have no export path here. Show unavailable when no trustworthy field exists. Never use legacy reads as an export fallback.

```json
{"action":"preview","expected_revision":4,"expected_appointment_revision":2}
```
```json
{"revision":4,"current":{"property":"DEMO-UNIT-4","unit":"4","unit_status":"known","starts_at":"2032-02-04T15:30:00Z","appointment_revision":2},"prior_status":"superseded","prior":{"property":"DEMO-UNIT-3","unit":"3","unit_status":"known","starts_at":"2032-02-03T19:00:00Z","appointment_revision":1},"preview_tag":"cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc","simulation_only":true,"confirmed":false}
```

Property is the exact current listing reference. Unit comes only from an explicit tenant fixture mapping captured at source write. Never parse listing strings. Missing unit is unit=null and unit_status=unknown. Only an immediately preceding, durably captured verified revision with history permission may appear as prior. Otherwise prior=null and prior_status=unavailable, including pre-migration gaps. The example tag represents an opaque 64-hex value. Keep it in the trusted backend and bind the draft to the actual authenticated reviewer, selected item and exact preview. Immediately before each copy send the returned tag.

```json
{"action":"copy_check","expected_revision":4,"expected_appointment_revision":2,"preview_tag":"cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"}
```

Success returns the same projection. No grant returns 403, missing or foreign review 404, changed tag, stale revision, hold or closed work 409. On any failure discard the draft. Require unchanged selection, text and response. Only the current property, unit status and time are actionable. Label any authorized history SUPERSEDED and separate it from current. Preserve simulation only and customer confirmed=false. Nothing here verifies booking, providers, travel, calendar or listing permission. A reread cannot guarantee freshness after it returns or revoke an OS clipboard write.
