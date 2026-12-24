# Showing v0.3 verification

23 December 2026 ET · Debian 13 x86-64 · PostgreSQL 17.12 · Python 3.12.16 · psycopg 3.3.10 · FastAPI 0.141.1 · Node 24.24.0 · Playwright 1.62.1 · headless Chromium 143.0.7499.0.

Core parent `010ec5395454150324f025ad10f5126d99a39c06`. The existing simulator came from the v0.2 source archive. Its manifest passed before the lab extension. No real accounts, data or payments were used.

| Execution | Observed result |
| --- | --- |
| `bash core/tests/verify.sh` on the pinned checkout | 14 legacy HTTP, 13 provider policy and 10 normal-server tests passed. Runtime OpenAPI parity, all 13 route schemas, repeated 002 migration, callback and cancellation restart checks passed. |
| `bash showing/tests/lab.sh --browser` | 13 normal-server and 5 fixture-phase checks passed. Sixteen exact ID/state comparisons across HTTP, current approvals and PostgreSQL. No mocked database or HTTP. |
| Connected browser against normal server | Passed at 1280×900, 390×844 and 320×740. Queue selection, replay, 409, refresh, amendment, reload without stored browser state, cancellation, closed UUID lookup and standalone isolation. No external origin or owner/signature header observed. |
| Original standalone and mock | 22 engine tests, one simulated DOM flow, 32 mock tests and all three offline browser sizes passed. |
| Original v0.1-only comparison | 24 packets and 30 state/action comparisons passed against the archived Python release with a fake cursor. This comparison is separate from v0.2 PostgreSQL evidence. |

## Example from the combined run

The normal server returned `409 provider_verification_required` with `realtor_calendar=unconfigured` and `listing_side=unconfigured`. No success audit or proof row was added by the failed check. The same appointment `2ce87406-7140-4a41-a020-c6366337a909` was verified throughout. A dropped response body was recovered by an identical replay.

| Revision | Approval ID | Observed transition |
| --- | --- | --- |
| 1 | 152a16a7-8c8d-4b3e-8537-1bdb9e8b4119 | Pending, owner approved, providers blocked |
| 2 | 5d91f5b3-b92e-4ea6-ae0a-d0682e5c11d7 | Contact-only correction returned pending |
| 3 | 9ac56ac8-7551-44e0-b628-fa214cf39999 | Refresh at the same time returned pending |
| 4 | 4c6355df-70b6-479b-befc-23cdb6c47260 | Counteroffer changed the slot |
| 5 | e773d683-29ad-4492-91e7-efe63c1fa322 | Two competing amendments returned 200 and 409. Cancellation persisted across restart. |

A separate synthetic phone payload submitted directly to Core created `26589539-2f62-41a9-a8f1-e64dbcd3d975`. The desk found the exact ID in the queue. A signed external amendment advanced it to revision 2. Acting on the original card failed and returned the revised record. A Cedar record was inaccessible from Harbour.

The fixture-only positive used `d6cf42d6-623f-4553-b0c5-8a1bca4dfe4f` and approval `38ab03ff-b613-4b36-aead-ce3e33d14ac2`. SQL matched tenant, exact appointment, approval, property, agent, revision and 30-minute interval. Both role proofs, verified travel and the shorter expiry were checked. A replay remained simulated. Post-simulation correction and movement were blocked. A replay after cancellation returned 409. All successful and rejected desk responses tested retained `confirmed=false`.

## Boundaries

The dropped-reply check discards a successful HTTP body. It does not simulate every network failure. The phone test supplied the pinned normalized fixture directly, without running the separate voice adapter or Vapi. Browser sizes emulate phones on Linux. No physical phone, Windows, Docker, n8n, real CRM, calendar, listing service, booking, invite or live cancellation was tested. The positive test runs via the HTTP harness only. The Chromium sessions use the normal denial server.

The harness discards its cluster, generated keys and private process logs. Only fictional IDs and results are recorded here. No deployment or merge was performed.
