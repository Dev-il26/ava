# Combined gate evidence | 24 December 2026 ET

**10 passed, 0 failed, 0 not run.** One disposable PostgreSQL instance and one appointment across all ten gates. Tested a local simulation only. No live approval or customer confirmation occurred. Incremental cost C$0.

Environment used Linux x86-64, Python 3.12.16, PostgreSQL 17.12, psycopg 3.3.10, FastAPI 0.141.1, Pydantic 2.13.4, Uvicorn 0.52.1, Node 24.24.0, Playwright 1.62.1 and Chromium 143.0.7499.0. The [pinned inputs and commands](README.md) and [84 SHA-256 hashes](sources.sha256) identify the run. Core came from the verified Git tree `cac9b7357a9d174f2ddc8faf648f5414a7717fd4`. Only the requested adapter subtrees were exported from the private repository. The adapters' 41 file contents matched their Git blob IDs.

| Gate | Observed acceptance result |
| --- | --- |
| 1 PASS | Chromium selected the Voice-created item in the actual Desk. The card, bridge, signed Voice read, Core detail and SQL matched on the appointment, approval and revision. |
| 2 PASS | The transport discarded the first committed HTTP reply. Reopening the SQLite queue and waiting until due produced the exact same body, a renewed signature and duplicate=true. One appointment, one initial receipt and one initial audit row. |
| 3 PASS | The Desk approved r1. A complete Voice correction changed the property and time on that ID. The old approval became superseded. The stale card received 409 with the r2 pending record. |
| 4 PASS | Two Voice workers branched from one durable checkpoint. A barrier released competing writes against r2. One HTTP 200 and one 409 produced only r3. The loser stayed disputed and idle. Either input 4 or 5 may win. |
| 5 PASS | The harness aged the r3 approval by 31 minutes in SQL. The Desk returned 409 for expiry. Refresh rotated the approval without moving the slot. A stale approve failed. A fresh r4 approval succeeded. |
| 6 PASS | Default Core returned provider_verification_required through the bridge, HTTP 409. Calendar and listing were both unconfigured. Neither proof nor confirmation audit was added. |
| 7 PASS | A separate fictional authority process read the same r4 row. One SQL proof matched tenant, appointment, approval, property, realtor, 30-minute interval, expiry, both decisions and travel. Chromium displayed Simulation only. Voice returned manual_review. Customer confirmed remained false. Voice and Desk held subsequent edits. |
| 8 PASS | The Desk cancelled the simulated viewing. After real PostgreSQL and API restart and reopening Voice, the current record and nine history entries matched. Replaying the successful confirmation and original intake each returned 409. Signed reconciliation read cancelled. Chromium showed a closed card with no write controls. |
| 9 PASS | The same standalone callback ID and pending_review survived restart and another delivery. SQL found no linked viewing. A combined callback and viewing stayed local in review. |
| 10 PASS | Foreign owner and signed reads and writes returned 401 or 404 in normal, fixture and restarted phases. Runtime row policies hid foreign data. The Desk denied tenant override and foreign origin. Matching callback and event IDs across tenants produced distinct records. |

## Sanitized final run

Full UUIDs were compared in memory. The log labels use the first 12 hex characters of SHA-256 of each fictional UUID. No payload, contact details, headers, credentials, transcripts, raw server logs or databases are retained here.

```text
READY 84 source files verified | PostgreSQL 17.12 | Python 3.12.16 | OpenAPI matched
PASS 02 [normal] discarded reply, exact body, fresh signature, duplicate=true, one appointment A=fb9c493c164f
PASS 01 [normal] Chromium 143.0.7499.0 queue and rendered card matched Voice, Desk, Core and SQL A=fb9c493c164f r1 approval=e450540232bd
PASS 03 [normal] approved r1 -> r2 input 3 same A, changed property/time, superseded approval, stale card 409, new approval=8943679d98fb
PASS 04 [normal] simultaneous full Voice amendments at r2: 200 + 409, loser held for review, one r3 input 5 approval=12c946bc6ca0
PASS 05 [normal] aged owner decision blocked 409, refresh same time r4 approval=aa34fbffb3fc, new owner approval
PASS 06 [normal] Desk HTTP 409, both provider roles unconfigured, no proof or confirmation audit
CHECKPOINT callback queued, combined intent held locally, waiting for restart
PASS 07 [fixture] r4 approval=aa34fbffb3fc two matching proofs + travel, simulation only in Chromium, confirmed=false, later correction held
PASS 08 [normal] A=fb9c493c164f r4 cancelled survived API + PostgreSQL restart, stale confirmation and intake 409, signed reread cancelled, 9 audit rows unchanged
PASS 09 [normal] callback=ba1f0c92da4c pending_review persisted after reopening Voice and restarting PG/API, no linked appointment, mixed request review only
PASS 10 [normal] tenant read/write probes 401/404, Desk tenant override 422 and origin 403, runtime RLS isolated, callback IDs distinct across normal/fixture/restart
COMPLETE 10/10 | children stopped and disposable lab removed
```

## Limits and handoff

The lab sent a synthetic tool-call envelope over real local HTTP. Lost reply means withholding a successful response from the worker. Expiry was accelerated through the single documented timestamp adjustment. Owner requests used synthetic tenant tokens. Chromium checked the initial, simulated and cancelled states. The harness sent mutations through the actual Desk backend. No live credentials or external booking, delivery or cancellation occurred.

Voice should keep combined requests and post-simulation corrections in review. Showing should continue rereading the approval after any correction, conflict or refresh. A signed lookup of a recorded event is not proof that disputed content was accepted. The current safety barrier against real confirmation remains required.

There was no blocking component defect and no component patch. No Windows, WSL, Docker, n8n, production deployment, real provider identity, physical phone or performance test was included.
