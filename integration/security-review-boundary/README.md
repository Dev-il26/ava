# AVA-SEC-02A | Proposed review access boundary

**Core integrator · 25 December 2026 ET · Characterization complete · Restricted profile HOLD**

[Permission matrix](policy.json) · [Executable characterization](characterize.py) · [Frozen v0.3.1 contract](../../docs/Ava-Core-v0.3.1.md)

**Assignment currently limits transfer more than reading.** After reassignment the former reviewer could still read a fictional buyer's contact. A tenant owner could also read contact through a held appointment despite the review projection masking it. Changing only the review detail response would leave other paths open.

These are differences from a **proposed** restricted profile. The [old lab contract](../../docs/Ava-Core-v0.3-review.md) intentionally supports tenant-wide reads and writer routing. This run used only generated fixtures. No breach, actual customer exposure or enforcement change is asserted.

## Evidence and provenance

- Branch `feature/security-review-boundary`, exact parent [871624e1b51e6f9a826617fdcf85503dd762a7d4](https://github.com/Dev-il26/ava/commit/871624e1b51e6f9a826617fdcf85503dd762a7d4). Prior contract `208739c722ecf259cb42c1adca5e53e6b78546c9`. The proposed matrix and its runner ship together.
- Private [rules v1.1](https://github.com/Dev-il26/ava/blob/ba826487aa3c4795313e71d40d3844d32fcc7c4f/rules.md) and [dispatch register](https://github.com/Dev-il26/ava/blob/ba826487aa3c4795313e71d40d3844d32fcc7c4f/VERSION_HISTORY.md) read via GitHub at the same main commit. No main merge.
- SHA-256 of `policy.json` is `d7054e0905931aabe88179feaf8e78657746ad29e70e1d970bd097bffcd351a5`. SHA-256 of `characterize.py` is `02fdac9c1183a3bdf46ef626f8cbef0df1bfe0349715b560e9a38e95e3417784`.
- One run on non-root Linux, Python 3.12.16, PostgreSQL 17.12, psycopg 3.3.10 and FastAPI 0.141.1. Use existing Core dependencies, Toronto timezone data, PG17 tools on PATH, assertions enabled and free loopback ports 56437 and 8000. From the repository root run

```sh
python -B integration/security-review-boundary/characterize.py
```

**Observed exit 2**, the explicit policy difference signal. Exit 1 indicates an incomplete run or changed fixture assumption. Zero is reserved for no reported gaps or unsupported items. A successful HTTP response can be a policy gap. A refusal can be compliant. Assertions about the frozen protocol stop the run on unexpected behavior.

One new private SCRAM cluster, bootstrap then 001 through 004, normal loopback Core readiness and signed fictional intake. Fresh role secrets. The runner checks the 21 business method/path pairs plus health and readiness against the served OpenAPI document. Schema GET/HEAD are catalogued separately. Route inventory does not mean every verb was exercised. No existing suite ran.

## Actual findings

Nine groups completed. **31 compliant observations, 28 reproduced gaps, 7 unsupported capabilities**, no incomplete or skipped groups. The first two totals cover 59 narrow predicates from real HTTP behavior. They include related checks on the same response. They are neither independent vulnerabilities nor a readiness score. Unsupported capabilities come from the pinned interface and source, outside the 59. Group 9 is the only group with no observed difference.

| Group | Compliant | Gap | Unsupported | What the lab did |
| --- | ---: | ---: | ---: | --- |
| 1. Same tenant | 1 | 3 | 1 | A transfer-granted writer could preview an open unassigned viewing. After assignment to Alice, Bob saw it in the list and detail but preview returned 409. |
| 2. Fields and holds | 2 | 4 | 0 | Bob read buyer contact and an assigned exception's disputed value. The assigned reviewer also saw that raw value. A hold masked contact, call, listing, time and disputes, but ordinary detail still returned metadata. |
| 3. Indirect reads | 1 | 3 | 1 | With zero assignments Bob saw three list items, tenant metrics and another review's audit. Sampled audit entries excluded payload canaries. |
| 4. Routing | 3 | 3 | 1 | Alice self-assigned, Bob took over, Bob resolved and Alice reopened. Non-assignee resolution returned 403. The four changes had ordered attributable revisions. |
| 5. Concurrent claims | 2 | 1 | 0 | Two simultaneous writer claims at one revision yielded 200 and 409 with one new audit entry. A stale action failed. Neither writer should have routing authority under the proposal. |
| 6. Former access | 3 | 1 | 2 | Former contact read succeeded. Former preview, stale copy, reused tag under the new actor/revision and held transfer were rejected. The tag case changed both actor and revision. |
| 7. Owner | 2 | 5 | 0 | Owner config read succeeded and direct reviews returned 401. Legacy queue, held appointment contact, callback list and callback detail remained accessible. The owner could decline a separate disposable viewing. |
| 8. Other roles | 9 | 8 | 2 | Observer saw list, contact, audit and metrics despite write/preview denials. A tenant adjudicator read and cleared without case assignment. Role separation and review-hook checks below held. General intake accepted a second source label with the same tenant credential and returned customer metadata on a viewing. |
| 9. Controls | 8 | 0 | 0 | Assigned contact, current preview and exact copy check worked. Cedar saw its own distinct callback only. Wrong-tenant reviewer and signed submission returned 401. Foreign detail and audit with valid Cedar credentials returned 404. |

The review hook could submit and replay an exact fictional voice event with the same server receipt. It could neither browse reviews nor sign a general viewing. A different exception source was refused. Reviewers could not clear and the adjudicator could not browse. Retaining the original left the exception open with confirmation false. No authenticated provider proof or confirmed appointment was created.

## Executable proposal and limits

The matrix maps methods to operations under `/v1/{business}`. Absent role/operation pairs deny. Each allowed pair requires every global and local fact. The runner tests the complete set and removes each required fact in turn, then compares scoped observations with those rules or direct field and state invariants. These model checks are excluded from the HTTP totals. Proposed grants are hypothetical facts for comparison. The app receives only its existing lab credentials. Examples of scope follow.

- A queue permission means **visibility of the row**. Apply the same predicate to detail, audit and all counts before filtering and pagination. Metrics require a separate grant. Return only that operation's field cap. A held cap overrides other fields, never widens authority. No prior transfer fields in this proposed profile.
- A restricted dispatcher must have an explicit routing grant for the named target. Route changes and revocation must serialize with decisions and copying. A former assignee loses further access immediately. Revocation cannot erase data already read or copied.
- Ordinary held work has no private review or transfer path. A distinct, expressly assigned adjudicator may disposition only the redacted case. Owner configuration, observation and signed ingestion confer no reviewer privileges. Disabled legacy record operations need an explicit restricted mapping before reuse.

**Seven unsupported items** are listed below in the runner output. The [review principals and handlers](../../core/app/reviews.py) and [static grants and transfer guard](../../core/app/integrity.py) expose no triage/dispatcher model, independent aggregate grants, case adjudicator binding or live revocation lifecycle. Review revision checks do not provide independent grant epochs or tag expiry. The [general signing boundary](../../core/app/security.py) selects one tenant hook. The [review schema](../../core/app/review_contract.py) and [tenant RLS](../../core/db/003.sql) implement the existing lab contract. See also [legacy routes](../../core/app/main.py) and [old writer tests](../../core/tests/test_reviews.py).

## Sanitized console evidence

```text
PG17/004 | redaction checks clean | storage removed | ports free
HTTP [(200, 51), (401, 7), (403, 3), (404, 2), (409, 10), (422, 1)]
1 COMPLIANT other_preview
1 GAP open_preview other_queue other_detail
1 UNSUPPORTED triage_role_and_bucketed_projection
2 COMPLIANT held_disputes_masked held_contact_masked
2 GAP other_contact other_raw_dispute assigned_raw_dispute held_detail_still_readable
3 COMPLIANT audit_no_payload
3 GAP other_audit other_totals visible_count
3 UNSUPPORTED separate_scoped_audit_and_aggregate_grants
4 COMPLIANT other_resolve assignee_resolve revision_audit
4 GAP self_assign self_reassign writer_reopen
4 UNSUPPORTED dispatcher_with_named_target_grants
5 COMPLIANT single_commit stale_rejected
5 GAP unauthorized_claim_won
6 COMPLIANT stale_copy_and_former_preview_denied tag_not_portable held_transfer_denied
6 GAP former_contact
6 UNSUPPORTED atomic_explicit_revoke_and_live_grant_version preview_expiry_and_assignment_epoch
7 COMPLIANT owner_config owner_review_denied
7 GAP owner_queue owner_held_buyer owner_callbacks owner_callback owner_action
8 COMPLIANT observer_action observer_preview adjudicator_queue reviewer_clear clear_no_approval hook_read review_hook_viewing wrong_source voice_receipt
8 GAP minimal_viewing_receipt observer_list observer_contact observer_audit observer_metrics unassigned_integrity unassigned_disposition general_hook_second_source
8 UNSUPPORTED per_case_adjudicator_assignment per_source_general_intake_credentials
9 COMPLIANT assigned_preview assigned_copy assigned_contact tenant_queue foreign_credential foreign_detail foreign_audit foreign_submission
TOTAL {'GAP': 28, 'COMPLIANT': 31, 'UNSUPPORTED': 7}
```

74 logged requests, excluding normal readiness. API log fields checked against the fixed allowlist. Selected unique fictional contact, dispute, source, record, tag and secret canaries were absent from API and PG logs. Temporary data removed and both ports released.

**Limits and next owner.** No live revocation, expiry, assigned adjudicator or dispatcher runtime tests were possible. No UI, clipboard, real user, live service, deployment or production assurance. No runtime changes. Baku owns policy acceptance and any separate implementation decision. C$0.
