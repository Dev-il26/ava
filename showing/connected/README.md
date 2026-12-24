# Showing v0.4 | Connected private review workspace

**Synthetic Linux lab only. Customer confirmed=false.** The workspace operates on Core reviews. It has no source mutations, provider client, CRM integration, booking, calling or messaging controls. The separate offline example in ../workspace remains unchanged.

| Input | Exact commit |
| --- | --- |
| Parent Core implementation, including migration 003 | `66dbe3efe370ffd079aca56c4d45282f5fb03c47` |
| Frozen [contract](../../docs/Ava-Core-v0.3-review.md) and [OpenAPI](../../docs/Ava-Core-v0.3-review.openapi.json) | `76d16ee55acb7522507afad9d1036a0188bcfcad` |
| Imported Showing tree including the five preview files | `bada11727678004682eaa45758f2766f8fc637f7` |
| Underlying Showing Desk | `a3077bce6309b67158b63986498331798324d590` |

## Reproduce the targeted check

From the branch root on non-root Linux, use a Python 3.12 environment with the existing Core lock dependencies, timezone data, PostgreSQL 17 tools on PATH, Node 24, Playwright and compatible Chromium. Set CHROMIUM_PATH to an existing browser executable if needed. No downloads or services beyond loopback are required.

```sh
python -B showing/connected/lab.py
```

Leave 127.0.0.1 ports 56437 and 8000 free. The runner uses Core’s disposable lab helpers, a new SCRAM cluster, bootstrap and migrations 001, 002, **003** in order, the normal Core HTTP API, synthetic inputs and three isolated managed browser contexts. Only the test driver uses the existing test helpers to seed and change sources. No owner token goes to the workspace. Each backend listens on a fresh loopback port. The runner releases the fixed ports and removes its database on normal completion. Never point this at an existing database. See [verification.md](verification.md).

## Core combined gate

Use one isolated PostgreSQL cluster and one normal Core on loopback port 8000. Apply 003 after 002 with the disposable administrator before starting Core. Use the private credential setup from the [Core verification guide](../../docs/verification-v0.3-review.md). Keep test intake and owner capabilities in the separate harness. Do not run lab.py inside the combined gate.

1. Import `openSession` and `launch` from `showing/connected/host.cjs` in the trusted Node supervisor. Pass `{business,reviewer,key}` from its authenticated individual principal. Supply exactly one matching tenant review key per session. Use Alice, Bob or observer in lowercase. The process authenticates to Core before opening the session. An unset, mismatched or foreign key fails closed.
2. Use `await launch()`, then `browser.newContext({serviceWorkers:'block'})`, `await session.attach(context)` **once**, then a new page and `page.goto(session.origin)`. Keep the returned faults array empty. Wait for `.layout[aria-busy=false]` and the expected reviewer and row. Never inject credentials into page code. Use separate sessions and contexts per principal. Close contexts, browser and sessions in finally. See check.cjs for the working pattern. Its stdin protocol belongs to lab.py only.
3. Feed the combined cases through the authorized source adapter. Correlate private test IDs on the server. Check the queue, selected review detail and history, source invariants and customer flag. Do not match a person by row number or assume identity from a call ID. A rejected or held intake may have no review. No Voice adapter is invoked by this downstream check.

For an individual managed desktop session, an authorized local supervisor can start `node showing/connected/host.cjs` with AVA_REVIEW_BUSINESS, AVA_REVIEW_PRINCIPAL and AVA_REVIEW_KEY privately provisioned for that person only. It also needs a graphical Chromium and display. Do not place credentials in arguments, URLs, screenshots or shell history. Close the window to end that session. A regular tab cannot open the private workspace. This headed path is untested.

## Trust boundary and decisions

The authenticated principal comes from the trusted launcher and Core’s individual credential. This assumes a trusted OS user, local processes and a private supervised window. There is no public sign-in, identity provider or protection against a compromised host. One managed context per session. The host uses a separate random channel secret held in Node only. It forwards actual HTTP over loopback and fulfills the managed page requests with the real responses. It never sends channel or Core credentials to Chromium. The browser receives no cookies or durable application state. The 30-minute local channel limit is independent of booking approval TTLs. Close the window when leaving. A visible page is not a screen lock.

The host pins tenant, origin, principal and role. It checks frame origin for data, exact Host and POST Origin, optional fetch metadata when present and a custom workspace header, rejects extra decision fields and client identity claims, and never follows redirects to Core. Page responses use no-store and an origin-restricted CSP. Only the review queue, metrics, detail, audit and actions go to Core. The signed exception intake belongs to Voice.

- **Open**, **Mine** and **Done** filter the same list. Counts come from metrics and are checked against the queue. Refresh rereads the list. Selecting a row checks detail against the list and latest audit. Views can age between reads. There is no push subscription.
- Alice and Bob can claim or reassign. Core decides whether a target is enabled. Only the assignee can resolve as handled, referred or duplicate. Reopen clears resolution and ownership. A terminal source stays closed. The observer has no decision, note or callback-number control. No review action changes the underlying booking or callback.
- Decisions use review_id and expected_revision from the review. The source revision is display-only. On a conflict, lost response or inconsistent read, the workspace clears the view. Refresh before acting again. There is no automatic replay.
- Reviewers see current source data only. The UI highlights source updates and shows both sides of explicit disputes. No previous viewing snapshot, provider proof, travel or approval record is available here. A historical confirmed source would display **Simulation only**. The UI never tells a customer to travel.
- The note contains fixed status and reason phrases, review revision, permitted assignee role, time and next step. Free text, contact data, dispute values, listing references and raw IDs are excluded. Preview and trusted Copy independently reread the queue principal, detail and audit. The second read must match the original selection, permissions, revision, data and visible text. A changed draft is discarded. No clipboard call occurs on preview, navigation or programmatic click. The browser may deny clipboard access or expire activation while waiting. A successful read and an OS clipboard write cannot be atomic. A later change cannot recall a copied note.
