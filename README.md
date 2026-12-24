# AVA Core 0.2.0 | Safety candidate

**Local mock only. No live bookings or outbound calls.** All booking receipts and inquiry reads include `confirmed: false`. A historical or fictional `status: "confirmed"` is a simulation. The normal server has no enrolled providers and blocks confirmation.

Built on the audited v0.1 foundation. The original contract and verification record in this directory tree describe that earlier version only.

- [Voice and showing handoff](docs/Ava-Core-v0.2-Contract.md) covers signed intake, reconciliation, corrections, callbacks and the approval rules.
- [OpenAPI 3.1](docs/Ava-Core-v0.2.openapi.json) matches the running API. [Synthetic examples](docs/fixtures/) use placeholders.
- [Test evidence and migration](docs/verification-v0.2.md) covers 37 tests, restart checks and the populated database upgrade.
- [Run the isolated Linux suite](core/tests/verify.sh) with `bash core/tests/verify.sh` after reviewing its prerequisites. It creates disposable data. The fictional provider server is confined to this test run and excluded from the runtime image.

Keep the two key roles server-side. [Configuration reference](core/config.example) contains empty names only. Keep secrets, generated files, workflow exports, backups and event contents outside Git. Raw release backups include unencrypted credentials.

Do not attach live phone, listing, calendar, messaging or CRM accounts. No Windows installation, container deployment or integration rollout is part of this branch.
