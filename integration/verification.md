# AVA v0.3 | Combined private acceptance, 24 December 2026 ET

**Final bounded run passed all nine grouped checks, zero failed, zero skipped.** The [documented headless command](README.md) exited successfully on Linux x86-64 with Python 3.12.16, PostgreSQL 17.12, FastAPI 0.141.1, psycopg 3.3.10, Node 24.24.0, Playwright 1.62.1 and existing headless Chromium 143.0.7499.0 selected by CHROMIUM_PATH. Incremental spend C$0.

## Sanitized output

```text
PASS wrong source/tenant refused before admission, wrong hook 401, zero Core rows
PASS exception committed once, reply withheld from Voice, both alternatives preserved
PASS PG/API restart and SQLite reopen, fresh signature, identical bytes and ID, divergent 409 held locally
PASS Showing rendered both proposals, claimed, resolved, reopened; callback resolved, sources unchanged
Chromium 143.0.7499.0 managed JSON replies 43
PASS observer 403, foreign read/write 404, origin 403, unmanaged 401, browser credentials/storage absent
PASS same viewing and review, source r2 review r4 open, stale decision 409, stale Copy zero, current preview = one recorder write
PASS source snapshots stable outside explicit amendment, zero proofs, customer confirmed=false
PASS API metadata and API/PG canary scan clean (147 requests)
PASS owned cluster, SQLite stores and controller removed, fixed and session ports released
```

## What the checks established

- **Identity and delivery.** The actual ReviewHandoff refused the unauthorized fixture and a mismatched tenant before admission. A separate outbox with the wrong tenant hook was denied by Core. Neither tenant had any review or booking rows at that point. The competing-correction fixture was then accepted over real signed HTTP. The harness withheld the first successful receipt from Voice after commit. It stopped Core and PostgreSQL, restarted both against the same cluster, reopened the SQLite outbox and delivered identical bytes with a fresh signature. One original review ID returned with duplicate=true and one creation audit entry.
- **Diagnostic boundary.** A different proposed time under that event ID from a separate test outbox returned 409. Voice retained the divergent evidence locally as hold_conflict. The original Core detail stayed intact. The changed body does **not** reach the desk for reconciliation. This remains an operator diagnostic gap. No replacement ID, silent second review or second user queue was created.
- **Connected decisions.** The Alice browser matched the review ID and every rendered original/proposed pair for edit-a and edit-b, including the alternative matching the starting time. Claim, resolve as referred and reopen produced four entries including creation, ending open and unassigned. Voice also delivered a separate callback. Alice claimed and resolved its review as handled. Its legacy callback detail stayed unchanged. The harness compared both tenants' full source rows before and after these decisions.
- **Late correction.** The ordinary Voice adapter used view.json with callback set false in memory, then the unmodified correction.json. A test owner approved the original request. After the browser claimed and previewed revision 3, the harness explicitly authorized Voice staging against the existing booking revision and approval. The correction alone changed the listing and time, reset approval and cleared ownership. The same viewing and review survived. The old decision was denied and stale Copy cleared the draft with zero recorder writes. After refresh the five-line preview matched the independently constructed note and exactly one recorder write. The final database had one appointment, one callback, one manual exception, three reviews total and no proof or confirmed booking. Review actions did not alter appointment, customer, call, task, approval, event, callback, follow-up, source audit or proof rows.
- **Managed boundary.** A Cedar writer received 404 on the Harbour review read and decision. The observer had no action or preview controls. The host denied observer writes, a wrong-origin POST and a request outside a managed session. Browser checks covered managed origins, request headers, JSON responses, console errors, markup, cookies, local/session storage, IndexedDB and Cache Storage. All observed workspace JSON had confirmed=false. The API log used the expected metadata keys. API and PostgreSQL logs were scanned for generated credentials, collected signatures, sample contacts, listing markers, review IDs, source references and dispute content. These checks cover this run only.
- **Cleanup and provenance.** The successful run used one cluster, one normal Core at a time and three managed contexts. Temporary data was removed and fixed and session ports were available again. Before execution all 118 pinned files and modes matched Git. Voice subtree `250325c3dd53687ab6026602ed4cc21481f2b18b` and Showing subtree `33e186f925f6ea8287acdeb3cd4362ced49bf29b` were reused unchanged. Earlier harness development attempts stopped on a case-sensitive heading assertion and two late browser-audit timeouts. The final driver checks the underlying heading text, consumes denied response bodies and audits each context while active. Those attempts are excluded from the final result. Each attempt used its own disposable lab.

**Not run:** graphical benchmark, OS clipboard, actual CRM, human timing, old regression or standalone component suites, external authentication, physical devices, providers, live calls, Windows, deployment or production. Earlier viewing snapshots and provider evidence are unavailable to reviewers. Review status never authorizes a booking or travel.
