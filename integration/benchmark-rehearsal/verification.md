# AVA-BENCH-01 | Technical rehearsal evidence

**Core integrator · TESTED · December 25, 2026 ET · C$0**

Private branch `feature/exception-benchmark-rehearsal` from [accepted EXC](https://github.com/Dev-il26/ava/tree/44d98be23438f9e4b1391bc4ca07409f25117b7b/integration/buyer-exception) at `44d98be23438f9e4b1391bc4ca07409f25117b7b`. Only additions under `integration/benchmark-rehearsal/`. [Rules v1.1](https://github.com/Dev-il26/ava/blob/b14e9d032d4c9cea5e2378409f1e85dae2b58d37/rules.md) and [register](https://github.com/Dev-il26/ava/blob/b14e9d032d4c9cea5e2378409f1e85dae2b58d37/VERSION_HISTORY.md) read through private GitHub. [Worksheet](https://github.com/Dev-il26/ava/blob/8581bbb9eebcd834a3c6c5ea1ec6606a87df8050/validation/AVA_DESIGN_PARTNER_TRIAL.md) at `8581bbb9eebcd834a3c6c5ea1ec6606a87df8050`. No interface or contract changes.

## Reproduce

Use the [existing lab prerequisites](README.md). Actual command from this directory, on non-root Linux with Python 3.12.16, PostgreSQL 17.12, psycopg 3.3.10 and FastAPI 0.141.1

```sh
python -B dry_run.py
```

[Driver](dry_run.py) starts [the same foreground executable](rehearse.py) as a subprocess with no extra options. A finite stdin transcript exercises A and B on each of four cards plus seven invalid submissions and `end`. The parent checks stdout in memory. The foreground executable does not load the driver, answer key or a stored comparison. The frozen EXC helper module loads its own unused example fixture on import. No existing suite or sample generator runs.

**Exit 0 · 7 grouped passes · 0 failures · 0 skips** in one fresh lab. Captured output

```text
Checks OK | four access stops | 34 table sets unchanged | 5 tasks | logs clean | queues 22 previews 2 tags 2
Private lab removed and both ports released.
PASS elm same raw pack A/B, three differences
PASS reed same raw pack A/B, three differences
PASS ash same raw pack A/B, stale stop
PASS pine same raw pack A/B, stale stop
PASS unknown card, unknown input, missing ID, decoy, tenant swap, edited capture and unit refused
PASS held review, current-only, observer and foreign key stopped before packet release
PASS read-only state, trace counts, canaries and private teardown
```

- One temporary SCRAM cluster, loopback only. [Lab](private_lab.py) reuses existing PG and API helpers. Bootstrap then 001, 002, 003 and 004, readiness, five signed viewing requests and five amendments. One deliberate changed-body retry returned 409 for an inaccessible held control. Each binding came from the actual receipt and authenticated queue. Random server credentials stayed inside the lab. No owner API requests.
- Each A output contained only the same original card as B and an ordinary-work instruction. B built both candidate rows from typed inputs. ELM and REED verified the exact current and superseded Toronto values, CRM unit difference and showing property and time differences. ASH stopped on a pre-issue capture and PINE on excessive age. Neither stale comparison printed a projected field. Both arms still have their original fictional records. All four B outputs said no customer confirmation.
- Four pre-display probes used the same packet gate. A held review, Bob with current-only permission and the observer each read the queue with HTTP 200 but could not open a card. A Cedar credential on Harbour returned 401. Twenty-two queue calls after setup include four probes, fourteen authorized packet opens and four comparator reads. Two previews and two successful tagged rechecks occurred over real loopback HTTP. Only review GET and transfer POST routes occurred after setup.
- Exact before/after ordered rows matched across 17 tables per tenant (Harbour and Cedar), including tasks, evidence, reviews and audit. Five seeded tasks stayed five. API log field allowlist and API/PG canaries covered generated secrets, seeded IDs, fictional buyer values, conflict marker and property prefix. The driver also checked selected output canaries. Temp directory absent and both ports reusable on normal exit. Forced-kill recovery was outside this exercise.
- Frozen comparator SHA-256 `c2077a97a1f5d348b81872ffdd1aa6880d563f976dbe43014d3de9b33c91cf69`. Frozen EXC gate SHA-256 `875a4c49530e17098a737a41153b29931748da35d534f0279c585aacb85a2c6e`.

**NOT RUN** · Human or incumbent A/B work, timings, six eligible pairs plus six controls, vendor access or proof of real cross-system identity. A exercises packet delivery only. B exercises transcription and real comparison using synthetic evidence. A prepared worksheet cannot reproduce vendor search or extraction cost. Baku owns acceptance and any later authorization. No deployment, contact, provider traffic or commercial result.
