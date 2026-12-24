# Voice exception delivery | Private v0.3 evidence

**24 December 2026 ET · Synthetic only · Customer confirmed=false · C$0**

[Adapter](review_v03.py) · [Focused checks](test_review_v03.py) · [HTTP and PostgreSQL runner](review_lab_v03.py) · [Frozen inputs](handoff_v03/cases.json)

This report supersedes the integration status in the unchanged prep notes. The branch adds only voice/ to tested Core. The 14 original Voice files and three prep files retain their exact Git blobs. The new adapter handles already normalized exception evidence separately from the v0.2 appointment path. There is no automatic conversion of old queues.

| Input | Frozen commit |
| --- | --- |
| Core parent | [66dbe3efe370ffd079aca56c4d45282f5fb03c47](https://github.com/Dev-il26/ava/commit/66dbe3efe370ffd079aca56c4d45282f5fb03c47) |
| [Review contract](../docs/Ava-Core-v0.3-review.md) and [OpenAPI](../docs/Ava-Core-v0.3-review.openapi.json) | [76d16ee55acb7522507afad9d1036a0188bcfcad](https://github.com/Dev-il26/ava/commit/76d16ee55acb7522507afad9d1036a0188bcfcad) |
| Voice | [543ca0ffc9ead540392c8cf146e7729d78dd9a9c](https://github.com/Dev-il26/ava/commit/543ca0ffc9ead540392c8cf146e7729d78dd9a9c) |
| Voice prep | [dcaf8efef8a81dce57e95738297d5a9580bd4ec6](https://github.com/Dev-il26/ava/commit/dcaf8efef8a81dce57e95738297d5a9580bd4ec6) |

## Reproduce

Use non-root Linux with Python assertions enabled, Toronto timezone data, the [Core dependencies](../core/requirements.lock) and PostgreSQL 17 programs on PATH. Run from this checkout's root with loopback ports 56437 and 8000 free. No separate services or supplied keys are needed.

```sh
set -e
python -B voice/test_review_v03.py
python -B voice/review_lab_v03.py
```

The runner imports the pinned Core lab's process helpers. It creates its own SCRAM cluster, explicitly applies bootstrap, 001, 002 and 003, starts the normal API on IPv4 loopback and compares the served review paths and schemas to the supplement. It generates disposable credentials, restarts the API and database on the same private data, then removes the cluster and verifies both ports are free. It does not run the Core test suite. The two synthetic control viewings have February 2032 times. Run before those dates.

## Results

Linux x86-64, Python 3.12.16, PostgreSQL 17.12, psycopg 3.3.10 and FastAPI 0.141.1. **Six integrated cases passed, zero failed, zero skipped. Eight outbox tests passed, zero failed, zero skipped.**

| Frozen case | Observed outcome |
| --- | --- |
| ambiguous-address | One open manual review. Both address interpretations and missing unit survived detail reread. No property selected. |
| mixed-callback-viewing | Two independent Voice outboxes posted concurrently. One original and one duplicate shared a review ID. Both intent choices survived and no callback or viewing was created. |
| competing-correction | Both input revision 3 alternatives survived, including the option matching the old time. A changed body from another outbox returned HTTP 409 on the original event. Both the rejected evidence and original were retained. No replacement event. |
| repeat-reconnect | Dropped the committed reply, assigned and resolved through an individual reviewer, then restarted PostgreSQL, API and reopened SQLite. Retry returned the original review ID with duplicate=true, identical bytes and a new signature. A second replay preserved the resolved detail and three audit entries. |
| post-approval-change | One manual review with both the proposed property and time. The separately seeded approved appointment and approval stayed unchanged. |
| unauthorized-source | Voice denied before admission, with zero queued entries. Separate HTTP probes rejected missing, wrong-role, wrong-tenant and tampered signatures with 401 and an invalid signed source with 422. The review credential could not submit a viewing. |

Five manual reviews total, four open and one resolved. No manual review linked a callback, buyer or appointment. Two existing controls deliberately used the same opaque source call references as the edits. Both their review cards and complete domain rows remained unchanged. The other tenant had no reviews and could not fetch the resolved item. No callback, proof or customer confirmation was created.

The focused suite covers pre-parse rejection and route isolation, the exact 12-row limit, durable overflow holds, invalid receipts, expired leases, an edit during dispatch, bounded retries and permanent denial. The initial log scan matched the word “viewing” in the static seed route. The final scan separately checks route templates and excludes that exact template from the value scan. It checks sampled business IDs, secrets, signature values, disputed bodies and value markers against API and database logs. Core generates its own request correlation IDs. The adapter logs nothing.

## Combined lab interface

Use a private directory with mode 0700 and a separate SQLite file per tenant and authenticated source. Provide a distinct random 64-character lowercase hex ingress secret per source and the dedicated tenant REVIEW_HOOK on the server. The tenant and principal come from trusted route configuration. Keep owner keys and reviewer credentials out of the adapter. From a Python worker with voice/ on its module path, use the following pattern for a valid normalized input.

```python
from adapter import encode
from review_v03 import ReviewHandoff

worker = ReviewHandoff(path, tenant=tenant, principal=principal,
                       source_key=source_secret, review_hook=tenant_review_hook)
raw = encode({k: case[k] for k in ("source", "current", "observations", "disputed", "base")
              if k in case})
result = worker.receive(authenticated_principal, route_tenant, presented_secret, raw)
assert result["confirmed"] is False
phase = worker.drain_one()
```

The caller must handle Rejected as a refusal. Never derive the trusted route or presented secret from the case. The source's stable delivery label is the event ID. Retry the same delivery, even after reconnect. A call label conveys no authority to link, modify or deduplicate a booking. Do not forward case IDs, instructions, attempts, expectations, contacts or transcripts. The only built-in transport posts signed bytes to the loopback review hook without a bearer, proxies or redirects. The optional send callable is a trusted test seam. Invoke drain_one again when work is due. No background worker starts.

Each group begins with an other row carrying the current revision and shared facts, plus the alternative label, revision and ordered field names. Original/proposed rows follow in that order. Missing sides stay null. Building uses other with a building label, priority uses intent, prior_call uses identity. The wire revision is the highest proposed input revision. Local evidence preserves the full normalized original, including any unrelated base labels. No base appointment or approval identifier is used as an instruction to Core.

The outbox persists canonical evidence, immutable wire bytes, lease, attempt count, due time, latest signing timestamp and receipt reference. Counts expose only aggregate phases. Acknowledged means Core accepted a review delivery. Only the authorized reviewer can check or decide its current status. Use the same file across restarts. A 60-second lease fences a late sender. Retry transient failures with backoff up to eight attempts. A receipt mismatch, permanent rejection, conflicting reuse, exhausted retries or unrepresentable evidence needs operator investigation. Do not mint another event, clear disputed evidence or infer success. Counts and held evidence are local delivery diagnostics, not a second user queue.

## Limits

The adapter accepts bounded synthetic evidence up to 32768 bytes. Oversized or unparseable ingress and unauthenticated requests are rejected before admission. Authenticated, addressable evidence that cannot fit 12 rows, 160 characters per side or the 16384-byte Core limit stays in a durable local hold. All five allowed fixtures fit. Core has no Voice read or amendment authority on a review, so a changed submission cannot append to a delivered review. The divergent evidence stays local for explicit reconciliation. The queue uses plaintext private SQLite for this synthetic lab. No real caller, live speech, CRM, provider, Windows, Showing UI, combined gate or deployment was tested.

### SHA-256 of tested sources

```text
2a9e6368ccd993578109f27229d2726717b058b23fe71afa48c74936105a0f09  voice/review_v03.py
59adabcb65319662549bce6dc4b9941ea566dfe5d134982bd76afa0e9dc58485  voice/review_lab_v03.py
a169e5819cfbb1603605e06f0b1ca59b63649c302f61597c51b8aa7a2ed3dd12  voice/test_review_v03.py
52f0fb99a7a7e61948c5a0ebbb79a5a16817806d9b13e6b99396c851a5d0ee67  voice/handoff_v03/cases.json
```
