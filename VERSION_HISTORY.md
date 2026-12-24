# AVA — Version history, active work and handoffs
Updated 2026-12-24 14:38 ET • Canonical coordinator register • Read [rules.md](rules.md) first.

**Current product:** Private fictional real-estate desk workflow, from structured phone intake to durable backend to reviewer desk. Not a live phone/CRM/showing system; no customer confirmation. No merges or deployments. C$0 incremental spend. `main` is documentation only; implementation lives on source branches. Accepted releases below are immutable commit pins, not moving branch tips.

## Accepted baselines and evidence
| Version | Component / verified pin | Acceptance and evidence |
|---|---|---|
| v0.1 foundation | Core `5179ddc34ce11f91b02e97cfce343fc2f16a95a4` | 14/14 initial Linux tests |
| v0.2 | Core `010ec5395454150324f025ad10f5126d99a39c06` | 37/37 backend safety tests |
| v0.2 | Voice `543ca0ffc9ead540392c8cf146e7729d78dd9a9c` | Runtime HTTP/PG, outbox and regression evidence: [verification](https://github.com/Dev-il26/ava/blob/543ca0ffc9ead540392c8cf146e7729d78dd9a9c/voice/verification.md) |
| v0.2 | Showing `a3077bce6309b67158b63986498331798324d590` | [Verification](https://github.com/Dev-il26/ava/blob/a3077bce6309b67158b63986498331798324d590/showing/verification.md) |
| v0.2 | Combined `d9ec7727020d33bfbbc4c1034e6e0c1e81b432e1` | 10/10 synthetic integration; [evidence](https://github.com/Dev-il26/ava/blob/d9ec7727020d33bfbbc4c1034e6e0c1e81b432e1/integration/verification.md) |
| v0.2 | Demo launcher `b36139894496e6002738be29d88ddfe3127cb991`; walkthrough evidence `604a57dfe310098be4bc272c0bd74c62717e470f` | Two full 5/5 runs; [evidence](https://github.com/Dev-il26/ava/blob/604a57dfe310098be4bc272c0bd74c62717e470f/docs/demo-v0.2-two-walkthroughs.md) |
| v0.3 | Core contract `76d16ee55acb7522507afad9d1036a0188bcfcad`; implementation `66dbe3efe370ffd079aca56c4d45282f5fb03c47` | Explicit migration 003, 14/14 real HTTP/PG17; [contract](https://github.com/Dev-il26/ava/blob/76d16ee55acb7522507afad9d1036a0188bcfcad/docs/Ava-Core-v0.3-review.md), [verification](https://github.com/Dev-il26/ava/blob/66dbe3efe370ffd079aca56c4d45282f5fb03c47/docs/verification-v0.3-review.md) |
| v0.3 | Voice `36bbe3614ffb8979ccee46f9e26c51ef34170c5f` | 6 actual HTTP/PG + 8 outbox checks; [evidence](https://github.com/Dev-il26/ava/blob/36bbe3614ffb8979ccee46f9e26c51ef34170c5f/voice/CONNECTED-v0.3.md) |
| v0.3 | Showing `9eff08cf4279d34e64d6762ef8a41362c0580745` | Eight grouped PG/Chromium checks; [evidence](https://github.com/Dev-il26/ava/blob/9eff08cf4279d34e64d6762ef8a41362c0580745/showing/connected/verification.md) |
| **v0.3** | **Combined `4199aa27b8b11446a4fdaa4f507a27adf705aaf2`** | **Latest accepted private technical baseline**, 9/9 grouped real PG17/003, HTTP, Voice and managed Chromium; [evidence](https://github.com/Dev-il26/ava/blob/4199aa27b8b11446a4fdaa4f507a27adf705aaf2/integration/verification.md). Baku verified provenance and reports, not independent rerun. Business benchmark NOT run. |

## Active v0.3.1 work register (do not duplicate)
| Task | Owner | State / scope | Dependency and acceptance |
|---|---|---|---|
| AVA-031-CORE | Core | TESTED AND ACCEPTED for downstream. Contract `208739c722ecf259cb42c1adca5e53e6b78546c9`; Core `7be3ecd17decef77285401c484a08a5811ad551f`; 13/13 targeted HTTP/PG, 004 required. [Evidence](https://github.com/Dev-il26/ava/blob/7be3ecd17decef77285401c484a08a5811ad551f/docs/verification-v0.3.1.md). | Authenticated same-existing-review revision-bound hold; explicit authorized adjudication never auto-approves; current authorized verified fields and prior superseded values; reject stale/unauthorized actions and redacted audit. Target actual PG/HTTP/restart checks. |
| AVA-031-VOICE | Voice | TESTED for integration, exact `b24ab49474d16b39ad86dc9d9c087d55985f8cc3` from 7be3ecd; 10 actual PG/HTTP and 6 outbox, [evidence](https://github.com/Dev-il26/ava/blob/b24ab49474d16b39ad86dc9d9c087d55985f8cc3/voice/INTEGRITY-v0.3.1.md). | Same accepted scoped event, changed bytes cause durable local discrepancy and same-review hold through published contract, no second item or replacement. Repeated/restart/stale cases. |
| AVA-031-DESK | Showing | TESTED for integration, exact `0fc363ca40a891cc6c56e5a9b7ae8c5300539dd5` from 7be3ecd; 8 grouped PG/Chromium and 7 guards, [evidence](https://github.com/Dev-il26/ava/blob/0fc363ca40a891cc6c56e5a9b7ae8c5300539dd5/showing/connected/verification.md). | Clear conflict banner, hold disables approval/resolution/export, explicit escalation, permissioned current property/unit/time and unmistakably superseded values, stale preview rejected. Actual Chromium + backend. |
| AVA-031-GATE | Core integrator | WORKING, assigned feature/combined-v0.3.1-test from exact 7be3ecd plus exact tested Voice and Showing pins. Only integration harness and report, no component edits. | One bounded end-to-end technical acceptance with no disputed export/false confirmation/duplicate/unauthorized action. |
| AVA-031-BENCH | Baku/QA | PROTOCOL PREPARED; NOT RUN. Six paired fictional cases. | After technical gate, use equivalent tasks, choose correct target and accurate authorized note/action; count every read/navigation/rekey and correction. Target ≥30% median time reduction, 100% required fields, zero critical errors. No live ROI claims. |
| AVA-031-QA | Gemini independent reviewer | Completed synthetic eight-case adversarial review; read-only advice. | Prioritize simultaneous conflict vs stale approval and older hold-clear vs newer conflict; verify role separation and post-clear no auto-approval. Treat exact original retry as idempotent, not new conflict. No source access or implementation; tests not executed. |

Core and both downstream branch heads identical to tested pins. Voice 25 voice-only additions; Desk 42 showing-only files, two commits. Baku verified scopes and evidence, not independent rerun. Combined gate sent to existing Core chat and Working/Stop verified; branch assigned, not yet verified created. 25% 5h/14% weekly before dispatch, zero credits. Do not duplicate dispatch.

## Decision log
- Dec 21–23: Keep historical personal phone/booking setup separate; new private AVA demo, fictional sandbox, existing project specialists, real-estate focus. No live provider or customer use.
- Dec 24 overnight: v0.2 integrated technical demo frozen; evidence and offline walkthrough available.
- Dec 24 morning: v0.3 review queue + Voice + Showing technical integration accepted and frozen. Hold business benchmark until two narrow fixes: reviewer-visible integrity hold and complete permissioned correction transfer.
- Dec 24 13:12: Introduce shared governance files on private main, separate from all frozen source refs. Future tasks use this register and [rules.md](rules.md); coordinator updates on material changes.

## Daily operating report
Report shipped artifacts and verified end-user behavior, current blockers, next step and cost. Avoid reporting test counts as customer value or describing prototype as deployed. Long-form working log and decisions remain in the private AVA Project Control Room. This file is the compact synchronization source, not a duplicated transcript.

## Production-readiness backlog (Dec 24, planned, not dispatched)
[PRODUCT_READINESS.md](PRODUCT_READINESS.md) records the targeted source audit, concrete blockers and proposed stages. Existing v0.3.1 feature assignments take precedence; after integrated gate, prioritize AVA-SEC-01 staging installer (missing migration 003 and reviewer/hook config) and encrypted isolated restore; then AVA-SEC-02 real identity/object access, AVA-SEC-03 authenticated provider gateway/worker/fallback, AVA-SEC-04 security verification, AVA-PROD-01 privacy and pilot package, AVA-PROD-02 sandbox CRM adapter only after approval. No live calls/data, deployments, charges, source merges or duplicate jobs; Baku selects and dispatches one bounded next dependency at a time. Audit is source-based, not pen test or actual deploy. C$0.
