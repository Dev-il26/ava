# AVA v0.2 | Private Linux demo

**Fictional requests only. Customer confirmed stays false.** A local owner token represents the operator. No calls, messages, invitations, reservations or provider accounts are involved. Run only on a trusted, isolated Linux workstation. Never connect this lab to production.

## Start and control one demo

Use a full private Git checkout of this branch with the objects listed below available locally. Commands start at the repository root. Use a non-root Python 3.12 environment with [Core dependencies](../core/requirements.lock), libpq, Toronto timezone data and PostgreSQL 17 tools on PATH. Node needs Playwright and a matching Chromium. If using an external Chromium, set CHROMIUM_PATH to its executable before launch. The launcher does not install anything. Keep Python assertions enabled. The fictional appointments begin on 3 February 2032.

**Terminal A** owns the lab. For a presentation, use a Linux desktop with a graphical Chromium and display.

```bash
python -B demo/ava.py launch --headed
```

For automated checks use `python -B demo/ava.py launch` instead. Wait for `state=ready` in the JSON output. The launcher opens a fresh managed window or headless context. The window carries a nonsecret run identifier. A regular browser tab has no run identifier and is refused. No owner or signing key goes to Chromium.

**Terminal B** controls that same local session. Submit one command at a time. The following sequence follows the Showing team's order. Pause between commands for the presenter.

```bash
python -B demo/ava.py status
python -B demo/ava.py run provider-block --step
python -B demo/ava.py next
python -B demo/ava.py next

python -B demo/ava.py reset
python -B demo/ava.py run correction --step
python -B demo/ava.py next
python -B demo/ava.py next

python -B demo/ava.py reset
python -B demo/ava.py run manual-review-conflict

python -B demo/ava.py reset
python -B demo/ava.py run callback-only

python -B demo/ava.py reset
python -B demo/ava.py run clean-fixture --step
python -B demo/ava.py next
python -B demo/ava.py next
python -B demo/ava.py next
python -B demo/ava.py shutdown
```

The runner drives the actions. **Observe the browser without repeating the clicks.** In step mode, pause at the new request, approval and any simulated result. Use next until last_result.complete is true. Omit --step for an uninterrupted case. Status reports current counts, the Voice queue dispositions and the last checked outcome. Keep IDs and operator output private. The automated runner checks the audit history, approval and revision. For callbacks and review, use private operator evidence. Neither case creates a Desk appointment.

| ID | What to verify |
| --- | --- |
| provider-block | The managed browser shows both unconfigured checks after a real HTTP 409. No proof is stored. |
| correction | One appointment moves from approved revision 1 to pending revision 2. The earlier card is rejected. |
| manual-review-conflict | Same-revision change rejected, mixed intent preserved in Voice and no Core writes. |
| callback-only | Pending review, same callback ID after restarting the private database and API and reopening Voice. |
| clean-fixture | Fictional calendar, travel and listing proof allow an internal simulation. The normal API is restored **before** the pause. Advance to cancel and verify the same closed record after a lab restart. |

## Inputs and attachment contract

| Source | Fixed commit | Integrity |
| --- | --- | --- |
| Core | `010ec5395454150324f025ad10f5126d99a39c06` | [84-file source manifest](../integration/sources.sha256) |
| Voice | `543ca0ffc9ead540392c8cf146e7729d78dd9a9c` | Only voice/ from this pin |
| Showing | `a3077bce6309b67158b63986498331798324d590` | Only showing/ from this pin |
| Combined harness | `d9ec7727020d33bfbbc4c1034e6e0c1e81b432e1` | [Six file hashes](integration.sha256) |
| Voice scenarios | `f030d4210c2113783dcecb5e6dbd224478507ed8` | [Five JSON hashes](voice.sha256) |
| Showing presentation | `0a1a21c6ee9d8f5461aff46abc1943338800ae5c` | [Three presentation hashes](walkthrough.sha256) |

The last two are separate attachments. The four implementation pins stay fixed. Use the original [Voice cases and caller script](https://github.com/Dev-il26/ava/tree/f030d4210c2113783dcecb5e6dbd224478507ed8/demo-voice) and [Showing operator sheet and owner cards](https://github.com/Dev-il26/ava/tree/0a1a21c6ee9d8f5461aff46abc1943338800ae5c/demo-walkthrough). The launcher never executes the other teams' runners. Their transcripts and presentation files are not imported into the application.

Default input is the raw Git blob at `demo-voice/fixtures/<scenario>.json` in the Voice scenarios commit. An exported copy must be byte-identical UTF-8, including LF endings. To use raw exports instead of local Git objects, provide an absolute AVA_PINNED_EXPORT root containing the 84 manifest paths for Terminal A and set AVA_DEMO_FIXTURES to the exported five-file fixtures directory for Terminal B. The following invocation selects one exported case.

```bash
python -B demo/ava.py run correction --input "$AVA_DEMO_FIXTURES/correction.json" --step
```

The file must match the chosen ID and SHA-256. It carries id, call_id, simulation_only=true, confirmed=false, ordered events and downstream_expect. Each event has envelope, voice and downstream_after. Only the requestViewing envelope goes to Voice. Route, event IDs, response codes, revision counters and status are expectations. The runner reads fresh server IDs and uses the fixture's fixed event UUIDs for the Desk. No caller-supplied approval or credential is accepted. Unknown or altered files fail before any Voice dispatch. A new scenario set requires a separately reviewed manifest update.

## Isolation and recovery

The harness verifies the combined source, input bytes and served OpenAPI. PostgreSQL binds to 127.0.0.1 port 56434, Core to port 8000 and the trusted bridge to port 8784. Only one launcher may run per OS user. Operator commands use a mode-0700 private directory under /tmp, with no control HTTP server. The epoch prevents accidental stale writes and is not individual user authentication.

Reset stops the owned children, removes the private temporary directory and starts a new run with fresh keys, cluster, SQLite queue and browser. It never clears a shared table. The positive step briefly replaces the normal API process with Core's existing test process. No production flag enables positive proofs. Core and PostgreSQL restarts in the two named cases occur only inside that disposable run. No machine restart or background startup task is involved.

Use shutdown or Ctrl+C in Terminal A. A failed gate stops the lab. If the process was forcibly killed, check the previous terminal and owned processes before recovery. Do not remove data, kill unknown listeners or reuse an existing database. After verifying no launcher or lab processes remain, move aside only your stale `/tmp/ava-v02-control-<uid>` directory and relaunch. A hard kill can leave private temporary state and needs manual inspection.

## Verification commands

With the demo stopped, run these separately in the prepared environment. The combined harness uses a one-shot port check. Run it first from a clean host or allow old TCP connections to expire.

```bash
python -B integration/run.py
python -B demo/verify.py
```

See [observed results](verification.md) for the exact boundaries, including the browser and export modes tested.
