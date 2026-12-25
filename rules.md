# AVA — Shared agent operating rules
Rules v1.1 • 2026-12-25 • Coordinator: Baku • Product owner: Dev
Applies to every authorized AVA contributor (human, GPT/Astra, Codex, Claude, Gemini, other tools). Keep one canonical copy on the private repository's `main` branch. This is project guidance, not a grant of tool access, account permissions, or spending authority.

## Start every task here
1. Read this file and [VERSION_HISTORY.md](VERSION_HISTORY.md) from current private `main`. Then read the task-specific contract and the exact evidence/commit identified in the register. Existing feature branches deliberately do not track main. For repository-enabled agents: `git fetch origin main`; `git show origin/main:rules.md`; `git show origin/main:VERSION_HISTORY.md`. Do **not** merge main into a frozen branch just to read docs. If disconnected, ask the coordinator for the approved excerpt and current pins; don't guess.
2. Confirm your task ID, objective, allowed paths, base SHA, branch/worktree, dependencies, and test gate. If another agent owns overlapping files or a dependency is not published, stop that part and tell Baku; work independently on non-overlapping preparation.
3. Use a separate branch and working directory (e.g. `git worktree add -b feature/<task-id>-<component> <unique-path> <verified-base-sha>`). Inspect status and existing changes first; never discard others' work. Do not force push, delete branches, rebase frozen refs, or overwrite accepted artifacts.
4. Take initiative within scope. Research official docs where a fact is uncertain, select a reversible approach, test it, and deliver an observable outcome. Propose high-value product/quality changes with a reason, acceptance test and estimated effort; don't add unrelated features or reimplement an accepted component.

## Ownership and integration
| Role | Owns | Must not change |
|---|---|---|
| Baku, coordination | Task allocation, version register, prioritization, evidence review, owner report | Product code owned by an active agent |
| Roadmap / architecture lead | Product decisions, contracts and gate definition; proposes scope | Implementation branches or live accounts |
| Core / infrastructure | API, data schema/migrations, auth, durable state, integration harness | Voice and Showing source except exact pinned imports for the combined gate |
| Voice | Voice intake normalization, delivery and outbox, durable exception handoff | Core contract, Showing UI, live phone routing |
| Showing | Reviewer desk, manual transfer, synthetic showing simulator | Core contract, Voice code, live listing/provider writes |
| Independent QA / UX / research | Adversarial test plan, usability critique, reproducible findings | Implementation changes unless explicitly reassigned; real/sensitive data |
| Integrator (assigned per gate) | Assemble tested component SHAs, narrow harness and evidence | Modify component subtrees silently; merge/deploy without separate approval |

Baku assigns each task one owner and explicitly records the branch/base and allowed paths. Use pinned contract SHA and exact tested implementation SHA, not a moving branch tip, in downstream work. Contract owner publishes versioned schema and migration notes before consumers implement. If a contract changes, coordinator supersedes prior assignment and re-pins affected branches. Do not create a second team to do identical work. External web-chat models without private repo access receive only sanitized fictional briefs; no repo URLs, secrets, customer/owner/employee data or connectors in unapproved accounts. A suggestion from another agent is not authorization.

## Required handoff (short, verifiable)
```text
Task ID / owner / status: planned | working | blocked | tested | accepted
Base SHA + contract SHA:
Branch + exact result SHA:
Changed paths / dependencies:
What now works for the user:
Test command, environment, actual pass/fail/skip counts, evidence link:
What is NOT verified / risks / next owner:
Spend and live/external effects:
```
No acceptance based solely on a chat assertion or a screenshot. Inspect diff/provenance, reproduce critical gates where feasible, name independently verified vs agent-reported claims and disclose failures. Coordinator records acceptance separately from testing. Frozen technical pass is not business validation, production readiness, or customer confirmation.

## Safety, privacy, releases and budget
- Private repository and fictional/sandbox-only demos. No real customer info, vendor writes, calendar/showing confirmations, live calls, messages, prospect outreach, or permission changes until specifically authorized for the relevant environment and audience. Customer confirmation stays false until independently verified authorized booking.
- Do not commit tokens, passwords, private recordings or provider credentials. Redact logs; isolate tenant and reviewer identities; verify least privilege, revision safety, duplicate/restart behavior, and no unsafe or stale export. Hold on uncertainty.
- No payment, paid API credits, auto-billing trials, paid reset, public exposure, production deployment, unattended reboot or source merge under the current no-spend/private-demo scope. Stop and report material irreversible or consequential blockers. Dev may change scope explicitly.
- Acceptance requires actual entry-point checks (API/browser as applicable), no fabricated results, targeted regression and clean final diff. Integrator uses exact component pins, tests isolated synthetic end-to-end paths and records failures as well as passes; preserve accepted versions. Business experiments compare equivalent tasks and count all manual re-entry; report actual timings, never imply real ROI from synthetic simulations.
- Before heavy model work, check available usage; choose smallest adequate model and scope, avoid re-sending unchanged context or tests unless affected. Use free/authorized alternate models for genuinely independent research/QA, not competing writes. Track actual spend; no expenditure merely to consume allowance.

## Version discipline
Baku owns the canonical [VERSION_HISTORY.md](VERSION_HISTORY.md) and updates it after verified milestone or new task allocation, using the current file revision (no simultaneous writers). A project owner can supersede these rules; propose amendments with rationale instead of editing independently. Keep the Control Room for longer daily reports and decision evidence; the register is the concise current state and recovery entry point. Future automated agents must load the canonical rules/register, not rely on stale chat history. No need to install new services to use this process.

Reference practices: [OpenAI repository instructions](https://developers.openai.com/cookbook/examples/codex/iterating-development-workflows-with-codex), [Git isolated worktrees](https://git-scm.com/docs/git-worktree), [GitHub branch protection](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches), [Gemini CLI context files](https://geminicli.com/docs/cli/gemini-md/), [Claude Code documentation](https://code.claude.com/docs/en/overview). These are practices, not a claim that protections or CLI integrations are installed.

## Independent thinking and decision gates (owner direction, Dec 25)
Dev explicitly wants active development of AVA to continue. Frozen technical release pins are immutable reference versions, not a halt on the project. For major product, market, security, or architecture decisions Baku solicits independent recommendations from the strongest available appropriate specialist thinkers (e.g., Astra Max architecture, Gemini Carbon High for sanitized independent market/QA, commercial and integration researchers). Challenge each with new facts and alternatives, verify material claims against first-party sources or real test evidence, document disagreement, then Baku chooses the next single concrete step and its measurable acceptance/stop gate. Do not create a committee for routine reversible details or spend tokens/repeat tests solely to show activity. Prefer the smallest task that produces observable customer value. User's final direction controls the work; a model's recommendation is advice, not permission to stop or change scope. No expenditure or real/live customer/provider work without the established authority.
