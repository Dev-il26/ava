# Operator sheet | Showing Desk v0.3

**SIMULATION ONLY · Customer `confirmed=false` throughout · Operator view, keep off the audience screen**

[Timed script](README.md) · [Owner cards](owner-cards.html) · [Combined acceptance evidence](https://github.com/Dev-il26/ava/blob/d9ec7727020d33bfbbc4c1034e6e0c1e81b432e1/integration/verification.md)

## Keep this in view

| Card | Control or cue | What must be true |
| --- | --- | --- |
| 2 · `provider-block` | **Approve** → **Check providers** | Missing proof blocks the visit. Hold the warning before rereading. |
| 3 · `correction` | **Approve** → Voice edit → **Reread detail** | Same appointment, new revision and approval, back to pending. |
| 4 · `manual-review-conflict` | Check Voice privately | A person must resolve the disputed input. No automatic retry. |
| 5 · `callback-only` | Check Core privately | Same pending callback after restart. No linked viewing. |
| 6 · `clean-fixture` | **Approve** → **Check providers** → **Cancel** | Fictional server only. **Simulation only** then **Cancelled**. |

If you cannot verify a cue, use the fallback in the script. **Never log a narrated outcome as observed.**

## Before the owner joins

- [ ] Use Core's separate isolated Linux demo launcher and Voice's matching scenario set. Confirm the pins below. This folder contains presentation material only. No launcher switches, fixture commands or new UI are assumed.
- [ ] Rehearse once with the operator. Identify which conflict variant Voice supplies. Establish who makes each mutation. If the runner drives a step, observe and reread it. Never make the same change twice.
- [ ] Use a fresh disposable run and browser context. Verify the initial queue and callback baseline before intake. Confirm the connected tab says **Core lab**, **Local · Fictional only** and **Core v0.2**. Keep **Standalone** and **Core mock** out of the connected demonstration.
- [ ] Use a private operator view for the launcher, Voice and Core results. Keep credentials, raw logs, developer tools, UUIDs and history off the shared display. If a safe crop is impractical, present the cards and narrate verified results. Each card is editorial, never evidence.
- [ ] Stage normal-server examples before the separate fictional provider phase. Use the launcher's actual order if different. Do not switch providers yourself, reuse one scenario's appointment for another or run nested component launchers. Pause the presentation clock for setup and restarts.
- [ ] Use only fictional information. No external services, messages, calls or calendar writes. Ensure customer results always carry `confirmed=false`. If true, missing or uncertain, stop the walkthrough and report the discrepancy.

## Find the right record every time

1. Have Voice run the named intake. Note the **current run's** appointment ID, approval ID, revision, property/unit, realtor and time privately. Do not reuse IDs from an earlier run. A callback ID is never a viewing ID.
2. In **Core lab**, click **Reload queue**. Select the matching row under **Open requests**. Reload may retain the old selection. For certainty, expand **Find by appointment ID**, enter the full appointment UUID and choose **Read appointment**. This also works for closed records. The queue lists up to 100 open tasks.
3. Match the card's exact appointment ID to the Voice and Core result. Verify property, buyer, realtor, time in ET and **Revision**. Open **Current approval and history** privately for the current approval ID, history and `"confirmed": false`. Collapse it before presenting. **Input** is the source edit counter and may differ from **Revision**.
4. Use **Reread detail** after a separate writer acts. There is no live push. Recheck the identifiers before the next decision. When an outcome is transient, inspect the warning before rereading. On missing or conflicting evidence, leave the item unverified.

**Avoid look-alikes.** **Create lab request** creates a separate desk intake. **Replay intake** repeats the last desk-created intake in this page, never a Voice submission. **Replace details** writes the entire form and discards other choices. **Counteroffer** moves the requested time. **Refresh approval** starts a new approval round at the same time. None of these stands in for a Voice correction or a simple reread.

## Exact action and evidence cues

### 1 · `provider-block` | Normal server

- [ ] Open the fresh Voice card showing **Awaiting approval**. **Approve** changes it to **Approved · unverified**. Observe the owner expiry. **Check providers** attempts the guarded confirmation. There is no further confirm button.
- [ ] With both authorities unconfigured, expect **409 · Provider verification required. No booking.** and **Unverified · Calendar and travel: unconfigured · Listing: unconfigured**. The card stays **Approved · unverified**. The warning belongs to this response and may disappear on reread.
- [ ] Verify the bridge's `provider_verification_required`, both check states, unchanged approval and revision, and no new confirmation history or proof in Core evidence. An unconfigured source means evidence is unavailable. It does not mean a seller rejected the request. A generic 409 alone is insufficient.

### 2 · `correction` | Normal server

- [ ] Open a different Voice-created request. Capture the original details and approval ID, click **Approve**, then have Voice apply the agreed full correction against this approved revision. Leave the older card visible until the operator confirms the change.
- [ ] Choose **Reread detail**. Expect the same appointment, corrected fields, **Revision** advanced by one, newer **Input**, a new approval ID, **Awaiting approval**, and **Approve** available again. **Check providers** should be gone. Never carry earlier proof forward. Historical approval is not current authorization.
- [ ] If an older action already returned **409 · Stale revision. Review before retrying.**, read the returned current record. Do not deliberately submit another stale action. If nothing changed, hold for review. A changed appointment ID fails this scenario.

### 3 · `manual-review-conflict` | Use the supplied variant

| Variant | What the presenter can show | Private evidence and operator decision |
| --- | --- | --- |
| Mixed callback and viewing | Card 4. No new viewing should appear for the mixed intent. | Voice holds the item in `review`. No independent callback or appointment is created by this held input. Clarify intent with the buyer before choosing a route. |
| Correction after a simulated confirmation | Use the isolated fixture phase for this variant. The existing card stays **Simulation only**. | Verify the later edit is held for review, with the same appointment, revision and time. No automatic cancel, move or replacement. Have a human reconcile it. |
| Two edits from the same revision | After **Reread detail**, show only the accepted change. The desk has no comparison panel. | Look for one 200, one 409 and exactly one revision advance. The losing edit stays disputed in Voice. A person must verify intent before any fresh correction. The winner is not predetermined. |

**No manual-review inbox exists in this desk.** Do not invent a button, toast or queue row. A review flag in Voice is distinct from a declined request. The owner controls **Decline** and **Cancel** change the record and are inappropriate for parking a dispute.

### 4 · `callback-only` | Normal server

- [ ] Have Voice submit the standalone callback. **Reload queue** should show no new viewing attributable to it. Other requests can remain visible. Show card 5.
- [ ] Require positive evidence from the operator's trusted Core output. Match the callback ID, `pending_review` and `confirmed=false`. Confirm no appointment link for this call. Core exposes owner reads at `GET /v1/{business}/callbacks` and `GET /v1/{business}/callbacks/{callback_id}`. The browser has no such screen. Keep owner credentials server-side.
- [ ] After a **restart of the same disposable store**, verify the same callback ID is still pending, with no linked viewing. If this evidence is missing, mark durability unverified. An empty viewing queue cannot prove persistence. No call has been placed.

### 5 · `clean-fixture` | Isolated fictional provider phase only

- [ ] Open the fresh intake. Confirm the launcher identifies the isolated provider process before **Check providers**. Choose **Approve** once. Expect **Awaiting approval** → **Approved · unverified**. Click **Check providers** once. The server evaluates calendar availability and travel plus listing permission. Never inject proof through a browser.
- [ ] On success, expect **Simulation only**, **No real showing is confirmed.**, **Reread detail** and **Cancel**. The item drops from open work. Verify the operator record binds both proofs to this tenant, appointment, approval, property/unit, realtor, 30-minute interval and revision. Internal `status=confirmed` is simulation only. Voice can return `manual_review`. The customer flag stays false.
- [ ] Click **Cancel** once in the fictional scenario. Expect **Cancelled** and only **Reread detail** among the card's action buttons. Use ID lookup if the item left the queue. Verify closed state and no reopening in the operator evidence. No external reservation was made or cancelled.

## Recovery and handoff

| Situation | Decision |
| --- | --- |
| Expired owner approval | Stop promising progress. For an approved future slot, **Refresh approval** rotates the approval ID, increments revision, retains the time and returns **Awaiting approval**. Recheck details and approve again only with operator agreement. The lab owner limit is 30 minutes and each proof lasts at most five minutes. Earlier expiry wins. |
| Missing proof in the positive example | Keep the item unverified. Check the isolated server phase privately. Do not claim success, switch to a mock or bypass the failure. |
| Wrong row, **Queue unavailable**, unexpected result or unavailable launcher step | Pause writes. **Reload queue** and use exact ID lookup. If unresolved, use the script's fallback and mark that step blocked or not run. Never recreate the request to hide a failure. |
| Old tab after reset | Discard the old context. Start fresh on the run-specific URL. No stale action may be treated as success. A reset creates an empty store, unlike a restart. |

### Record the candidate result

Use **observed**, **blocked** or **not run** for each scenario. Attach only the launcher's sanitized references. Verify matching full IDs privately, then record aliases or digest tags. Keep failure reasons, revision changes and server mode alongside the result. Do not retain raw identities, headers or database files.

| Check | Run 1 | Run 2 |
| --- | --- | --- |
| Clean launch, correct pins, no remaining data, no browser credentials | Not run | Not run |
| `provider-block` · both checks missing, 409, no booking | Not run | Not run |
| `correction` · same appointment, new approval and pending state | Not run | Not run |
| `manual-review-conflict` · record actual variant and hold reason | Not run | Not run |
| `callback-only` · same pending callback after restart, no appointment | Not run | Not run |
| `clean-fixture` · fictional proof, false customer flag, cancellation | Not run | Not run |
| All customer flags false, operator shutdown and clean reset | Not run | Not run |

Use the launcher to discard **only** its private run data. Start the second run in a fresh browser context. Stop after recording any failed safety check. The older combined 10/10 is historical evidence, never a substitute for these two candidate runs.

## Source and scope

- [Showing v0.3 UI](../showing/laboratory/ui.js), [label substitutions](../showing/laboratory/build.js) and [bridge](../showing/laboratory/bridge.py) frozen at `a3077bce6309b67158b63986498331798324d590`.
- [Core contract](../docs/Ava-Core-v0.2-Contract.md) frozen at `010ec5395454150324f025ad10f5126d99a39c06`.
- [Voice review behaviour](https://github.com/Dev-il26/ava/blob/543ca0ffc9ead540392c8cf146e7729d78dd9a9c/voice/README.md) and [combined run](https://github.com/Dev-il26/ava/blob/d9ec7727020d33bfbbc4c1034e6e0c1e81b432e1/integration/verification.md) are references. The prior combined run used one viewing through four revisions and a separate callback. It did not demonstrate five independently launched scenarios.

Only the separate narrative cards were rendered for this handoff. The frozen application was reviewed from source. No new candidate run, UI capture, fixture, component change or live interaction is represented by these materials.
