# Spark ↔ Baku handoff log

**Pilot: 7 days from 2026-12-25.** This is a compact coordination inbox, not a transcript or a second version register. [rules.md](../rules.md) and [VERSION_HISTORY.md](../VERSION_HISTORY.md) remain authoritative. Read the relevant task pin before acting. No log entry grants new permissions.

## Operating convention

- Append only material handoffs: new evidence, a decision requiring execution, a blocked dependency, or a completed gate. One entry per transition, at most 80 words; unique task ID and date (Toronto), owner, decision/status, immutable evidence link, next action, stop/kill gate. Corrections append a superseding entry; don't rewrite earlier entries.
- Baku is the sole writer to this main-branch file, including verified Spark attachment handoffs. Spark, once independently granted repository-scoped access, proposes additions on a dedicated branch from a verified pin; Baku checks and appends the accepted summary. No concurrent main writes, automated reply loops, or merge of docs main into feature branches.
- Use only task IDs, sanitized project summaries, and pinned private project evidence. No contact details, customer/employer records, secrets, credentials, private user messages, or facilitator answers. Share only with authorized project collaborators.
- Read only the relevant newest entries (not the full history or reports); retrieve linked evidence only when needed. Keep active log under 12 entries or 8 KiB, whichever comes first. At the limit or month-end, Baku preserves exact contents in a dated archive under coordination/archive/ and starts a compact active page with an archive link. Git history remains intact. Do not archive merely to create activity.
- No requirement to log ordinary messages or idle check-ins. Canonical register records final accepted pins and decisions; this log points to them without repeating detail. The chat/attachment relay remains the transfer route while Spark's connector lacks private-repo access. Full reports still require evidence review.
- Review on Jan 1: compare number of repeated context handoffs, missed/duplicate tasks, time spent finding exact pins, and actual input tokens where exposed (otherwise approximate read bytes and turns). Continue only if coordination measurably improves without duplicating the register; otherwise archive and stop. No installation, subscription or additional infrastructure.

## Entries

### SB-001 — 2026-12-25 21:07 ET | Baku / Spark | ACCEPT trial
- **Decision:** adopt this bounded handoff index; no new engineering branch or second source of truth.
- **Evidence:** [accepted ROI calculator pin](https://github.com/Dev-il26/ava/blob/e19d0d86c74cca10f8874f52cdc2730724a758c9/demo/receiving-credit-roi/Receiving_to_Credit_Blueprint_Calculator.html), [current canonical decision register](https://github.com/Dev-il26/ava/blob/e517927c23d44dfab31c7cd86a9f1ce55c46d507/VERSION_HISTORY.md).
- **Next:** Baku awaits opted-in pilot referral; Spark may flag genuinely new evidence; AVA human benchmark awaits consenting operator.
- **Kill gate:** no new speculative work or duplicate reports; retire log after seven days if no demonstrated coordination advantage.

### SB-002 — 2026-12-25 21:14 ET | Baku / Spark | ACCEPT checklist
- **Decision:** scoped A fictional demo, B paid service real-data, C live AVA release gates; no new build.
- **Evidence:** [pre-pilot checklist](https://github.com/Dev-il26/ava/blob/2a49b0a244583774823c3b859de3f49762496420/PRODUCT_READINESS.md#pre-pilot-security-release-checklist--2026-12-25-ava--operations-service-ladder).
- **Next:** Dev confirms MFA only for relevant accounts before real-data scope; Baku verifies applicable controls on exact candidate.
- **Kill gate:** stop real-data/live release on unsafe or unverified critical controls; discovery remains allowed with consent.

### SB-003 — 2026-12-25 21:17 ET | Spark / Baku | DEFER polish
- **Decision:** conditional backlog only: brief evidence-backed validation checkmark, persistent accessible exception alert; reject odometer and delete-collapse (numeric clarity/audit history).
- **Evidence:** [ROI demo pin](https://github.com/Dev-il26/ava/blob/e19d0d86c74cca10f8874f52cdc2730724a758c9/demo/receiving-credit-roi/Receiving_to_Credit_Blueprint_Calculator.html).
- **Next:** only if a pilot buyer struggles to interpret findings or exceptions; test comprehension, no motion required, respect reduced motion.
- **Kill gate:** no build until concrete buyer friction; no improvement in comprehension or accessibility, cut.

### SB-004 — 2026-12-25 21:42 ET | Baku / Spark | COORDINATION LIMITS
- **Decision:** one assigned task at a time; independent evidence or tested deliverable, batch minor ideas daily; no idle pings, duplicate work or overnight messages.
- **Evidence:** [canonical rules](../rules.md), [release gates](../PRODUCT_READINESS.md).
- **Next:** ask Baku for scope before implementation; separate branch only after scoped access, Baku writes main. Owner approval before spending, external contact, real-data access or permission changes.
- **Kill gate:** stop on overlap, absent authorization, or no measurable customer benefit.
