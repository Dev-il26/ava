# AVA BrokerBay / Supra One notification and calendar extraction

Checked Dec 25, 2026. Public official sources only. No real account access, no live data, no contact or outreach, no signups, no spending.

Assignment from Baku: identify exactly what a buyer-side agent can extract from BrokerBay / Supra One's own appointment notifications or calendar exports, and what still must be confirmed manually. Include timestamps, unit/property/appointment status, identifiers, and whether fields are documented or unknown.

AVA context: Ontario pilot adjusted to Follow Up Boss plus BrokerBay / Supra One markets, showing data via calendar/email parsing or reviewer-confirmed list, human confirm, write back to Follow Up Boss first, Manage in BrokerBay task, no live write adapter.

## Verdict first

Notification/calendar ingestion is enough to start a pilot conflict detector, but not enough to run it unattended, and not enough to promise a complete showing record.

What is documented is narrower than the product surface suggests. A buyer/showing agent is documented to receive a confirmation with showing/access instructions, a conditional temporary lockbox code, an Add to Calendar action, a notification after seller confirm/deny selection, an Access Change notification, and automatic feedback requests. Calendar sync is documented for buyer-agent and listing-agent activity, with Google, Outlook, and iCalendar named by one MLS, and future pending or confirmed showings populating the chosen calendar in 2022 release notes.

What is not documented in public official sources is almost everything a parser actually needs to be reliable: sender address/domain, subject lines, message templates, appointment ID, MLS number in the message, unit number, end time, timezone, request/confirmation timestamps, buyer/client name, calendar event title/location/description/UID, iCal feed URL, .ics attachment, and reschedule/cancel propagation to an external calendar.

Architecture implication: build the pilot as email/calendar ingestion plus a mandatory reviewer confirmation card that cites source and freshness for every showing, treats every parsed field as provisional until a real authorized account sample set is validated, and never treats absence of a cancellation email as proof an appointment is still live. The minimum manual step is one reviewer confirm per showing record before it can trigger a conflict flag, plus a freshness re-check on the day of the showing. If a pilot team will not do that confirm step, notification/calendar ingestion alone is not a safe basis for conflict detection.

That is a documentation gap, not proof the fields are absent from real messages. Real confirmation emails very likely contain address and time in human-readable form. AVA just cannot claim, design a brittle parser around, or sell against specific fields until they are verified from authorized samples or written vendor/board documentation.

## Baku qualifications incorporated

1. Follow Up Boss API keys: official Follow Up Boss help says by default anyone can create an API key, unless the account enables the API Key Restriction Power-Up, in which case owners grant/revoke per person. Developer docs say every user has a unique key from Admin > API, with the same privileges as that user's login. Pricing and plan-breakdown pages do not state a plan-level API guarantee for Grow, Pro, or Platform. Do not assume Pro/Platform is required, and do not assume it is sufficient. Confirm per account/plan in writing before relying on write-back.
   - https://help.followupboss.com/hc/en-us/articles/360014289393-API-Key
   - https://help.followupboss.com/hc/en-us/articles/15512708762135
   - https://docs.followupboss.com/docs/start-here-brand-new-integration
   - https://www.followupboss.com/pricing
   - https://help.followupboss.com/hc/en-us/articles/4414062754071-Follow-Up-Boss-Plan-Breakdown

2. Cornerstone: Baku noted Cornerstone's membership benefits document lists both ShowingTime and BrokerBay listing integration, so AVA needs each team's actual workflow rather than an assumed board-wide default. That point stands as a design rule. Verification note: the supplied PDF URL returned HTTP 404 when checked Dec 25, 2026, and no indexed official Cornerstone page naming either tool was found, so the contents of that document are unverified in this check.
   - Supplied URL, 404 on Dec 25, 2026: https://www.cornerstone.inc/wp-content/uploads/sites/12/2025/01/Cornerstone_Member-vs-Super-Subscriber.pdf
   - ITSO, of which Cornerstone is a member association, says member associations choose their integrated showing facilitation software, including BrokerBay and ShowingTime, and that Standard/Super Subscriber access does not include ShowingTime or BrokerBay integration, which is available separately through participating member associations. ITSO does not state which tool Cornerstone chose.
   - https://itsosystems.ca/
   - https://support.itsosystems.ca/kb/304?export=pdf

Design rule from both qualifications: onboard per team, not per board. Record each team's actual showing system, notification recipients, calendar provider, Follow Up Boss plan, and API-key permission state before enabling conflict detection for that team.

## Ontario board context

Verified:
- TRREB added BrokerBay to core products/services for members in fall 2021, included through membership dues, brokerage use opt-in, after-hours answering separate, no appointment/call centre included in the TRREB service, with integration to Ontario call-centre providers a brokerage can subscribe to independently.
  - https://trreb.ca/wp-content/files/news_releases/news2021/nr_BrokerBay.pdf
  - https://trreb.ca/hlfiles/pdf/BrokerBay_FAQ.pdf
- TRREB's 2026-2029 Strategic Plan still lists BrokerBay, by that name, under Core Services.
  - https://trreb.ca/hlfiles/pdf/2026-Strategic-Plan.pdf
- BrokerBay renamed to Supra One effective Jan 27, 2026, branding only, service/features/functionality/username/password/subscriptions/settings unchanged, per a North Carolina Regional MLS member FAQ. No TRREB/PropTx page documenting the rename for Ontario members was found; TRREB materials checked still say BrokerBay.
  - https://www.ncrmls.com/Supra-BrokerBay-Brand-Member-Comm_FAQ.pdf
- ITSO member associations choose BrokerBay or ShowingTime; subscriber access excludes both integrations.
  - https://itsosystems.ca/
- TRREB/PropTx public FAQ/Q&A checked do not document buyer-agent booking steps, notification settings/types, or calendar sync guidance. PropTx-hosted and Cornerstone-hosted BrokerBay calendar/notification documentation was not found in public search. Absence from public search is not proof member-only documentation does not exist.

Unknown:
- Cornerstone's actual showing tool(s) as a member benefit.
- Which showing tool each ITSO association chose.
- Whether Ontario members were directed to Supra One name/app/login on Jan 27, 2026, and whether sender domains/subject lines/templates changed with the rename.
- Board/brokerage configuration differences that affect notifications, lockbox, feedback, and appointment desk in Ontario.

## 1. Appointment notifications to a buyer-side agent

Public official documentation is heavily listing-agent, seller, brokerage, and MLS focused. Supplementary official MLS-hosted BrokerBay documentation from MIBOR and REcolorado is included below and labelled as U.S. implementation evidence, not Ontario configuration.

### Verified triggers and channels

| Trigger | Documented to buyer/showing agent? | Channels documented | Notes |
|---|---|---|---|
| Requested / pending | Unknown | Unknown | Listing/seller booked notification documented; buyer-agent pending acknowledgement not separately documented. |
| Confirmed / approved | Yes | Email; phone call for instructions in MIBOR docs; in-app/calendar | Confirmation/access instructions sent to showing agent. Auto-confirm sends instructions automatically. |
| Declined / denied | Partially | Unknown | Showing agent notified after seller confirm/deny selection; exact declined message/channel not published. |
| Rescheduled / time change / suggested time | Partially | Unknown | Time Change notification exists, suppressed under auto-confirm; recipient/channel/fields not fully specified. Seller suggest-a-time documented. |
| Cancelled | Unknown for buyer agent | Unknown | Cancelled updates documented for listing-side notifications. |
| Reminder | Unknown for buyer agent | Unknown | Reminder toggle exists for listing contacts; timing/recipient/buyer applicability not documented. |
| Feedback request | Yes | Unknown | Automatic feedback requests, customizable forms/templates documented; timing/channel unknown. |
| Lockbox/access | Yes | Email; app; resend to inbox | Temporary code may be in confirmation email if listing agent enables it; valid only for confirmed appointment time. |
| Access change | Yes | Unknown | Access Change notification goes only to showing agent, per release notes. |

Sources:
- https://mibor.zohodesk.com/portal/en/kb/articles/tips-for-success-with-mibor-s-showing-and-property-access-system
- https://mibor.zohodesk.com/portal/en/kb/articles/unlocking-a-lock-box-using-brokerbay
- https://mibor.zohodesk.com/portal/en/kb/articles/how-does-my-client-use-broker-bay
- https://mibor.zohodesk.com/portal/en/kb/articles/how-do-i-change-my-notification-settings
- https://mibor.zohodesk.com/portal/en/kb/articles/brokerbay-web-release-notes-2023-05-11
- https://mibor.zohodesk.com/portal/en/kb/articles/brokerbay-release-notes-2022-10-31
- https://buildings.honeywell.com/content/dam/hbtbt/en/documents/downloads/hon-ba-supra-one-booking-an-appointment-agent-reva.pdf
- https://buildings.honeywell.com/us/en/support/technical-support/technical-solutions/article-detail.ka_000063414
- https://buildings.honeywell.com/us/en/brands/our-brands/supra-systems/who-we-serve/brokerages-teams
- https://recolorado.com/who-you-gonna-call-brokerbay/

### Channels

Verified:
- Email: confirmation/access instructions, conditional temporary lockbox code, seller/listing notices, Add to Calendar from confirmation email.
- SMS/text: listing-agent accept/deny, seller notices/dashboard links, managing/confirming/denying/suggesting showings, appointment status updates under SMS terms, same-number CRTC-approved short-code sending claimed. Actual short-code number unknown. Terms page dated Jan 21, 2020, current Ontario wording unverified.
  - https://www.brokerbay.com/terms-of-service
- In-app/web: book/manage showings, confirm/deny/suggest from mobile/web/SMS, calendar sync for buyer and listing activity.
- Voice/Appointment Desk: varies by market/subscription. TRREB service includes no call centre. BrokerBay ITSO page markets paid 24/7 Appointment Desk. REcolorado complimentary scheduling centre is a U.S. implementation, not Ontario evidence.
  - https://trreb.ca/hlfiles/pdf/BrokerBay_FAQ.pdf
  - https://www.brokerbay.com/mls/itso-brokerbay

Unknown:
- Push notification specification for Ontario buyer-agent appointments.
- Buyer-agent notification preference matrix by trigger/channel, additional recipients/CC, team/assistant copying, quiet hours, reminder timing.
- Sender From name/address/domain, Reply-To, subject-line formats, SMS short-code number, push title/body. Support addresses support@brokerbay.com / support@brokerbay.ca are published as support contacts, not documented notification senders, and must not be used as sender identifiers.

## 2. Calendar export and sync

Verified:
- REcolorado buyer-broker FAQ: BrokerBay offers calendar integrations with Google, Outlook, and iCalendar. Published 2022-04-22, updated 2023-08-07. "iCalendar" is undefined there; feed URL vs .ics download vs Apple Calendar is unknown. Apple Calendar by name is unknown.
  - https://recolorado.com/brokerbay-faqs-buyers-brokers/
- BrokerBay Web v3.45 release notes, 2022-08-30, via MIBOR: calendar sync automation for members, available for both buyer-agent and listing-agent activity, setup in Account Settings > Listing Settings, all future pending or confirmed showings populate automatically in chosen calendar, manual sync from Showings Calendar for all users, buyer agents sync all or selected, listing agents sync all / one listing / selected.
  - https://mibor.zohodesk.com/portal/en/kb/articles/release-notes-2022-08-30
- Web v3.50, 2022-11-14: manage calendar sync in Account Settings.
  - https://mibor.zohodesk.com/portal/en/kb/articles/brokerbay-release-notes-2022-11-14
- Add to Calendar on confirmation email or in mobile app starts sync setup/provider selection.
  - https://mibor.zohodesk.com/portal/en/kb/articles/adding-showings-to
  - https://mibor.zohodesk.com/portal/en/kb/blc/showing-ecosystem/general
- Reset: toggle calendar sync off and save erases prior connection; toggle on, select provider, save.
  - https://mibor.zohodesk.com/portal/en/kb/articles/how-to-reset-calendar-in-broker-bay
- Seller dashboards sync showings to personal calendar of choice.
  - https://www.brokerbay.com/trreb
  - https://www.brokerbay.com/mls/itso-brokerbay-association-information

Unknown, all of these:
- Subscribable iCal/.ics feed URL, per user/listing/seller.
- One-time .ics export, single or bulk. Manual sync of selected showings is documented, mechanism is not.
- OAuth provider connection vs feed subscription for Google/Outlook.
- Every external event field: title, location, description, attendees, organizer, UID stability, timezone, status representation, address, unit, MLS number, instructions/access code inclusion, agent/client names, link back, reminders, recurrence. Start/end is only implied by a timed showing populating a calendar; duration/all-day handling undocumented.
- Reschedule/cancel/deny/delete/status propagation to external calendar, duplicate vs update on pending-to-confirmed, refresh/polling delay, two-way vs one-way sync, backfill range, reassignment/team behavior, whether toggling off deletes synced events.
- .ics invite attachment, text/calendar MIME, METHOD REQUEST/CANCEL, RSVP.
- Current Supra One 2026 confirmation that 2022 sync scope still applies unchanged in Ontario configurations. Branding-only rename supports continuity, does not document calendar specifics.

## 3. Summary table: field by field

Documented means explicitly documented in, or directly tied to, a buyer/showing-agent notification or calendar surface in public official sources checked Dec 25, 2026. A field existing in MLS/listing/dashboard/booking flow is marked unknown for notification/calendar content.

| Field | Notification | Calendar event | AVA treatment |
|---|---|---|---|
| Appointment start date/time | Partially documented: booking selects date/time, confirmation has Add to Calendar, lockbox validity tied to approved time. Exact field/format unpublished. | Partially implied: pending/confirmed showings populate calendar. Format unknown. | Parse provisionally, reviewer confirm, cite source timestamp. |
| Appointment end / duration | Unknown | Unknown | Manual confirm. Do not derive silently; label derived end as derived. |
| Request timestamp | Unknown | Unknown | Use email received timestamp as ingestion freshness, label as received time, not request time. |
| Confirmation timestamp | Unknown as field; confirmation event documented | Unknown | Use email received timestamp, label clearly. |
| Timezone | Unknown | Unknown | Manual confirm. Default display America/Toronto for Ontario pilot only as labelled assumption, never as source fact. |
| Property street address | Unknown as explicit notification field | Unknown | Parse provisionally if present in sample-validated template; reviewer confirm. Gable matches listing emails by street address, listing-side precedent only. |
| Unit number | Unknown | Unknown | Manual confirm, high conflict risk in condos. Never merge unit and building. |
| City / postal code | Unknown | Unknown | Manual confirm if used for matching. |
| MLS number | Unknown | Unknown | Manual confirm / CRM cross-check. Do not use as join key until sample-validated. |
| Listing brokerage | Unknown | Unknown | Manual confirm. |
| Listing agent name/contact | Unknown | Unknown | Manual confirm before any outreach task. |
| Buyer/showing agent name/contact | Unknown in buyer notification; documented in seller notifications separately | Unknown | Match to team roster manually at onboarding; reviewer confirm per showing. |
| Buyer/client name | Unknown. Inviting buyer to showing documented 2022, name field not documented. | Unknown | Manual CRM match, always. This is the core identity join and cannot be automated from documented fields. |
| Appointment status | Partially documented: confirmed/instructions, seller selection notification, time change, access change. Full status labels unknown. | Unknown representation; pending/confirmed populate per 2022 notes | Treat status as provisional, freshness-cited, re-check day-of. Absence of cancel email is not proof of live status. |
| Appointment ID | Unknown | UID unknown | Generate AVA-internal ID; dedupe on address+start+agent as proposed heuristic, reviewer resolves duplicates. |
| Confirmation code | Unknown. Lockbox code is not a confirmation code. | Unknown | Do not store as appointment identifier. |
| Listing ID | Unknown | Unknown | Manual confirm if needed. |
| Showing instructions / restrictions | Documented: Showing Agent Instructions included in confirmation email or phone call; access type, entry, animal, alarm notes intended there. Structured restriction fields unknown. | Unknown inclusion | Store as sensitive free text, reviewer-visible, never auto-send to buyer. Currency must be re-confirmed; access change notification exists. |
| Lockbox/access notes | Documented as instruction content | Unknown | Sensitive. Minimum retention, restricted access, no buyer-facing copy. |
| Temporary lockbox code | Documented, conditional on listing-agent enablement, valid only for confirmed time | Unknown | Do not extract/store by default. If parsing encounters it, redact from conflict card and logs. Gable ShowingTime precedent: lockbox/access codes never read or kept. |
| Alarm code/instructions | Documented as configurable instruction content | Unknown | Same handling as lockbox code: redact by default. |
| Add to Calendar action | Documented in confirmation email/app | Sync setup documented | Usable onboarding path: agent connects calendar, AVA reads agent calendar with consent. Event content still sample-validate. |
| Manage/dashboard link | Documented for seller; unknown for buyer agent | Unknown | Manage in BrokerBay task remains manual link-out, no deep-link promise. |
| Feedback request/link | Partially documented: automatic request, customizable templates; timing/channel/link format unknown | N/A | Feedback content manual confirm; do not infer offer intent from feedback request alone. |
| Sender name/address/domain | Unknown | Unknown | Cannot allowlist by sender from public docs. Sample-validate, then verify authentication (SPF/DKIM/DMARC) before trusting parse. |
| Subject line format | Unknown | N/A | Cannot route by subject from public docs. Sample-validate. |
| SMS sender/short code | Partially documented: same-number CRTC short code claimed, number unknown | N/A | Do not build SMS ingestion for pilot. |

## 4. Email parsing feasibility and precedent

Verified precedent, listing-side only:
- Gable ingests BrokerBay emails by being added as a per-listing contact twice: Concierge contact with Booked, Confirmed, Cancelled, Denied, Time Change ticked; Seller contact with only Feedback Collected ticked and Can Confirm off so it never approves. Per-listing setup required because account-wide contacts only take agents at your brokerage, per Gable. Emails matched to listing by street address. Duplicate detection uses date, start time, buyer agent, brokerage.
  - https://gableclients.com/help/q41-brokerbay-showings
  - https://gableclients.com/help/q25-showings-and-feedback
  - https://gableclients.com/help/showing-emails-missing
- Gable ShowingTime ingestion: per-listing seller contact, notifications only, showings/feedback appear in portal/report, lockbox/access codes never read or kept. Event types for cancellation/time change not enumerated. Forwarding guidance conflicts across Gable pages: missing-showing page says manually forwarded email is not read, only straight from showing system; other pages suggest forwarding works. Unresolved for Canada.
  - https://gableclients.com/help/showingtime-showings
- Gable deliberately ignores showings booked on someone else's listing when street address does not match your listing. That is exactly AVA's buyer-side case, so Gable proves listing-side email ingestion, not buyer-agent ingestion.

Feasibility read for AVA:
- No official BrokerBay integration email address pattern, parse-in address, API, webhook, partner directory, or Follow Up Boss integration was found in public official sources. Existence unknown, not disproven.
- Buyer-side ingestion therefore has two candidate routes, both requiring agent consent and sample validation:
  1. Agent mailbox route: agent forwards/auto-forwards BrokerBay/Supra One notifications to an AVA ingestion address, or connects mailbox with scoped consent. Risk: forwarding breaks sender authentication, Gable precedent warns forwarded mail may not be read/trusted, templates unknown, lockbox codes in body create sensitive-data handling duty.
  2. Agent calendar route: agent enables BrokerBay calendar sync to Google/Outlook/iCalendar, then shares/connects that calendar to AVA. Risk: event fields, update/cancel propagation, and refresh delay all unknown; calendar may contain personal events requiring strict filtering.
- Recommended pilot route: calendar route for upcoming showing list plus email route for status/access-change signals, reconciled against each other, reviewer confirms merged record. Neither route alone is documented well enough.
- Sender/subject routing cannot be designed from public docs. First pilot step, with written team consent, is collecting authorized sample messages for each trigger and a calendar export snapshot, redacting lockbox/alarm codes, then freezing a parser version against those samples. That is account-level validation, outside this public-source check, and needs Dev/team approval before any real data is touched.

Illustrative parse schema below is proposed, not documented. No sample email format is asserted.

## 5. What must still be confirmed manually

Reviewer must confirm, per showing, before a conflict flag can fire:
1. Buyer identity match to CRM contact. No documented buyer/client name field in notification/calendar. Wrong match creates false conflicts and privacy risk.
2. Property identity: street address, unit vs building, city. Unit unknown in documented fields, condo risk high.
3. Appointment start, end/duration, timezone. End and timezone unknown.
4. Status and freshness: confirmed vs pending vs cancelled vs denied vs time-changed, and when that status was last verified. Cancel/decline/reminder buyer notifications undocumented; calendar propagation unknown.
5. Duplicate appointments: same buyer/property/time from email plus calendar, reschedule creating second record, team coverage agent booking under another name.
6. Access instructions currency: instructions documented in confirmation, access change notification exists, but whether AVA's copy is current at showing time must be re-checked. Lockbox/alarm codes redacted, never buyer-facing.
7. Instruction conflict itself: changed buyer instruction vs CRM fields/notes vs upcoming showing. This is AVA's core human-confirm card, not automatable from showing data alone.
8. Feedback meaning and offer intent. Feedback request documented, content/timing unknown, intent never inferred automatically.
9. Team workflow reality: which showing system this team actually uses per listing/board, notification recipients, calendar provider, Follow Up Boss plan/API permission. Per Baku Cornerstone qualification, do not assume board-wide default.
10. Coverage gaps: showings booked by phone/Appointment Desk, on ShowingTime listings, by teammates, or outside BrokerBay will not appear. Reviewer confirms completeness of upcoming list, AVA must display coverage source and last-confirmed time, not imply completeness.

## 6. Proposed AVA ingestion schema

Proposed, not documented. Confidence starts low for every parsed field and rises only after authorized sample validation per team/board configuration.

| AVA field | Source | Documented / unknown | Confidence at pilot start | Freshness to cite on conflict card |
|---|---|---|---|---|
| ava_showing_id | AVA generated | Proposed | High, internal | Created timestamp |
| source_system | Team onboarding: BrokerBay/Supra One, ShowingTime, manual, other | Manual | Medium, per-team record | Onboarding/last verified date |
| source_channel | Email, calendar, manual entry | Proposed | High for channel, low for content | Ingested timestamp |
| raw_message_ref | Mailbox/calendar event reference, redacted | Proposed | Medium | Received/event updated timestamp |
| status | Notification/calendar/manual | Partially documented trigger, label unknown | Low until sample-validated | Status source timestamp plus reviewer confirmed timestamp |
| start_at | Notification/calendar | Partially documented/implied, format unknown | Low-medium | Source timestamp |
| end_at | Manual, or derived from duration if sample-validated | Unknown | Low | Reviewer confirmed timestamp; label derived |
| timezone | Manual assumption labelled America/Toronto for Ontario | Unknown | Low | Reviewer confirmed timestamp |
| property_address | Notification/calendar/manual | Unknown as documented field | Low until sample-validated | Source plus reviewer timestamp |
| unit | Manual | Unknown | Low | Reviewer confirmed timestamp |
| mls_number | Manual/CRM cross-check | Unknown | Low | Reviewer confirmed timestamp |
| listing_brokerage_agent | Manual | Unknown | Low | Reviewer confirmed timestamp |
| showing_agent | Team roster/manual | Unknown in buyer notification | Medium | Reviewer confirmed timestamp |
| buyer_crm_contact_id | Reviewer match to Follow Up Boss | Manual, always | High only after reviewer confirm | Reviewer confirmed timestamp |
| instructions_text_redacted | Confirmation email, codes redacted | Documented inclusion, format unknown | Medium for existence, low for currency | Confirmation received timestamp; re-check flag day-of |
| access_change_flag | Access Change notification | Documented trigger, format unknown | Low-medium | Notification received timestamp |
| feedback_status | Feedback request/manual | Partially documented | Low | Request received timestamp |
| dedupe_key | Proposed: normalized address + unit + start + showing agent | Proposed heuristic, Gable duplicate precedent uses date/start/buyer agent/brokerage listing-side | Low | Reviewer merge decision timestamp |
| reviewer_confirmed_by_at | Reviewer card | Manual | High | Confirmation timestamp, required before conflict flag |
| last_freshness_check_at | Day-of re-check task | Manual | High | Re-check timestamp |

Rules:
- No conflict flag without reviewer_confirmed_by_at and buyer_crm_contact_id.
- Every conflict card cites both records: changed instruction source/timestamp, CRM field/note timestamp, showing source channel, status timestamp, reviewer confirmation timestamp.
- Lockbox/alarm codes: do not extract, store, log, or display by default. Redact in raw storage if ingestion cannot avoid receiving them, restrict raw access, short retention.
- Write-back: Follow Up Boss first, subject to per-account API permission confirmation. Showing system: Manage in BrokerBay manual task only, no live write adapter, no deep-link promise.

## 7. Architecture decision

Enough for pilot, with guardrails:
- Ingest from agent calendar plus forwarded/connected notification email, merge, dedupe provisionally, reviewer confirms one card per showing, then conflict detection runs against Follow Up Boss CRM record and confirmed upcoming showings.
- Sell/describe it honestly as reviewer-confirmed reconciliation, not native sync, not real-time, not complete coverage.
- Minimum manual step: reviewer confirm per showing record, plus day-of freshness re-check. That step is the product's trust mechanism, not a temporary workaround to hide.

What breaks:
- Cancellation/denial/time-change may not reach AVA, or may reach email but not calendar, leaving stale confirmed showings that trigger false conflicts. Mitigation: status freshness expiry, day-of re-check, conflict card shows status age.
- Buyer identity join fails without documented buyer name. Mitigation: manual CRM match, no auto-match by property/time alone.
- Condo unit ambiguity, duplicate records, teammate bookings, phone bookings, ShowingTime listings in same market. Mitigation: per-team workflow record, coverage label, duplicate merge UI.
- Template/sender changes with Supra One rename or board configuration. Mitigation: parser versioning per team, sample regression set with codes redacted, parse-failure queue to reviewer instead of silent drop.
- Sensitive access codes in email body. Mitigation: redaction, restricted raw storage, no buyer-facing instructions copy, retention limit.
- Follow Up Boss write-back blocked by plan/API permission despite default-on keys. Mitigation: confirm per account before pilot, fallback is reviewer task/note draft for manual entry, labelled as such.

Stop conditions for pilot architecture:
- If authorized samples show confirmation email/calendar lack address or start time in parseable form, ingestion value collapses to manual list; pivot to reviewer-entered upcoming showings or pause Ontario pilot.
- If status updates do not arrive reliably for cancel/time-change in samples, conflict flags must be limited to instruction-vs-CRM conflicts, with showing time treated as unconfirmed context only.
- If reviewer confirm time per showing exceeds time saved in pilot measurement, narrow to one high-cost conflict type or pivot, consistent with prior reports.

## Verified vs unknown, consolidated

Verified:
- Buyer/showing agent confirmation with showing/access instructions, conditional temporary lockbox code, Add to Calendar, seller-selection notification, Access Change notification, automatic feedback requests.
- Calendar sync for buyer-agent and listing-agent activity, Google/Outlook/iCalendar named, future pending/confirmed populate, manual all/selected sync, seller dashboard sync.
- TRREB BrokerBay core/opt-in/no call centre, ITSO association choice, Supra One rename branding-only Jan 27, 2026 outside TRREB sources.
- Gable listing-side BrokerBay email ingestion lifecycle Booked/Confirmed/Cancelled/Denied/Time Change plus Feedback Collected, per-listing contact, street-address match, duplicate heuristic, never-approve configuration for feedback contact, ShowingTime codes never read/kept.
- Follow Up Boss API keys default-on unless restricted, no plan-level guarantee documented.

Unknown:
- Complete buyer-agent trigger/channel matrix in Ontario, including pending, declined, cancelled, reminder, push.
- Sender, subject, templates, and every exact message field listed in the table.
- Calendar feed/export mechanism, event fields/UID, update/cancel propagation, refresh delay.
- API/webhook/partner/CRM integration, integration email pattern.
- Cornerstone showing tool(s), supplied PDF contents (404 Dec 25, 2026), per-association ITSO choices, Ontario Supra One rename handling.
- Whether real messages contain address/time/MLS/unit in parseable form. Likely in human-readable form, unverified as specification.

## Sources

BrokerBay / Supra / Honeywell:
- https://www.brokerbay.com/trreb
- https://www.brokerbay.com/mls/itso-brokerbay
- https://www.brokerbay.com/mls/itso-brokerbay-association-information
- https://www.brokerbay.com/terms-of-service
- https://buildings.honeywell.com/content/dam/hbtbt/en/documents/downloads/hon-ba-supra-one-booking-an-appointment-agent-reva.pdf
- https://buildings.honeywell.com/us/en/support/technical-support/technical-solutions/article-detail.ka_000063414
- https://buildings.honeywell.com/us/en/brands/our-brands/supra-systems/who-we-serve/brokerages-teams
- https://buildings.honeywell.com/us/en/brands/our-brands/supra-systems/what-we-do/showing-management

Ontario boards:
- https://trreb.ca/wp-content/files/news_releases/news2021/nr_BrokerBay.pdf
- https://trreb.ca/hlfiles/pdf/BrokerBay_FAQ.pdf
- https://trreb.ca/hlfiles/pdf/2026-Strategic-Plan.pdf
- https://trreb.ca/hlfiles/pdf/2025-FAM-QA.pdf
- https://itsosystems.ca/
- https://support.itsosystems.ca/kb/304?export=pdf
- https://support.itsosystems.ca/kb/302?export=pdf
- https://www.cornerstone.inc/
- https://www.cornerstone.inc/wp-content/uploads/sites/12/2025/01/Cornerstone_Member-vs-Super-Subscriber.pdf (404 checked Dec 25, 2026)

Official MLS-hosted BrokerBay documentation, U.S. implementations:
- https://mibor.zohodesk.com/portal/en/kb/articles/tips-for-success-with-mibor-s-showing-and-property-access-system
- https://mibor.zohodesk.com/portal/en/kb/articles/unlocking-a-lock-box-using-brokerbay
- https://mibor.zohodesk.com/portal/en/kb/articles/how-does-my-client-use-broker-bay
- https://mibor.zohodesk.com/portal/en/kb/articles/how-do-i-change-my-notification-settings
- https://mibor.zohodesk.com/portal/en/kb/articles/release-notes-2022-08-30
- https://mibor.zohodesk.com/portal/en/kb/articles/brokerbay-release-notes-2022-11-14
- https://mibor.zohodesk.com/portal/en/kb/articles/brokerbay-release-notes-2022-10-31
- https://mibor.zohodesk.com/portal/en/kb/articles/brokerbay-web-release-notes-2023-05-11
- https://mibor.zohodesk.com/portal/en/kb/articles/adding-showings-to
- https://mibor.zohodesk.com/portal/en/kb/articles/how-to-reset-calendar-in-broker-bay
- https://mibor.zohodesk.com/portal/en/kb/blc/showing-ecosystem/general
- https://recolorado.com/brokerbay-faqs-buyers-brokers/
- https://recolorado.com/who-you-gonna-call-brokerbay/
- https://www.ncrmls.com/Supra-BrokerBay-Brand-Member-Comm_FAQ.pdf

Email-ingestion precedent:
- https://gableclients.com/help/q41-brokerbay-showings
- https://gableclients.com/help/showingtime-showings
- https://gableclients.com/help/q25-showings-and-feedback
- https://gableclients.com/help/showing-emails-missing

Follow Up Boss API qualification:
- https://help.followupboss.com/hc/en-us/articles/360014289393-API-Key
- https://help.followupboss.com/hc/en-us/articles/15512708762135
- https://docs.followupboss.com/docs/start-here-brand-new-integration
- https://www.followupboss.com/pricing
- https://help.followupboss.com/hc/en-us/articles/4414062754071-Follow-Up-Boss-Plan-Breakdown
- https://www.followupboss.com/open
