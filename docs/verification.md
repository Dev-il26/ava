# Core 0.1.0 verification record

23 December 2026 | Private source baseline

## Provenance

| Input | SHA-256 |
| --- | --- |
| Original v0.1 source archive | `7dbc1c00211e85f18b1a8c96ee8575b56943052ea9e281b57206f0abd9d38712` |
| P0 kit | `38a970b5476c782f4d1eb1a0cecefb837bf1acd868fa7005d65068e976b06984` |

All 32 original entries matched the P0 hash list. The 24 retained source, test and configuration files preserve the release content. Git stores normalized line endings and restores CRLF for PowerShell via the original attributes. The repository replaces release packaging and operational notes with a source README, ignore rules, empty configuration reference and integration documentation. The OpenAPI copy omits recorded examples. Fixtures use fictional contacts and placeholder approval IDs.

## Release checks

In a fresh Linux x86-64 lab, the retained source passed **14/14** HTTP and database tests with Python 3.12.16, FastAPI 0.141.1 and PostgreSQL 17.12. Coverage includes authentication, tenant isolation, duplicate delivery, races, rollback, approval revisions and cancellation. The fictional buyer demo created a request, approved it, simulated confirmation and cancelled. Its detail checksum matched after restarting both PostgreSQL and the API. Compose configuration validated without starting containers.

The earlier P0 run also exercised local n8n with synthetic signed intake and an isolated PostgreSQL restore. Its backup was unencrypted. Those checks were not repeated for this source import. Windows, WSL, Docker runtime and live providers remain unverified here.

## Separate P0 preview

The earlier `0.1.0+gate.preview` run passed **8/8** with synthetic provider adapters and PostgreSQL. The cases covered both providers required, missing adapters, untrusted or negative results, stale or future evidence, mismatched identity or slot, timeout and retry, fresh checks after counteroffer, and stale receipts after cancellation. Without adapters the preview returned HTTP 409. Client-supplied evidence was rejected with 422.

These are preview results only. No preview files, provider implementations, credentials, database contents, raw evidence or execution logs are included. Core 0.1.0 does not enforce the two-provider rule.
