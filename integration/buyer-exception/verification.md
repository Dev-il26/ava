# AVA-EXC-01 | Buyer exception proof

[Open the generated owner report](SAMPLE.md) · [Read the contract](CONTRACT.md) · [Six-pair human guide](BENCHMARK.md)

**Core integrator · TESTED · 25 December 2026 ET · C$0.** Private technical proof awaiting Baku review. This example flags the CRM unit and the showing record's property and time. The buyer's requested change is the comparison reference. The check cannot determine whether an external record is authoritative.

| Input | Exact pin |
| --- | --- |
| Read-only main, rules v1.1 and version register | `1bb49bb16cd9553927348ffc795823b93bd0e166` |
| [Market memo](https://github.com/Dev-il26/ava/blob/fcb54f9fe0d7a92197582a3229800e6a0a119fa7/validation/MARKET_REALITY_CHECK_2026-12-25.md) | `fcb54f9fe0d7a92197582a3229800e6a0a119fa7` |
| [Combined base](../verification.md) | `871624e1b51e6f9a826617fdcf85503dd762a7d4` |
| [Core review and projection contract](../../docs/Ava-Core-v0.3.1.md) | `208739c722ecf259cb42c1adca5e53e6b78546c9` |
| Contract and fixture checkpoint | `446c66fef5ae8a028740a92754c4ebf5340e69f6` |

Branch `feature/buyer-exception-proof` adds only files under `integration/buyer-exception/`. The technical base stays pinned. Installer and recovery remain separate. No external system, API, database schema, permission model or dashboard was added.

## Run the narrow gate

From the candidate root, use an existing non-root Linux lab with assertions, Python and Core lock dependencies, Toronto timezone data, PostgreSQL 17 tools on PATH, loopback ports 56437 and 8000 free and a clock before the fictional February 2032 appointments.

```sh
python -B integration/buyer-exception/gate.py
```

The [gate](gate.py) creates one temporary SCRAM cluster, explicitly applies bootstrap and 001 through 004 and starts the normal Core HTTP service using the existing lab helpers. It generates fresh credentials. Only setup submits fictional signed events. The owner keys required at server startup never authenticate a harness request. No previous suite runs. The gate creates SAMPLE.md when absent and checks existing bytes instead of overwriting them. Expected SHA-256 is `a2e6516d0cffbe211c0410772036703000c30795379e5a169d60a87d96c13e37`.

Actual Linux run with Python 3.12.16, PostgreSQL 17.12, psycopg 3.3.10 and FastAPI 0.141.1. Exit 0. **Nine grouped passes, zero failures, zero skips** on the final targeted run.

```text
PASS exact repeat, CRM unit and showing property/time conflicts, current and authorized superseded Toronto fields
PASS full match without confirmation, offset equivalence, missing source and fields, unverified and unknown values
PASS correction and 15-minute boundaries, stale or future captures and unsupported revision claims blocked
PASS ambiguous, missing, crossed and foreign links refused without fuzzy matching
PASS hold and stale bindings withhold details, direct held/stale preview and obsolete tag returned HTTP 409
PASS Bob current only, read-only observer and foreign credentials refused, Cedar writer without transfer grant denied
PASS 17 source tables per tenant identical, four tasks unchanged, no proof or duplicate work
PASS 34 report evaluations, 55 HTTP reads including direct denials, 67 API records, redaction checks clean
PASS temporary cluster removed, both ports released, authorized owner report generated or verified byte for byte
```

## Evidence and limits

- The [comparator](compare.py) receives a pre-established link and an individual reviewer. The [two example rows](fixture.json) cannot choose the Core endpoint, tenant, review, authority or prior data. For eligible requests it checks exact review and appointment IDs, status and integrity, then uses the frozen preview and copy_check reads. A changed or rejected projection yields no report details. No clipboard, transfer operation or task write is performed. Reads can become stale immediately after the final check. Refresh the inputs before relying on any result.
- Twelve setup requests included signed seed attempts, authenticated link reads and one pre-correction tag. All 55 later HTTP calls were restricted to GET reviews or POST transfer with read-only projection actions. This count includes direct denial checks. The normal report path refused held and stale links before requesting a projection. Separate direct requests verified HTTP 409 for held and old revisions and an obsolete tag. Cedar's writer without a grant received 403 and a credential from the wrong tenant received 401.
- Complete row comparisons covered 17 tenant-scoped tables in both tenants, including review history, snapshots, approvals, tasks and proof checks. Four setup tasks remained four. No confirmation evidence existed. Sampled API metadata and PG log checks covered credentials, identifiers, booking fields, contact and private markers. The report check also rejects raw source identifiers. This is a bounded canary scan.
- Two development assertions were corrected. The initial privacy check matched the substring 2:00 PM inside the noon check time. It now tests the prior time with its delimiter. The log scanner initially flagged the literal route placeholder for review_id. It now verifies the exact permitted route templates and removes only the fixed transfer template before scanning for private values. No component was changed.
- External links, snapshots, checked-field labels and clock are fictional and trusted for this exercise. Acquisition, vendor permissions, real cross-system identifiers and revision availability remain unproved. There is no external lookup or write, customer confirmation, listing approval, travel clearance, live data, deployment or human timing. A static sample is for the authorized history example only. Real customer use, business value and willingness to pay are outside the gate.
