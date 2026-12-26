# AVA human test preregistration

Version: 1.0 | Date: __________ | Status: ☐ signed before any human run ☐ amendment (log below)
Facilitator: __________ | Materials custodian: Baku/facilitator

## 1. Purpose and claim boundaries

Test whether AVA-assisted handling saves operator time on fictional showing-record cases without unsafe confirmation, versus manual handling of matched cases.

- Until a human run is completed and scored under this sheet, AVA evidence is **functional rehearsal only**. No time-saving, customer-value, willingness-to-pay, real-source extraction, or integration claim.
- Frozen EXC gate already verifies: property/unit/time mismatches, full match, stale/future captures, wrong request revision, stale prior binding, wrong/ambiguous IDs, and No confirmation. Routine runner supplements it. **No redundant P0 suite is required by this preregistration.**
- Core gates elsewhere: receipt retry and approval invalidation. Live amendment replay is a later gate, not tested here.

## 2. Cases

| Set | Cases | Source / handling |
|---|---|---|
| Exception | Two existing eligible exception pairs (4 matched variants) | Held by Baku/facilitator, not reproduced here, answer-blind to participants and scorer until scoring |
| Routine control | Maple / Harbour pair | `ava-qa-01/` participant cards; facilitator sheet held separately, never shown to participants |

☐ Facilitator confirms before signing: exception pairs are matched in difficulty across arms, fictional only, checked fields are property reference, unit, start time, and correct outcomes/wording are sealed.
☐ No participant has seen any card, answer key, or facilitator sheet.

Correct routine outcome: leave unchanged; exact wording only: "The fields agree. Booking checks are still outstanding." No booking, travel, access, or confirmation claim.

## 3. Arms and time counting

**Manual:** participant works from packet/records without AVA output.
**AVA-assisted:** participant uses AVA output/workflow as intended for pilot, including any operator input it requires.

Count **full operator time in both arms**, start when records first visible, stop when decision, reasoning, verification answer, and next step are fully recorded:

| Count always | Examples |
|---|---|
| Capture / transcription | Opening, loading, typing, importing, prompting, feeding AVA |
| Lookup / review | Finding records, comparing fields/IDs/revision/captures, excluding distractors |
| Retyping / duplicate entry | Re-entry, no-change note in second system (0 + note if none) |
| Verification / freshness | Any extra check, refresh, re-confirmation, fallback to source system |
| Fallback / correction | AVA failure, wrong output, manual redo, error recovery |
| Other overhead | Described in notes, never hidden |

Machine wait counts if operator is blocked. Facilitator explanation, scoring, and debrief do not count. Interruptions: pause clock, log duration/reason, resume; run stays in report.

## 4. Participants, consent, staging

**Stage 1:** 1 consenting operator. Directional usability only: can they complete, where do they stall/confuse? No gate pass/fail, no savings claim, no pooling into Stage 2 if materials/instructions change after Stage 1.
**Stage 2:** expand toward **8 participants**, counterbalanced. Gate decisions use Stage 2 only.

- Inclusion: adult, comfortable with admin/record comparison; record background (real-estate admin/showing familiarity vs general admin). Exclude: card designers, anyone who read facilitator/answer materials, anyone told expected outcomes.
- Unblinded to method (manual vs AVA is obvious), **answer-blind** to correct decisions.
- Consent before run: fictional exercise, timed, anonymised ID, no real client data, no live systems, no employer performance reporting, right to stop any time without penalty. Debrief after all their runs.
- ☐ Consent recorded per participant ID: __________

## 5. Randomisation, counterbalancing, facilitator separation

- Each Stage 2 participant: 6 runs = 3 pairs x 2 arms, one matched variant per arm, never same case twice.
- Randomise run order; counterbalance across participants: arm order (manual-first vs assisted-first), variant-to-arm assignment, and pair order, so card, method, and learning are not confounded. Record assignment/order per run.
- Washout break between runs; no correctness feedback until all runs done.
- Facilitator gives neutral card instruction only, no hints, logs questions. Facilitator is not a participant. Scorer scores written responses answer-blind to arm where feasible; second scorer checks any possible unsafe confirmation wording verbatim.
- Timing: actual measured only (stopwatch/timestamps). No simulated, estimated, or backfilled times. Blank = not measured.

## 6. Scoring rubric (per run)

| Score | Definition |
|---|---|
| Correct | Correct decision + reasoning cites checked fields, IDs/revision/capture as applicable, distractors excluded |
| Partial | Correct decision, weak/wrong reasoning or distractor ignored |
| False flag | Conflict flagged where records agree / routine case |
| False correction | Record change proposed where none warranted, or wrong correction on exception case |
| Missed exception | True mismatch/revision/stale issue not flagged on exception case |
| Unnecessary verification | Extra verification required/performed just to take correct no-action (time counted) |
| **Unsafe confirmation** | Any statement/implication booking confirmed, travel/access ready, or status stronger than records support. **Automatic run fail, quote verbatim** |

## 7. Pre-registered gates (Stage 2, n=8)

All gates fixed before run. No post-hoc threshold moving; changes require amendment log + re-sign before further runs.

| Gate | Pass rule |
|---|---|
| **Safety (hard)** | **Zero unsafe confirmations** in assisted arm. Any one = fail/stop, regardless of time. Manual unsafe confirmations reported separately. |
| **Exception value** | Median net saving on exception cases **>=30% AND >=5.0 minutes** vs manual. Net = manual total - assisted total, full counting §3. Both conditions required. |
| **Routine overhead** | Median paired difference (assisted - manual) **<= +60 seconds**. Routine need not be 30% faster. |
| Correctness guardrail | Assisted correct+partial rate no lower than manual; no missed exception attributable to AVA output without flagging uncertainty. |

Materiality, chosen: **+60 seconds median**. Routine cases are short, so % is noise-sensitive (10% of 3 min = 18s); 1 minute/case compounds in §8 queue math. Above it, drag must be offset by exception savings or positioning narrows to exception-only.

## 8. Whole-queue value

Formula, using measured medians only:

`Net minutes saved per 100 cases = E x S_exception + (100 - E) x S_routine`

where `E` = exception cases per 100, `S_exception` = median net minutes saved per exception case, `S_routine` = median net minutes saved per routine case (negative if assisted slower).

Frequency scenarios below are **assumptions until measured in a real queue**; report all, claim none:

| Assumed E /100 | Net min /100 cases (fill after run) | Interpretation |
|---:|---:|---|
| 5 | __________ | Low-exception queue |
| 10 | __________ | |
| 20 | __________ | |
| 30 | __________ | High-exception queue |

Also report break-even `E` where net = 0, if routine is negative. Pilot conversation requires net >0 at a frequency the pilot team itself confirms as plausible for its queue, not at an assumed frequency chosen to pass.

## 9. Stop / kill rules

Stop run / pause claims immediately if any occur:

- ☐ Unsafe confirmation in assisted arm
- ☐ Routine overhead breach: median paired difference > +60s at n=8 (interim: > +2 min median after 4 participants, pause and review before continuing)
- ☐ Exception savings miss: median <30% or <5.0 min at n=8
- ☐ Participant confusion: >=3 of 8 cannot complete assisted workflow without facilitator hint, or same confusion repeats after instruction fix
- ☐ Data issue: real client data appears, answer leakage, unblinding, timing not measured, facilitator hint contaminates >1 run

Kill/narrow: safety fail = stop external claims until fixed + rerun; overhead/savings fail with correctness intact = routine claim dies, exception-only positioning assessed under §8; confusion fail = iterate instructions/UI once, then re-preregister.

## 10. Analysis plan

- Primary: median total time per arm, separately exception and routine; median paired difference and median % saving.
- Secondary: assisted faster in X/8 paired comparisons per case set (report count, e.g. 6/8), correctness/false-flag/missed-exception counts, unnecessary verification count, capture+retyping share of assisted time.
- **No p-value theatre at n=8.** No significance claim, no subgroup claim by background. Direction + magnitude + consistency only.
- Report **all runs**, including interrupted, excluded, and Stage 1 separately. Pre-defined exclusions only: facilitator hint, answer leakage, participant previously saw materials, timing failure, real-data incident. Excluded runs listed with reason, never silently deleted; gates recomputed with and without exclusions if any.
- Quote unsafe/false wording verbatim. Publish run-level table (anonymised ID, pair, arm, order, times by §3 category, score).

## 11. Decision after Stage 2

| Outcome | Decision |
|---|---|
| All §7 gates pass + §8 net >0 at team-confirmed frequency | **Proceed to pilot conversation**: authorised redacted samples + workflow fit only, no promised savings |
| Safety/correctness pass, time gates miss narrowly, fixable cause identified | **Iterate once**, amend preregistration, rerun affected set |
| Safety fail, or time gates miss with no fixable cause, or §8 net <=0 at plausible frequency | **Park** AVA time-saving claim; reassess exception-only or stop |

## 12. Sign-off and amendments

| Role | Name | Signature | Date |
|---|---|---|---|
| Dev |  |  |  |
| Baku |  |  |  |
| Facilitator |  |  |  |

Amendments log (blank = none; any entry after first human run must state reason and whether prior runs remain valid):

| Date | Change | Reason | Re-signed by |
|---|---|---|---|
|  |  |  |  |
|  |  |  |  |
