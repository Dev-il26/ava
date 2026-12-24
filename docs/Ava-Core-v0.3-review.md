# AVA Core v0.3 | Private review API

Contract checkpoint for Showing and Voice. [OpenAPI 3.1 supplement](Ava-Core-v0.3-review.openapi.json) defines the six new operations, exact required fields, nulls and enums. Implementation and test evidence follow separately. Existing [v0.2](Ava-Core-v0.2-Contract.md) operations keep their meanings. Synthetic data only. Nothing here books, approves, cancels, calls or messages anyone. Every success returns confirmed=false.

Use loopback HTTP under `/v1/{business}` with harbour or cedar. The trusted backend authenticates its own user and selects that user's server-side credential. Never accept a browser's choice of tenant, reviewer or actor. Never ship keys to a browser. Keep details, signed bodies and headers out of logs and caches. Use application/json and at most 16384 bytes on POST. Do not send unknown JSON fields.

## Showing

Send one Authorization header with Bearer and the individual's opaque key. Per tenant, the optional Core environment variables are HARBOUR_REVIEW_ALICE, HARBOUR_REVIEW_BOB, HARBOUR_REVIEW_OBSERVER and HARBOUR_REVIEW_HOOK. Replace HARBOUR with CEDAR for the other tenant. Each enabled key is a distinct random 64-character lowercase hex string. Missing keys disable their respective identities. Alice and Bob can read and decide. Observer can read only. Owner and intake keys have no review access.

| Operation | Meaning |
|---|---|
| GET /reviews | Returns reviewer, can_decide, items and confirmed. Default status=outstanding includes open and assigned. Use ?status=resolved or ?status=all for history. Oldest first, no pagination in this small lab. |
| GET /reviews/{review_id} | Item plus call_id, input_revision, buyer and disputed_fields. Only details contain contact or disputed values. Manual cases have no buyer or linked appointment/callback. |
| POST /reviews/{review_id}/actions | Returns updated item. Use the review revision, independent of appointment_revision. |
| GET /reviews/{review_id}/audit | Chronological actor, action, resulting revision, state, assignment, resolution and time. |
| GET /review-metrics | Outstanding counts by kind. Assigned is a subset. Resolved is a separate total. |

Use review_id (UUID) for every review operation. Viewing and callback items link to their distinct source UUIDs. Use kind, reason, status and assignee for triage. Never label approved or historical source_status=confirmed as booked. Actions in sequence on an open revision 1 item look like this.

```json
{"action":"assign","assignee":"alice","expected_revision":1}
```
```json
{"action":"resolve","resolution":"referred","expected_revision":2}
```
```json
{"action":"reopen","expected_revision":3}
```

A writer can assign or reassign to an enabled writer. Only the assignee can resolve, using handled, duplicate or referred. Reopen clears assignment and resolution. Each success adds one revision. Stale revision, invalid state, unchanged assignment or unavailable target returns 409. Reread before deciding again, including after a lost reply. A source status or booking revision change invalidates the old card and resets active viewing work. Terminal viewing sources close review and cannot reopen. Review decisions never edit the source. Legacy callback listings remain intake history.

## Voice

POST /webhooks/review uses only the tenant REVIEW_HOOK text key. Send one X-Ava-Timestamp (decimal Unix seconds within 300 seconds) and one X-Ava-Signature (lowercase hex HMAC-SHA256 over UTF-8 business + "." + timestamp + "." followed by exact raw JSON bytes). Use a fresh signature on retry. No bearer. This key cannot submit a viewing or read cases.

```json
{"source":"voice","synthetic":true,"event_id":"demo-hold-1","call_id":"demo-call-1","input_revision":2,"reason":"revision_conflict","disputed_fields":[{"field":"unit","original":"4A","proposed":"4B"}]}
```

Use a stable opaque event_id per exception, unique within the tenant review stream. Persist and retry identical bytes. HTTP 200 returns review_id, event_id, duplicate and confirmed=false. Exact retry returns the same review_id and duplicate=true even after resolution. Changed bytes under the same ID return 409. Do not silently mint another ID on conflict. A call_id is an opaque source reference, never authority to link or modify a record. Preserve both versions in order as bounded strings, using null for a missing side. Include 1 to 12 disputes, no transcripts, real identities or credentials. Use mixed_intent with field intent for mixed requests. See ExceptionIntake and Dispute for all values.

Wrong or missing credentials return 401, forbidden decisions 403, unknown or foreign review IDs 404, malformed or invalid fields 422, oversized payloads 413 and wrong media 415. Treat any failure as unconfirmed. On temporary failure retain work and retry delivery safely. Do not treat an exception receipt as appointment intake.
