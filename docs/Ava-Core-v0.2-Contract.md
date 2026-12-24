# AVA Core 0.2.0 | Integration handoff

**Fictional only. Keep `confirmed=false` everywhere.** Even a successful simulated confirmation is not a real reservation. The safe buyer message after a successful intake is “Your request was recorded. The realtor still needs to confirm it.” Callback acceptance means queued for review. Never promise that a call was placed.

## What each adapter changes

**Voice** keeps the original final viewing payload and stable event ID. Include the adapter's actual positive integer `input_revision` when available. Recover lost replies by retrying the identical event or using signed reconciliation. Use a new event for a later complete correction. Send standalone callback requests separately only when there is no viewing for that call. Keep combined requests, ambiguous conflicts and post-confirmation corrections in manual review.

**Showing** keeps the original actions URL. Read the current appointment and use its current approval ID. Discard both provider decisions and the previous human approval after a detail or slot change. Show an unverified request on a provider denial. Never map a seller statement, calendar fixture, CRM acknowledgement or local receipt to a live booking.

[OpenAPI](Ava-Core-v0.2.openapi.json) defines the request and response fields for all 13 operations. The runtime serves the same document at `/openapi.json`. Examples below are independent except for the phone, lookup and amendment sequence.

## Wire contract

Use local `http://127.0.0.1:8000`. Let B = `/v1/{business}`, A = `B/appointments/{appointment}`. Resolve the business (`harbour` or `cedar`) from trusted routing. Do not use caller-supplied tenant or owner credentials.

| Operation | Auth | Body and result |
| --- | --- | --- |
| POST B/webhooks/viewing | Signed | [Phone](fixtures/phone-normalized.json) or [viewing](fixtures/viewing.json). Returns pending approval, appointment, approval, revision, customer and duplicate fields. |
| POST B/webhooks/reconcile | Signed | [Lookup](fixtures/reconcile.json). Read only. Include the original event ID, call ID, source and literal kind. Returns the current IDs, status, Core revision, input revision and event_recorded. No contact fields. |
| POST B/webhooks/amendment | Signed | [Replacement](fixtures/amendment.json). Use actual appointment and approval UUIDs. Returns a new pending revision, approval ID and input revision. |
| POST B/webhooks/callback | Signed | [Callback](fixtures/callback.json). Literal kind callback, no listing or slots. Returns callback_id, pending_review, duplicate and input revision. Creates no appointment or viewing task. |
| GET B/callbacks and GET B/callbacks/{callback_id} | Owner | First 100 by creation time or one callback with buyer, external call ID and source. No completion, pagination, dialler or delivery endpoint. |
| GET B/queue and GET A | Owner | First 100 open viewing tasks by due time or current detail with inquiry contact snapshot, approvals, history and preview. Use call.external_id for external identity. |
| POST A/actions | Owner | [Six examples](fixtures/actions.json) plus refresh. Use a new event_id and current approval_id. |
| GET B/integrations and PUT B/integrations/ai/{provider} | Owner | Read provider labels or choose short/template preview. No provider authorization. |
| GET /healthz and GET /readyz | None | Service version and database readiness. |

**Signed** means POST JSON up to 16,384 raw bytes with exactly one X-Ava-Timestamp (ASCII decimal epoch seconds, at most 12 digits, within 300 seconds either way) and one X-Ava-Signature (lowercase HMAC-SHA256 hex). Sign the UTF-8 hook key as literal text, never as decoded hex. The HMAC input is the ASCII business, dot, timestamp, dot, then the exact body bytes. Use Content-Type application/json. Never serialize again after signing. Only a trusted server adapter may sign, after authenticating the upstream source.

```python
import hashlib, hmac, json, time

raw = json.dumps(event, ensure_ascii=False, separators=(",", ":")).encode()
stamp = str(int(time.time()))
message = f"{business}.{stamp}.".encode("ascii") + raw
headers = {"Content-Type": "application/json", "X-Ava-Timestamp": stamp,
           "X-Ava-Signature": hmac.new(hook_key.encode(), message, hashlib.sha256).hexdigest()}
```

**Owner** means Authorization with a Bearer tenant owner token. Reserve it for human-controlled backend operations. The local token is a proxy for human approval. Core cannot establish individual human identity. No signed ingress accepts owner actions or provider evidence.

## Correct, retry and reconcile

1. Use stable tenant-scoped external call IDs and event IDs. One call maps to one viewing or one callback. Never change a call ID to bypass a conflict. Viewing slots are one to three distinct future offset-aware instants on UTC half-hour boundaries, first preference first. Each slot lasts 30 minutes. Preserve exact listing and unit identifiers.
2. After a lost reply, keep the original body and ID, renewing the timestamp and signature. An identical current command returns 200 with duplicate true. Changed content, target or stale receipt returns 409. A failed transaction creates no successful receipt. Never retry provider denial as a success.
3. Reconcile using the original call ID and source. event_recorded means that event ID was stored for this inquiry. It does not prove two payloads matched. A lookup returns current state even when the original acknowledgement is stale. If absent (404) during an uncertain send, retry only the original event. Preserve a disputed event for review. Never auto-rebase a conflicting correction.
4. For a subsequent agreed correction send the full buyer, agent, listing and slots plus the unchanged call ID and source, fresh event ID, appointment_id, current approval_id, expected_revision and strictly newer input_revision. The input counter defaults to 1 at intake. It is independent of Core's booking revision. Omitted or null email clears it on replacement. Changes update this inquiry's contact snapshot. A separate call using the same phone cannot rewrite it.
5. Only pending_approval or approved can be amended. Even a contact-only replacement supersedes approval, advances the booking revision, resets work and requires two fresh checks. Concurrent edits have one winner. Stale approval, wrong source, wrong call, conflicting version or terminal states return 409. A confirmed correction requires human review. No implicit cancellation, new booking or reopening.

## Owner actions and proof

Approve or decline a pending request. Escalate once when due. A counteroffer on pending or approved requires a different future starts_at and replaces the slot and alternatives. Refresh on approved uses the same body shape as approve with action `refresh` and rotates approval at the same future time. Both operations increment Core revision and return pending_approval. Cancel pending, approved or simulated confirmed. Declined and cancelled are terminal. Always read the current record. Prior approved rows remain historical after cancellation.

To simulate confirm, the locked current approval must come from the v0.2 owner, be younger than 30 minutes and precede both checks. Each trusted server-side result must bind the same tenant, appointment, approval, property/unit, realtor, UTC interval and revision. The authorized realtor calendar must report available with travel verified. The authorized listing account must approve. Both must still be valid, at most five minutes old (expiry is exclusive), and the slot must be future. The shorter deadline wins. A duplicate confirm rechecks both providers and cannot outlive the original evidence. Only the isolated fixture server supplies positive results.

The default response after approval is HTTP 409 with detail.code `provider_verification_required` and detail.checks for `realtor_calendar` and `listing_side`. Both default to `unconfigured`. Other blocking outcomes include missing, unavailable, stale, expired, invalid_time, mismatch, travel_unverified, untrusted, pending, busy, denied or revoked. No client may supply proofs. The confirmation receipt, checks, audit and state commit atomically. A failed check leaves the previous state intact.

Treat 401 as authentication failure, 404 as absent or foreign, 409 as a reason to reconcile, and 413/415/422 as invalid requests. Retry transport failures or 5xx with bounded backoff and the original command identity. Keep credentials and contact content out of logs.
