# AVA private v0.3 combined gate

Synthetic Linux lab only. No calls, external services, CRM connection, provider simulation, live approvals or notifications. Customer confirmed stays false. The test owner is a fixture control. Only the trusted supervisor handles individual reviewer keys.

| Component | Immutable source |
|---|---|
| Core parent | `66dbe3efe370ffd079aca56c4d45282f5fb03c47` |
| [Voice](../voice/CONNECTED-v0.3.md) | `36bbe3614ffb8979ccee46f9e26c51ef34170c5f` |
| [Showing](../showing/connected/README.md) | `9eff08cf4279d34e64d6762ef8a41362c0580745` |

The branch contains exact Voice and Showing subtrees on the single Core parent. [Manifest](sources.sha256) covers all 118 input files. [Python](gate.py) verifies it on every invocation. Run from the combined repository root as a non-root Linux user with Python 3.12 in the prepared [Core environment](../core/requirements.lock), Toronto time zone data, PostgreSQL 17 tools on PATH, Node 24, Playwright and compatible Chromium. CHROMIUM_PATH may specify the executable. No installation, credentials or pre-existing database required by the runner. Use before the February 2032 synthetic dates.

## Automated acceptance

```bash
python -B integration/gate.py
```

Keep 127.0.0.1 ports 56437 and 8000 free. Managed sessions use additional ephemeral loopback ports. One invocation owns its temporary directory, private SCRAM cluster, random keys, SQLite files, normal Core and browser. It applies bootstrap, 001, 002 and 003 once. The same data directory is reopened during the lost-reply test. The runner imports helpers without invoking any standalone test suite. See [results and limitations](verification.md).

## Later fictional benchmark for Baku

Use a Linux desktop with a display and full graphical Chromium. From the same prepared checkout, run only the following. Omit the environment override if Playwright already has a compatible graphical browser.

```bash
CHROMIUM_PATH=/path/to/graphical/chromium python -B integration/gate.py --benchmark
```

Wait for **Seeded** and the updated DEMO-UNIT-4 card. This mode seeds one showing through Voice, applies a fictional owner approval and reviewer claim, then explicitly stages the late correction. The harness checks stale refusal before handing over an unassigned, open review. No callback or manual exception is seeded. Keep the operator terminal private.

1. On the managed Showing page check **Needs your review**, booking revision 2, review revision 4, and February 4, 2032 at 10:30 a.m. Toronto time. Keep the card unchanged for the timed comparison.
2. Choose **Preview note**, check it, then **Copy note**. In the adjacent **Mock CRM** tab select **Paste recorded note**. The tab uses only an in-memory recorder. For a manual comparison type into the blank mock field. Keep any comparison fictional and avoid real clipboard contents. No note is persisted.
3. Compare the five lines verbatim. They cover the simulation and customer-confirmation warning, request type and current review label with review revision, assignee and state, requested time in ET, and the verification instruction. Preserve the actual localized time formatting. Do not add booking revision, listing, address, contact, IDs, disputed text, prior values or claims of permission. Close the Showing tab to stop the lab. Finish within 28 minutes.

The [window driver](window.cjs) uses the actual host and managed UI. Only clipboard writes go to a test recorder. The mock tab is a separate local test destination. The headed benchmark is a prepared procedure and has not been run. No human speed, accuracy or savings result is established.
