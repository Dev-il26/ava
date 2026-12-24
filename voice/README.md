# AVA voice intake v0.2

Isolated integration of Ava Intake P1 with Core `010ec5395454150324f025ad10f5126d99a39c06`. Core remains authoritative. Use fictional requests only. No live ingress, dialler, background process or deployment is included.

## Reproduce

Use the integration branch or put this directory beside `core/` and `docs/` in the pinned checkout. Run as a non-root Linux user with Python 3.12, Toronto zoneinfo and PostgreSQL 17 tools (initdb, pg_ctl, postgres and psql) on PATH. Use an isolated environment with FastAPI 0.141.1, Pydantic 2.13.4, psycopg 3.3.10 with libpq, Uvicorn 0.52.1 and HTTPX 0.28.1. No installer or service account is needed in a prepared environment.

```sh
set -e
git diff --exit-code 010ec5395454150324f025ad10f5126d99a39c06 -- core docs
cd voice
python -B -m unittest -q test_adapter test_v02
python -B check_core.py ../core -q
python -B pg_v02.py
```

The first command after set checks tracked files in a Git checkout. For the original three v0.1 contract probes also run `python -B check_core.py /path/to/Core-0.1 -q` with the extracted historical tree containing app/. The v0.1 snapshot is separate. Use a clock before the February 2032 fixture slots. Keep Python assertions enabled.

The harness creates temporary credentials, a fresh SCRAM cluster and an HTTP server on loopback. It runs bootstrap.sql, 001.sql and 002.sql on that cluster. It compares the served OpenAPI with the checked-in document at both starts. The first server uses the default provider gate. Only the restarted child uses Core's fictional FixtureRegistry. Owner controls are test-only in the harness. The adapter accepts only the ingress bearer and the Core hook. The harness stops the children and removes its private temporary directory on normal exit.

## Adapter boundary

- Use `intake_v02.Voice`. It extends P1's normalization, transaction log, durable lease and retry policy. `offline.FakeCore` remains the P1 test double. Use a new private SQLite file per trusted business, assistant and agent. The route guard refuses a P1 database in v0.2. No live migration is included.
- `receive(authorization, raw)` accepts the fictional requestViewing envelope. Use a full snapshot with an increasing input revision. Tool IDs correlate replies only. One external call uses one original event ID, vapi followed by a colon and the call ID. Conflicting content at the same stored input revision is rejected. Combined callback and viewing requests go to review. A standalone callback enters pending review without a showing.
- `drain_one(send)` takes a server-only transport accepting path, headers and exact body bytes and returning an HTTP status and decoded object. Raise OSError for transport failures. After a lost reply the worker renews the signature over the unchanged bytes. Wait for the recorded due time. After eight failures use operator review. Only an unchanged outage can be resumed with `resume_outage`.
- `current(send, cid, input_revision)` makes a signed read for an archived command. Local queue receipts are historical. A 409 prompts a lookup and review even if the event exists. A failed lookup leaves the conflict unresolved. A 404 after an uncertain successful write retries the same event. If a newer input interrupts delivery, hold both for review.
- `stage_amendment(send, cid, input_revision, base_revision, approval_id)` is a trusted server operation after agreement on a correction. Use the exact acknowledged Core revision and approval. The adapter rereads before staging a complete snapshot with the same call ID and a deterministic new event per input revision. Core checks that base atomically. An omitted email clears the previous value. A competing writer, disputed receipt, changed approval, callback or terminal state cannot trigger automatic rebasing.
- Never give a caller the internal queue or Core response. Every caller-facing result keeps `confirmed=false`. Acknowledged means recorded only. For a verified pending intake say “Your request was recorded. The realtor still needs to confirm it.” For a callback say “Your callback request is queued for review.” On uncertainty say “This needs a manual check.”

## Rollback

Stop the isolated runner and switch back to the pinned checkout. Preserve any separate queue for review. Do not replay a v0.2 queue through P1. No Core rollback, account action or production change is required.
