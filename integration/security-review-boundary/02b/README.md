# AVA-SEC-02B | Standalone restricted reads

**Core · TESTED · December 25, 2026 ET · Private synthetic proof · C$0**

On a real reassignment, the former reviewer lost both list visibility and detail access even with an active, revision-current scope row. The new reviewer gained both. Withdrawing that grant then removed both reads at the **same review revision**. These observations apply only to this explicitly launched process. The [SEC-02A findings](../README.md) still apply to the original product API.

[Route and field manifest](routes.json) · [App](../../../core/app/restricted_reads/__main__.py) · [Fixture SQL](fixture.sql) · [Fixture supervisor](fixtures.py) · [HTTP gate](gate.py)

## Provenance and reproduction

- Branch `feature/security-restricted-reads`. Sole parent [d4e10279ff9e12ef240382a39716cac4c5f3c471](https://github.com/Dev-il26/ava/commit/d4e10279ff9e12ef240382a39716cac4c5f3c471). [Frozen policy](../policy.json) SHA-256 `d7054e0905931aabe88179feaf8e78657746ad29e70e1d970bd097bffcd351a5`. Base tree `9f188f95a58adbd415ccea7114e263452710ef29`.
- Read [rules](https://github.com/Dev-il26/ava/blob/6eedad3bb07598d166df593b180cc79fae42d68d/rules.md) and [register](https://github.com/Dev-il26/ava/blob/6eedad3bb07598d166df593b180cc79fae42d68d/VERSION_HISTORY.md) via private GitHub at the same main revision. No main merge. No earlier file changed.
- From the repository root, use the existing non-root Linux lab with Python assertions, Core dependencies, Toronto timezone data, PG17 binaries on PATH and free loopback ports 56437 and 18062.

```sh
python -B integration/security-review-boundary/02b/gate.py
```

One run, exit 0. Python 3.12.16, PostgreSQL 17.12, psycopg 3.3.10, Uvicorn 0.52.1. The supervisor launches `python -B -m app.restricted_reads` from `core/` with `AVA_READ_PROFILE=synthetic-02b` and a new in-memory `AVA_READ_PASSWORD`. No separate setup or credentials needed. The service is fixed to 127.0.0.1:18062. No inherited routers, browser mode switch, health or seeding route. The only server process is the restricted app.

Only use the disposable gate. It runs the original bootstrap and 001 through 004 in order, installs isolated fixture SQL and creates 13 fictional Core reviews through real domain calls and review triggers. The supervisor alone sets fixture states and grants. It deliberately includes an assigned held exception, a cancelled viewing that subsequently received a conflict, a stale scope and an assigned viewing without a reviewer grant. The old HTTP app stays off. The SQL belongs exclusively to the disposable fixture.

## ENFORCED in this process

| Reader | Allowed records | Exact output |
| --- | --- | --- |
| Reviewer list | Active grant at current review revision, literally assigned to this actor, clear and outstanding | opaque_ref, category, age_bucket, status, revision |
| Reviewer detail | Same predicate and an exact scoped reference | opaque_ref, category, status, revision, sanitized_reason, checks_needed |
| Triage list | Granted open and unassigned records, including held | opaque_ref, category, age_bucket, held |
| Dispatcher list | Granted actionable open or assigned records, including held | triage fields plus assigned boolean |

- `GET /restricted/reviews` returns only `items`. Optional category, limit 1 to 50 (default 20) and offset 0 to 9999. Sort by opaque reference after scoping. No total, link, cursor or history. The fixture issues a stable random UUID per principal and review scope, rendered as 32 lowercase hex characters. It is independent of Core IDs and cannot grant access.
- `GET /restricted/reviews/{opaque_ref}` is reviewer-only. Reason and checks come from fixed labels, never source text. No contact, disputed fields, property, exact time, record IDs, other actor names or history are projected. Unknown or forbidden lookups share the same 404 and body. Unsupported list queries return 400 after authentication. Responses use no-store, including failures.
- Each read uses an individual random bearer digest and a fresh read-only repeatable-read transaction. Database views check credential and principal activity, tenant, role and issuance epoch. The same snapshot checks active record scope, review revision, actual assignee, hold, nonterminal review and source status. No tenant or role comes from the client. Both assignment and explicit scope must agree. A committed change is visible to the next request. A response already in flight cannot be recalled.
- The new login can select only the two fixture views for application data. It lacks Core role membership, bypass privileges and base-table data access. The projection view uses the existing tenant RLS role with fixture-only access to the identity view and scope table. No product RLS policies changed. The supervisor verifies default read-only mode and compares ordered contents of all 21 public and fixture tables around six read-only phases. The deliberate supervisor changes occur between phases.
- The gate tested positive lists and details, scope-only and assignment-only denials, former assignee with still-active scope, inactive principal, inactive credential, old epoch with otherwise active credential, replacement credential, peer and foreign references, excluded roles, unknown credentials, invalid configuration, scoped pages, filtering, metadata and database failure. After PG shutdown both previously readable paths returned 503. Generated secrets and selected fictional field, identifier and dispute canaries were checked against responses and logs. Opaque refs were checked against logs.

## DISABLED by omission

The manifest is checked against all 21 business method/path pairs and four service/schema pairs in the pinned policy. Each was called on the new port and returned 404, including legacy lists, records and configuration, review actions, audit, metrics, transfer, adjudication and intake. HEAD, POST, PUT, PATCH, DELETE and OPTIONS also returned 404 on each new path. These 37 refusals are **disabled surface checks**. They establish no authorization fix in a legacy handler. Owner configuration remains outside this app.

## Actual sanitized output

```text
ENFORCED no launch for missing/unknown profile or missing database credential
ENFORCED reviewer, triage, dispatcher field sets and exact scope, held and terminal exclusions
ENFORCED peer, opaque guess, tenant, unknown and excluded roles, uniform lookup denial
ENFORCED scoped order, pages and category, no totals, unsupported queries rejected
DISABLED 25 frozen pairs and 12 non-GET probes on the two new paths
ENFORCED former assignee lost access, new grant worked, grant withdrawal at unchanged revision
ENFORCED active principal, current credential epoch and credential withdrawal without restart
ENFORCED reader privileges and unchanged snapshots across 21 tables
ENFORCED database offline, no cached listing or detail
CLEAN canaries, no-store responses, storage removed and ports free [(200, 21), (400, 10), (404, 78), (503, 2)]
```

Eight enforcement groups completed with zero failures or skips, plus the separate disabled surface and cleanup checks. 111 HTTP responses including readiness by anonymous denial. No retained data, accounts, deployed service or external requests from the lab.

## UNTESTED and out of scope

No revocation or assignment service exists here. Reassignment, credential and grant transitions were direct privileged fixture operations. No concurrent revoke race, identity provider, timing side-channel analysis, network perimeter test, production secret custody, browser, Desk compatibility, old-profile retest, clipboard, vendor or pilot assurance. The old application must remain isolated. No merge or deployment. Baku owns acceptance and any follow-on decision.
