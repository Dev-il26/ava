# Ava Core v0.1 | Integration contract

**Scope**  Unmodified release 0.1.0, verified 23 December 2026 against its source, HTTP responses and PostgreSQL. This is the shared contract for Showing Desk and phone intake. The separate P0 preview outside this repository has stricter confirmation rules. It has not been promoted.

Release SHA-256 is `7dbc1c00211e85f18b1a8c96ee8575b56943052ea9e281b57206f0abd9d38712`.

**Live confirmation is blocked.** The release's `confirmed` state is a simulation. A local owner and a fixture calendar can produce it without either external provider. The phone agent can say “I’ve recorded your viewing request. The realtor still needs to confirm it.” Never promise the time, send an invite, or present a local status as provider approval. A cancellation here changes only the Core record.

## Where requests go

Use `http://127.0.0.1:8000` from the Windows host and `http://api:8000` from the local Compose network. Let `B` be `/v1/{business}` and `A` be `B/appointments/{appointment_id}`. Business slugs are `harbour` and `cedar`. An appointment ID is a UUID. The tenant belongs to trusted routing configuration. Never allow a caller or model to select an arbitrary tenant.

| Method and path | Authorization | Operation |
| --- | --- | --- |
| GET /healthz | None | Process liveness and release version |
| GET /readyz | None | PostgreSQL access, schema and row security readiness |
| POST B/webhooks/viewing | Tenant HMAC | Record one normalized viewing event, customer, call, appointment, approval, task and follow-up |
| GET B/queue | Owner bearer | First 100 open tasks ordered by due time, current approval IDs and overdue flags. No pagination. |
| GET A | Owner bearer | Authoritative current status, revision, property, UTC start, alternatives, approvals, customer, call, task, follow-up, history and delivery preview |
| POST A/actions | Owner bearer | Approve, decline, confirm, counteroffer, escalate or cancel |
| GET B/integrations | Owner bearer | Provider names without credentials |
| PUT B/integrations/ai/{provider} | Owner bearer | Select `short` or `template` for preview text only |

There is no generic `/events` endpoint, independent `/approve`, `/cancel` or `/reschedule` route, direct Vapi callback, provider verification webhook or delivery API. Event IDs travel inside the two POST bodies. Approval and cancellation both use `/actions`. The runtime `/openapi.json` omits signed raw-body details and many response fields. The [annotated OpenAPI contract](Ava-Core-v0.1.openapi.json) fills these in from source and observed responses. See the [synthetic payloads](fixtures/) for independent request examples.

## Phone or showing request

```http
POST /v1/harbour/webhooks/viewing HTTP/1.1
Content-Type: application/json
X-Ava-Timestamp: <epoch-seconds>
X-Ava-Signature: <lowercase-hex-mac>
```

```json
{
  "event_id": "phone-demo-event-174",
  "call_id": "phone-demo-call-174",
  "source": "vapi-adapter",
  "buyer": {"full_name":"Asha Example","phone":"+19055550139"},
  "listing_ref": "HAM-DEMO-42-UNIT-3",
  "agent": "realtor-demo-02",
  "slots": ["2031-02-05T11:00:00-05:00"]
}
```

- A trusted backend adapter authenticates the upstream source first, resolves the brokerage, exact listing including unit, and realtor, then signs the normalized event. `source` is a label only. Use `fixture`, `vapi-adapter` or `local-adapter`. A raw phone callback cannot be sent directly. Production provider authentication is absent.
- `event_id`, `call_id`, `listing_ref` and `agent` match `^[a-zA-Z0-9][a-zA-Z0-9_:.~-]{0,99}$`. Use stable opaque IDs. A call ID must be unique within a tenant. A second request from the same actual call needs an explicit upstream mapping decision.
- `buyer.full_name` is 2 to 100 characters. `phone` is required and matches `^\+[1-9][0-9]{7,14}$`. Optional email may be null. Core trims text and lowercases email. A repeated tenant and phone updates the name and replaces email only when supplied. Phone-based matching needs review for shared numbers.
- Send one to three distinct future instants as offset-aware ISO timestamps. Slots start on UTC half-hour boundaries with zero seconds and microseconds. Slot length is 30 minutes. First choice becomes `starts_at`. Other choices are alternatives. Use America/Toronto rules for display. Resolve ambiguous or nonexistent daylight saving times before submission.
- Extra JSON fields are rejected, including client-supplied provider decisions. Keep access instructions, freeform notes, recordings and transcripts out of these events. Avoid placing tenant keys in browsers, prompts, public workflows or logs.

### Signing and retries

The callback must carry `application/json`. Up to 16,384 bytes are accepted. `X-Ava-Timestamp` is an ASCII decimal integer, at most 12 digits, within 300 seconds of server time in either direction. The hook key is its literal UTF-8 text. Do not hex-decode the key. The signed sequence is the business slug, a dot, timestamp, another dot, and the exact raw body bytes.

```python
import hashlib, hmac, json, time

raw = json.dumps(event, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
stamp = str(int(time.time()))
signed = f"{business}.{stamp}.".encode("ascii") + raw
mac = hmac.new(hook_key.encode("utf-8"), signed, hashlib.sha256).hexdigest()
headers = {"Content-Type": "application/json",
           "X-Ava-Timestamp": stamp, "X-Ava-Signature": mac}
# Send the same raw bytes. Do not serialize the event twice.
```

No operational signing key is supplied. Owner requests use `Authorization: Bearer <tenant-owner-token>`. Keep both credentials server-side and separate.

A successful request returns HTTP 200. Representative fictional response with placeholder UUIDs follows.

```json
{
  "business":"harbour",
  "appointment_id":"11111111-1111-4111-8111-111111111111",
  "approval_id":"22222222-2222-4222-8222-222222222222",
  "revision":1,
  "status":"pending_approval",
  "duplicate":false,
  "customer_created":true,
  "customer_id":"33333333-3333-4333-8333-333333333333"
}
```

Intake and actions share one `(business,event_id)` namespace. Retry the same target and validated content with the same ID. Webhooks can be freshly signed on retry. Identical retries return the original receipt with `duplicate=true`. Changed content or target with an existing ID returns 409. Failed transactions leave no success receipt. HTTP 200 on a retry is historical. **Always GET the appointment before announcing a result.** A replay of a formerly successful confirmation returned `confirmed` after cancellation in the release test. The stored appointment remained `cancelled` and no history was added.

## Approvals, revisions and cancellation

POST JSON to `/v1/harbour/appointments/{appointment_id}/actions`. Use a new `event_id` per intent and the current `approval_id`. No request accepts a client-specified revision. Core binds the approval ID to the current appointment, revision and time. The action receipt contains the same fields as intake except `customer_id` and `customer_created`.

```json
{"event_id":"owner-101","action":"approve","approval_id":"22222222-2222-4222-8222-222222222222"}
```

```json
{"event_id":"owner-102","action":"counteroffer","approval_id":"22222222-2222-4222-8222-222222222222","starts_at":"2031-02-05T14:30:00-05:00"}
```

```json
{"event_id":"owner-103","action":"cancel","approval_id":"44444444-4444-4444-8444-444444444444"}
```

The third example assumes the counteroffer returned the new approval ID shown. Replace every example UUID with the receipt values.

| Action | Allowed current state | Effect in v0.1 |
| --- | --- | --- |
| approve | pending_approval | Records local owner approval for an unexpired slot. Result is approved. |
| decline | pending_approval | Terminal declined. Follow-up resolved. |
| counteroffer | pending_approval or approved | Requires a different future `starts_at`. Supersedes the prior approval, increments revision, creates a new approval ID and returns pending_approval. No separate accept event or calendar hold. |
| confirm | approved | Requires current local approval, future time, fixture availability and no simultaneous confirmed booking for that tenant, agent and instant. Simulation only. |
| cancel | pending_approval, approved or confirmed | Terminal cancelled. Cancels task and follow-up. Withdraws a pending approval. Historical approved rows can remain approved. |
| escalate | pending_approval | Only after a scheduled follow-up is due, once. Changes the next task to contact the realtor. No outbound message. |

Only counteroffer uses a non-null `starts_at`. A confirmed appointment cannot be rescheduled in place. A new booking requires a distinct request with fresh approvals. Never cancel an existing confirmed slot merely to propose an alternative. Declined and cancelled appointments have no valid next action.

**Read model.** The detail response uses `id` and `business_id`. Its `call_id` is Core's UUID. The external call reference is `call.external_id`. Read the approval whose revision equals the appointment revision and whose instant matches `starts_at`. The canonical appointment status takes precedence over old approvals, historical receipts and the text preview. After a counteroffer `alternatives` can still include the current slot. The audit array excludes event IDs. `delivery.status` is `preview_only`. A fixture receipt does not prove delivery or an external calendar change.

## Mapping for the two workstreams

| Workstream input | Core mapping |
| --- | --- |
| Showing Desk eventId, property, realtor | event_id, listing_ref including unit, agent |
| Buyer ID | Resolve to permitted full name, phone and optional email on the trusted server |
| Toronto date/time | Resolve offset explicitly, then slots[0] or counteroffer starts_at |
| requestId | Use Core appointment_id and re-read after every successful command |
| seller_approved, tentative hold, travel buffer, accept proposal | Separate simulator concepts. No native equivalent. Never translate seller approval into authorized provider evidence. |
| Phone platform event and call IDs | Map stably into tenant-scoped event_id and call_id. Authenticate upstream before normalization. |
| Phone caller says “confirmed” | Caller intent only. Never issue owner approve or confirm from this statement. |

## Missing verification states and mandatory release gate

The current release has no authoritative external confirmation state. The following two checks are required in addition to fresh human approval. They are **absent from the v0.1 response schema**. Until a trusted adapter verifies both, downstream clients must present an unverified request.

| Independent check | Required positive evidence | Outcomes that must block confirmation |
| --- | --- | --- |
| Realtor calendar | Authorized calendar account for this tenant and realtor verifies availability for the full interval including required travel time | Unconfigured, missing, pending, busy, denied, revoked, unavailable, expired, untrusted, invalid time or mismatch |
| Listing side | Authorized listing-side provider account for this exact property verifies approval | Unconfigured, missing, pending, denied, revoked, unavailable, expired, untrusted, invalid time or mismatch |

Both must bind the same business, appointment, approval ID, listing and unit, realtor, UTC start and end, and booking revision. Verify account scope, authenticated provider response, provider reference, check time and expiry at decision time. A counteroffer invalidates both prior proofs. Old callbacks, cancellations, timeouts and untrusted claims must never authorize a confirmation. Re-read the current locked row before committing. Downstream customer notification additionally needs evidence of the real provider booking and delivery status.

The separate `0.1.0+gate.preview` candidate enforces this rule at the confirmation transition with trusted server-side read interfaces. With no enrolled providers it returns 409 and `detail.code=provider_verification_required` with two check states. Both independent positive results are simulated only in tests. The candidate also rejects stale approval and confirmation receipts after cancellation or revision change. There is no provider credential enrollment, persistent provider evidence ledger, atomic external reservation, live callback processing, external cancellation or delivery outbox in either version. Keep this code isolated from real traffic.

## Errors

| HTTP | Client behavior |
| --- | --- |
| 401 | Check tenant, key role, timestamp, clock and signed bytes |
| 404 | Unknown appointment or foreign tenant |
| 409 | Re-read current state. Reconcile event, call, approval, timing or slot conflict before retrying |
| 413 / 415 / 422 | Correct body size, JSON content type or request fields |
| 500 / 503 | Preserve the event ID, refresh signing headers and retry with bounded backoff. Record the request ID and keep secrets out of diagnostics. |

Source of truth for this snapshot is the verified release's `app/main.py`, `models.py`, `security.py`, `service.py`, `providers.py` and `db/001.sql`. The examples use fictional identities and placeholder IDs.
