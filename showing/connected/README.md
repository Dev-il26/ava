# AVA-031-DESK | Integrity and manual transfer

Private Linux lab. All data is fictional. **Customer confirmed=false**. No booking, provider action, outreach or CRM write. The connected Desk requires migration **004**. The offline workspace is a separate earlier mock.

| Input | Exact pin |
| --- | --- |
| Tested Core parent | `7be3ecd17decef77285401c484a08a5811ad551f` |
| Frozen [contract](../../docs/Ava-Core-v0.3.1.md) and [OpenAPI](../../docs/Ava-Core-v0.3.1.openapi.json) | `208739c722ecf259cb42c1adca5e53e6b78546c9` |
| Showing source | `9eff08cf4279d34e64d6762ef8a41362c0580745` |
| Exact 40-file import on Core before the Desk delta | `925277dc104911751d07a370bb98ffef7fa58d82` |

## Reproduce

From the repository root use non-root Linux, Python 3.12 with the Core lock dependencies, Toronto timezone data, PostgreSQL 17 tools on PATH, Node 24, Playwright and compatible Chromium. Set CHROMIUM_PATH privately to an existing executable if necessary. No downloads. Leave loopback ports 56437 and 8000 free.

```sh
node showing/connected/guards.cjs
python -B showing/connected/lab.py
```

The first command exercises malformed and inconsistent messages locally. The second creates a new SCRAM cluster, applies bootstrap, 001, 002, 003 and 004 before starting the normal Core API. It uses synthetic signed HTTP inputs and four isolated browser sessions. Only the private test driver holds the source, owner and adjudicator privileges. It checks source invariants, log canaries and cleanup. See [verification.md](verification.md).

## Operator guide

- Choose an item in Open, Mine or Done. Refresh queue rereads the selection. A conflict shows **Conflicting information · review required** on that same item. Stop. No review, resolution, reopening, preview or copy is allowed. An attached trusted escalation handler can privately route the hold to a separate adjudicator. Otherwise ask the local supervisor to arrange adjudication. Do not pass source details through chat.
- Refresh after adjudication. A manual review needs a new reviewer decision. A previously held viewing needs a separate authorized source refresh or valid replacement revision for transfer. Neither clearance nor review creates an approval. Only the assignee can resolve. The terminal source rule still applies.
- **Preview note** is available for eligible open viewing work only. Check the selected row and the CURRENT REQUEST. The explicit unit can be unavailable, even when the listing name contains digits. SUPERSEDED history must never be used as current. Prior unavailable covers no grant, no snapshot and no eligible prior revision without revealing which applies.
- **Copy note** spends one preview. The browser checks the actual selected row, session, visible title, review and booking details and exact rendered note before and after a fresh check. A stale response, changed role or selection, denied clipboard or expired activation produces no automatic retry. Preview again. A last read cannot make an OS write atomic or recall text. There is no paste or send operation.

## Six-case headed rehearsal for Baku

On a private Linux desktop with a display and a graphical Chromium, run:

```sh
python -B showing/connected/lab.py --headed
```

Close the window to stop the disposable lab. This path seeds six Harbour examples for Alice and intentionally keeps clipboard writes in a page-local recorder. It does not exercise OS paste or measure time. The automated path covers the other roles. The headed rehearsal uses the manual escalation guidance, with no clearance or automatic supervisor action.

| Select | Check |
| --- | --- |
| DEMO-UNIT-4 | Current unit 4, Feb 4, 2032 at 10:30 am Toronto. SUPERSEDED unit 3, Feb 3 at 2 pm. |
| UNMAPPED-UNIT-99 | Unit unknown, history unavailable. Never infer 99. |
| Held showing | Listing and time withheld. Escalate through the trusted supervisor. |
| Held human review | No disputes, decisions or export. |
| Callback | Review actions only. No phone number or transfer. |
| Cancelled viewing under Done | No transfer or reopening. |

No graphical run, paired timing, OS clipboard acceptance or business benchmark is claimed. Count selection, verification, re-entry and corrections separately in any later authorized comparison.

## Integration handoff for AVA-031-GATE

Use the same tested Core with 004 and the exact Desk and Voice subtrees. Use one disposable cluster, one normal server on 127.0.0.1:8000 and individual credentials. Do not nest lab.py. Follow Core’s [grant and migration setup](../../docs/verification-v0.3.1.md). The tested Harbour grants are REVIEW_TRANSFER=alice,bob and REVIEW_HISTORY=alice with the tenant prefix. Cedar has neither. The supervisor must provision the authenticated principal. These fictional local credentials assume a trusted OS and supervisor.

1. From Node import `openSession` and `launch` from `showing/connected/host.cjs`. Supply `{business,reviewer,key,onEscalate}` from trusted server state only. The key is that individual's review credential. The optional callback receives only business, review_id, revision and generation in process. Use a private supervisor channel to an independently authorized adjudicator. Never log that message, pass adjudicator credentials into the host or clear on notification. Verify both fences under the separate identity. The callback is an integration hook, not a durable messaging service.
2. Use `await launch()`, one new context with serviceWorkers blocked per session, `await session.attach(context)` once, then a page at session.origin. Keep the returned faults array empty. Wait for .layout[aria-busy=false] plus expected row or hold content. The page only speaks POST /desk with a display position and session turn. Never navigate to an internal review ID or inject a role. See check.cjs for the test-only clipboard recorder. Close each context, browser and session in finally.
3. Correlate the original receipt privately. A new conflict must advance the same review without a second row. Test a stale draft or decision, generation changes, separate clearance and a fresh valid reviewer decision. Select rows by visible fictional scenario data. For held records use kind, receipt time and private harness correlation. The old v0.3 GET /items and legacy five-line export are intentionally absent.
4. Each session owns its list and selected record, rechecks Core identity, review revision, integrity, detail and ordered audit, and sends only the documented transfer preview and copy_check bodies to Core. The host retains the tag and compares the entire result. Review actions use the review revision. The separate booking revision applies to transfer only. Read and action responses require integrity. No fallback to legacy export, no free-text, dispute, contact, raw identifier or tag in the note.
5. The Desk rereads on interaction, with no push feed. Refresh to see changes made by another reviewer while idle. Session requests expire after 30 minutes. Close unattended windows. The browser session uses one managed context with a private host channel, exact loopback origin checks, no cookies and no durable application storage. The individual CLI host remains available with AVA_REVIEW_BUSINESS, AVA_REVIEW_PRINCIPAL and AVA_REVIEW_KEY supplied by the private supervisor only. Avoid arguments, logs and shell history. No remote user sign-in or production trust is implied.
