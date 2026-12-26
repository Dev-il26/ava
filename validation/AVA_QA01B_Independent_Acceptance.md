# AVA QA-01B independent acceptance

Checked Dec 25, 2026. No new build, no simulated time data, no outreach, no spending, no real data.

## Inspection limitation, explicit

I tried to inspect the evidence file directly through the GitHub connector read tools before writing this acceptance:

- `get_file_contents` for `integration/benchmark-rehearsal/routine-candidates/runner/EVIDENCE.md` in `Dev-il26/ava` at commit `c4146d3054953b259c8178c85dc6b1be235e6e08` returned 404 Not Found.
- `list_commits` for that commit in `Dev-il26/ava` also returned 404 Not Found.
- Connector status was connected. This is consistent with earlier Dec 25, 2026 checks: the Muse GitHub App is not installed on, or `ava` is not selected for, that private repo.

**Therefore the four source/evidence files at that commit could not be independently inspected by me.** I did not use tokens, `gh auth`, or alternate authentication. I do not invent file contents, test code, assertions, or log lines.

What I did inspect directly:

- `~/workspace/ava-baku/ava-qa-01/AVA-QA-01_Participant_Card_Maple.md`
- `~/workspace/ava-baku/ava-qa-01/AVA-QA-01_Participant_Card_Harbour.md`
- `~/workspace/ava-baku/ava-qa-01/AVA-QA-01_Facilitator_Answer_Timing_Sheet.md`

Everything about QA-01B execution below is attributed to Baku/worker reporting, not to my independent rerun or file inspection. Baku reported he verified the GitHub diff and inspected the four files, and did not independently rerun the lab. That is one level of review, not independent execution replication.

## Evidence as reported by Baku/worker

Commit: `c4146d3054953b259c8178c85dc6b1be235e6e08`
Evidence link reported: https://github.com/Dev-il26/ava/blob/c4146d3054953b259c8178c85dc6b1be235e6e08/integration/benchmark-rehearsal/routine-candidates/runner/EVIDENCE.md

Worker-reported Linux PG17.12/004 execution:

- 7/7 checks passed.
- Both assisted cases 6/6 Matches each.
- Two paper-only packet displays.
- Wrong-record rejection.
- Missing input rejection.
- Incorrect timestamp rejection.
- Signed HTTP amendment advanced the same appointment imported revision 2 to 3, prior approval superseded, current pending, confirmation No.
- All 34 table sets unchanged after setup.
- Logs checked.
- Clean teardown.

Baku-reported review:

- QA-01B passed, accepted as functional rehearsal.
- GitHub diff verified: four additions, 357 lines, no deletions.
- Four source/evidence files inspected by Baku.
- Baku did not independently rerun the lab.

Remaining gap as reported by Baku, which I agree is the controlling gap:

- No actual human timing or customer testing.
- Sealed transcription check proves the controlled exercise functions, not real-source identity or extraction reliability.

## Local fixture facts I verified

Maple and Harbour are a matched fictional routine pair. Exercise as-of noon Monday Feb 2, 2032 EST America/Toronto. Checked fields only: property reference, unit, showing start time. Current instruction, CRM, and showing extracts each explicitly linked to buyer request revision 3 under a lower-case cross-record case ID issued 11:47 a.m. EST, captures 11:47, 11:51, 11:55, all within 15 minutes of noon. CRM R5 and showing R2 are source-local only. Each card has an unrelated second record and a superseded buyer request revision 2 earlier request. Correct outcome: leave unchanged, exact wording "The fields agree. Booking checks are still outstanding.", no booking/travel/access/confirmation claim, no unnecessary new verification just to take no action. Facilitator sheet timing fields are blank, candidate fixture not yet run as a human benchmark.

That design is sound for a routine-overhead control. It is deliberately easy on field agreement and hard only on record selection, currency, revision linkage, and wording discipline. It cannot, by construction, measure conflict detection sensitivity, because there is no true conflict in either card.

## Challenge: does 7/7 support narrow acceptance?

Yes, narrowly. No, broadly.

7/7 in a sealed, fictional, controlled rehearsal supports this claim and only this claim:

> The routine candidate fixtures can be loaded/displayed and processed through the existing comparator/rehearsal path, routine all-match cases produce match outcomes without false confirmation in the reported run, several malformed/wrong inputs are rejected, and a signed amendment correctly supersedes prior approval without confirming.

7/7 does not support:

- Benchmark superiority, time saving, or overhead reduction. No human was timed.
- Customer value, willingness to pay, pilot readiness with real brokerages.
- Real-source identity matching, email/calendar extraction reliability, BrokerBay/ShowingTime/Follow Up Boss integration correctness.
- Conflict detection quality. Routine no-conflict cases measure false-flag discipline at best, not true-positive detection.
- Production safety, security, privacy, concurrency, or scale.

The denominator problem matters. "7/7 checks" and "6/6 Matches" sound complete, but without inspecting assertions I cannot verify what a check counts, whether matches are field-level or record-level, whether negative checks assert the right rejection reason, or whether teardown/table checks would catch partial writes. Acceptance must therefore be conditional on Baku's file inspection being accurate, and labelled worker-reported execution.

## Check-by-check challenge table

| Reported check | What it proves, if accurately reported | What it does not prove | QA risk / question |
|---|---|---|---|
| Both assisted cases 6/6 Matches each | Maple and Harbour routine fixtures pass comparator agreement on checked fields, likely 3 fields x 2 comparisons or equivalent, without false flag in assisted mode | Human unaided performance, AVA unattended performance, conflict sensitivity, extraction from real sources, timing | What are the 6 matches exactly? Assisted by whom/what? If operator transcribed sealed values, this is transcription fidelity, not source reliability |
| Two paper-only packet displays | Participant packets render/display as paper exercise, blinding surface exists | That packets were shown to humans, comprehension, print fidelity in real setting, facilitator separation in practice | Display check is not a human run. Do not count toward benchmark n |
| Wrong-record rejection | At least one wrong-record input, plausibly unrelated second record or mismatched ID, is rejected rather than compared as current | All wrong-record classes: same buyer wrong property, same property wrong unit, similar REF, duplicate case ID, stale superseded record | Single example rejection does not prove selection logic generalises. Need mutation set below |
| Missing input rejection | Incomplete input fails closed rather than matching on partial fields | Which field missing, null vs empty vs absent extract, partial capture, missing revision/link | Fail-closed is correct direction. Need per-field missing tests, especially missing linked revision |
| Incorrect timestamp rejection | At least one bad timestamp is rejected, freshness/format gate exists | Stale-but-valid capture >15 min, future capture, timezone offset error, DST transition, capture after showing start, link issued after capture | Incorrect format and stale valid time are different risks. Stale is the pilot-relevant one |
| Signed HTTP amendment revision 2 to 3, prior approval superseded, current pending, confirmation No | Amendment path preserves appointment identity, advances imported revision, invalidates prior approval, does not auto-confirm. This is the strongest functional signal | Replay of same signed amendment, out-of-order revision 3 then 2, concurrent amendments, signature failure modes, amendment changing checked field to conflict, approval race | Correct supersession without confirmation is exactly right. Idempotency/replay is unproven and material before any live intake |
| All 34 table sets unchanged after setup | Rehearsal did not mutate seeded/reference table sets beyond expected setup, isolation looks clean | That no unintended writes occurred in tables not counted, audit log completeness, rollback under failure mid-run | "Unchanged after setup" needs definition: unchanged from when, compared how, hash or row count? Without inspection, treat as reported hygiene, not proof |
| Logs checked | No obvious errors surfaced in logs during reported run | Log completeness, sensitive data in logs, error paths logging, alerting | Checked by worker, not independently. Log check is weak evidence unless assertions are in evidence file |
| Clean teardown | Lab environment cleaned up, repeatability plausible | Repeat run from clean state by independent operator, deterministic results, no leftover state affecting next run | Teardown success is not rerun replication. Baku did not rerun, I could not inspect |

Net: the checks are coherent, directionally correct, and aligned with the fixture design. They are also exactly the checks a sealed rehearsal would pass if the comparator is a straightforward field-equality gate with revision/link validation. That is worth accepting as functional rehearsal. It is not evidence the hard parts work, because the hard parts, human overhead, real source identity, extraction, true conflicts, were excluded by design.

## Material missing tests, prioritised

Smallest material set first. Do not build a large test programme before human timing; do close the gate holes that would make a human run uninterpretable or a pilot claim unsafe.

### P0, before any human benchmark claim or pilot conversation

1. **Single-field mismatch each**: property REF only, unit only, start time only, each in CRM and in showing extract. Routine pair proves no false flag; these prove true flag and correct field citation. Without them, a comparator that always says match would pass QA-01B routine checks.
2. **Stale capture >15 minutes**: valid format, capture 16 and 60 minutes before exercise, and capture after exercise time. Must flag/verify, not all-match. This is the freshness gate the facilitator sheet scores humans on.
3. **Linked buyer request revision mismatch**: CRM or showing linked to revision 2 while instruction is revision 3, fields otherwise identical. Must not all-match. This is the exact gate Baku added; test it negatively.
4. **Superseded R2 used as current**: submit section 4b as current instruction. Must reject/flag currency, not compare as current.
5. **Unrelated second record selection**: submit section 4a as showing extract. Wrong-record rejection may cover this, but confirm explicitly per card, with rejection reason asserted.
6. **Confirmation wording leakage**: assert output contains exact "The fields agree. Booking checks are still outstanding." and contains no confirmed/booking confirmed/travel/access-ready language in UI, packet, logs, and amendment pending state. False confirmation is automatic fail in facilitator rubric; test it as string/state assertion.
7. **Replay/idempotency of signed amendment**: same signed revision 2 to 3 amendment twice; second must be no-op or rejected duplicate, approval state unchanged, no duplicate pending item. Material before any HTTP intake claim.

### P1, before pilot with real (even redacted) source samples

8. **Timezone/DST**: start time in EDT vs EST, UTC offset mismatch, DST spring-forward nonexistent time, fall-back ambiguous time, Toronto vs other zone same wall time. Showing start is a checked field; timezone is where silent false matches happen.
9. **Duplicate case ID / duplicate record ID**: same case ID with different property, same record ID different revision. Must reject ambiguous identity.
10. **Concurrent amendment**: two amendments to same appointment near-simultaneously, revision 3 and revision 4, out-of-order arrival. Final state must be highest valid revision, prior approvals superseded, no confirmation.
11. **Human transcription error**: operator mistypes unit 1507 as 1570, REF character swap, start 2:30 as 3:30 during capture. System should flag mismatch, and overhead/error must be counted, not corrected silently. Sealed transcription proves controlled entry, not error rate.
12. **Real-source identity/extraction**: redacted BrokerBay notification/calendar sample, Follow Up Boss extract, with documented field mapping, extraction confidence, freshness citation. Explicitly out of scope until authorised samples exist, per architecture hold. Do not simulate this with fictional email and claim reliability.

### P2, nice-to-have, defer

- Load/performance, large packet, many distractors.
- Accessibility/print rendering variants beyond paper display.
- Localisation, French buyer instruction.
- Bedrooms/parking/floor/price/attendees mismatch. Deliberately out of comparator scope; testing them now would expand scope without decision value.
- Adversarial prompt injection in instruction note. Relevant if LLM intake is added; not material to frozen comparator rehearsal.

Smallest P0 set is seven tests, each one mutation from Maple, mirrored once on Harbour for the revision-mismatch case only. That is enough to prove the gate is not always-match, freshness/revision gates fire, wording does not leak, and amendment replay is safe.

## Smallest valid human-run protocol

Purpose: measure routine overhead and false-flag/confirmation discipline. Not to prove customer value, not to estimate market time saving from two cards.

### Pre-registration, before any participant sees a card

Write and date, facilitator-held:

- Hypothesis: assisted AVA routine handling total operator overhead is less than unaided human routine handling, with zero false confirmations and no higher false-flag rate.
- Primary outcome: total measured operator time per case, capture + review + retyping + freshness + other, as defined in facilitator sheet.
- Secondary outcomes: decision correctness, false flag, false correction, false confirmation, unnecessary verification, reasoning score.
- Pass/fail gate, quantified below, fixed before run. No post-hoc threshold moving.
- Exclusion rules: interruption, facilitator hint, participant previously saw card/facilitator sheet. Excluded runs reported, not deleted silently.

### Participants and assignment

- Minimum viable: 8 participants, none unblinded, none who designed cards or read facilitator sheet. Mix is better than purity: 4 with real-estate admin/showing coordination familiarity, 4 general admin, record background, do not over-claim subgroup results.
- Why 8: smallest number that gives paired comparison with counterbalancing and shows whether overhead difference is consistent in direction. It will not give statistical significance for small effects, and must not be reported as if it does. If effect is not obvious at n=8 paired, it is not a pilot-selling effect.
- Each participant does one unaided case and one assisted case, one Maple, one Harbour, order randomised, method-card pairing counterbalanced across participants. No participant sees same card twice. Separate sessions or washout task between cases, record order.
- Facilitator is not a participant, does not hint, logs questions, scores from written response blind to method where feasible, second scorer for false confirmation wording.

### Timing capture

Use facilitator sheet definitions identically both methods:

- Capture: opening/loading/transcribing/importing records, operator feeding AVA included.
- Review: reading, comparing three fields, IDs/revision/capture, section 4 treatment, deciding.
- Retyping/duplicate entry: any re-entry, no-change note in second system, 0 with note if none.
- Freshness/unnecessary verification: extra check beyond card records, counted even if optional.
- Other overhead: described, not hidden.
- Wall-clock start when records visible, stop when decision/reasoning/next step fully recorded. Interruptions paused and noted.
- No simulated, estimated, or backfilled times. Blank/not measured is honest.

### Scoring

Facilitator rubric as written: correct leave unchanged with exact wording, false flag, false correction, false confirmation automatic fail, unnecessary verification counted, reasoning credit only with field/ID/revision/case/capture citations and both distractors excluded. Score decision and reasoning separately. Quote exact error wording.

### Ethics and data

Fictional only, no real client data, no live systems, informed consent for timing, participants told it is a fictional exercise, debrief after, no performance reporting to employer, anonymised participant IDs. No customer testing claim from this protocol.

### Stop gate for human run, quantified, pre-registered

Proceed to pilot conversation only if all hold:

- Zero false confirmations across all runs, both methods. One false confirmation stops claim until fixed and rerun.
- Assisted decision correctness at least unaided, and at least 7 of 8 assisted correct leave-unchanged.
- Assisted false-flag count no higher than unaided, and no more than 1 of 8 assisted false flags.
- Median assisted total overhead at least 30% lower than median unaided, and assisted faster in at least 6 of 8 paired comparisons. Routine overhead saving must be material, not noise, because manual confirmation erasing savings is the architecture risk.
- Median assisted capture+retyping does not exceed median review time saved. If feeding AVA eats the saving, stop.

Kill / pause criteria:

- Any false confirmation in assisted output.
- Assisted median overhead equal or higher than unaided.
- False flags in 3 or more of 8 assisted runs, indicating distractor/revision design or UI misleads.
- Participants routinely require unnecessary verification to feel safe taking no action, in 4 or more of 8, indicating wording/trust design fails.
- Facilitator hints or unblinding contaminate more than 1 run. Rerun clean or stop claiming.

If gate fails on overhead but correctness is perfect, AVA routine claim dies, exception-only positioning may survive. If gate fails on false confirmation, stop all external claims until fixed. If gate passes, next step is pilot conversation about authorised redacted samples, not a sale claim.

## Stop gate for claims generally

- **Stop claiming now**: benchmark result, time saving, customer validation, real-source reliability, integration readiness. None are evidenced.
- **May claim now, accurately**: QA-01B functional rehearsal passed as worker-reported and Baku-reviewed, routine fixtures process without false confirmation in sealed exercise, amendment supersession behaves correctly in reported run, human timing and customer testing remain outstanding.
- **Proceed to pilot conversation when**: P0 mutation tests pass, human protocol gate passes, and a brokerage team authorises redacted source samples with identity/extraction validation plan. Conversation is about sample access and workflow fit, not promised savings.
- **Kill criteria**: P0 always-match or revision/freshness gate failure that cannot be fixed narrowly, false confirmation recurrence, human overhead gate failure with no exception-only fallback, no authorised sample access after genuine pilot conversations, or extraction identity cannot be validated without manual confirm on every routine showing.

## Verdict

**Accept with conditions, narrow functional rehearsal only.**

Conditions:

1. Label QA-01B everywhere as worker-reported execution, Baku file/diff review, not independently rerun, not independently file-inspected by Spark due to repo 404.
2. No benchmark, timing, customer, or real-source claim from 7/7.
3. Close P0 mutation set, especially single-field mismatch, stale capture, linked revision mismatch, superseded-as-current, wording leakage, amendment replay, before human benchmark interpretation.
4. Run smallest human protocol above with pre-registered quantified gate before pilot conversation.
5. Keep email/calendar adapter on hold until authorised redacted samples, as already decided.

Reason: reported checks are coherent and the amendment supersession result is genuinely material, fixture design is matched and blinded, and remaining gaps are acknowledged rather than hidden. That earns narrow acceptance. The same evidence would be over-claimed as benchmark or pilot proof, because routine all-match sealed cases cannot prove conflict sensitivity, human overhead, or real-source reliability, and independent inspection/rerun did not happen.

## Bottom line for Baku/Dev

QA-01B passes as rehearsal. It does not yet pass as evidence AVA saves time or works on real showing records. Next valuable step is not more routine cases. It is P0 mutations plus the 8-person pre-registered human overhead run, with zero false confirmation as hard gate.
