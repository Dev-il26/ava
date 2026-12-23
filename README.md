# AVA | Core v0.1

Private development repository for the AVA AI receptionist and business workflow integrations.

**Local mock only. Live confirmation is blocked.** Core 0.1.0 stores fictional requests in PostgreSQL. A local owner and a fixture calendar can produce `confirmed` without a real booking. Never tell a buyer that a time is confirmed, send an invite, or connect this baseline to live phone, calendar, listing, CRM or messaging services.

## Integrate with the mock

- Start with the [API contract](docs/Ava-Core-v0.1-Contract.md) and [OpenAPI schemas](docs/Ava-Core-v0.1.openapi.json). The signed intake uses the exact raw JSON bytes. Only a trusted adapter may sign.
- Use the fictional [phone](docs/fixtures/phone-normalized.json) or [showing](docs/fixtures/viewing.json) request. The [six owner actions](docs/fixtures/actions.json) are independent examples. Substitute the current approval ID and use a distinct event ID for each intent.
- Read the current appointment after each command. A duplicate receipt can replay an earlier success even after cancellation. Cancellation is terminal. A counteroffer creates a new revision and invalidates the previous approval.
- Keep the buyer-facing response at “Your viewing request is recorded. The realtor still needs to confirm it.”

## What a live showing would require

A current human approval, an authorized realtor calendar check covering availability and travel, and authorized listing-side provider approval must all agree on the business, appointment, approval, realtor, property and unit, time interval and booking revision. Recheck both providers after any slot change. Missing, expired, revoked or conflicting evidence must block confirmation. A CRM acknowledgement cannot authorize a booking. Real reservation and delivery also need independent verification.

The stricter P0 candidate passed **8/8** synthetic policy tests separately. Its code is excluded. The [verification record](docs/verification.md) distinguishes those checks from the release tests.

## Source and test boundaries

[core/](core/) contains the original Python service, SQL, tests, local operations scripts and pinned dependency configuration. [config.example](core/config.example) lists variable names only. The stack generates runtime secrets outside the source tree. Keep credentials, local state, workflow exports, backups and test output out of Git. Raw backup archives contain unencrypted key material.

With an isolated disposable Core instance already running on loopback and its test environment loaded, run `python -m unittest -v tests.test_api` from `core/`. This writes synthetic records. Never run against a shared or production database.

This branch is for source review. The release's Windows wrapper expects its own single directory under `D:\Ava` for setup. A nested Git checkout does not satisfy that layout. Use the original release runbook for any separately authorized installation or recovery. Windows deployment is pending.
