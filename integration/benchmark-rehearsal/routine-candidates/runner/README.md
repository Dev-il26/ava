# AVA-QA-01B | Private routine rehearsal

Use one assigned card and one method per fresh process. Keep the terminal private. Never distribute this checkout, the facilitator sheet, terminal output or a completed transcript. Use fictional card data only. A report cannot authorize a booking, travel, access or an edit.

## Run from the repository root

Use the existing non-root Linux BENCH environment with Core dependencies, Python 3.12 with assertions, Toronto zone data and PostgreSQL 17 binaries on PATH. Loopback ports 56437 and 8000 must be free. No connection settings, existing database or credentials are needed.

```sh
runner=integration/benchmark-rehearsal/routine-candidates/runner/run.py
python -B "$runner" B maple
```

Select `maple` or `harbour` according to the private assignment. Method `A` opens just the authorized card for a paper decision. Method `B` opens the same card and prompts the facilitator for the comparison. Never show both methods for the same card to a participant. Retain the original facilitator rules for assignment and timing, including every navigation, lookup, entry, retry and verification. This executable does no timing or scoring.

## Manual entry for B

Read the displayed packet in full, including other records. Locate the linked records on that card. Type one space-separated line per prompt in the displayed order. Use the exact spelling and case, bare buyer revision numbers, and the full source-local label including its R. Type each date and time as `MM-DD/HH:MM` on the 24-hour clock in Toronto, 2032 (UTC-05:00 here).

1. Enter the trusted case ID and link issuance. Keep it separate from capture times.
2. Enter the current instruction ID, buyer revision, linked revision, case ID, capture, property reference, unit and requested start.
3. For each external extract enter its own ID, local revision, linked buyer revision, case ID, capture, property reference, unit and recorded start. Look up every value independently.
4. Enter the earlier request ID, buyer revision, receipt time, property reference, unit and requested start.

For uncertainty enter `?` and stop. Never guess, reuse a value from another record or consult the scoring sheet for input. Exit 0 means a completed round, 2 a transcription or comparison stop, 1 a failed setup or gate. Discard any output after a failed run. Check the cleanup message before starting another round.

## Boundary

The original participant files are byte-pinned. Only the displayed case is loaded. The facilitator sheet is never opened. The card supplies the private fixture and validation reference. There is no default entry or prefilled snapshot. External comparison fields come from stdin. The trusted record IDs come independently from the sealed card. Only the linked buyer revision goes into the comparator. Source-local labels, instruction identity, receipt and capture facts are checked separately.

The scratch database starts at the earliest documented request, revision 2. Setup imports that pending fixture directly using Core helpers and tenant-scoped SQL, plus explicit fixture unit mappings. It never invents a revision 1, backdates Core events or writes snapshots directly. Core triggers create the review and snapshots. Core processes a signed HTTP amendment to revision 3 on the same appointment. The previous approval request must be superseded. No approval is granted.

The fixed lab tenant, reviewer and Core test contact/agent placeholders are technical setup only. They are independent of card names and never used as comparison facts. The comparator clock is noon Toronto on February 2, 2032. HTTP signatures, database audit times and future-slot checks retain the real host clock. Use before the fictional slots expire. See [private evidence](EVIDENCE.md).
