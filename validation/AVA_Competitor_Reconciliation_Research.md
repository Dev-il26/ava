# AVA competitor reconciliation research

Checked Dec 25, 2026. Public official sources only. No customer outreach, no paid tools, no signups.

Revised Dec 25, 2026 for AVA-COMP-01 to address Baku's challenge on Follow Up Boss native ShowingTime sync, Smart Actions, and the Follow Up Boss ChatGPT plugin. No live API calls to competitors were made for this revision.

Assignment from Baku: independently investigate whether Gable, BrokerBay, ShowingTime, and Follow Up Boss already reconcile a changed pre-offer buyer request against CRM and showing records.

AVA context: AI receptionist and workflow assistant for real-estate showing coordination, focusing on changes to buyer instructions that conflict with CRM and showing records. Done: synthetic backend, voice intake, reviewer dashboard, correction/conflict detection, restricted-access security proof, pitch demo. Blocked: live brokerage integrations, proven customer time savings, paying pilot.

## Summary

Short answer: none of the four is verified, in official public sources checked Dec 25, 2026, as doing AVA's specific workflow: taking a buyer's changed pre-offer instructions, comparing that change against both CRM records and showing records, flagging a semantic conflict, and proposing or writing a correction for human review.

Each competitor owns an adjacent piece. Gable owns post-accepted-offer client portal and deal records. BrokerBay and ShowingTime own the showing record, listing-side instructions, scheduling, feedback, and offer administration, plus live appointment answering. Follow Up Boss owns the CRM record, automations, and the best public API of the four. The reconciliation layer between a changed buyer instruction and those two records is not documented in any of them.

Follow Up Boss already documents native ShowingTime sync, Smart Actions that update three CRM fields after a Follow Up Boss call, and a ChatGPT plugin for prompted Follow Up Boss work. That weakens any broad AVA pitch based on calendar sync, generic post-call CRM updates, or a generic AI assistant. It does not, in official sources checked Dec 25, 2026, document reconciliation of a buyer's newly corrected instructions against both the CRM record and upcoming showing records. See the Baku challenge section below.

That narrower gap is a real gap in public documentation. It is not proof the feature does not exist privately, in a partner module, or in an unpublicized release. It also does not prove customers will pay to close the gap. Those are separate tests.

| Competitor | Core job | Reconciles a changed pre-offer buyer request against CRM + showing records? | Public API for AVA to build on | Public price checked Dec 25, 2026 |
|---|---|---|---|---|
| Gable | Client portal and transaction management from listing or accepted offer to closing. Explicitly not a CRM, and buyer side starts at accepted offer. | No. No pre-offer buyer workflow found. Conflict handling is missing CRM fields, duplicate contacts/deals, and duplicate showings. | Intake API key to create a deal from a CRM stage/tag. No general public API reference, no outbound webhooks documented. Showing ingestion is by email. | US: $69 single deal, $99 to $199/month plans. Canada: $99 CAD single deal, $149 to $299 CAD/month. First transaction free up to six months. |
| BrokerBay | Showing management ecosystem for brokerages, teams, agents, MLSs, plus 24/7 live Appointment Desk answering. | Not verified. Showing instructions are listing-side configuration. No buyer-change intake, CRM comparison, or conflict flagging found. No named CRM integration verified. | No public API docs, developer portal, or webhooks found. Partner API status unknown. | Partly public, MLS-specific examples: Tier 1 free member service in one market, Tier 2 example $2 to $6 per agent/month, Appointment Desk $8 per active listing/month brokerage-paid or $20/month agent-paid. Currency not stated on pages checked. |
| ShowingTime / ShowingTime+ | Showing scheduling, listing availability rules, feedback, Offer Manager, Appointment Center live specialists. Zillow Group. | No. It manages appointment time-slot conflicts and syncs appointment changes into Follow Up Boss. No interpretation of changed buyer instructions, no semantic conflict detection against CRM or showing history found. | Real-Time Availability API only in public docs: read available times, cannot submit appointments, approval-gated, licensed MLS member required. No public appointment read/write API or webhook catalogue found. | Appointment Center $25/month for an individual agent on canonical product page. Team, office, MLS, Front Desk, and Offer Manager add-on pricing quote-only or not public. One indexed variant still showed $15/month, verify before customer use. |
| Follow Up Boss | Real estate CRM for solo agents, teams, brokerages. System of record, automations, calling/texting/email, AI summaries and suggestions. | No native workflow found. Custom fields can store instructions, automations trigger on stage/tag/appointment, MCP assistant can flag stage/activity mismatches for human review. No trigger on instruction content, no showing-record reconciliation, no auto-correction. | Best of the four. Public REST API v1 and webhooks for people, deals, notes, tasks, appointments. Owner controls webhooks and API keys. External systems must register. ShowingTime-synced fields are read-only in Follow Up Boss. | Grow $69/user/month monthly or $58 annual, calling add-on extra. Pro $499/month for 10 users. Platform $1,000/month for 30 users. Annual prices lower, see section. |

## Recommendation in one line

Narrow and continue. Do not pivot away, and do not continue as a general AI receptionist. The narrow wedge is a pre-offer buyer-instruction change reconciliation layer for buyer-agent teams already on Follow Up Boss plus ShowingTime, with human review, writing corrections back to Follow Up Boss first and treating the showing system as read-and-link until partner access is proven. Full reasoning is at the end.

## Baku challenge: native sync, Smart Actions, and the ChatGPT plugin

Checked Dec 25, 2026, from official Follow Up Boss sources only. Baku's point is correct and material: the original report understated how much of the surrounding workflow Follow Up Boss already owns. This section separates what is now verified as native from what still is not documented.

### 1. Native ShowingTime sync is real, and it is not reconciliation

Verified:
- Follow Up Boss can open ShowingTime with buyer and, for Zillow tour requests, requested property pre-filled, and confirmed ShowingTime tours sync back into the Follow Up Boss calendar with ongoing updates when tours change in ShowingTime. [Schedule ShowingTime Tours from Follow Up Boss](https://help.followupboss.com/hc/en-us/articles/39713359693847-Schedule-ShowingTime-Tours-from-Follow-Up-Boss)
- A synced tour stays up to date when it is rescheduled, canceled, or reassigned in ShowingTime, with no manual edits needed in Follow Up Boss. The synced appointment shows property address, Zillow property link, ShowingTime status, and attendees. [Schedule ShowingTime Tours from Follow Up Boss](https://help.followupboss.com/hc/en-us/articles/39713359693847-Schedule-ShowingTime-Tours-from-Follow-Up-Boss)
- Editable in Follow Up Boss on a synced appointment: Appointment Type, Appointment Outcome, and Send Update Email and Reminder. Read-only in Follow Up Boss, edit in ShowingTime: date and time, location, attendees, and appointment status. To reschedule or cancel, the agent clicks Manage in ShowingTime, changes it there, and Follow Up Boss updates automatically. [Schedule ShowingTime Tours from Follow Up Boss](https://help.followupboss.com/hc/en-us/articles/39713359693847-Schedule-ShowingTime-Tours-from-Follow-Up-Boss)
- Requirements and limits are explicit: Zillow two-way integration enabled, Zillow agent profile linked to the Follow Up Boss user, MLS with ShowingTime NextGen enabled (Northwest, Bright, and METRO currently not supported), and the user must be the assigned agent on the lead. One-time data-sharing consent is required and can be revoked in Integrations, after which tours stop syncing. [Schedule ShowingTime Tours from Follow Up Boss](https://help.followupboss.com/hc/en-us/articles/39713359693847-Schedule-ShowingTime-Tours-from-Follow-Up-Boss)
- After a buyer becomes a synced contact by using Schedule tour in ShowingTime once, that article says future ShowingTime tours booked for that buyer from ShowingTime web, mobile, or an MLS that integrates with ShowingTime will automatically sync to the Follow Up Boss calendar if the synced contact is selected. [Schedule ShowingTime Tours from Follow Up Boss](https://help.followupboss.com/hc/en-us/articles/39713359693847-Schedule-ShowingTime-Tours-from-Follow-Up-Boss)
- Real-Time Touring and My Agent Tour appointments on ShowingTime-enabled properties are automatically added to Follow Up Boss and kept up to date, and changes made in ShowingTime automatically update the synced Follow Up Boss appointment. Appointment change requests from buyers still reach the agent through push notifications, SMS, and email, and the agent clicks Manage in ShowingTime to accept, reschedule, or cancel. [Managing Real-Time Touring and My Agent Tour Appointments](https://help.followupboss.com/hc/en-us/articles/29070989469591-Managing-Real-Time-Touring-and-My-Agent-Tour-Appointments)
- That second article also states a narrower limit: presently, ShowingTime appointment syncing only works for Zillow-requested tours, and appointments created on your own, in ShowingTime in the MLS, or outside Follow Up Boss will not sync, unless booked through Follow Up Boss with Manage in ShowingTime. [Managing Real-Time Touring and My Agent Tour Appointments](https://help.followupboss.com/hc/en-us/articles/29070989469591-Managing-Real-Time-Touring-and-My-Agent-Tour-Appointments)

Unknown / tension to verify in a pilot, not assume away:
- The two official articles do not fully agree on scope for tours booked outside Follow Up Boss after a contact is synced. Treat coverage as workflow-dependent until tested in a real account: Zillow-requested and Follow Up Boss-booked tours are clearly in scope; MLS-booked tours for a synced contact are claimed in one article and excluded in the other article's FAQ. AVA must not assume every ShowingTime tour is visible in Follow Up Boss.
- Whether ShowingTime-synced appointments fire Follow Up Boss appointment webhooks remains not stated in webhook docs checked. AVA cannot assume a real-time trigger from a synced tour change.
- No official page checked says the sync compares a tour against buyer criteria, budget, area, timing preference, notes, custom fields, or a newly corrected instruction, or flags a tour that no longer fits.

Native sync versus AVA reconciliation:

| Question | Native Follow Up Boss + ShowingTime sync | AVA reconciliation, as narrowed |
|---|---|---|
| What triggers it? | A tour is confirmed, rescheduled, canceled, or reassigned in ShowingTime. | A buyer gives a new or corrected instruction, by voice or text, that may contradict existing records. |
| What is compared? | The ShowingTime tour record is mirrored into the Follow Up Boss calendar. Core fields stay read-only in Follow Up Boss. | The changed instruction is compared against Follow Up Boss person fields, notes, deals, tasks, and synced upcoming tours, citing the two records that conflict. |
| What does the human get? | An up-to-date calendar appointment and a Manage in ShowingTime link. Change requests still arrive by push, SMS, and email for the agent to handle. | A conflict flag with original instruction, corrected instruction, conflicting CRM and showing records, and a proposed correction on a confirm card. |
| What is written, and where? | ShowingTime remains source of truth for date, time, location, attendees, and status. Follow Up Boss mirrors them. | On human approval, write back to Follow Up Boss first: custom fields, audit note, tasks. Showing change is a human task with a Manage in ShowingTime deep link. No live ShowingTime write adapter in v1. |
| Example it handles | Buyer tour moves from Tuesday 2pm to Wednesday 3pm in ShowingTime, calendar updates. | Buyer says no condos, budget dropped, weekends only, or pause tours, while Follow Up Boss still shows a condo tour booked Tuesday and stale criteria fields. Sync alone mirrors that Tuesday tour faithfully; it does not flag that it now conflicts. |

Conclusion on sync: Baku is right that AVA must not sell calendar sync, tour mirroring, or reschedule propagation. Follow Up Boss and ShowingTime already do that for in-scope tours, and ShowingTime owns the core showing fields. AVA's only defensible claim is the semantic step before a human edits ShowingTime: detecting that a corrected buyer instruction makes an existing CRM record or upcoming tour wrong, and proposing the exact correction for approval.

### 2. Smart Actions weaken the generic post-call CRM update pitch

Verified, checked Dec 25, 2026:
- Smart Actions is in beta. After a call made through a Follow Up Boss phone number, it reviews the conversation transcript and suggests CRM updates by text message. [Smart Actions](https://help.followupboss.com/hc/en-us/articles/37957434220055-Smart-Actions)
- It covers exactly three update types: stage updates, with only Zillow buyer lead stages supported at the moment; appointments, where a follow-up appointment agreed on the call is suggested by text for yes/no approval; and timeframe to move, which it updates automatically with every change in the lead change log. It only acts when it detects one of those three scenarios. [Smart Actions](https://help.followupboss.com/hc/en-us/articles/37957434220055-Smart-Actions)
- Requirements: Follow Up Boss Calling with calls made through the Follow Up Boss number, call recording power-up enabled by the account owner, and Zillow two-way integration active. It currently only runs for leads in a Zillow stage; leads in a custom stage do not receive suggestions. [Smart Actions](https://help.followupboss.com/hc/en-us/articles/37957434220055-Smart-Actions)
- Admins choose Suggest only or Automatic per category. In Automatic, early Zillow pipeline stages and suggested appointments can be applied automatically, and timeframe is always automatic. Approved and automatic updates appear in the change log and can be undone from the lead profile change log. [Smart Actions](https://help.followupboss.com/hc/en-us/articles/37957434220055-Smart-Actions)

Effect on AVA's case:
- Weakens AVA if AVA is pitched as AI that listens to a call and updates the CRM. Follow Up Boss already does a beta version of that for stage, follow-up appointment, and timeframe, inside the CRM, with human approval for most changes.
- Does not document covering changed budget, areas, property criteria, showing preferences, offer terms, or a correction that invalidates an already-booked ShowingTime tour. Those are not among the three Smart Actions update types.
- Does not document intake outside a call made through the Follow Up Boss number, for example a buyer text, email, voicemail, or call to a different number, and does not run for custom-stage leads in official docs checked.
- Creates a record AVA must respect, not duplicate: if Smart Actions already auto-updated timeframe, AVA should read that change log state and reconcile tours and criteria against the new timeframe, rather than proposing the same timeframe update again.

### 3. The ChatGPT plugin weakens the generic assistant pitch

Verified, checked Dec 25, 2026:
- Follow Up Boss in ChatGPT lets a user look up, prioritize, update, and draft in Follow Up Boss using plain language, with answers from live Follow Up Boss data as cards, lists, and calendars linking back to Follow Up Boss. An admin enables MCP first, then each team member connects with their own Follow Up Boss login. [Follow Up Boss in ChatGPT](https://help.followupboss.com/hc/en-us/articles/45518279286167-Follow-Up-Boss-in-ChatGPT)
- It is included with the Follow Up Boss account at no added Follow Up Boss cost; the user must have a ChatGPT account, on any ChatGPT plan, subject to workspace admin allowance for Business or Enterprise. No Zillow Pro membership is needed. [Follow Up Boss in ChatGPT](https://help.followupboss.com/hc/en-us/articles/45518279286167-Follow-Up-Boss-in-ChatGPT)
- Documented actions include looking up contacts, history, notes, tasks, appointments, deals, Smart Lists, and activity; prioritizing follow-up; updating a contact, logging a note, creating, completing, or rescheduling a task, booking or editing an appointment, creating a deal or moving its stage, and pausing an action plan; and sending texts and emails the user confirms first. Every change is shown in a review card and nothing is saved until the user confirms. [Follow Up Boss in ChatGPT](https://help.followupboss.com/hc/en-us/articles/45518279286167-Follow-Up-Boss-in-ChatGPT)
- Limits are explicit: it will not search listings or MLS data, and it cannot see anything the user's Follow Up Boss login cannot already see. Follow Up Boss is the source of truth and permissions stay the same. It is available in ChatGPT today, with Claude and other AI tools stated as coming soon. [Follow Up Boss in ChatGPT](https://help.followupboss.com/hc/en-us/articles/45518279286167-Follow-Up-Boss-in-ChatGPT)
- The integration page gives the same shape: ask about a contact and ChatGPT pulls history, notes, tasks, and recent activity; draft follow-ups from what is already in Follow Up Boss, reviewed and sent by the user. [ChatGPT Integration](https://www.followupboss.com/integrations/chatgpt)

Unknown / not documented:
- No official page checked says the ChatGPT plugin automatically triggers when a buyer corrects instructions, monitors incoming buyer messages for conflicts, compares a correction against ShowingTime tours, or flags a tour that no longer fits without the agent prompting it to look.
- No official page checked says the plugin can edit ShowingTime-synced read-only fields (date/time, location, attendees, status) or write back into ShowingTime. Those fields are documented as read-only in Follow Up Boss and edited in ShowingTime, so AVA must not assume plugin write access to them.
- Whether a skilled agent with a saved prompt could manually reproduce part of AVA's check inside ChatGPT for one buyer at a time is plausible but not a documented product workflow. That manual workaround is a real competitive risk for low-volume teams and must be tested in pilot interviews, not dismissed.

Effect on AVA's case:
- Weakens AVA if AVA is pitched as ask AI about your CRM, draft follow-ups, add notes and tasks, or update records with a confirm card. Follow Up Boss already ships that inside ChatGPT at no added Follow Up Boss cost.
- Does not document the cross-system, trigger-driven step: a buyer correction arrives, AVA compares it against CRM fields and upcoming synced tours without waiting for an agent prompt, flags only concrete conflicts with citations to both records, and queues a proposed Follow Up Boss correction plus a Manage in ShowingTime task for human confirmation.
- The plugin also confirms the market pattern AVA should copy: human confirm before any write, permissions inherited from the CRM login, and no silent sending. AVA should not differentiate on confirm cards alone.

### 4. Why would a brokerage still need AVA, plainly?

The case weakens, materially, for three versions of AVA:
- A calendar-sync or tour-mirroring product: already native for in-scope ShowingTime tours.
- A post-call CRM updater: Smart Actions already covers stage, follow-up appointment, and timeframe after a Follow Up Boss call, in beta, for Zillow-stage leads.
- A generic ChatGPT-style CRM assistant: already included with Follow Up Boss, prompted by the agent, with confirm-before-save.

A brokerage would still need AVA only if AVA proves a narrower, costly miss that the native stack leaves to human memory:
- A buyer corrects instructions in a way that makes an upcoming booked tour, a CRM criteria field, a note, a task, or an offer term wrong, and nobody notices until the tour is wasted, the wrong property is shown, or the agent acts on stale criteria.
- Native sync mirrors the wrong tour accurately. Smart Actions updates timeframe, stage, or a new follow-up appointment, not criteria-versus-tour fit. The ChatGPT plugin helps only if an agent already suspects a problem and prompts it, and it cannot search listings or MLS data or see beyond Follow Up Boss permissions.
- AVA's value, if proven, is automatic detection of that specific conflict, with both records cited, a proposed correction, human confirmation, write-back to Follow Up Boss first, and an audit trail. No live ShowingTime write adapter should be built or promised in v1; the showing change remains a human Manage in ShowingTime task.

If a pilot cannot show those conflicts are frequent enough, costly enough, and caught accurately enough that reviewer time saved clearly exceeds review time, the honest conclusion is that Follow Up Boss plus ShowingTime plus Smart Actions plus ChatGPT is good enough and AVA should narrow further to one proven high-cost conflict type or pivot. This research does not prove willingness to pay. It only shows the semantic reconciliation step is not documented as native.

Recommendation after Baku's challenge is unchanged in direction and tighter in scope: narrow and continue, buyer-agent teams on Follow Up Boss plus ShowingTime, human confirm, write back to Follow Up Boss first, no live write adapter, and no pitch based on sync, generic post-call updates, or a generic assistant.


---

## 1. Gable

Checked Dec 25, 2026. Official sites: [gableclients.com](https://gableclients.com/) US and [getgable.ca](https://getgable.ca/) Canada. No official real-estate product was verified at gable.com in this check.

### What it is

Verified:
- Client-portal, seller-report, and transaction-management tool for residential agents and teams. One private page per client with listing views, social reach, showings, feedback, documents, and next steps. [Gable homepage](https://gableclients.com/)
- Explicitly not a CRM. Gable states it starts when a deal does: a listing, or a buyer's accepted offer. Leads remain in the CRM. [Gable homepage](https://gableclients.com/)
- Seller coverage begins with a listing. Buyer coverage runs from accepted offer to closing. [Gable homepage](https://gableclients.com/)
- Works beside a brokerage compliance/document system, with tasks, contingencies, deadlines, key dates, and shared documents. [Gable homepage](https://gableclients.com/)
- US agents can use it anywhere in the US. A Dec 21, 2026 official comparison says Canadian accounts were then open to agents in Ontario. [Gable vs Beacon](https://gableclients.com/blog/gable-vs-beacon)

### Relevance to AVA's workflow

Verified:
- No pre-offer buyer workflow found. Buyer help says the buyer side runs from accepted offer to closing, so there is no status for a buyer still searching. Buyer statuses are conditionally accepted, pending, or closed. [How do I add a buyer deal?](https://gableclients.com/help/q04-add-a-buyer-deal)
- No inbound voice receptionist or buyer-instruction intake found. The AI surface is agent-facing Ask Gable: typed or microphone input from the agent, answers from Gable records, books appointments, moves dates, adds or moves showings, and every change requires the agent to press Confirm on a card. It cannot add a buyer, waive a condition, change deal status, or send email on its own. [What can Ask Gable do?](https://gableclients.com/help/ask-gable)
- CRM reconciliation is limited to deal creation and missing-field or duplicate handling. When a CRM contact reaches a selected stage or tag, Gable opens the deal and writes a note with the Gable link back to the CRM. If required listing information is missing, Gable writes a note identifying what must be added and creates nothing. A contact already in Gable is not added twice. [Connect Follow Up Boss](https://getgable.ca/help/connect-follow-up-boss), [Connect GoHighLevel](https://getgable.ca/help/connect-gohighlevel), [Connect Lofty](https://getgable.ca/help/connect-lofty)
- Follow Up Boss does not send every contact edit to Gable. It reports stage changes, not every edit, so after fixing a missing address or price the agent must move the contact out of the stage and back in. [Connect Follow Up Boss](https://getgable.ca/help/connect-follow-up-boss)
- Showing records are ingested mainly by email. ShowingTime bookings, cancellations, and feedback arrive after the agent adds a Gable email address to the ShowingTime profile. A showing booked by the agent on someone else's listing as buyer agent is ignored. [ShowingTime showings](https://getgable.ca/help/showingtime-showings)
- BrokerBay bookings, cancellations, time changes, and feedback can also arrive through Gable email contacts added to each BrokerBay listing, configured so Gable never approves a showing. [BrokerBay showings](https://gableclients.com/help/q41-brokerbay-showings)
- Clearest conflict handling is duplicate-showing detection inside Gable: same date, start time, buyer agent, and brokerage prompts the agent to delete, merge, or keep both. Nothing is removed until the agent chooses. [BrokerBay showings](https://gableclients.com/help/q41-brokerbay-showings)
- No official page reviewed describes comparing a changed buyer instruction against CRM preferences, booked showings, showing restrictions, or offer terms, flagging a substantive mismatch, contacting buyer or agent for clarification, or writing a correction back to ShowingTime or BrokerBay.

Assessment: Gable is the closest adjacent product in workflow shape, with CRM handoff, showing ingestion, deal records, agent confirmation, and AI-assisted updates. It does not cover AVA's core pre-offer workflow in official docs. Its buyer product starts after acceptance, its showing flow is seller-listing oriented, and its conflict handling is missing fields and duplicates. The risk is expansion backwards into pre-offer buyer work, not current overlap.

### Integrations, API, pricing

Verified:
- Native CRM connections: Follow Up Boss, Lofty, GoHighLevel, each starting a deal from stage/tag and writing a link note back. Other CRMs via webhook, Zapier, Make, or n8n. [Does Gable connect to my CRM?](https://getgable.ca/help/send-clients-from-your-crm)
- Showing systems: ShowingTime and BrokerBay, both by email delivery to a Gable address, not a documented direct showing-system API.
- API keys under Settings. A CRM or automation tool can POST a signed client to the intake endpoint with name, email, phone, plus address, city, price for a listing. CRM contact ID prevents duplicates. Documented webhook direction is inbound to Gable.
- Connected assistants such as ChatGPT or Claude can read deals, log a showing, and tick off a task, with changes under the user's Gable access. [Gable pricing](https://getgable.ca/pricing), [Gable Privacy Policy](https://getgable.ca/privacy)
- Pricing public and self-serve. US: first transaction free up to six months, then $69 single deal, Starter $99/month up to 3 active transactions, Growth $149 for 10, Pro $179 for 20, Unlimited $199, extra person $35/month, 30% off first six months advertised. Canada: $99 CAD single deal, Starter $149 CAD/month for 3, Growth $199 for 10, Pro $249 for 20, Unlimited $299, extra person $49 CAD/month. [Gable homepage](https://gableclients.com/), [Gable Canada pricing](https://getgable.ca/pricing)

Unknown / not found:
- Inbound telephone receptionist, call transcription, or buyer-message intake.
- Pre-offer buyer search, preference, or changed-instruction records.
- Cross-system conflict detection between buyer instructions, CRM fields, and showing records.
- Write-back to ShowingTime or BrokerBay.
- General public API reference, outbound webhooks, rate limits, partner terms, or enterprise pricing.

---

## 2. BrokerBay

Checked Dec 25, 2026. Official BrokerBay product, MLS-partner, upgrade, and terms pages only.

### What it is

Verified:
- Advanced showing management ecosystem to reduce agent and staff workloads from one central location. Mobile app lets agents interface with team, brokerage, and MLS, and search, manage, share, book, and offer on listings. [BrokerBay NTREIS page](https://www.brokerbay.com/mls/ntreis-brokerbay)
- Aimed at brokerages, teams, agents, brokerage administrators and front-desk staff, and MLSs or boards that provide it to members. Dashboards coordinate listings, showings, and offers. [BrokerBay NTREIS page](https://www.brokerbay.com/mls/ntreis-brokerbay)
- Sellers confirm, deny, suggest better times, and sync showings to a personal calendar. [BrokerBay NTREIS page](https://www.brokerbay.com/mls/ntreis-brokerbay)
- Brokerage upgrades are managed by the managing or head broker. [BrokerBay Full Plan Upgrade](https://www.brokerbay.com/mls/brokerbay-full-plan-upgrade)

### Relevance to AVA's workflow

Verified adjacent workflows:
- Showing management: manage, confirm, deny, suggest new showings from mobile, web, or SMS, and accept, deny, or reschedule appointments. [BrokerBay NTREIS page](https://www.brokerbay.com/mls/ntreis-brokerbay)
- Listing-side showing instructions and rules: brokerages add showing instructions on listings, with granular auto-confirm times, multiple tenant approvals, and team assistant workflows.
- Offer workflow: Offer Registration System on some plans, customizable offer strategy and notification process with compliance. [BrokerBay Full Plan Upgrade](https://www.brokerbay.com/mls/brokerbay-full-plan-upgrade)
- Feedback, activity tracking, and analytics for appointments and offer registrations.
- Brokerage messaging, automated notifications, documents, events, haves/wants, announcements, and answering-service integration.
- Appointment Desk is a 24/7/365 live answering service staffed by appointment specialists, fully integrated with BrokerBay. [BrokerBay NTREIS page](https://www.brokerbay.com/mls/ntreis-brokerbay)

Unknown / not found:
- No official page describes intake of a buyer's changed pre-offer instructions as a distinct workflow.
- No official page describes comparing that change against CRM records.
- No official page describes detecting, flagging, resolving, or correcting conflicts between buyer instructions, CRM data, and showing records.
- No official page describes automatically updating a CRM or showing record after a buyer changes instructions.
- Documented showing instructions appear to be listing-side access and showing configuration, not buyer-instruction change management. Absence from public pages does not prove a private module does not exist.

Assessment: strong adjacent competitor for showing coordination, offer registration, front-desk work, and live appointment answering. Not verified as performing AVA's buyer-change reconciliation workflow.

### Integrations, API, pricing

Verified:
- MLS integrated, SSO from MLS dashboard, profile pre-populated from MLS, booking icon on listings. Terms say the portal allows brokerages to integrate with multiple MLS association listing portals. [BrokerBay Terms](https://www.brokerbay.com/terms-of-service)
- Lockbox management across brands with role-based access and audit trail, including direct Supra integration on an official MLS page. [BrokerBay and Elko](https://www.brokerbay.com/mls/brokerbay-elko)
- Third-party call centre integration, and brokerages can integrate front desk with any answering service. [BrokerBay Full Plan Upgrade](https://www.brokerbay.com/mls/brokerbay-full-plan-upgrade)
- Terms prohibit accessing the site or portal other than through the provided interface, including bots or scrapers sending excessive requests. That section is marked last modified Sep 29, 2022 and may not describe current partner arrangements. [BrokerBay Terms](https://www.brokerbay.com/terms-of-service)
- Pricing partly public and MLS-specific. One official upgrade page labels Tier 1 a free member service including booking portal, mobile app, web platform, lockbox management, offer registration, analytics, call-centre integration, and feedback. Tier 2 example pricing is $2 to $6 per agent per month depending on brokerage size. [Contra Costa upgrade](https://www.brokerbay.com/mls/contra-costa-association-of-realtors-upgrade)
- Appointment Desk: $8 per active listing per month brokerage-paid, or $20 per month flat agent-paid. [BrokerBay NTREIS page](https://www.brokerbay.com/mls/ntreis-brokerbay)

Unknown / not found:
- CRM integrations: search of official brokerbay.com pages for CRM returned no results on Dec 25, 2026. No named CRM integration verified, no integration directory found.
- No public API documentation, developer portal, webhook docs, SDK, sandbox, authentication guide, or rate limits found. Partner-only API status, read versus write, and webhooks are unknown.
- Exact MLS systems, data fields, sync direction, and update frequency not specified on pages checked.
- Currency for dollar figures not stated. No universal price list, minimums, setup fees, or market applicability confirmed.

---

## 3. ShowingTime / ShowingTime+

Checked Dec 25, 2026. Official ShowingTime, ShowingTime+, and Zillow Help pages only.

### What it is

Verified:
- ShowingTime+ is Zillow Group's unified software brand for agents, brokers, and MLSs, including ShowingTime, dotloop, Bridge Interactive, and 3D tours. ShowingTime is the showing-management component, not a CRM or AI receptionist. [Introducing ShowingTime+](https://showingtime.com/resources/blog/a-single-streamlined-brand?hs_amp=true)
- Agent product simplifies showing and offer management, with market reports. [Showing management for agents](https://showingtime.com/solutions/showings-and-offers)
- Primary customers are listing agents, buyer agents, teams, offices, brokers, and MLSs or associations. [Solutions for MLSs](https://showingtime.com/mls-and-associations)
- Components: ShowingTime for the MLS with Schedule a Showing button, mobile scheduling, feedback, ShowingCart, reports; Appointment Center paid suite with 24/7 live appointment specialists; Front Desk for agents, teams, brokers, offices, MLSs; Offer Manager included with Appointment Center and as an add-on elsewhere subject to market availability, organizing offers by listing with notifications, read receipts, mass updates, and side-by-side comparisons. [ShowingTime for the MLS](https://showingtime.com/solutions/showings-and-offers/showingtime-for-the-mls), [Appointment Center](https://showingtime.com/solutions/showings-and-offers/appointment-center/offer-registration), [Front Desk](https://showingtime.com/solutions/showings-and-offers/front-desk), [Offer Manager](https://showingtime.com/solutions/showings-and-offers/appointment-center/offer-manager)

### Relevance to AVA's workflow

Verified partial overlaps:
- Reschedule or cancel an individual showing from dashboard, appointment screen, mobile, or desktop, with notifications and accept/decline. Entire tour cannot currently be rescheduled to a different day as one action. [Reschedule help](https://www.zillow.help/article/Can-I-reschedule-ShowingTime-appointments)
- Listing-side instruction and availability rules: appointment type, confirmation requirements, lead time, availability, overlap, buffer time, access details, notes, attachments. Types include Auto Confirm, Confirmation Required, and View Instructions Only. [Listing Setup tab](https://www.zillow.help/article/listing-setup-tab)
- Scheduling conflict prevention is time-slot management: overlapping appointments, warnings, exclusive appointments, maximum concurrent appointments, buffer time. It is not semantic conflict detection between changed buyer instructions and CRM or showing history.
- Buyer contact and showing history: add a buyer to an appointment or tour, store contact details and notes, view upcoming and past showing activity. [Adding Buyers](https://www.zillow.help/article/984061-adding-buyers)
- Automated showing feedback after a showing, with reminders. No documented comparison of feedback with a later buyer instruction change.
- Offer Manager is listing-side offer administration after offers are submitted: publish offer instructions, organize offers, notify buyer agents, status updates, mass email. Not documented as intake or reconciliation of changed pre-offer buyer instructions.
- Follow Up Boss sync: confirmed ShowingTime tours sync into Follow Up Boss, and date/time changes, cancellations, and reassignment update the synced appointment. Date, time, location, attendees, and status are read-only in Follow Up Boss and must be edited in ShowingTime. [Schedule ShowingTime Tours from Follow Up Boss](https://www.zillow.help/article/Schedule-ShowingTime-Tours-from-Follow-Up-Boss)
- Buyer change requests in that workflow arrive by push, SMS, and email, and the agent uses Manage in ShowingTime to make the change. No documented interpretation, CRM comparison, or conflict flag. [Managing touring appointments](https://www.zillow.help/article/FUB-Managing-Real-Time-Touring-and-My-Agent-Tour-Appointments)

Unknown / not found:
- No AI receptionist or voice agent receiving changed buyer instructions.
- No extraction of structured changes from call, text, email, or conversation, such as budget, location, timing, criteria, showing preferences, or offer terms.
- No comparison against CRM notes, contact fields, saved search criteria, prior feedback, tour history, or intended offer.
- No semantic conflict detection, for example proceeding on a property CRM notes say the buyer rejected, or a deadline conflicting with a booked showing.
- No proposed correction, human reviewer routing, CRM update after approval, or audit trail of original versus changed instructions.

Assessment: strong incumbent for the showing record. Official sources do not establish AVA's narrower reconciliation workflow. The Follow Up Boss sync is record synchronization after a change is made in ShowingTime, not buyer-instruction reconciliation.

### Integrations, API, pricing

Verified:
- MLS integration with Schedule a Showing button on MLS listings. [ShowingTime for the MLS](https://showingtime.com/solutions/showings-and-offers/showingtime-for-the-mls)
- Bridge Interactive provides MLS listing-data distribution through a Bridge API intended to meet RESO Web API standards. That is listing-data infrastructure, not a documented appointment or buyer-instruction API. [Data distribution](https://showingtime.com/solutions/data-distribution)
- Follow Up Boss sync requires Zillow two-way integration enabled, Zillow profile linked, MLS with ShowingTime NextGen, and user as assigned agent.
- Calendar sync by .ics or webcal feed. Secure Access uses confirmed appointment information to control home access during the appointment window.
- Real-Time Availability API lets broker, team, and agent sites display actual available tour times in JSON. ShowingTime explicitly says no, it does not allow submitting an appointment directly. Full specification is provided only after approval, stated turnaround 2 to 5 business days. Requester must be a licensed MLS member or representative, and another page says brokerages, teams, and agents must be current ShowingTime users and agree to terms. [Real-Time Availability API](https://showingtime.com/lo/real-time-availability-api)
- Pricing: Appointment Center $25/month for an individual agent on the canonical page, team and office pricing through sales. MLS pricing by form or sales representative, no public price. Front Desk no public price found. Offer Manager included with Appointment Center, add-on elsewhere, no separate public add-on price found.

Unknown / not found:
- No general CRM integration catalogue found. Follow Up Boss verified through Zillow Help.
- No bidirectional sync of buyer preferences, CRM notes, saved searches, tasks, pipeline stages, or offer instructions confirmed.
- No public developer docs for reading or writing appointments, buyers, feedback, offers, or listing instructions.
- No public webhook catalogue for appointment created/changed, feedback submitted, buyer instruction changed, or offer status changed.
- No confirmed partner API for AVA to write a corrected buyer instruction back into ShowingTime or subscribe to showing changes in real time. Private, partner-only, MLS-only, or enterprise APIs may exist undocumented.
- Pricing inconsistency: some indexed official variants showed $15/month for Appointment Center while canonical pages showed $25/month. Verify before customer-facing use. [Appointment Center variant](https://showingtime.com/lp/appointment-center)

---

## 4. Follow Up Boss

Checked Dec 25, 2026. Official Follow Up Boss product, help, and API pages only.

### What it is

Verified:
- Real estate CRM for solo agents, teams, and brokerages. Connects 200+ lead sources and IDX websites, routes leads, and lets teams call, text, and email from one place, with automations, reporting, and AI built in. [Pricing](https://www.followupboss.com/pricing)
- Grow is for agents and small teams, Pro for growing teams, Platform for large teams. Every plan includes unlimited contacts, lead sources and integrations, Smart Lists, Action Plans, calendar/email sync, and AI features. [Pricing](https://www.followupboss.com/pricing)

### Relevance to AVA's workflow

Verified: no native AVA-equivalent workflow found. No official page describes detecting a changed pre-offer buyer instruction, comparing it against CRM fields and showing records, flagging a conflict, and correcting the stale record. Building blocks exist, reconciliation logic would have to be supplied by the team or an external system such as AVA.

Custom fields:
- People custom fields: date, text, number, dropdown. Only the account owner can create them, 256-character limit, type cannot be changed after creation, no mass update. Usable for filtering and merge fields. [Custom Fields](https://help.followupboss.com/hc/en-us/articles/360015273733-Custom-Fields)
- Deal custom fields are separate, also owner-created, do not appear on the lead profile and vice versa. Date deal fields can trigger automations. [Custom Fields for Deals](https://help.followupboss.com/hc/en-us/articles/4857030021527-Custom-Fields-for-Deals)
- Assessment: instructions could be stored in a text or dropdown field, but that is record-keeping, not conflict detection.

Automations and Action Plans:
- Automations 2.0 triggers: Stage Change, Tag Added, Deal Stage Change, Inquiry, Property Saved, Property Viewed, Calendar Date, Appointment, Manual. Actions include send email, reassign, add/remove collaborators or tags, create task, change stage, add note, pause plans or automations, run automation. [Automations 2.0 Overview](https://help.followupboss.com/hc/en-us/articles/33056241868311-Automations-2-0-Overview)
- Action Plans run timed steps: task, email, stage change, note, tags, collaborators, pause other plans. [Action Plans Overview](https://help.followupboss.com/hc/en-us/articles/1500008539982-Action-Plans-Overview)
- Assessment from the official trigger list: no trigger for a custom field value changing other than a calendar date arriving, a note being added, or call/text content changing buyer instructions. A change only starts a workflow if a human or external system also changes stage, adds a tag, or manually runs an automation, and actions cannot compare records or correct a showing.

AI features:
- Smart summaries of calls and lead history, marked beta, suggested tasks, smart messages, and predictive lead prioritization. No additional charge for AI features currently, but many rely on Follow Up Boss Calling, which is an added charge on certain plans. Account data is not used to train global AI models. [AI features](https://www.followupboss.com/features/ai)
- MCP App connects the account to external assistants such as Claude and ChatGPT. It signs in as the user, every change is shown on a review card and nothing is written until the user confirms, and one workflow can find leads whose stage, timeframe, recent activity, or notes do not line up. The assistant flags possible mismatches and does not change stages. [MCP App docs](https://docs.followupboss.com/docs/follow-up-boss-mcp-app)
- Smart Actions (beta, checked Dec 25, 2026): after a call through a Follow Up Boss number, transcript review suggests only stage updates (Zillow buyer stages only), follow-up appointments, and timeframe-to-move updates, the last automatic. Requires Follow Up Boss Calling, call recording power-up, Zillow two-way integration, and a Zillow-stage lead. [Smart Actions](https://help.followupboss.com/hc/en-us/articles/37957434220055-Smart-Actions)
- Follow Up Boss in ChatGPT (checked Dec 25, 2026): included at no added Follow Up Boss cost with the user's own ChatGPT account, admin enables MCP, agent prompts in plain language to look up, prioritize, update, and draft, with a review card before any save. It will not search listings or MLS data and sees only what the Follow Up Boss login can see. [Follow Up Boss in ChatGPT](https://help.followupboss.com/hc/en-us/articles/45518279286167-Follow-Up-Boss-in-ChatGPT), [ChatGPT Integration](https://www.followupboss.com/integrations/chatgpt)
- Assessment: MCP stage-consistency review, Smart Actions, and the ChatGPT plugin are the closest official AI-update features. Together they cover prompted CRM work and three post-call update types. None is documented as automatically reconciling a buyer's newly corrected instructions against CRM criteria and upcoming ShowingTime tours, flagging a tour that no longer fits, or writing a correction back to ShowingTime. See the Baku challenge section for the full distinction.

Duplicate handling:
- Automatic deduplication on email match, or phone plus first and last name, with manual merge. Merging adds a timeline note including custom field information that could not be automatically added, and does not remove or override lead information. [Lead Deduplication](https://help.followupboss.com/hc/en-us/articles/11460704008855-Lead-Deduplication)
- Assessment: identity deduplication, not instruction-change reconciliation.

### Showing integrations

Verified ShowingTime via Zillow:
- Schedule and manage ShowingTime tours from Follow Up Boss with buyer and property details pre-filled. Confirmed tours sync back into the Follow Up Boss calendar, with updates for reschedules, cancellations, and reassignments. [Schedule ShowingTime Tours](https://help.followupboss.com/hc/en-us/articles/39713359693847-Schedule-ShowingTime-Tours-from-Follow-Up-Boss)
- Synced appointments show address, Zillow link, ShowingTime status, attendees. Editable in Follow Up Boss: appointment type, outcome, reminders. Read-only in Follow Up Boss, edit in ShowingTime: date/time, location, attendees, status.
- Requirements: Zillow two-way integration enabled, Zillow profile linked, MLS with ShowingTime NextGen enabled with some MLSs not supported, and user must be assigned agent on the lead.
- Assessment: ShowingTime is source of truth for core showing facts, Follow Up Boss mirrors it. No documented detection that a showing no longer matches updated buyer instructions, and no correction pushed back other than the agent manually using Manage in ShowingTime.

Unknown / not found:
- BrokerBay integration: no official Follow Up Boss page found Dec 25, 2026. Not proof no third-party integration exists.
- Other showing systems: no official integration page found in this check.

### API, webhooks, pricing

Verified:
- Public REST API v1, HTTPS only. If accessing the API to provide services to a Follow Up Boss customer, the system must be registered. [API Getting Started](https://docs.followupboss.com/reference/getting-started)
- Authentication by OAuth Bearer or API key via HTTP Basic Auth. Every user has a unique API key with the same privileges as that user's login. Owner has access to everything, Admin cannot access webhooks, Agent only accesses assigned or collaborated contacts. [Authentication](https://docs.followupboss.com/reference/authentication)
- External systems must register and send X-System and X-System-Key headers. Customer generates the key in Admin, API, shown only at creation. [Integration guide](https://docs.followupboss.com/docs/start-here-brand-new-integration)
- Documented read/write endpoints include People, Notes with no list-notes endpoint listed, Tasks, Deals, Appointments, Custom Fields and Deal Custom Fields, Action Plans, and Automations. [API index](https://docs.followupboss.com/llms.txt)
- Webhooks post JSON for people, tags, stage, notes, tasks, appointments, deals, calls, texts, and emails. Only the owner can create, update, or delete webhooks. Limit two webhooks per event per system, secure callback URLs required, X-System header required. Custom field values are not returned by default after peopleUpdated, receiver must request fields=allFields. Appointment webhooks only fire when the appointment was created in Follow Up Boss, not when synced from integrated Google or Office 365 calendars. [Webhooks](https://docs.followupboss.com/reference/webhooks-guide)
- Rate limit: sliding 10-second window, global 250 requests, dropping to 125 without a valid X-System-Key, 429 when exceeded. [Rate Limiting](https://docs.followupboss.com/reference/rate-limiting)
- Pricing checked Dec 25, 2026, USD plus tax where applicable, annual billing includes two months free, free trial, no contract: Grow $69/user/month monthly or $58 annual, calling add-on $39 monthly or $33 annual per user. Pro $499/month monthly or $416 annual for 10 users, extra users $49 or $41, unlimited calling and texting included. Platform $1,000/month monthly or $833 annual for 30 users, extra users $20 or $17, unlimited calling and texting included. [Pricing](https://www.followupboss.com/pricing)

Unknown / not found:
- Whether ShowingTime-synced appointments fire appointment webhooks is not stated in webhook docs checked.
- Whether an external system can write back to ShowingTime through the Follow Up Boss API is not documented. API appointments are Follow Up Boss appointments, and ShowingTime-synced fields are read-only in Follow Up Boss.
- API or webhook access by plan tier is not stated on pages checked. Do not assume Grow includes it without confirmation.

Bottom line: mature CRM and system of record with the best public API here, but no documented native reconciliation of changed buyer instructions against CRM and showing records. AVA would sit on top of Follow Up Boss as the reconciliation layer, using owner-approved webhooks and API access to detect, flag, and write back corrections in the CRM. Showing-side correction still depends on ShowingTime or BrokerBay access outside Follow Up Boss.

---

## Verified vs unknown, across all four

### Verified from official sources checked Dec 25, 2026

- Gable buyer workflow starts at accepted offer. There is no pre-offer buyer status. Its conflict handling is missing CRM fields, duplicate contacts or deals, and duplicate showings, all with agent confirmation.
- BrokerBay and ShowingTime own listing-side showing instructions, scheduling rules, confirmation, rescheduling, feedback, and offer registration or management. Both offer live human appointment answering, BrokerBay Appointment Desk and ShowingTime Appointment Center.
- ShowingTime appointment changes sync into Follow Up Boss, where core showing facts are read-only. That is synchronization after a human makes a change in ShowingTime.
- Follow Up Boss automations trigger on stage, tag, deal stage, inquiry, property saved or viewed, calendar date, appointment, or manual run. No official trigger on instruction content or custom-field value change was found.
- Follow Up Boss MCP review can flag leads whose stage, timeframe, activity, or notes do not line up, with human confirmation before any write, and it does not change stages itself.
- Follow Up Boss native ShowingTime sync mirrors confirmed tours into the Follow Up Boss calendar and updates on reschedule, cancel, or reassign in ShowingTime. Appointment Type, Outcome, and reminders are editable in Follow Up Boss; date/time, location, attendees, and status are read-only there and edited in ShowingTime. Requirements include Zillow two-way integration, linked Zillow profile, ShowingTime NextGen MLS (Northwest, Bright, METRO not supported), assigned agent, and one-time consent. [Schedule ShowingTime Tours from Follow Up Boss](https://help.followupboss.com/hc/en-us/articles/39713359693847-Schedule-ShowingTime-Tours-from-Follow-Up-Boss)
- Buyer appointment change requests still arrive by push, SMS, and email, and the agent uses Manage in ShowingTime to change or cancel. [Managing Real-Time Touring and My Agent Tour Appointments](https://help.followupboss.com/hc/en-us/articles/29070989469591-Managing-Real-Time-Touring-and-My-Agent-Tour-Appointments)
- Smart Actions is beta and covers only stage, follow-up appointment, and timeframe updates after a Follow Up Boss call, for Zillow-stage leads, with Follow Up Boss Calling, call recording, and Zillow two-way integration required. [Smart Actions](https://help.followupboss.com/hc/en-us/articles/37957434220055-Smart-Actions)
- Follow Up Boss in ChatGPT is included at no added Follow Up Boss cost, requires the user's ChatGPT account and admin MCP enablement, confirms before saving, will not search listings or MLS data, and sees only what the user's Follow Up Boss login can see. [Follow Up Boss in ChatGPT](https://help.followupboss.com/hc/en-us/articles/45518279286167-Follow-Up-Boss-in-ChatGPT)
- Gable Ask Gable and Follow Up Boss MCP both use a human-confirm card before writing. That review pattern is already the market norm for AI writes in this stack.
- Follow Up Boss has a public REST API and webhooks covering people, deals, notes, tasks, and appointments, gated by owner-controlled API keys and system registration.
- ShowingTime public API is read-only availability, approval-gated, and cannot submit appointments. BrokerBay and Gable have no general public API reference found. Gable showing ingestion and CRM handoff patterns rely on email and stage/tag triggers.

### Unknown or not found

- Whether any competitor has a private, partner-only, beta, or unpublicized buyer-instruction reconciliation feature. Public absence is not proof of private absence.
- Whether BrokerBay has a partner API, webhooks, or named CRM integrations. No public docs found.
- Whether ShowingTime has a partner appointment read/write API or webhook catalogue beyond Real-Time Availability.
- Whether ShowingTime-synced appointments fire Follow Up Boss appointment webhooks.
- Whether tours booked outside Follow Up Boss for a synced contact reliably sync. One official article says future tours from ShowingTime web, mobile, or MLS sync if the synced contact is selected; another official FAQ says appointments created outside Follow Up Boss will not sync. Workflow-dependent until tested in a real account.
- Whether the ChatGPT plugin can edit ShowingTime-synced read-only fields or write into ShowingTime. Not documented; core showing fields are documented read-only in Follow Up Boss.
- Whether agents can manually reproduce AVA's conflict check with a saved ChatGPT prompt well enough that a separate product is unnecessary for low-volume teams. Plausible workaround, not a documented workflow; test in pilot interviews.
- Whether Follow Up Boss API and webhook access is included on Grow, or requires a higher plan.
- Exact BrokerBay pricing by market, currency, minimums, and setup fees. Exact ShowingTime team, MLS, Front Desk, and Offer Manager add-on pricing.
- Whether buyers actually change instructions by voice or text often enough, and in ways that create costly conflicts, to pay for reconciliation. No competitor page proves or disproves that demand. Only pilot data can.
- How much time a human reviewer saves versus doing the check manually. AVA's blocked item, proven customer time savings, remains unproven by this research.

## Recommendation: narrow and continue

### Why not pivot away

The specific workflow is not documented as solved by the four most relevant incumbents, and each incumbent leaves a clean seam:

- Follow Up Boss is open enough to build on, with webhooks and write access to the CRM record, but it cannot detect instruction-content changes or reconcile against showings on its own.
- ShowingTime and BrokerBay control the showing record but expose little or no public write API, which makes a read, flag, and deep-link product more realistic than a full two-way automation product, and also makes the reconciliation logic itself the value rather than the integration plumbing.
- Gable proves agents will pay $99 to $199 USD per month for a deal-record layer beside the CRM, and proves the email-ingestion plus human-confirm pattern works in this market, while explicitly leaving pre-offer buyer work uncovered.

### Why not continue broad

A general AI receptionist runs straight into BrokerBay Appointment Desk at $8 per active listing or $20 per month agent-paid, and ShowingTime Appointment Center at $25 per month for an agent, both with live human specialists and MLS distribution AVA does not have. A general CRM or showing scheduler runs into Follow Up Boss, ShowingTime, and BrokerBay as systems of record. AVA wins, if at all, on the narrow semantic step none of them document: what changed, what does it conflict with, and what exact correction should a human approve.

### Narrowest wedge

Buyer-agent teams already on Follow Up Boss plus ShowingTime, handling active pre-offer buyers with multiple upcoming showings.

Product shape for the wedge:
1. Intake only changed buyer instructions, by voice or text, structured into fields such as budget, areas, timing, property criteria, showing preferences, and offer terms, with original wording preserved.
2. Read the Follow Up Boss person, custom fields, notes, deals, tasks, and synced ShowingTime appointments through owner-approved API access and webhooks.
3. Ingest showing changes the way Gable does, by email or calendar sync, until ShowingTime or BrokerBay partner access is proven. Do not promise showing-system write-back in v1.
4. Flag only concrete conflicts: a booked showing that no longer fits new criteria or timing, a CRM field or note contradicted by the change, a deadline or offer term inconsistent with an upcoming showing, or a duplicate or stale instruction. No flag without citing the two records that conflict.
5. Reviewer dashboard shows original instruction, changed instruction, conflicting CRM and showing records, and a proposed correction on a confirm card, matching the Gable and Follow Up Boss MCP pattern.
6. On approval, write back to Follow Up Boss only: update custom fields, add a note with audit trail, create or complete tasks, and create a Manage in ShowingTime task with a deep link for the showing change a human must make.
7. Measure the pilot on conflicts caught, reviewer minutes per conflict, corrections accepted versus edited versus rejected, and showings saved from being wasted. That is the time-savings proof Baku flagged as blocked.

Pricing anchor from this research: Gable charges $99 to $199 USD per month for a beside-the-CRM deal layer, Follow Up Boss Grow is $69 per user per month, and live answering add-ons are $20 to $25 per month. AVA pricing should be tested against reviewer time saved per team, not against answering-service prices, and should not be set from competitor prices alone.

### Risks and kill criteria

- Gable expands backwards into pre-offer buyer work. Mitigation: move fast on the Follow Up Boss wedge and keep the conflict dataset and reviewer workflow as the moat, not the intake.
- Follow Up Boss MCP, Smart Actions, or the ChatGPT plugin expands into instruction reconciliation. This risk increased on Dec 25, 2026 evidence: Smart Actions already updates stage, follow-up appointment, and timeframe after a Follow Up Boss call, and the ChatGPT plugin already does prompted CRM updates with confirm-before-save at no added Follow Up Boss cost. Mitigation: stay cross-system and trigger-driven, CRM plus showing, flagging only concrete conflicts a prompted assistant would miss, and do not pitch sync, generic post-call updates, or a generic assistant.
- Showing-side access stays closed. Mitigation: v1 writes to the CRM and links to the showing system. If customers require automatic showing changes to pay, that is a pivot signal.
- Conflicts are rare or low-cost in real teams. Kill criterion: in a pilot with active buyer teams, if flagged conflicts are mostly trivial, reviewer edits most proposals, or time saved does not clearly exceed review time, narrow further to a specific high-cost conflict type or pivot.
- API access by plan tier or owner approval blocks onboarding. Verify Follow Up Boss plan-tier API access before selling a pilot. That was unknown in public sources.

### Next steps, in order

1. Confirm Follow Up Boss API and webhook access by plan tier from official docs or support pages, public sources only.
2. Pick one conflict type for the pilot, for example a changed showing preference or criteria change that invalidates an upcoming booked showing, and build the evaluation set around it.
3. Run the synthetic backend against that single conflict type with reviewer accept, edit, and reject rates recorded.
4. Only then seek a paying pilot with a Follow Up Boss plus ShowingTime buyer team, selling measured reviewer time saved, not eight-agent or receptionist claims.

## Sources

All sources are linked inline in each competitor section above and were checked Dec 25, 2026. Key official domains: gableclients.com, getgable.ca, brokerbay.com, showingtime.com, zillow.help, followupboss.com, help.followupboss.com, docs.followupboss.com.

Baku challenge sources, checked Dec 25, 2026:
- https://help.followupboss.com/hc/en-us/articles/39713359693847-Schedule-ShowingTime-Tours-from-Follow-Up-Boss
- https://help.followupboss.com/hc/en-us/articles/29070989469591-Managing-Real-Time-Touring-and-My-Agent-Tour-Appointments
- https://help.followupboss.com/hc/en-us/articles/37957434220055-Smart-Actions
- https://help.followupboss.com/hc/en-us/articles/45518279286167-Follow-Up-Boss-in-ChatGPT
- https://www.followupboss.com/integrations/chatgpt

Prices in this report keep their original country and currency where the official page stated them: Gable US dollars and Canadian dollars are separated, Follow Up Boss pricing is USD plus tax where applicable, BrokerBay and ShowingTime dollar figures are reported as stated with currency or market limits noted where the page did not specify them. No currency conversion was performed.
