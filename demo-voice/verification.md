# Voice scenario checkpoint | 24 December 2026 ET

**SIMULATION ONLY · Customer confirmed=false · C$0 incremental spend**

**Voice passed 5, failed 0, not run 0.** Two consecutive fresh runs produced identical summaries. Selecting correction separately passed 1, failed 0, not run 4. [Instructions and pins](README.md) · [Caller scripts](CALLS.md)

Linux x86-64, Python 3.12.16, SQLite, FastAPI 0.141.1, Starlette 1.6.0 and Pydantic 2.13.4. The private connector export matched the combined source manifest for all 14 Voice files plus Core app __init__, config, models, security and main. The runner checks the six imported files again. No adapter or Core source changed.

## Final local output

```text
SIMULATION ONLY | signed Voice + Core validation | scripted receipts
PASS clean-fixture | signed=6 write_attempts=1 reads=5 confirmed=false
PASS provider-block | signed=5 write_attempts=1 reads=4 confirmed=false
PASS correction | signed=10 write_attempts=3 reads=7 confirmed=false
PASS manual-review-conflict | signed=0 write_attempts=0 reads=0 confirmed=false
PASS callback-only | signed=3 write_attempts=1 reads=2 confirmed=false
Voice: 5 passed, 0 failed, 0 not run
NOT RUN here: Core writes, PostgreSQL, Desk, provider checks, live traffic
```

The 24 signed requests comprise 6 write attempts, including one replay, and 18 reconciliation reads. The unmodified Voice adapter handled normalization, durable local storage, dispatch, retry, explicit amendment staging and status projection. Core signed_body checked every request in process and the matching Core input model parsed the bytes. The runner supplied scripted replies. It neither started an API nor committed any remote records.

| Evidence | Result |
| --- | --- |
| Clean request | Reopened queue and replayed the envelope without another write. Internal simulated confirmation projected to manual review. Cancellation projected to cancelled. |
| Missing provider proof | One intake. The adapter continued to report confirmed=false with the scripted approved state. Actual HTTP denial remains a downstream check. |
| Correction | Reopened after dropped reply. Identical bytes, new signature, duplicate receipt. Late change held until explicit staging. Signed base read used the original event. Amendment reused the appointment ID and original approval, then accepted a different approval at r2. |
| Conflicting intent | Reopened the held mixed request. Changed content at the same revision raised revision_conflict. Original snapshot unchanged, zero sends. |
| Callback | Reopened SQLite, verified acknowledged receipt and duplicate suppression. Signed read of scripted pending_review had a callback ID and no appointment ID. |

## Additional checks

- Pinned regressions passed 29/29 and the signed Core probe passed 3/3. From voice/ run `python3 -B -m unittest -q test_adapter test_v02` and `python3 -B check_core.py ../core -q`.
- A separate input check found 24 distinct non-null call, tool, command and action IDs. All seven action shapes with synthetic card fields validated against the existing Showing bridge Action model at `a3077bce6309b67158b63986498331798324d590`. No actions were sent.
- Four negative controls in throwaway copies failed as expected. A changed amendment ID, an unsafe confirmation flag, a missing event list and mismatched Voice source each stopped a successful result.
- The first draft runner failed correction by comparing the base lookup with the next event ID. The corrected runner checks the archived original event during staging. Both full reruns above used the corrected version.

**Downstream not run for these five inputs.** Human approval, actual provider denial and fixture proof, cancellation, approval invalidation, database restart and browser behavior belong to the integrated launcher. The earlier [10/10 combined run](https://github.com/Dev-il26/ava/blob/d9ec7727020d33bfbbc4c1034e6e0c1e81b432e1/integration/verification.md) used other inputs. No phone, customer data, live service, deployment or public access was used.

## Input and runner SHA-256

```text
4ce54cbd6e59c172c8581e9a1611b5635b86aead89fc732b57ad9e1b5cf521eb  demo-voice/run.py
1e139e6b94e0c47fbeb2eda15d4b10f1efee5b50a88363fbed0ee8e711492542  demo-voice/fixtures/callback-only.json
c895cab2b0ee5563fcf4d64f6b4dd1a9fb20ca91db71b40e0e6da4ca850b690a  demo-voice/fixtures/clean-fixture.json
d6be34635281e8c8e0a3e447b39e7ab6238f4df24d265d2f46a1cdeb37ce305c  demo-voice/fixtures/correction.json
fa66fe2bbbdc6db11f1afd1447b71025be79049f29c69f0df2f6310242648cfd  demo-voice/fixtures/manual-review-conflict.json
b39d9c69767dc06d319c256ca355f349bb4f5ba47b716229a9e3eb83fc42a14a  demo-voice/fixtures/provider-block.json
```
