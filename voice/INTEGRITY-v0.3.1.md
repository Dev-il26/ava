# AVA-031-VOICE | Same-review conflict delivery

**Voice tested · 24 December 2026 ET · Private synthetic data · C$0**  
Coordinator acceptance and the combined Desk gate remain separate.

| Input | Exact commit |
| --- | --- |
| Private main rules and register, read only | `5e5af8568b124b42eefedd6231d03ca662dd7911` |
| Core parent | `7be3ecd17decef77285401c484a08a5811ad551f` |
| [Contract](../docs/Ava-Core-v0.3.1.md) and [OpenAPI](../docs/Ava-Core-v0.3.1.openapi.json) | `208739c722ecf259cb42c1adca5e53e6b78546c9` |
| Voice import, 21 unchanged files | `36bbe3614ffb8979ccee46f9e26c51ef34170c5f` |

Branch `feature/v0.3.1-integrity-voice` adds the prior Voice subtree plus [adapter](integrity_v031.py), [outbox checks](test_integrity_v031.py), [HTTP runner](integrity_lab_v031.py) and this report. No edits to Core, the original Voice files, Showing or main.

## Reproduce

Run from this branch's root on non-root Linux with the [Core lock](../core/requirements.lock), Toronto timezone data, PostgreSQL 17 tools on PATH, assertions enabled and loopback ports 56437 and 8000 free. Use a clock before the February 2032 fictional appointments.

```sh
set -e
python -B voice/test_integrity_v031.py
python -B voice/integrity_lab_v031.py
```

The runner creates a temporary SCRAM cluster, applies bootstrap, 001, 002, 003 and [004](../core/db/004.sql) explicitly before API startup, and restarts PostgreSQL and the normal API on the same data. It reopens SQLite and checks both ports and directory cleanup. It uses existing Core and Voice test helpers without running either prior suite. Only the independent test controller has reviewer and adjudicator keys.

## Actual results

Linux x86-64, Python 3.12.16, PostgreSQL 17.12, psycopg 3.3.10, FastAPI 0.141.1. **HTTP/PG 10 passed, 0 failed, 0 skipped. Outbox 6 passed, 0 failed, 0 skipped.**

| HTTP/PG gate | Observed result |
| --- | --- |
| Migration and contract | Version 4 ready. Conflict operation and three relevant models matched the supplement. An approved fictional viewing served as a control with the same call label. |
| Lost original | Dropped the committed intake response. A competing proposal arrived. Reopening Voice replayed identical original bytes with a fresh signature and recovered the same receipt before reporting. |
| Local discrepancy | Only the five signed notice fields went over the conflict route. Both hashes matched the stored wire bytes. The resolved review reopened unassigned, its details were withheld, and assignment failed while held. The first notice reply was discarded. |
| Restart | The pending notice survived database and API restart and reopening Voice. Its retry used identical notice bytes with a fresh signature. Revision 4, generation 1 and the original review ID persisted. |
| Binding and roles | Wrong review, event, accepted digest and foreign binding returned 404. Equal digests returned 422. A reviewer signing attempt, wrong tenant key and source clearance attempt returned 401. No state change. |
| Adjudication | Only the test adjudicator retained the original. A duplicate local delivery did not clear the stored observation. Explicit notice reconciliation observed held=false, intact disputes and an open review. |
| Independent changed delivery | A second worker with no prior local receipt encountered HTTP 409 during ordinary signed intake. It stopped locally. The original worker reported the corresponding digest. Both paths shared generation 2. Stale clearance failed and replaying the first signal and accepted original left the newer hold intact. |
| Domain comparison | One manual review alongside the unchanged control card. Two hold audit entries and one explicit clear. No foreign review, source mutation, callback, booking, proof or customer confirmation. |
| Redaction | API metadata shape and sampled secrets, signatures, fingerprints, business identifiers, disputed values and contact markers checked against API and PostgreSQL logs. Core generates its own request correlation IDs. This is a scoped canary check. |
| Cleanup | Temporary data removed and both ports released. |

Six focused local cases covered unavailable or identical wire representations, pre-delivery and legacy discrepancies, ingress scope, late lease completion, rejected or inconsistent signal replies, and retry order with a newer variant.

## Integration handoff

Import `IntegrityHandoff` from `integrity_v031` with voice/ on the trusted backend's Python path. Use the [existing server-only configuration and normalized input](CONNECTED-v0.3.md). Replace the worker class for this gate and use one private SQLite file per tenant and source. Do not mix worker versions on that file. The caller supplies the stable original delivery ID. Never derive a binding from a call label or a reviewer page.

1. Call `receive(principal, tenant, credential, raw)` for each normalized input. Authentication precedes parsing. The exact original delivery remains in the old outbox. The new notices table keeps the canonical divergent evidence and exact candidate wire bytes. No second intake or replacement event is generated for a known discrepancy.
2. Drive `drain_one()` until idle and revisit when retries are due. A lost original needs the original receipt first. A notice uses the tenant REVIEW_HOOK and exact SHA-256 digests with no bearer. Each attempt has a fenced 60-second lease. Transient failures retry with backoff up to eight attempts. No background process starts.
3. `status(event)` is private diagnostic state. Pending or escalated results have no last_observed value. Only a validated conflict response can yield core_held or core_not_held. Observations are historical. Call `reconcile(event)` on a previously observed notice and drain again for an explicit refresh. A duplicate receipt never establishes current integrity. Only Core can authorize an action. Every returned customer confirmation flag stays false.
4. An independent HTTP 409 supplies no trustworthy receipt pair. Preserve the original and competing evidence at their respective sources. Use the accepted worker's local discrepancy path when exact matching evidence is available. Otherwise escalate locally. Never send a divergent review just to raise a hold. Legacy conflicts lacking a frozen wire, malformed or oversized variants, changed local metadata with identical wire bytes and unbound responses stay unverified. Local escalation cannot itself block Core.

No automatic hold clearance, production storage, live phone, Desk/browser, combined gate, provider, CRM, Windows, deployment or full old regression was exercised. Private SQLite contains synthetic evidence in plaintext. Core owns the next integrated check.

### Tested files

```text
d7dfb62277f3853b828d82d09f7b30d5f903c2a1be32f451c527356ab962e46d  voice/integrity_v031.py
6acff2f2987fc26ea5a22d2812fd3bc39be2e7192c802448a22959d2863099e5  voice/integrity_lab_v031.py
ae4d5f83203bb9cdb7b190b688a93daacfad1d0e0cb82427e0d2af9fd9c96e04  voice/test_integrity_v031.py
```
