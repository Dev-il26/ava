# AVA Showing Desk v0.3

**Private, fictional lab only** · 23 December 2026 ET · Core 0.2.0 pinned to `010ec5395454150324f025ad10f5126d99a39c06`

The original v0.2 shell, listings, mock simulator, standalone page and tests remain here. The local lab adds a server adapter and a connected UI. It makes no real bookings. The customer-facing flag stays `confirmed=false` even when the fixture server reports a simulated confirmation.

## Run the combined lab

Use a clean LF checkout of this branch. If using just the source ZIP, extract its `showing/` beside `core/` and `docs/` from the pinned commit. All commands below start in the repository root.

Use a non-root Linux account with Bash, Python 3.12 and the packages in `core/requirements.lock`, PostgreSQL 17 tools on PATH, Node 22+, curl and OpenSSL. The harness does not install software. For browser checks make the Node package `playwright` and its Chromium available. Set `CHROMIUM_PATH` to an existing compatible browser executable if needed.

```bash
bash showing/tests/lab.sh
bash showing/tests/lab.sh --browser
bash showing/tests/lab.sh --interactive
```

Choose one command at a time. The first runs the integrated HTTP and SQL assertions. The second adds Chromium flows. The third opens a fresh normal-server lab for manual testing at [the local desk](http://127.0.0.1:8784/). Press Enter in its terminal to stop and discard it. The interactive mode has no positive provider fixtures.

The harness checks 26 Git blob hashes against the pinned application, migrations, test helpers, contract, OpenAPI and six fixture files. It requires free loopback ports 56434 for PostgreSQL, 8000 for Core and 8784 for Showing. It generates new keys and a private temporary SCRAM cluster. It runs bootstrap, 001 and 002. Default tests use the unmodified `app.main:app`. Only after those tests finish does it restart PostgreSQL and launch the separate `tests.fixture_api` process. Both sets of assertions make actual HTTP requests. Only the test oracle reads SQL. The bridge has no database password or SQL access. Shell exit stops these processes and removes only this temporary cluster.

## Handoff for the Core and voice engineers

For a combined test, start the disposable cluster and normal Core once. Do not nest lab launchers. With the same process-local synthetic keys and fixed ports as `showing/tests/lab.sh`, run the following from the root in a separate terminal or subprocess.

```bash
python showing/tests/pin.py
node showing/laboratory/build.js
cd showing/laboratory
unset PGPASSWORD AVA_DB_PASSWORD N8N_DB_PASSWORD CEDAR_OWNER CEDAR_HOOK
python -m uvicorn bridge:app --host 127.0.0.1 --port 8784 --no-access-log --no-proxy-headers
```

Only the bridge needs `HARBOUR_OWNER`, `HARBOUR_HOOK` and `AVA_DISPOSABLE_FIXTURES=yes`. Supply these through the parent process. Never enter them into the browser, command arguments or a checked-in file. Keep the trusted local host isolated. Host, origin, JSON and custom header checks limit browser access. This lab lacks individual login and assumes trusted local processes.

1. Submit a fictional Harbour inquiry via the voice adapter. Keep the exact appointment ID and approval ID from Core. In the desk use Reload queue or Find by appointment ID. Compare both IDs, revision, input revision, property/unit, agent and start against Core detail. A callback-only inquiry has no viewing card.
2. Approve and select Check providers. Normal Core must return 409 with both checks unconfigured. Verify the record remains approved, unverified and has no confirmation proof. Refresh approval rotates its ID at the same time. A counteroffer changes time and clears alternatives.
3. Send a full correction from the voice adapter while the old card remains open. Acting on that card must produce 409, reread the exact ID and require renewed approval. Never infer identity from queue position. Use Replace details only for an intentional full synthetic replacement. It uses all five form fields, only one slot and the next input revision. For voice-owned input sequences, submit the correction through voice so its counter stays synchronized.
4. Cancel and replay the original inquiry. Check the signed lookup, exact cancelled ID and absence from open work. The original event being recorded does not prove that a disputed payload matched. Reopen a closed record by UUID for inspection only.
5. For the included automated probe, use `python showing/tests/postgres.py default "$tmp/current.json"` in an empty test lab with the harness test environment. Then stop normal Core and restart PostgreSQL and the isolated fixture API. Run `python showing/tests/postgres.py fixture "$tmp/current.json"`. The temporary JSON contains only synthetic IDs, counters and status. The fixture probe verifies the prior cancellation plus a separate positive simulation. Do not enable this fixture server in any shared environment.

## How the integration behaves

- `laboratory/bridge.py` exposes a small desk API. It pins Harbour and loopback, signs synthetic requests and full amendments with exact bytes, and uses owner authorization only on server-to-server calls. It refuses arbitrary tenant, proof and provider fields. The browser never signs Core commands and cannot register providers.
- Queue and detail come from `GET /v1/harbour/queue` and `GET /v1/harbour/appointments/{id}`. The browser keeps a rendered selection and one intake retry intent in memory. It does not persist a competing database. Queue contains at most 100 open tasks. There is no pagination or automatic push. Explicit rereads and completed commands refresh the display.
- Before writing, the bridge rereads the selected appointment and binds the current approval by tenant, appointment, revision and exact start. It checks the submitted approval and both counters. Core locks and decides. The bridge reads again on success and after a conflict. Connection failures and server errors get one bounded retry with the same payload and event ID. Intake conflicts use signed reconciliation. Unresolved failures require review. No automatic rebasing or durable outbox.
- The desk never imports local mock approvals. Core owns verification. The lab owner limit is 30 minutes, each proof at most five minutes, with earlier expiry and slot start taking priority. The bundled positive fixture issues two-minute evidence. Refresh, counteroffer and contact-only edits rotate approval. There is no client proof cache. Current provider denial is displayed only against the matching revision. A closed record cannot be amended or revived.
- No live enrollment, upstream authentication, real reservation, notifications, cancellation propagation or production identity is implemented. The bridge is restricted to synthetic people and listings for writes. It can read other fictional Core records. Full v0.2 offline behavior remains separate.

## Original offline modes and teardown

```bash
sh showing/tests/run.sh /path/to/Ava-Core-v0.1.zip
node showing/tests/browser.js
```

The first command generates the original offline HTML and tests the v0.1-compatible mock. Omit the ZIP argument to skip the historical Python source comparison. Open `showing/AVA-Showings-v0.2.html` for offline mock and standalone, or `showing/standalone/AVA-Showings.html` for the standalone-only page. These simulated approvals and storage do not feed Core. Only the original standalone mode uses local storage for persistence.

For rollback, stop the disposable lab and switch back to the pinned Core branch. No Core file, persistent schema, workflow or production service was changed. See [verification](verification.md) for the exact test runs and limitations.
