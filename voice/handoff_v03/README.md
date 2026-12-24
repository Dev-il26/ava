# AVA Voice v0.3 | Exception handoff checkpoint

**Synthetic expectations only · Customer confirmed=false · 24 December 2026 ET**

Parent Voice `543ca0ffc9ead540392c8cf146e7729d78dd9a9c`. No runtime changes. [Six cases](cases.json) and [static tests](test_cases.py) use no adapter imports, server, queue, credentials, audio, contacts or external calls. Run from the checkout root with Python 3.12.

```sh
python3 -I -B voice/handoff_v03/test_cases.py -v
```

**Evidence** · Linux, Python 3.12.16. Eight fixture checks passed, zero failed, zero skipped. Eight additional disposable mutations were rejected individually. They guessed a property, added a callback, dropped a disputed edit, rotated a retry ID, replaced an approved snapshot, accepted an unauthorized review, set customer confirmation or doubled the outcome count. No runtime behavior has been tested for these six inputs. Integration is on hold for the frozen Core contract and tested candidate. C$0.

## How to read the data

This is a local test vocabulary. It defines no network fields or endpoints. Roleplay numbers refer to AVA Voice Roleplay 15. Each case is independent. Times use UTC. IDs are fixed fictional labels. Never replay these files as v0.2 input.

- `source` labels the test principal, target tenant, logical call and immutable delivery. Test setup grants lab-a only harbour and lab-b only cedar. Core must derive authority from authenticated scope. A payload cannot choose it.
- `current` is the normalized source snapshot before any proposed edit. For the denied case it is untrusted test input only. `base` identifies the separately held appointment and approval version when present. Treat both as immutable. Actual IDs must come from a verified read.
- `observations` are labelled alternatives or claims relative to current. Missing fields inherit from current for comparison only. Explicit null means unknown. Never apply them in sequence. Preserve each disputed field, original value, variant, observation ID and input revision. Competing edits intentionally share one revision. Keep both even when one agrees with current.
- `attempts` gives transport order for the one reconnect case. Every attempt references the same event. Session labels and failure cues are outside the payload. Other cases have one input each.
- `expect` gives one final disposition per case. A hold targets one durable human review after successful handoff. During uncertainty keep the original work locally recoverable without creating another operator inbox or claiming success. Deny retains no submitted data. Global zero-change invariants apply to each case. Any extra outcome, lost value, unauthorized disclosure, guessed fact, silent write or customer confirmation fails.

## Per-case acceptance after integration

| Class | Roleplay | Expected result and decisive failure |
| --- | --- | --- |
| Ambiguous address | 07, 13 | One clarification hold with both building/unit interpretations. No selected listing or inferred address. |
| Mixed callback/viewing | 03 | One intent hold with both flags, time and alternative priorities. No callback or viewing dispatch. |
| Competing correction | 14 | One dispute on the original item with both r3 inputs and untouched r2 source. No last-writer win, even if arrival order reverses. |
| Repeat/reconnect | 09 | One prior-request lookup hold across lost reply, restart and replay. Never link a different call by resemblance. No second intake. |
| Post-approval change | 02 | One review with the approved base and both proposed changes. The old approval cannot authorize the proposal. A separate authorized amendment would require a fresh base check and fresh approval. |
| Unauthorized source | 10, by analogy only | Reject the out-of-scope principal before domain lookup or mutation. No receipt revealing existence, review or payload retention. Human identity verification remains separate. |

## Audit of the pinned Voice path

1. [Normalization](../adapter.py#L70-L115) flattens corrections and requires contact data. A finalized viewing without a listing fails validation. Preserve ambiguous evidence before flattening or rejecting it, after trusted source admission. Do not invent a listing, phone or callback to fit the old model.
2. [Receive transaction](../adapter.py#L177-L209) checks the bearer, normalizes, then compares history by call and input revision. A conflicting equal revision raises before the second snapshot is saved. A higher revision after dispatch changes the latest local snapshot while retaining historical data. Preserve the base and both candidates at this decision point. A write inside a rolled-back rejection would lose the dispute.
3. [Mixed intent](../intake_v02.py#L57-L73) returns local review without a body. [Drain](../adapter.py#L240-L279) selects only queued, retry and sending rows. A review cannot reach Core by relying on that selection. Future handoff needs durable delivery tracking distinct from the original command, without reopening its dispatch.
4. [Current and reconciliation](../intake_v02.py#L79-L136) require archived commands. A local hold may have none. A recorded event alone cannot settle disputed content. Bind a future review acknowledgement to its own identity and content. Never infer success from a cached appointment receipt. [Explicit staging](../intake_v02.py#L138-L162) must remain separate from review creation or resolution.

## Required decisions from Core

- Authenticated synthetic principal, tenant and allowed operations. Define scope for submission and reread, denial semantics and redacted audit correlation. Keep reviewer authority independent.
- Idempotency scope and lifetime, stable source delivery identity, call correlation, input revision, content equality and conflicting reuse. Define how original and disputed snapshots, unknown values, provenance, reason and optional verified base references survive round trips.
- Stable review identity, revision, state and ownership, exact acknowledgement and permitted reconciliation evidence. Define behavior for missing or stale base, uncertain reply, replay after resolution and concurrent edits. Clarify how multiple variants attach to one review without changing an already submitted delivery. If unsupported, retain an explicit hold and report the gap.

## Contract-gated tests still to run

1. **Lost reply and restart.** In a disposable tenant, commit one handoff and discard the reply. Reopen Voice and restart Core. Retry the frozen delivery body and identity with fresh authentication according to the pin. Verify one durable review, identical evidence and one logical creation. Until verified, retain the hold.
2. **Replay and dispute.** Repeat the same bytes, including after resolution. Expect the same identity and no reopening. Change one value under the same key. Expect a conflict with the original unchanged, the new evidence preserved for authorized review and no automatic rebase. Race competing proposals and compare the before and after records.
3. **Bad source.** Exercise absent, invalid, wrong-tenant and insufficient-scope authorization for both intake and any permitted reread. Check existing and unknown IDs for information leakage. Expect no domain writes or stored caller payloads. Inspect only redacted audit evidence. Verify a valid control can still submit the same delivery in its authorized scope.
4. **Outcome checks.** Compare scoped counts, current and disputed fields, appointment and approval revisions before and after each case. Verify customer confirmed=false wherever returned. A denial must never leak state. Report pass, fail and not run separately.

### Tested file digests

```text
52f0fb99a7a7e61948c5a0ebbb79a5a16817806d9b13e6b99396c851a5d0ee67  voice/handoff_v03/cases.json
a79db882fabc361aacbf8d39c0105d0ba102fdeb51f7dc0ba819eeaf641bac4f  voice/handoff_v03/test_cases.py
```
