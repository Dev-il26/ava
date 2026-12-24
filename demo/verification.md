# AVA v0.2 demo candidate | 24 December 2026 ET

**Isolated Linux evidence.** Five Voice case files, an unchanged ten-gate combined regression and separate launcher lifecycle tests. No live provider or physical device result is implied. Incremental service cost C$0.

## What ran

The [commands and pins](README.md) use Core 010ec53, Voice 543ca0f, Showing a3077bc and combined d9ec772. The existing harness and component source bytes were unchanged. The lab consumed raw private connector exports after hash validation, including the actual five Voice case files at f030d42. The operator ordering was read from the separate walkthrough at 0a1a21c. Its three file hashes are [recorded here](walkthrough.sha256). No fixture, transcript, presentation or generated page is copied into this branch.

Linux x86-64, Python 3.12.16, PostgreSQL 17.12, FastAPI 0.141.1, psycopg 3.3.10, Node 24.24.0, Playwright 1.62.1, headless Chromium 143.0.7499.0. The Linux image lacked its previous browser executable. A temporary copy of the packaged Chromium test binary from @sparticuz/chromium 143.0.4 was used outside the repository. Its SHA-256 was `52bfc7e573cc3d0f1647ef4c10e646c47ae7bf5f9a7e8c0f7832abd961fb5c0c`. No package download is part of launch.

The test environment supplied absolute paths for the prepared Python interpreter, PostgreSQL tools, browser, and pinned exports. From the branch root the checks were run as follows.

```bash
set -euo pipefail
export PATH="$PG_BIN:$PATH"
export CHROMIUM_PATH="$HEADLESS_CHROMIUM"
export AVA_PINNED_EXPORT="$PINNED_EXPORT"
export AVA_DEMO_FIXTURES="$VOICE_FIXTURES"
"$CORE_PYTHON" -B integration/run.py
"$CORE_PYTHON" -B demo/verify.py
```

The [unchanged harness](../integration/run.py) checked its 84 content hashes, 26 Showing blob references and live OpenAPI equality. The launcher imports that runner's Lab class, extraction, loopback transport, process handling and database utilities. Its additional startup logic enables immediate reset after a TCP close, supplies the browser guard and creates the per-run Voice store. Only the disposable copy assembles the Desk page.

## Combined regression

```text
READY 84 source files verified | PostgreSQL 17.12 | Python 3.12.16 | OpenAPI matched
PASS 02 [normal] discarded reply, exact body, fresh signature, duplicate=true, one appointment A=7cd508c80358
PASS 01 [normal] Chromium 143.0.7499.0 queue and rendered card matched Voice, Desk, Core and SQL A=7cd508c80358 r1 approval=e5a84fa7452e
PASS 03 [normal] approved r1 -> r2 input 3 same A, changed property/time, superseded approval, stale card 409, new approval=63e2752f81ee
PASS 04 [normal] simultaneous full Voice amendments at r2: 200 + 409, loser held for review, one r3 input 5 approval=2c8d93daa43b
PASS 05 [normal] aged owner decision blocked 409, refresh same time r4 approval=2f1929e46342, new owner approval
PASS 06 [normal] Desk HTTP 409, both provider roles unconfigured, no proof or confirmation audit
CHECKPOINT callback queued, combined intent held locally, waiting for restart
PASS 07 [fixture] r4 approval=2f1929e46342 two matching proofs + travel, simulation only in Chromium, confirmed=false, later correction held
PASS 08 [normal] A=7cd508c80358 r4 cancelled survived API + PostgreSQL restart, stale confirmation and intake 409, signed reread cancelled, 9 audit rows unchanged
PASS 09 [normal] callback=63932a259e94 pending_review persisted after reopening Voice and restarting PG/API, no linked appointment, mixed request review only
PASS 10 [normal] tenant read/write probes 401/404, Desk tenant override 422 and origin 403, runtime RLS isolated, callback IDs distinct across normal/fixture/restart
COMPLETE 10/10 | children stopped and disposable lab removed
```

## Launcher checks

```text
PASS launch 1 empty normal, Chromium 143.0.7499.0
PASS modified fixture rejected before writes
PASS correction via file, new approval, previous card denied, second scenario refused
PASS new run, old directory removed, stale Chromium cancel and create denied 409, no writes
PASS manual-review-conflict: same revision disputed, original mixed intent preserved, zero calls or writes
PASS provider-block default 409 in Desk and browser, zero proofs
PASS shutdown 1 released all ports, discarded lab and browser, second shutdown harmless
PASS launch 2 fresh browser, zero events, no previous queue
PASS clean-fixture stepped: two proofs + travel, simulation only, confirmed=false, same ID cancelled after PG + API restart
PASS callback-only pending review persisted across PG/API/Voice reopen, no viewing
PASS shutdown 2 released all ports, no run data retained
PASS occupied PG listener refused and left untouched
PASS barrier race Desk confirm=409, signed Voice amendment=200, one transition, confirmed=false
PASS final cleanup
```

The race is an additional isolated test, never an operator command. The [test](verify.py) releases a real signed amendment and Desk confirmation against the same approved revision. It checks one HTTP 200, one 409, one appointment, one winning audit transition and either zero proof rows for an amendment or one for a simulated confirmation. Only the outcome printed above was observed in this run. Changed-content replay already has dedicated coverage in the pinned Core test_same_event_different_content_and_call_collision and Voice pg_v02.py scenario. The standalone adapter launcher was not run here.

The [browser checks](browser.cjs) reject other web origins, authorization, signature, timestamp or cookie headers in managed page requests. They check page markup for known credential markers, empty cookies and browser storage, and the returned status, ID, approval and revision. The provider-block button uses the Voice file's fixed correlation UUID for its real outgoing Desk request. Playwright supplies that UUID in place of the page's random one and does not fabricate responses. The [old-tab test](stale.cjs) keeps an independent browser context open across reset to try both a stale action and a new intake. The guard rejects both before forwarding to the bridge.

## Walkthrough order rehearsal

The operator sequence from the README was exercised in headless mode using the same controls. Each scenario began with empty database counts and a distinct run ID. The current result was checked after every step.

```text
PASS provider-block pending_approval / approved / approved confirmed=false
PASS correction pending_approval / approved / pending_approval confirmed=false
PASS manual-review-conflict revision_conflict confirmed=false
PASS callback-only pending_review confirmed=false
PASS clean-fixture pending_approval / approved / simulation_only / cancelled confirmed=false
PASS five fresh contexts in walkthrough order, normal API after every step
```

## Boundaries and next step

The Linux rehearsal passed 5/5 scenarios with zero failed and zero skipped. The combined regression passed 10/10. The checks used raw pinned exports and headless Chromium. The local Git object loading path, a visible desktop and a human presentation with the separate cards and script were not exercised. Browser observations cover the managed session. Use only synthetic inputs while the dated slots are in the future.

Baku can now rehearse privately on a Linux desktop with the same inputs and --headed, keeping operator output off the shared screen. Architecture review remains pending. No Windows, phone, live Vapi, n8n, calendar, listing service, customer traffic, merge or deployment was part of this run.
