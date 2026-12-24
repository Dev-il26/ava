# Connected workspace | 24 December 2026 ET

**Pass for the targeted private review gate.** Synthetic inputs, actual PostgreSQL 17.12, Core HTTP 0.3.0 with explicit migration 003, three authenticated review sessions and headless Chromium 143.0.7499.0. Linux, Python 3.12.16, psycopg 3.3.10, FastAPI 0.141.1, Node 24.24.0, Playwright 1.62.1. C$0. See [pins, prerequisites and commands](README.md). The test used an existing Chromium executable via CHROMIUM_PATH.

The five examples below use Core’s synthetic test helpers. They exercise review behavior. They are not a replay of the Voice fixtures, previous demo or a combined acceptance run.

| Scenario | Observed | Boundary |
| --- | --- | --- |
| provider-block | Test setup alone approved a synthetic source and received HTTP 409 on confirmation. The Desk showed Reviewed · booking pending and Verification required. Full source unchanged. | The reviewer API cannot see the denial, proof status or approval ID. The verification warning is conservative. |
| correction | After approval and claim, a synthetic amendment changed home and time. Same review ID, review revision 3 to 4, booking revision 2, open, unassigned and needs review. Old Copy did not write. Old decision got 409. Later independent test cancellation closed the source, with no reopening control and 409 for a forced reopen. | Prior field values are unavailable. The UI flags the update and current values only. The workspace cannot amend or cancel. |
| manual-review-conflict | Both versions of a unit and conflicting intent were preserved. Concurrent Alice/Bob claims returned 200 and 409. A non-assignee resolve got 403. The winner referred the exception. Three history entries, no linked appointment or callback. | Voice ingestion itself is for the combined gate. |
| callback-only | Claim, reassign to Bob, resolve and reopen. Five history entries. Reopening cleared assignment and resolution. A subsequent ownership change invalidated Alice’s preview. Legacy callback snapshot unchanged. | No dialler, contact or automatic follow-up. |
| clean-fixture | Review of an ordinary open viewing was claimed, resolved and reopened. Full appointment snapshot unchanged. Three seeded viewing records remained. | Only review separation tested. No positive provider fixture, simulated confirmation or actual booking run. |

## Final focused run

```text
PASS unconfigured, wrong principal, cross-tenant credential, unmanaged session and origin guards
PASS observer read only, foreign read/write denial and injected identity/unknown fields
PASS concurrent claims 200/409, only assignee resolves, disputes visible and excluded from note
PASS callback claim, reassign, resolve, reopen, mobile focus, keyboard copy and stale owner denial
PASS source reset on same review, review revision 4 vs appointment 2, stale decision/copy and clipboard denial
PASS terminal denial, zero external page requests, empty storage, no credential markers · Chromium 143.0.7499.0
PASS unchanged source snapshots, disputed values, three appointments, zero proofs or confirmations
PASS log canaries, disposable cluster removed and fixed ports released
```

The eight lines are grouped checks from one command. The runner exited 0. UI reads and actions used real HTTP through the managed host. Both simultaneous claims used the same revision via two Chromium sessions. The desktop and narrow viewports were 1360×885, 390×844 and 320×720. Checks covered width, control height, keyboard activation and mobile queue focus. The page network check was scoped to managed contexts. Storage and credential checks sampled page requests, responses, markup and browser state. The log check scanned generated credentials and selected synthetic contact and listing markers in the temporary API and database logs. All observed workspace JSON responses carried confirmed=false. SQL found zero confirmation proofs and zero confirmed appointments in the seeded tenant.

An initial attempt required Fetch Metadata on every POST. Chromium supplied Origin but omitted that optional header on intercepted requests. The final host checks frame origin, exact POST Origin, session channel and application header, and rejects inconsistent Fetch Metadata when supplied. The final run passed after that correction.

The OS clipboard was replaced by an in-memory recorder in the tests only. Trusted Enter activation copied exactly the preview after reread. Synthetic clicks, a changed owner and a correction did not copy. A simulated clipboard denial cleared the preview. Real OS clipboard permission, headed browser, physical mobile, long session expiry, human identity verification outside the local supervisor, positive provider simulation, Voice integration and the complete v0.2 suite were not tested. No external CRM, calls, providers, Windows, deployment or production changes.
