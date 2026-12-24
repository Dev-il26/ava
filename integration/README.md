# Combined AVA acceptance lab

One fictional Voice inquiry goes through the actual Core HTTP service and PostgreSQL into the trusted Showing Desk backend and Chromium. This directory contains only the harness, source manifest and [sanitized evidence](verification.md). It does not deploy services or merge adapter code.

## Inputs

| Component | Immutable commit | Files read |
| --- | --- | --- |
| Core 0.2.0 | `010ec5395454150324f025ad10f5126d99a39c06` | core/ plus eight contract and fixture files under docs/ |
| Voice 0.2 | `543ca0ffc9ead540392c8cf146e7729d78dd9a9c` | voice/ only |
| Showing 0.3 | `a3077bce6309b67158b63986498331798324d590` | showing/ only |

The two adapter commits are each one commit ahead of the Core pin. [sources.sha256](sources.sha256) lists exact Git blob content hashes for all 84 files. The runner checks the manifest digest, every file and the 26 Core blob IDs recorded by Showing before starting any server. The source trees in your checkout are never used as executable inputs.

## Reproduce

Use a non-root Linux account, a trusted local host, LF source files, Python assertions enabled, timezone data for America/Toronto and a clock before the February 2032 fictional appointments. Use the environment for [Core's locked dependencies](../core/requirements.lock) with libpq, PostgreSQL 17 client and server utilities on PATH, Node with Playwright and a compatible installed headless Chromium. No downloads are performed by the lab. Ports 56434, 8000 and 8784 must be free on IPv4 loopback. Do not run the component launchers.

From the root of a full private checkout containing this branch and the three commit objects, run the following in Bash. If using an external compatible Chromium, set CHROMIUM_PATH to its executable first.

```bash
set -euo pipefail
for pin in 010ec5395454150324f025ad10f5126d99a39c06 543ca0ffc9ead540392c8cf146e7729d78dd9a9c a3077bce6309b67158b63986498331798324d590; do
  git cat-file -e "$pin^{commit}"
done
node -p "require('playwright/package.json').version"
unset AVA_PINNED_EXPORT
python -B integration/run.py | tee "$(mktemp)"
```

If Git objects are unavailable, supply an absolute AVA_PINNED_EXPORT directory containing the exact raw pinned file paths from the manifest. The same content checks apply. This was the path exercised with private connector exports. With the lab interpreter, utilities and browser available, the invocation was equivalent to the following.

```bash
set -euo pipefail
export PATH="$PG_BIN:$PATH"
export AVA_PINNED_EXPORT="$PINNED_EXPORT"
export CHROMIUM_PATH="$HEADLESS_CHROMIUM"
"$CORE_PYTHON" -B integration/run.py | tee "$(mktemp)"
```

The runner creates fresh keys and a private temporary SCRAM database, applies bootstrap, 001 and 002 once, and assembles the pinned Desk page in the temporary copy. It starts the normal app, swaps only the API process to the isolated fixture server, then restarts PostgreSQL and returns to the normal app. The bridge stays up throughout. All three API starts compare the served OpenAPI against the pin. The only direct test mutation of application data ages one synthetic approval to exercise expiry.

The harness prints each check immediately. A nonzero exit identifies the failing gate or setup and the gates not run. Gate 2 finishes before gate 1 because the first receipt is deliberately discarded. A complete run ends with `COMPLETE 10/10`. On normal exit or caught failure the harness stops its own processes and discards the cluster and queues. After interruption, retain only sanitized output and rerun cleanly. Do not reuse a partially executed lab.

## Source map

- [run.py](run.py) verifies inputs, manages local processes and supplies isolated credentials.
- [scenario.py](scenario.py) calls the pinned Voice adapter and Showing bridge, verifies exact identity across HTTP and PostgreSQL, and exercises the two tenants.
- [desk.cjs](desk.cjs) reads the real connected queue and closed cards. It blocks non-Desk page requests and rejects authorization or signature headers in browser requests.
- The combined lab uses Voice.receive, drain_one, stage_amendment and current. The final stale intake replay also uses the pinned internal Voice._exchange method to resubmit the original body despite the local duplicate guard. No FakeCore, injected UI state or mock transport supplies a successful response.
