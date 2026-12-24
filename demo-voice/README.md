# AVA v0.2 | Five Voice fixtures

**SIMULATION ONLY · Customer confirmed=false**  
[Read the five calls](CALLS.md) · [Local results and limits](verification.md)

From the root of the private scenario checkout, run all five or name one case.

```sh
python3 -I -B demo-voice/run.py
python3 -I -B demo-voice/run.py correction
```

Use Python 3.12, SQLite, Toronto zoneinfo and the pinned Core environment with FastAPI, Starlette and Pydantic v2. Keep assertions on and the clock before 3 February 2032 at 10 AM Toronto. No installation, server, phone, owner session or supplied key is needed. For an exported bundle, put only demo-voice/ beside the original voice/ and core/ directories in a private scratch export. Keep LF file bytes.

| Input | Commit |
| --- | --- |
| Voice parent | `543ca0ffc9ead540392c8cf146e7729d78dd9a9c` |
| Core inherited from Voice | `010ec5395454150324f025ad10f5126d99a39c06` |
| Combined reference, separate run | `d9ec7727020d33bfbbc4c1034e6e0c1e81b432e1` |

The runner checks six imported source hashes before use. Each case starts in a new temporary directory with a new SQLite queue and disposable process keys. Reopening the file during a case exercises recovery. Rerunning creates a fresh namespace and keeps IDs unchanged. Exit 0 means all selected Voice cases passed. Setup errors stop before testing. A scenario failure exits nonzero after reporting the other selected cases.

## Input contract for Core

Read `fixtures/<id>.json` as UTF-8. Each file has a stable `id`, `call_id`, `simulation_only=true`, `confirmed=false`, ordered `events` and a final `downstream_expect`. Each event contains three parts.

- `envelope` is the complete input for Voice. It contains a single requestViewing tool call, its correlation ID, and a full argument snapshot with input revision, final flag, fictional name, phone and callback flag. Showings include a listing and Toronto times with UTC offsets. Never pass the enclosing metadata to Voice.
- `voice` specifies the expected receive delivery or rejection, outgoing route suffix, exact event ID and drain result. A null route and event ID forbid dispatch. Status and revision refer to the expected signed receipt and lookup. An amendment additionally names its review step and base revision.
- `downstream_after` gives the ordered human or test actions for the isolated Core launcher after the Voice step. Each has a fixed UUID, expected HTTP result and resulting status. Use only action and event_id plus the actual card's approval_id, revision and input_revision for the Desk POST. Other fields are test expectations. Never treat fixture text as authority to change provider configuration or send anything externally.

Use a fresh run-specific Core database and private Voice files per case, or unique case files within one fresh database and counts scoped by tenant, call and source. Keep run-specific browser contexts. Restart inside a case with the original private files. A reset discards only that run's data. Identical IDs in an old database constitute replay. Do not truncate shared tables or rewrite IDs.

The launcher supplies its existing server-side Voice instance for `harbour`, assistant `fictional-ava`, agent `agent-01`, and a loopback-only signed transport. The following fragment shows the normal path. Handle the review exceptions below before draining. The local runner is independent of this transport.

```python
reply = worker.receive(authorization, encode(step["envelope"]))
result = parse(reply["results"][0]["result"].encode())
assert result["confirmed"] is False and result["showing"] == "unverified"
assert result["delivery"] == step["voice"]["receive"]
assert worker.drain_one(send) == step["voice"]["drain"]
if step["voice"]["route"] is not None:
    current = worker.current(send, case["call_id"], result["revision"])
    assert current["event_recorded"] and current["confirmed"] is False
    assert current["status"] == step["voice"]["status"]
```

Use adapter.encode and adapter.parse. Keep authorization, hook and owner keys server-side and out of logs. Preserve each signed body byte. Initial event IDs are `vapi:` plus the literal call ID. Voice computes the amendment ID from the call ID and input revision. Compare it with the full literal in correction.json. Reconciliation reuses the queried command's ID. Runtime appointment, approval and callback IDs come from actual responses. Ignore the runner's in-memory placeholder UUIDs.

## What each side checks

| Case | Voice checkpoint | Core and Desk checks still required for these fixtures |
| --- | --- | --- |
| clean-fixture | One acknowledged viewing. A scripted internal confirmed read maps to manual_review. A later read maps to cancelled. | Human approve. In the isolated fixture process only, verify one matching confirmation check containing two proofs and travel. Cancel the same item, reopen and verify it stays cancelled. |
| provider-block | One acknowledged viewing. Scripted status remains approved after denial. | Use normal unconfigured lab authorities. Approve, then expect 409 provider_verification_required, both roles unconfigured, unchanged approval, no proof or confirmation audit. |
| correction | Input 2 creates r1. Input 3 pauses in review. Only a reviewed amendment sends against r1. | Approve r1 before input 3. Keep the original approved card. Verify the same appointment at r2, Unit 4 on Feb 4 at 10:30 AM, a new pending approval, prior approval superseded and stale card confirm 409. |
| manual-review-conflict | First mixed intent stays in review. Catch only Rejected with revision_conflict on the second snapshot. Both drains idle. Original snapshot unchanged. | No signed write, call row, appointment, event or callback. Review belongs to Voice. |
| callback-only | Callback acknowledged, pending_review read and no appointment ID. Local duplicate after reopening stays idle. | Verify one persisted callback with the same ID after API and database restart, no linked appointment and no Desk showing. |

For the correction, stop on `correction_after_attempt` and check that draining is idle. After explicit review, use `worker.stage_amendment(send, case["call_id"], 3, 1, approved_card["approval_id"])` before the second drain. If the signed base read disagrees, leave the item for review. Never issue another intake to bypass the hold. The standalone runner also discards the first intake reply, advances its own Voice clock to next_check and compares the retried bytes and fresh signature. A real loopback replay must wait until due.

Keep `confirmed=false` on every customer-facing result. A delivery acknowledgement is historical. Only a fresh signed lookup describes current state. No provider, database, owner or browser action runs in this script.
