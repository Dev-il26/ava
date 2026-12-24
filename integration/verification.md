# AVA-031-GATE | Private combined v0.3.1

**Core integrator · December 24, 2026 ET · TESTED, awaiting Baku acceptance.** One bounded run exited 0. Nine grouped checks passed, zero failed, zero skipped. Synthetic data only. C$0. No changes to existing components, branches, main or installations.

## Provenance

Branch `feature/combined-v0.3.1-test` has one parent, the exact Core below. Read private main rules and version register through the connector, rechecked at `2c728a956f11abf763a61875b69d3cadae8d4014`. No merge. Both downstream branch heads were checked. Desk has an intermediate import commit on Core.

| Input | Commit | Git tree |
| --- | --- | --- |
| [Core](../core/) | `7be3ecd17decef77285401c484a08a5811ad551f` | Base root `754a213ede23b39e33ccbbcd76b1b50a924eca74` |
| [Contract](../docs/Ava-Core-v0.3.1.md) | `208739c722ecf259cb42c1adca5e53e6b78546c9` | Parent of Core |
| [Voice](../voice/INTEGRITY-v0.3.1.md) | `b24ab49474d16b39ad86dc9d9c087d55985f8cc3` | voice/ `51c1b1e20e33923938214ec60c3b8f9b1864cc8f` |
| [Desk](../showing/connected/verification.md) | `0fc363ca40a891cc6c56e5a9b7ae8c5300539dd5` | showing/ `a3aa0a482a435eca49c4b292d9068fa923741e05` |

Compared all 131 input paths, blob IDs and modes with the pinned trees. The only additions over Core are 25 Voice files, 42 Showing files and four integration files. [Source hashes](sources.sha256) exclude integration. The harness verifies them before starting. Previous component suite totals belong to their respective reports and are excluded here.

## Reproduce

From the combined root on non-root Linux with free loopback ports 56437 and 8000, assertions on, Toronto timezone data and a clock before the fictional February 2032 dates. Use existing Core lock dependencies, PG17 tools on PATH, Node with Playwright and compatible local Chromium. This run used Python 3.12.16, PostgreSQL 17.12, psycopg 3.3.10, FastAPI 0.141.1, Node 24.24.0, Playwright 1.62.1 and CHROMIUM_PATH pointing to an existing headless executable.

```sh
set -e
sha256sum --check --quiet integration/sources.sha256
node --check integration/desk.cjs
python -B integration/gate.py
```

[Controller](gate.py) uses Voice's Gate transport helper and real IntegrityHandoff, Core's test client and PG/API context managers. [Browser driver](desk.cjs) uses Showing's openSession, broker and launch. Neither standalone suite runs. Fresh random secrets, one temporary SCRAM cluster, bootstrap then 001 through 004 before normal Core startup, same cluster on restart. Only individual reviewer credentials enter the trusted Node process. Escalations return via a private pipe. The Python controller explicitly adjudicates under a separate credential. No adjudication key reaches the Desk.

## Captured checkpoints

```text
PASS PG17 migration 004 after 003, lost receipt, identical bytes with fresh signature, same review
PASS lost digest notice, PG/API restart, outbox reopen, same hold, foreign binding/read/clear and reviewer clear denied
PASS Desk held twice, private escalations match both generations, stale clear 409, replays leave generation 2 held
PASS retain original only, restored disputes, separate refreshed Alice claim and referral, zero domain writes
PASS signed correction same IDs, stale copy refused, Alice current and superseded, Bob current only, tag isolation
PASS held draft refused, approval and transfer still locked after clear, source snapshots stable, no proof or confirmation
PASS Chromium 143.0.7499.0, 42 managed replies confirmed=false, role/tenant/origin and privacy checks
PASS 198 API metadata records, no 5xx, API/PG log canaries absent
PASS temporary cluster and outbox removed, fixed and session ports released
```

- Voice's delivery shim discarded two successful HTTP replies after commit. The original retry recovered the existing receipt before the first digest notice. PostgreSQL and the API restarted after that notice. Reopening SQLite and retrying the notice preserved generation 1. Both private Desk escalation signals matched the same review, revision and generation. The first clear and replayed first notice could not remove generation 2. Exact original replay returned duplicate. No divergent payload was sent as a new review.
- The held item withheld disputes, contact, listing and time. Desk blocked actions and transfer. Retaining the original restored the accepted values and left the manual item open. The refreshed Alice session separately claimed and referred it. The audit recorded adjudicator, Alice and Alice for those last three revisions. Both tenants had empty source tables at this point.
- A separate synthetic viewing came through the signed Core fixture client. One explicit signed amendment kept both IDs. Alice copied current unit 4 and its Toronto time with unit 3 and its prior time explicitly superseded. Bob copied only current details with prior unavailable. Each permitted write matched the preview. Stale and held clicks added zero writes. A divergent amendment put that viewing on hold. After adjudication it stayed pending with approval and transfer locked until a separate source refresh or correction. No additional source refresh was performed.
- Compared ten source tables per tenant around the intentional setup and correction. Final state was one manual review, one viewing review, one pending appointment, no confirmation checks and no confirmed appointments. The separate viewing never bound to the manual receipt. Browser checks covered four managed sessions, role and origin denials, cross-tenant isolation, request and reply markers, markup, empty cookies and application storage. The API and PG scan sampled generated credentials, identifiers, contacts, disputes, signatures, digests and preview tags. These checks cannot establish general leak freedom. Interleavings were ordered, without concurrent load testing.

## AVA-031-BENCH | NOT RUN

No display or Wayland session here. Baku/QA can use the [existing six-case guide](../showing/connected/README.md) on a private graphical Linux desktop with local graphical Chromium after gate acceptance. Close the automated lab first. From this same root run `python -B showing/connected/lab.py --headed` and close the window to tear down. This separate Alice rehearsal seeds synthetic data directly. It does not run the combined Voice path.

Pair each case against the equivalent manual task and fictional destination. Verify the selected target, current property, mapped unit and Toronto time, keeping superseded history separate. Mark unmapped unit unknown. Escalate the held viewing and held human review without transfer. Review the callback without copying contact. Check the cancelled viewing under Done without reopening or exporting. Count every read, navigation, rekey, verification and correction, including any manual transcription to a mock destination. Record time, completeness and critical errors per pair. The targets are at least 30% median reduction, all required fields and zero critical errors.

Both browser paths use an in-page recorder. No OS clipboard, real paste, human timing, savings or ROI was tested. A final read cannot recall a write or prevent changes after the response. No live providers, CRM, calls, outreach, production, Windows, deployment or full regression. Next owner is Baku for provenance review and the separate benchmark decision.
