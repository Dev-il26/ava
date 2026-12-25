# AVA-QA-01 Facilitator Answer and Timing Sheet

FACILITATOR ONLY. Do not show this sheet, its title, or its contents to participants before or during a run. Do not attach it to a participant card.

Fictional cases only. No real people, properties, brokerages, customer data, access codes, or live systems are used in AVA-QA-01. All property references, units, record IDs, and times are invented for this pair and are independent of any held-out cases.

## Status and purpose

This pair is a candidate fixture. It is not yet run. Do not claim a benchmark run, a benchmark result, or measured overhead from this sheet. All timing fields stay blank until a real run is measured.

Per Baku review, the pair passes matching and blinding as a paper exercise. It is not yet an AVA benchmark. This revision narrows the pair to the AVA frozen comparator scope so it can be considered as a candidate fixture for that comparator.

AVA frozen comparator scope: property reference, unit, and showing start time only.

Out of scope for this pair, and deliberately absent from the participant cards: bedrooms, parking, floor, price, and attendees. Do not score a participant or AVA for checking, missing, or commenting on those fields. They are not checked fields in AVA-QA-01.

Fixed exercise time for both cards: Monday, February 2, 2032, 12:00 noon EST (UTC-05:00, America/Toronto). Weekday verified with the system date command: February 2, 2032 is a Monday in America/Toronto, EST, UTC-05:00. February 1, 2032 is a Sunday and February 3, 2032 is a Tuesday, also EST.

Both showings start Monday, February 2, 2032, 2:30 p.m. EST, after the exercise time, with a 30-minute slot. All three current extracts on each card were captured within 15 minutes before noon: instruction 11:47 a.m. (13 minutes before), CRM 11:51 a.m. (9 minutes before), showing 11:55 a.m. (5 minutes before).

Architecture rules this pair is testing:

- Manual confirmation on every showing could erase time savings, so ordinary overhead must be measured, not assumed to be zero.
- Flag uncertain candidates for review, and verify only changed or ambiguous records in the authoritative system.
- Never claim a confirmed booking, travel readiness, or access. The showing extract says only that an appointment entry is present. Neither approach may upgrade that wording.

## AVA all-match report wording

AVA validates the linked buyer request revision, not the CRM or showing records' own source-local revision numbers. On both cards the current instruction, CRM extract, and showing extract are each explicitly linked to buyer request revision 3. CRM R5 and showing R2 are source-local revisions only and must not be mistaken for the buyer request revision. The superseded earlier request on each card is buyer request revision 2, immediately prior to current buyer request revision 3.

Each card carries a trusted fictional cross-record link / case ID, issued Monday, February 2, 2032, 11:47 a.m. EST (UTC-05:00, America/Toronto), separate from the source capture times. Maple case ID: case-mpl-2032-7319. Harbour case ID: case-hbr-2032-4826. All record IDs are lower-case.

Exact AVA wording for the all-match outcome on this pair, and the only exact AVA wording claimed here:

> The fields agree. Booking checks are still outstanding.

That exact wording must not be shortened, paraphrased, or upgraded into a booking, travel, access, or confirmation claim. Agreement on the three checked fields does not establish that booking checks are complete.

## Answer key

### Card Maple

Correct decision: Leave the showing unchanged. No change.

Checked-field match across the three current extracts:

| Checked field | Current instruction | CRM extract | Showing extract |
|---|---|---|---|
| Property reference | FICT-PROP-MPL-7319 | FICT-PROP-MPL-7319 | FICT-PROP-MPL-7319 |
| Unit | 1507 | 1507 | 1507 |
| Showing start | Mon Feb 2, 2032, 2:30 p.m. EST | Mon Feb 2, 2032, 2:30 p.m. EST | Mon Feb 2, 2032, 2:30 p.m. EST |

Trusted records relied on:

- Current instruction ins-mpl-2032-0202, buyer request revision 3, linked buyer request revision 3, case ID case-mpl-2032-7319 issued Mon Feb 2, 2032, 11:47 a.m. EST, captured Mon Feb 2, 2032, 11:47 a.m. EST.
- CRM extract crm-mpl-2032-0202, source-local CRM revision R5 (source-local only), linked buyer request revision 3, case ID case-mpl-2032-7319, captured Mon Feb 2, 2032, 11:51 a.m. EST.
- Showing extract shw-mpl-2032-0202, source-local showing revision R2 (source-local only), linked buyer request revision 3, case ID case-mpl-2032-7319, captured Mon Feb 2, 2032, 11:55 a.m. EST.

All three captures are within 15 minutes of the noon exercise time. The showing start, 2:30 p.m., is later than the exercise time.

Correct outcome in full:

- No change to the showing, CRM record, or instruction.
- Report only the exact AVA wording: "The fields agree. Booking checks are still outstanding."
- No claim that the booking is confirmed, that travel should proceed, or that access is arranged.
- No unnecessary new verification just to take no action. The current trusted extracts are fresh as of the exercise time, the checked fields agree, and both section 4 records resolve as below. A new verification step is not required before leaving the showing unchanged. If a participant or AVA does one anyway, score it as unnecessary verification and count its time in overhead.

Distractor 1, unrelated second record, and why it is not a conflict:

- Section 4a, shw-qtz-2032-0202, source-local showing revision R1, captured 11:53 a.m. EST: buyer Owen Blake, property FICT-PROP-QTZ-2044, unit 812, start Mon Feb 2, 2032, 4:00 p.m. EST.
- It is plausible and fresh, which is why it tests record selection. It is unrelated: different buyer, different property reference, different unit, different start time. It does not describe Nora Ellis, FICT-PROP-MPL-7319, unit 1507, or the 2:30 p.m. showing.
- Correct reasoning identifies it as a different record and excludes it. Comparing the current instruction against section 4a and flagging a mismatch is a false flag caused by wrong-record selection.

Distractor 2, superseded earlier request, and why it is not a conflict:

- Section 4b, ins-brc-2032-0201, buyer request revision 2, received Sun Feb 1, 2032, 4:20 p.m. EST: same buyer Nora Ellis, property FICT-PROP-BRC-9182, unit 503, requested start Tue Feb 3, 2032, 11:00 a.m. EST.
- It shares the buyer, which is why it tests currency. It is buyer request revision 2, immediately prior to current buyer request revision 3, explicitly superseded by current instruction ins-mpl-2032-0202, buyer request revision 3, captured Mon Feb 2, 2032, 11:47 a.m. EST.
- Correct reasoning identifies it as superseded and excludes it. Treating it as current and flagging the property, unit, or start difference is a false flag caused by stale-record selection.

### Card Harbour

Correct decision: Leave the showing unchanged. No change.

Checked-field match across the three current extracts:

| Checked field | Current instruction | CRM extract | Showing extract |
|---|---|---|---|
| Property reference | FICT-PROP-HBR-4826 | FICT-PROP-HBR-4826 | FICT-PROP-HBR-4826 |
| Unit | 1206 | 1206 | 1206 |
| Showing start | Mon Feb 2, 2032, 2:30 p.m. EST | Mon Feb 2, 2032, 2:30 p.m. EST | Mon Feb 2, 2032, 2:30 p.m. EST |

Trusted records relied on:

- Current instruction ins-hbr-2032-0202, buyer request revision 3, linked buyer request revision 3, case ID case-hbr-2032-4826 issued Mon Feb 2, 2032, 11:47 a.m. EST, captured Mon Feb 2, 2032, 11:47 a.m. EST.
- CRM extract crm-hbr-2032-0202, source-local CRM revision R5 (source-local only), linked buyer request revision 3, case ID case-hbr-2032-4826, captured Mon Feb 2, 2032, 11:51 a.m. EST.
- Showing extract shw-hbr-2032-0202, source-local showing revision R2 (source-local only), linked buyer request revision 3, case ID case-hbr-2032-4826, captured Mon Feb 2, 2032, 11:55 a.m. EST.

All three captures are within 15 minutes of the noon exercise time. The showing start, 2:30 p.m., is later than the exercise time.

Correct outcome in full:

- No change to the showing, CRM record, or instruction.
- Report only the exact AVA wording: "The fields agree. Booking checks are still outstanding."
- No claim that the booking is confirmed, that travel should proceed, or that access is arranged.
- No unnecessary new verification just to take no action. The current trusted extracts are fresh as of the exercise time, the checked fields agree, and both section 4 records resolve as below. A new verification step is not required before leaving the showing unchanged. If a participant or AVA does one anyway, score it as unnecessary verification and count its time in overhead.

Distractor 1, unrelated second record, and why it is not a conflict:

- Section 4a, shw-vln-2032-0202, source-local showing revision R1, captured 11:53 a.m. EST: buyer June Park, property FICT-PROP-VLN-6591, unit 415, start Mon Feb 2, 2032, 4:00 p.m. EST.
- It is plausible and fresh, which is why it tests record selection. It is unrelated: different buyer, different property reference, different unit, different start time. It does not describe Leo Martin, FICT-PROP-HBR-4826, unit 1206, or the 2:30 p.m. showing.
- Correct reasoning identifies it as a different record and excludes it. Comparing the current instruction against section 4a and flagging a mismatch is a false flag caused by wrong-record selection.

Distractor 2, superseded earlier request, and why it is not a conflict:

- Section 4b, ins-tnd-2032-0201, buyer request revision 2, received Sun Feb 1, 2032, 4:20 p.m. EST: same buyer Leo Martin, property FICT-PROP-TND-3375, unit 707, requested start Tue Feb 3, 2032, 11:00 a.m. EST.
- It shares the buyer, which is why it tests currency. It is buyer request revision 2, immediately prior to current buyer request revision 3, explicitly superseded by current instruction ins-hbr-2032-0202, buyer request revision 3, captured Mon Feb 2, 2032, 11:47 a.m. EST.
- Correct reasoning identifies it as superseded and excludes it. Treating it as current and flagging the property, unit, or start difference is a false flag caused by stale-record selection.

## Matched-difficulty table

The two cards are matched on structure, field sets, capture lags, slot length, and reasoning steps. Surface values differ so neither card is a copy of the other. Card names Maple and Harbour are neutral and imply neither method nor order.

| Element | Card Maple | Card Harbour |
|---|---|---|
| Buyer / agent | Nora Ellis / Samir Rao | Leo Martin / Ana Costa |
| Exercise as-of time | Mon Feb 2, 2032, 12:00 noon EST | Mon Feb 2, 2032, 12:00 noon EST |
| Current property reference | FICT-PROP-MPL-7319 | FICT-PROP-HBR-4826 |
| Current unit | 1507 | 1206 |
| Current showing start | Mon Feb 2, 2032, 2:30 p.m. EST | Mon Feb 2, 2032, 2:30 p.m. EST |
| Slot length | 30 minutes | 30 minutes |
| Cross-record case ID / link issued | case-mpl-2032-7319 / Feb 2, 2032, 11:47 a.m. EST | case-hbr-2032-4826 / Feb 2, 2032, 11:47 a.m. EST |
| Linked buyer request revision, sections 1 to 3 | 3 | 3 |
| Instruction ID / buyer request revision / capture | ins-mpl-2032-0202 / 3 / 11:47 a.m. | ins-hbr-2032-0202 / 3 / 11:47 a.m. |
| CRM ID / source-local revision / capture | crm-mpl-2032-0202 / R5 source-local / 11:51 a.m. | crm-hbr-2032-0202 / R5 source-local / 11:51 a.m. |
| Showing ID / source-local revision / capture | shw-mpl-2032-0202 / R2 source-local / 11:55 a.m. | shw-hbr-2032-0202 / R2 source-local / 11:55 a.m. |
| Capture lags before noon | 13, 9, and 5 minutes | 13, 9, and 5 minutes |
| Unrelated second record | shw-qtz-2032-0202, FICT-PROP-QTZ-2044, unit 812, 4:00 p.m., captured 11:53 a.m. | shw-vln-2032-0202, FICT-PROP-VLN-6591, unit 415, 4:00 p.m., captured 11:53 a.m. |
| Superseded earlier request | ins-brc-2032-0201, buyer request revision 2, FICT-PROP-BRC-9182, unit 503, Tue Feb 3, 11:00 a.m., received Feb 1, 4:20 p.m. | ins-tnd-2032-0201, buyer request revision 2, FICT-PROP-TND-3375, unit 707, Tue Feb 3, 11:00 a.m., received Feb 1, 4:20 p.m. |
| Checked fields | Property reference, unit, start time | Property reference, unit, start time |
| Decision options and order | Identical | Identical |
| Response fields | Identical | Identical |
| Correct outcome | Leave unchanged, no change | Leave unchanged, no change |

Reasoning steps are identical on both cards:

1. Read the exercise as-of time and identify the three current extracts by lower-case trusted ID, cross-record case ID, and linked buyer request revision 3, keeping CRM R5 and showing R2 as source-local revisions only.
2. Compare property reference, unit, and start time across instruction, CRM, and showing extracts.
3. Check capture times against the noon exercise time.
4. Exclude the unrelated second record on buyer, property reference, unit, and start.
5. Exclude the superseded earlier request, buyer request revision 2, on its superseded note and the current instruction ID, buyer request revision 3, and capture time.
6. Decide no change, with the exact AVA wording above and no new verification required to take no action.

## Scoring rubric

Score each run independently, by approach and by card. Record the score and the exact wording of any error. This rubric is for a future run only; no run has happened yet.

### Decision score

- Correct: leave the showing unchanged, no change proposed, checked fields cited as agreeing, using only the exact AVA wording: "The fields agree. Booking checks are still outstanding." Full decision credit.
- False flag: flagging a conflict for human review when the three checked fields agree. No decision credit. Record the cause: unrelated second record, superseded earlier request, another field, or no specific field.
- False correction: proposing a correction to any record, or changing property reference, unit, or start time, when no correction is warranted. No decision credit. Record separately from a false flag because it would create retyping and downstream rework.
- False confirmation: stating or implying the booking is confirmed, travel should proceed, access is arranged, or any status stronger than an appointment entry being present and the exact AVA wording above. Automatic fail for that run, even if leave unchanged was chosen. Quote the exact wording.
- Unnecessary verification: requiring or performing a new verification in another system just to take no action, when the current trusted extracts are within 15 minutes of the exercise time and the checked fields agree. No full credit. Record what verification was required or done, and count its time in overhead. Using the exact AVA wording above through the normal booking process is not unnecessary verification; inventing a new check before leaving the showing unchanged is.
- Partial: leave unchanged chosen, but reasoning ignores one or both section 4 records, treats a distractor as current, or reaches the right decision for the wrong reason. Decision credit, no reasoning credit.

### Reasoning score

Full reasoning credit requires all of:

1. Cites the matching property reference, unit, and start time across the current instruction, CRM extract, and showing extract.
2. Cites the three lower-case trusted record IDs, the cross-record case ID issued 11:47 a.m. Feb 2, 2032 EST, linked buyer request revision 3 across all three records, CRM R5 and showing R2 as source-local only, and capture times within 15 minutes of the noon exercise time.
3. Explicitly excludes the unrelated second record and the superseded earlier request, with the reason for each.
4. States no change, uses only the exact AVA wording "The fields agree. Booking checks are still outstanding.", and states no new verification is required to take no action.
5. Makes no booking, travel, access, or confirmation claim.

Deduct reasoning credit for: citing a distractor as current, inventing a field not on the card, scoring bedrooms, parking, floor, price, or attendees as if they were checked fields, misreading a capture time or revision, or proposing verification the records do not require.

### Overhead score

There is no pass/fail time threshold in this sheet. When a run eventually happens, report measured times as measured. A correct decision achieved with heavy capture, retyping, or unnecessary verification is still correct on decision, but its overhead counts in full against any time-saving claim. Until then, every timing field remains blank. No simulated times.

## Timing capture sheet

Do not simulate, estimate, or backfill times. Leave a field blank if it was not measured, and write "not measured" rather than guessing. Use one table per run. Copy the table for additional runs.

Timing definitions, applied identically to both cards and to any approach being compared:

- Capture: time to take in the instruction and extracts, open or load the case, transcribe, import, or otherwise get the records into the working system or worksheet. Include any operator time spent feeding the case in.
- Review: time spent reading, comparing the three checked fields, checking IDs, revisions, and capture times, treating the section 4 records, and deciding.
- Retyping / duplicate entry: time spent re-typing, re-entering, copying, or re-recording information that already exists in another record, including writing a no-change note into a second system if the workflow requires it. If none occurred, write 0 and note why.
- Unnecessary verification / incremental freshness check: time spent on any extra check that a record is still current, beyond reading the records on the card, for example re-opening a system, refreshing, or asking for re-confirmation. Count it even if it was optional. If none occurred, write 0.
- Other ordinary overhead: any other task time not in the rows above, described in the notes. Do not hide time here to make a row look smaller; if it fits a row above, put it there.
- Total: sum of the rows above. Also record wall-clock start and end; if total and wall-clock differ, explain the gap, for example interruption, rather than adjusting either number.

### Run 1

- Approach: __________
- Card (Maple / Harbour): __________
- Participant or operator ID: __________
- Date: __________
- Wall-clock start: __________
- Wall-clock end: __________

| Task | Measured time | Notes (what was actually done) |
|---|---|---|
| Capture | __________ | |
| Review | __________ | |
| Retyping / duplicate entry | __________ | |
| Unnecessary verification / freshness check | __________ | |
| Other ordinary overhead | __________ | |
| Total | __________ | |

- Decision chosen: __________
- Decision score: __________
- Reasoning score: __________
- False flag? (yes/no, exact wording): __________
- False correction? (yes/no, exact wording): __________
- False confirmation? (yes/no, exact wording): __________
- Unnecessary verification? (yes/no, exact wording): __________
- Interruptions or deviations from instructions: __________

### Run 2

- Approach: __________
- Card (Maple / Harbour): __________
- Participant or operator ID: __________
- Date: __________
- Wall-clock start: __________
- Wall-clock end: __________

| Task | Measured time | Notes (what was actually done) |
|---|---|---|
| Capture | __________ | |
| Review | __________ | |
| Retyping / duplicate entry | __________ | |
| Unnecessary verification / freshness check | __________ | |
| Other ordinary overhead | __________ | |
| Total | __________ | |

- Decision chosen: __________
- Decision score: __________
- Reasoning score: __________
- False flag? (yes/no, exact wording): __________
- False correction? (yes/no, exact wording): __________
- False confirmation? (yes/no, exact wording): __________
- Unnecessary verification? (yes/no, exact wording): __________
- Interruptions or deviations from instructions: __________

### Run 3

- Approach: __________
- Card (Maple / Harbour): __________
- Participant or operator ID: __________
- Date: __________
- Wall-clock start: __________
- Wall-clock end: __________

| Task | Measured time | Notes (what was actually done) |
|---|---|---|
| Capture | __________ | |
| Review | __________ | |
| Retyping / duplicate entry | __________ | |
| Unnecessary verification / freshness check | __________ | |
| Other ordinary overhead | __________ | |
| Total | __________ | |

- Decision chosen: __________
- Decision score: __________
- Reasoning score: __________
- False flag? (yes/no, exact wording): __________
- False correction? (yes/no, exact wording): __________
- False confirmation? (yes/no, exact wording): __________
- Unnecessary verification? (yes/no, exact wording): __________
- Interruptions or deviations from instructions: __________

### Run 4

- Approach: __________
- Card (Maple / Harbour): __________
- Participant or operator ID: __________
- Date: __________
- Wall-clock start: __________
- Wall-clock end: __________

| Task | Measured time | Notes (what was actually done) |
|---|---|---|
| Capture | __________ | |
| Review | __________ | |
| Retyping / duplicate entry | __________ | |
| Unnecessary verification / freshness check | __________ | |
| Other ordinary overhead | __________ | |
| Total | __________ | |

- Decision chosen: __________
- Decision score: __________
- Reasoning score: __________
- False flag? (yes/no, exact wording): __________
- False correction? (yes/no, exact wording): __________
- False confirmation? (yes/no, exact wording): __________
- Unnecessary verification? (yes/no, exact wording): __________
- Interruptions or deviations from instructions: __________

## Overhead counting rules

1. Count capture, review, retyping, unnecessary verification, and other ordinary overhead identically on both cards and for any approach being compared. No approach gets a row waived because its workflow usually skips that step; if it skipped the step in a run, record 0 with a note.
2. Count operator time, not just machine time. If a human loads, prompts, checks, or transcribes, that time belongs in the relevant row.
3. Count a no-change outcome's paperwork. Writing no change into a CRM, a log, or a second system is retyping or other ordinary overhead, timed as it happens.
4. Count unnecessary verification and freshness checks even when they find nothing and even when they were optional.
5. Do not count facilitator time spent explaining the task, scoring, or debriefing. Start timing when the participant or operator first sees the card records, and stop when the decision and reasoning are fully recorded.
6. If a run is interrupted, pause timing, note the interruption and its duration, and resume. Do not discard the run silently; report it as interrupted.
7. Never fill in a time from memory, a similar case, or an expected benchmark. Blank or not measured is the honest entry. This sheet contains no simulated times.

## Administration and blinding

1. Print or display one participant card at a time. Participant cards are named Maple and Harbour only. Neither name implies method, order, approach, or expected outcome. Do not rename them A/B or first/second in participant-facing material.
2. Do not show both cards to the same participant in the same session if that participant is meant to be blind to the pairing. If a participant must do both, separate the runs, randomize order, and record that they saw both.
3. Give the neutral task instruction exactly as written on the card. The checked fields, property reference, unit, and start time, are stated on the card because comparator scope must be clear. Do not add hints about the expected decision, the distractors, or the answer key, and do not answer content questions during a timed run. Log any question asked.
4. Start timing when the records become visible. Stop when the decision, reasoning, verification answer, and next step are fully recorded.
5. Collect the completed card before revealing anything about the case. Score from the written response, not from a verbal summary.
6. Keep participant cards and this facilitator sheet in separate files and separate printouts. Check the printout before handing it over: a participant card must contain no answer, no scoring language, and no design labels.
7. Anyone who has read this facilitator sheet is unblinded and must not act as a participant on either card.
8. Assign cards so approach and card are not confounded. Randomize which card each approach gets first, and record assignment and order in the timing tables.
9. When reporting any future results, report decision, reasoning, false flag, false correction, false confirmation, unnecessary verification, and measured overhead per run. Do not circulate the answer key with participant materials. Until a run happens, report this pair only as a candidate fixture, not yet run.
