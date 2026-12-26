# AVA-QA-01B | Private execution evidence

Tested against candidate `d8266510fa00406ac2ba2b2b5d58f19d97685145` on BENCH `b9e31233f83704740fbbdb377bb3e0dec04f93f8`. The local dependency tree matched the candidate Git tree `98bca3deed5560d0dac1423641d1c9e26969f5cf` before runner additions. No merge from main. No scoring materials or completed inputs included here.

Linux x86_64, non-root Python 3.12.16, psycopg 3.3.10, PostgreSQL 17.12, bootstrap and migrations 001 through 004, actual Core Uvicorn on loopback. Existing BENCH PATH with `PYTHONTZPATH=""` and `PYTHONDONTWRITEBYTECODE=1`. Each command below ran as a fresh subprocess using the environment's Python. A private in-memory driver piped five lines manually transcribed from the corresponding participant card for B, with the specified single change on each negative. A used empty stdin. It captured stdout and stderr for assertions. No scoring sheet, auto-extracted answers or retained transcript.

```sh
runner=integration/benchmark-rehearsal/routine-candidates/runner/run.py
python -B "$runner" B maple    # exact transcription
python -B "$runner" B harbour  # exact transcription
python -B "$runner" B maple    # substitute only the other showing ID
python -B "$runner" B harbour  # replace the CRM linked revision with ?
python -B "$runner" A harbour
python -B "$runner" B harbour  # advance the CRM capture by one minute
python -B "$runner" A maple
```

**7 passed, 0 failed, 0 skipped** across those commands. A preliminary quoting error in the external assertion driver was corrected before any runner process started.

- Both assisted rounds exited 0. Each printed the original card verbatim and the frozen report with two rows of three Matches, the exact sentence “The fields agree. Booking checks are still outstanding.” and customer confirmation **No**. Checked current and superseded property, unit, Toronto date/time and offset, both capture times, noon clock and the unchanged no-booking/access/travel/write notice.
- The other record ID reached the frozen identity check after a fresh queue read. Exit 2, identity unverified, details withheld, no comparison table or second projection. Both incomplete and plausible-but-corrupt inputs exited 2 before comparison with no results. Both paper runs exited 0 with the original authorized packet only.
- Every process checked the same review and appointment across the signed amendment, actual input and appointment revision 3, superseded revision 2, pending current approval request, and matching current and prior projection fields. Review revision was read independently. Each pre-display check used the assigned history reader and real queue, preview and tag recheck. Both completed comparisons repeated all three reads through EXC. No clipboard operation.
- Every run compared all 17 table sets in both tenants before and after the facilitator round. All 34 unchanged, no confirmation checks or false confirmations. After fixture setup the HTTP log contained only review queue and transfer reads, all 200. Metadata shape and selected sensitive markers checked. Every temporary cluster was stopped and removed and both ports rebound successfully. Separate final check found no matching temporary directory or listener.

Only synthetic functional execution. No human participant, terminal usability study, timing, ROI, live records or provider checks. No historical intake before the imported prior revision tested. No wider suite rerun. C$0.

Tested file SHA-256 values

```text
cb21f6a3d945fdc11228dfe9ab4751d3b95f2a890eee1d12ae040c41d011458a  run.py
3deae0f4bda3a1429cceeb57db0c642c1b7cf2221ecb392c71f325fb6a6db6f1  sandbox_lab.py
```
