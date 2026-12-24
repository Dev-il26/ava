# Showing workspace v0.4 | Private pilot preview

**Simulation only. All five people and requests are fictional. Customer confirmed=false throughout.**

Base Showing `a3077bce6309b67158b63986498331798324d590`. This checkpoint adds only this directory. It leaves the v0.3 Desk, standalone simulator, demo launcher, Core and Voice unchanged.

## Try it offline

Open `showing/workspace/index.html` from a local checkout with its sibling CSS and JS files. No build, server, credentials or install. Reload resets the examples. The page has no transport or persistent state. Jules and Team lead are placeholder roles. Ownership changes, handoffs and closure exist only in this tab. No phone, provider checks, bookings, messages or CRM writes occur.

Use **Open** for active work, **Mine** for Jules’s active subset and **Done** for concluded examples. The simulation result is kept under Done, where it can be cancelled. Selecting a row focuses the request. On narrow screens **Team queue** returns to that row. Keyboard users can Tab and activate buttons with Enter or Space.

| Fictional path | What to try | Decision |
| --- | --- | --- |
| correction | Compare the struck-through home and time with Unit 4 on Wednesday. Mark reviewed. | Starts **Needs your review** at revision 2. The previous review no longer applies. **Reviewed · booking pending** still needs checks. |
| provider-block | Open Jordan, already reviewed. Check fictional evidence, then assign verification to lead. | **Verification required**. Missing evidence leaves the task open. It does not imply the listing side refused entry. |
| callback-only | Take ownership of Casey, preview the parking note and mark the callback resolved. | **Callback requested** becomes **Callback resolved**. A human would handle the follow-up separately. No showing is created. |
| manual-review-conflict | Take ownership of Riley. Route to the lead or close without a showing. | **Needs clarification** stays open with the lead after routing. Closing creates no visit. Neither conflicting time is selected. |
| clean-fixture | Mark Avery reviewed, run fictional checks and cancel the simulated visit. | **Simulation only** then **Cancelled**, with no action to revive it. This is a scripted visual example, independent of the actual fixture server. |

## Note safety and integration boundary

**Preview note** displays a plain-text allowlist of the simulation warning, request type and fictional name, current topic or unit and Toronto time, revision when applicable, status, owner, context and next step or outcome. The previous slot, raw IDs, contacts, transcript and technical history are excluded. **Copy note** alone requests a clipboard write on trusted user activation. Where the browser denies access, the note remains selectable. Copying is optional and never changes queue state.

A change of item, filter, owner or workflow clears the draft. Before writing, the page rechecks the local generation, selected key, regenerated note and displayed text. A changed note requires another preview. These checks cover this tab only. They cannot detect another operator or recall text already copied.

## Required from the frozen review contract

These are information needs, not assumed field names, endpoints or permissions. Wait for the contract pin and map only documented capabilities through the trusted local backend. Keep owner credentials outside the browser.

| Concern | Needed semantics |
| --- | --- |
| Queue and detail | Stable scoped work identity and type, origin, optional linked appointment, current disposition, permitted display name, topic, current assignee and viewer, permitted actions, open/closed meaning, paging and count scope. Represent callback and review without requiring an appointment. |
| Freshness | A version covering all note-visible changes including owner and resolution, current input and booking revisions, current approval identity and expiry, stable linkage across edits, server time and stale/conflict behavior. |
| Review and changes | Sanitized reason, previous and current permitted home/unit, start, zone and duration, invalidation of previous decisions, competing inputs and whether a human must decide. No guessed slot or inferred linkage. |
| Verification | Distinct calendar, travel and listing decisions, freshness and applicability to this home, time and version, missing versus denied proof, simulation marker and customer confirmation flag. Fail closed on absent or contradictory evidence. |
| Work actions | Who may claim, route, review, close or resolve, valid outcomes, required reason, concurrency preconditions, retry/deduplication behavior and authoritative post-action read. Hide unsupported actions. |
| Note policy | Permitted copy fields, role limits, authoritative read semantics and how to compare a preview with current detail. Do not infer disclosure rights from a visible field. |

**Later connected gate.** Build a new preview from an authorized current detail read. On explicit copy, reread authoritative detail and compare identity, all versions, permission, approval, ownership, evidence freshness and permitted note content. On error, stale response, navigation or mismatch clear the note and require a fresh preview. Never retry clipboard writes in the background. If the browser loses activation during the read, require a fresh user gesture and revalidation or leave copying unavailable. A read cannot guarantee atomicity with an OS clipboard write. Do not advertise a stronger guarantee. No connected copy or mutation is implemented here.

## Focused verification | 24 December 2026 ET

From the repository root, with Node and Playwright already available, run the following. Set CHROMIUM_PATH to an existing compatible Chromium executable if necessary.

```sh
node showing/workspace/check.cjs
```

Passed on Linux, Node 24.24.0, Playwright 1.62.1 and headless Chromium 143.0.7499.0. Checked all five mock paths, both conflict outcomes, counts and filters, owner changes, current-only note text, explicit keyboard and pointer copy, ignored synthetic click, stale text rejection, denied clipboard, cancellation and reload. Checked layout widths 1360, 390 and 320 CSS pixels, button heights, mobile return focus, no page errors, no external page requests and empty local/session storage. The clipboard is a test double. No system clipboard, physical handset, screen reader, Core, Voice, PostgreSQL, provider, CRM or full demo run was tested here.
