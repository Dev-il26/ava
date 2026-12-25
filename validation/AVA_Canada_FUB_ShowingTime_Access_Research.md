# AVA Canada access research: Follow Up Boss + Zillow two-way + ShowingTime NextGen in Ontario

Checked Dec 25, 2026. Public official sources only. No customer outreach, no paid tools, no signups, no live API calls. Unknowns are stated explicitly. Prices keep their stated currency, no conversion performed.

Assignment from Baku: verify whether Ontario/Canadian brokerages can actually use Follow Up Boss + Zillow two-way integration + ShowingTime NextGen together, and which Follow Up Boss plans expose the API/webhooks AVA would need.

AVA context: AI receptionist and workflow assistant for real-estate showing coordination. Narrow wedge from prior research: buyer-agent teams on Follow Up Boss plus ShowingTime, intake changed buyer instructions, flag concrete conflicts against CRM fields/notes and upcoming showings with both records cited, human confirm card, write back to Follow Up Boss first, create a Manage in ShowingTime task, no live ShowingTime write adapter. Prior report: `AVA_Competitor_Reconciliation_Research.md`, checked and revised Dec 25, 2026.

## Verdict first

**An Ontario-only brokerage cannot be verified, from official public sources checked Dec 25, 2026, as able to run the full Follow Up Boss + Zillow two-way + ShowingTime NextGen stack today. The honest planning assumption is: not at all as a complete native stack, partially in pieces.**

- Follow Up Boss itself: **yes, Canada is a supported market.** Canadian users, Canadian numbers, GST/HST handling, and Canada-specific texting rules are documented. Ontario is not treated separately in any official page found.
- ShowingTime in Ontario: **yes in pockets, no as the Ontario default.** ShowingTime has a real Canadian and Ontario footprint, and ITSO member associations choose between BrokerBay and ShowingTime. But TRREB, Canada's largest board, made BrokerBay (renamed Supra One effective Jan 27, 2026) its core dues-included showing service in fall 2021, still referenced in fall 2025, and PropTx covers 14 of 21 Ontario boards per TRREB fall 2025.
- Zillow two-way integration for an Ontario-only team: **not verified, and the documented prerequisites point to the US.** Two-way requires Zillow Premier Agent participation, Zillow stages, and team-lead enablement. Premier Agent routing is ZIP-code based, Zillow Preferred (successor to Flex) is invite-only and ZIP-based, and Preferred onboarding uses US state licence verification. Canadian listings and free Canadian agent profiles exist on Zillow.com. That is not Premier Agent advertising, Preferred participation, Real-Time Touring, or two-way eligibility. No official page found expressly says Canada is ineligible, so this is a strong inference from prerequisites, not a quoted geographic ban.
- ShowingTime NextGen enablement for a Canadian MLS in the Follow Up Boss workflow: **unknown.** Follow Up Boss names Northwest, Bright, and METRO as currently not supported. It does not list any Canadian board as supported. An Ontario ShowingTime board does not automatically equal Follow Up Boss-eligible NextGen.
- Follow Up Boss API/webhooks by plan tier: **unknown from official docs.** Pricing table and plan breakdown do not list API keys, webhooks, custom fields, or MCP at all. Nothing official says API is Pro-only, nothing official says it is included on Grow. Do not pitch Grow teams on API write-back until Follow Up Boss confirms in writing or a Grow trial account is tested.

Consequence: the native Follow Up Boss ShowingTime sync and Smart Actions that weaken AVA's pitch in the US are **likely unavailable to an Ontario-only team**, because both are gated behind Zillow two-way. That cuts both ways. AVA faces less native competition in Ontario, but AVA also cannot rely on native sync to get showing records into Follow Up Boss in Ontario. The showing record in most of Ontario lives in BrokerBay/Supra One, which has no public API and no named CRM integration verified.

Recommendation: **adjust the wedge to Canada reality if the pilot market is Ontario; keep the US stack as the benchmark and as the alternative market. Do not continue pitching an Ontario Follow Up Boss + ShowingTime native-sync wedge as if it were verified.** Details and reasons at the end.

## Summary table

| Layer | Ontario/Canada status checked Dec 25, 2026 | Verified or unknown |
|---|---|---|
| Follow Up Boss account | Canada supported, Canadian users and numbers hosted, USD pricing, GST/HST handling documented | Verified |
| Follow Up Boss calling/texting Canadian numbers | Yes, opted-in US/Canadian numbers. Texting Canadian numbers needs Canadian company address on file, no A2P 10DLC. Texting US numbers from Canada needs Business Registration with Canadian Business Number | Verified |
| Follow Up Boss plans | Grow $69/user/month monthly, $58 annual, calling add-on $39/$33. Pro $499/month, $416 annual, 10 users, unlimited calling/texting. Platform $1,000/month, $833 annual, 30 users. USD plus tax where applicable | Verified |
| API keys / webhooks by plan | Not listed in pricing table or plan breakdown. Owner-only webhooks, system registration, rate limits documented. Tier gate not stated | Unknown |
| Custom fields / MCP ChatGPT plugin by plan | Custom fields owner-created, tier not stated. ChatGPT plugin included at no added Follow Up Boss cost, admin enables MCP, tier not stated | Unknown |
| Automations / Action Plans | Grow feature list includes Action Plans, shared automations all plans | Verified |
| Zillow Canadian listings and free agent profiles | Yes on Zillow.com and app, free profiles expressly for Canada and US agents | Verified |
| Zillow Premier Agent advertising in Canada | No official Canadian program found. Product framed around US ZIP codes and US model | Not verified, inference US-only |
| Zillow Preferred/Flex in Canada | Invite-only, ZIP-based, state licence verification, no Canadian path found | Not verified, inference US-only |
| Zillow two-way integration for Ontario-only team | Requires Premier Agent participation and Zillow stages. No Canada exception or Canadian eligibility documented | Not verified, likely unavailable |
| Smart Actions in Ontario | Requires Calling, recording, Zillow two-way, Zillow-stage lead. Will not fire on non-Zillow-stage leads | Likely unavailable for Ontario-sourced leads |
| ShowingTime in Ontario | Real footprint, ITSO associations choose BrokerBay or ShowingTime, 54 Canadian boards claimed in 2021 | Verified in pockets, current roster unknown |
| BrokerBay/Supra One in Ontario | TRREB core dues-included opt-in service since fall 2021, still live fall 2025, renamed Supra One Jan 27, 2026. PropTx 14 of 21 Ontario boards | Verified |
| ShowingTime NextGen for Canadian MLS in Follow Up Boss | Northwest, Bright, METRO named not supported. No Canadian board listed supported | Unknown |
| Native Follow Up Boss + ShowingTime sync in Ontario | Four gates: Zillow two-way, linked profile, assigned agent, NextGen MLS. Canadian eligibility unverified at two gates | Not verified |
| Follow Up Boss + BrokerBay native integration | No official page found. No public BrokerBay API, no named CRM integration | Unknown, none verified |

---

## 1. Follow Up Boss availability in Canada and Ontario

Checked Dec 25, 2026. Official Follow Up Boss sources only.

### Verified

- Canada is a supported market. The GST/HST article says the GST/HST registration number is required for Follow Up Boss to continue offering services in Canada and comply with Canada Revenue Agency regulations. https://help.followupboss.com/hc/en-us/articles/28210541224471-GST-HST-Information
- Canadian users and phone numbers are hosted. Follow Up Boss says it can host Canadian users and their phone numbers, with manual Canadian porting through Twilio, typically 1 to 2 weeks, mobile port approval text answered within 90 minutes. https://help.followupboss.com/hc/en-us/articles/40967557197847-Porting-Phone-Numbers-Canadian-Port-Requests
- Documented conflict: an older article says toll-free and Canadian numbers cannot be ported in. The Canadian port article is newer. Inference: manual process supersedes. Verify before promising a client their number can move. https://help.followupboss.com/hc/en-us/articles/33413691070359-Buying-Phone-Numbers-Porting-them-to-FUB
- Currency is USD. Pricing structured data lists 69 USD, prices shown as dollars plus tax where applicable, no CAD pricing found. https://www.followupboss.com/pricing
- Plans, checked Dec 25, 2026: Grow $69/user/month monthly or $58 annual, calling add-on $39 monthly or $33 annual per user. Pro $499/month monthly or $416 annual for 10 users, extra users $49 or $41, unlimited calling and texting included. Platform $1,000/month monthly or $833 annual for 30 users, extra users $20 or $17, unlimited calling and texting included. Annual billing includes two months free, free trial, no contract. Every plan includes unlimited contacts, lead sources and integrations, 7-day phone and email support. https://www.followupboss.com/pricing
- Calling and texting: Follow Up Boss can call and text any opted-in US or Canadian number. Outbound to numbers outside US/Canada is not supported. Agent cell in Settings must be US or Canadian. https://help.followupboss.com/hc/en-us/articles/10321054750487-International-Calling-and-Texting
- Texting Canadian numbers does not require A2P 10DLC Business Registration. Registration is only needed to text US numbers. https://help.followupboss.com/hc/en-us/articles/4406955536919-How-to-register-your-phone-numbers
- But outbound texting to Canadian numbers is disabled until owner/admin adds the company address in Admin, Company. Inbound texts, calling, and email are not impacted. https://help.followupboss.com/hc/en-us/articles/27977605522839-Business-Registration-Impacted-Canadian-Accounts
- Texting US numbers from a Canadian account requires Business Registration using the account owner's Canadian Business Number, website opt-in language, and privacy policy. https://help.followupboss.com/hc/en-us/articles/16489917980951-Business-Registration-Canada
- Canadian compliance sits with the user: CASL, CRTC rules, National Do Not Call List, PIPEDA consent for call recording, CWTA SMS guidelines. Numbers are Twilio-provided. https://www.followupboss.com/legal-pages/acceptable-use-policy
- Spam Label Calling Protection is not available on Canadian numbers. https://help.followupboss.com/hc/en-us/articles/31510509488535-Spam-Label-Calling-Protection
- SMS multi-factor authentication supports US phone numbers only. Canadian users should use an authenticator app. https://help.followupboss.com/hc/en-us/articles/43519321592855-Trouble-Signing-in-to-Follow-Up-Boss
- Email sync supports Google Workspace, Microsoft 365 Business, personal Gmail. Pricing table lists 2-way email sync, drip, templates, batch, tracking across all plans. https://help.followupboss.com/hc/en-us/articles/4402379324183-Connect-Your-Email-Supported-Email-Providers
- Lead sources: 200+ sources, IDX websites listed across plans. At least one listed IDX integration claims US and Canada MLS coverage, IDXBoost. https://help.followupboss.com/hc/en-us/articles/360014275433-IDX-Integrations and https://www.followupboss.com/integrations/idxboost

### Unknown

- Ontario specifically: no Ontario page, restriction, or pricing found. Absence of evidence, not a guarantee nothing differs by province.
- Exact tax charged to an Ontario buyer on USD prices, and total CAD cost. Not stated.
- Canadian signup requirements, trial eligibility on same terms, Canadian card or business number at signup. Not stated.
- Data residency for Canadian accounts beyond an archived Terms statement that services are hosted in the United States. Relevant for PIPEDA questions from an Ontario brokerage. https://www.followupboss.com/legal-pages/terms-of-service-archive
- CREA DDF and REALTOR.ca: searches of followupboss.com and help.followupboss.com returned no results. No official page claims a CREA DDF feed or REALTOR.ca lead integration. Documented intake paths are email parsing, lead email address, third-party IDX via API, or open API. Verify before selling any REALTOR.ca workflow.
- Ontario area code inventory, whether a new Canadian account gets a Canadian company number by default, toll-free provisioning, Canadian texting throughput or per-message fees, group texting/MMS/recording parity on Canadian numbers. Not documented.

Assessment: Follow Up Boss is usable by an Ontario team today as a CRM with Canadian calling and texting, priced in USD. The Canada risk is not Follow Up Boss itself. It is the Zillow layer and the showing-system layer below.

## 2. Zillow two-way integration requirements, US vs Canada

Checked Dec 25, 2026. Official Follow Up Boss and Zillow sources only.

### Verified: what two-way is and requires

- Two-way syncs Zillow leads both directions: stage, assignment, notes, communications, deals, My Agent status, and for active My Agent contacts viewed/saved properties. Initial integration covers Zillow leads modified within two years, including profile, Market Based Pricing, and Zillow Preferred leads. https://help.followupboss.com/hc/en-us/articles/8895957403927-Zillow-Two-Way-Integration-Overview
- Since August 2023, available to all Zillow agents including independent agents, not only teams. The page does not define whether that includes Canadian free-profile agents. Same source as above.
- Team lead must enable two-way before members link profiles. Each agent links a Zillow Premier Agent profile with the Premier Agent login email, one profile per Follow Up Boss user. https://help.followupboss.com/hc/en-us/articles/31993537949079-Linking-Your-Zillow-Profile-to-Follow-Up-Boss
- Before enabling, agents receiving leads must be active in both Follow Up Boss and Zillow Premier Agent with matching names and emails. Zillow-sourced leads must use Zillow contact statuses as Follow Up Boss stages, or stages get overwritten. https://help.followupboss.com/hc/en-us/articles/24009747927831-Zillow-Two-Way-Integration-Before-Integrating
- Smart Actions requires Follow Up Boss Calling, call recording power-up, active Zillow two-way, and a lead in a Zillow stage. Custom-stage leads get no suggestions. https://help.followupboss.com/hc/en-us/articles/37957434220055-Smart-Actions
- ShowingTime scheduling from Follow Up Boss requires team Zillow two-way, linked Zillow profile, MLS with ShowingTime NextGen, and user as assigned agent. https://help.followupboss.com/hc/en-us/articles/39713359693847-Schedule-ShowingTime-Tours-from-Follow-Up-Boss
- Zillow Messages, My Agent, and deal sync carry the same dependency. Deal sync requires assigned agent with Zillow Premier Agent account, source Zillow or Zillow Flex, and address fields including state and zip code. https://help.followupboss.com/hc/en-us/articles/35169405333783-Creating-a-Deal-and-Syncing-it-with-Zillow

### Verified: Premier Agent and Preferred are US-framed programs

- Premier Agent is paid advertising/connections, routed by share of voice in the shopper's preferred ZIP code. https://www.zillow.com/premier-agent/ and https://www.zillow.help/article/premier-agent-faq-zd360000985228?networkDataCategoryId=9cnHu000000CaeuIAC
- Zillow's own help calls it the U.S. Premier Agent model. https://www.zillow.help/article/what-is-zillow-premier-agent-based-on-us-premier-agent-model-zd360011748854
- Zillow Preferred is successor to Flex, Flex teams became Preferred Oct 15, 2025, invite-only, post-pay success fee, ZIP-code preferences, paid Follow Up Boss seat per agent. https://www.zillow.com/preferred/faq/
- Zillow Pro onboarding for Preferred brokers/team leads includes state licence verification against verified state data. https://www.zillow.help/categories/Real-Estate-Professionals/Premier-Agent-Zillow-Pro
- Real-Time Touring routes tour requests to Premier Agent partners, eligible listings set up in ShowingTime with online scheduling. Rollout material lists US metros, no Canadian market identified. https://www.zillow.com/premier-agent/real-time-touring/

### Verified: Zillow in Canada is listings plus free profiles

- Canadian listings searchable on Zillow.com and app by postal code, city, province, with map search and saved-search alerts. https://zillow.zendesk.com/hc/en-us/articles/360010793953-How-do-I-view-Canadian-listings-on-Zillow
- Canadian for-sale listings launched Oct 2018 through brokerage/franchisor agreements, displaying listing agent contact and linking to brokerage site. https://investors.zillowgroup.com/news-and-events/news/news-details/2018/Zillow-Adds-First-Canadian-Listings-to-Mobile-App-and-Website/default.aspx
- Free agent profiles expressly offered to agents in Canada and the US for visibility, listing promotion, branding, reviews. https://www.zillow.help/article/do-non-premier-agents-benefit-from-zillow-zd360011848633?networkDataCategoryId=9cnHu000000CaeuIAC
- ShowingTime Offer Registration upgrade is expressly for Canadian markets, proving ShowingTime Canada functionality, not Zillow touring or two-way eligibility. https://www.zillow.help/article/1938796-offer-registration-for-canada

### Unknown and inference

- Unknown: no current official page found saying Premier Agent is available in Canada, and none expressly saying it is unavailable in Canada. No Canadian postal-code advertising inventory, Canadian success-fee program, or Canadian Preferred invitation path found.
- Unknown: whether a Canadian free profile counts as the Premier Agent profile needed for two-way. Follow Up Boss docs consistently use Premier Agent terminology with no Canada exception.
- Unknown: whether Zillow would manually enable two-way for a Canadian free-profile team, whether a Canadian brokerage with US licence/US campaign could enable it for US leads in the same account, or whether an unpublished Canadian pilot exists.
- Unknown: Zillow.ca as a separate official Canadian portal. Official material directs to Canadian listings on Zillow.com and app.
- Inference: an Ontario-only brokerage with no US MLS, US ZIP campaign, or US state licence likely cannot complete step 1, qualifying Premier Agent or Preferred relationship, through a documented Canadian program. Therefore it likely cannot get Zillow stages via two-way, Smart Actions eligibility, Zillow Messages, My Agent, or native ShowingTime buttons in Follow Up Boss. Manual Zillow-like stage names are not documented as sufficient, official requirement is active two-way plus Zillow stage.

Acquisition context, verified: Zillow agreed to acquire Follow Up Boss Nov 2023, closed Dec 8, 2023, Follow Up Boss to remain standalone. Zillow closed ShowingTime acquisition Oct 1, 2021, noting US and Canada use. Neither announcement found commits to a Canada launch timetable for Premier Agent, Preferred, Real-Time Touring, or two-way. https://zillow.mediaroom.com/2023-11-01-Zillow-Group-to-acquire-Follow-Up-Boss,-an-industry-leader-in-customer-relationship-management and https://investors.zillowgroup.com/news-and-events/news/news-details/2021/Zillow-Group-Closes-Acquisition-of-ShowingTime-the-Industry-Leader-in-Home-Touring-Technology/default.aspx

## 3. ShowingTime, NextGen, and BrokerBay/Supra One in Ontario

Checked Dec 25, 2026. Official vendor, board, association, and MLS sources only.

### Verified: Ontario is split, BrokerBay is the TRREB default

- TRREB June 10, 2021: BrokerBay added to core products and services for members and Partner Board MLS users that fall, scheduling, 3D virtual showings, offer registration, documents, notifications, e-lockbox integration. https://trreb.ca/wp-content/files/news_releases/news2021/nr_BrokerBay.pdf
- TRREB FAQ: full ecosystem included through membership dues, support/training no extra cost, after-hours answering separate, available on an opt-in basis if brokerage not already a subscriber. BrokerBay includes no appointment/call centre, integrates with major Ontario call centre providers brokerages subscribe to independently. https://trreb.ca/hlfiles/pdf/BrokerBay_FAQ.pdf
- Still live late 2025: TRREB fall 2025 Q&A discusses Supra lockboxes through BrokerBay, Supra eKEY inside BrokerBay app, LSTAR transitioned, Timmins/Cochrane/Timiskaming transitioning, more boards possibly joining Supra network in 2026. PropTx listed as including TRREB, Central Lakes, Quinte, Northumberland, Peterborough Kawartha, London St. Thomas, Niagara, Kingston, Timmins area, Ottawa, Cornwall, Renfrew, Rideau-St. Lawrence, Oakville Milton, OnePoint, Guelph, Huron Perth, Grey Bruce Owen Sound, Woodstock area, North Bay, 14 of 21 Ontario boards, more than 86,000 REALTORS in database. https://trreb.ca/hlfiles/pdf/2025-FAM-QA.pdf
- BrokerBay renamed Supra One effective Jan 27, 2026, branding only, service unchanged, access via MLS SSO or brokerbay.com. https://www.ncrmls.com/Supra-BrokerBay-Brand-Member-Comm_FAQ.pdf
- London St. Thomas: LSTAR 2021 review says BrokerBay replace ShowingTime as showing appointment app, launch scheduled 2022. https://members.lstar.ca/sites/default/files/AnnualGeneralReview/AGR_2021.pdf
- ITSO choice model, current page checked Dec 25, 2026: member associations choose showing facilitation software including BrokerBay and ShowingTime, subscriber access does not include either integration, available separately through participating associations. https://itsosystems.ca/
- ShowingTime Canada scale dated Aug 5, 2021: 54 Canadian boards served, growth in Greater Toronto, Ontario, eastern Canada, more than one million Canadian showings booked H1 2021, Right at Home Realty Ontario partnered since 2019. Proves Ontario presence in 2021, not current roster. https://www.businesswire.com/news/home/20210805005882/en/ShowingTime-Adds-50-Team-Members-in-Canada-to-Serve-Its-Growing-Customer-Base
- ShowingTime for the MLS is association-provided, Schedule a Showing link, features vary by MLS/market. https://www.zillow.help/article/Get-to-Know-ShowingTime-Products
- Touchbase is a third Canadian system, board-wide showing/messaging, Canadian data hosting, Fraser Valley board use documented Jan 2022. https://services.touchbaserealestate.com/products/for-real-estate-associations

### Verified: NextGen and the Follow Up Boss gate

- NextGen is a redesign of ShowingTime platform, not a separate network. Mar 28, 2023 update, updated July 2, 2024, fundamental redesign, pilot, no extra cost, market-by-market rollout. https://showingtime.com/resources/blog/next-gen-update
- Exact Follow Up Boss requirement, quoted: Your MLS has ShowingTime NextGen enabled (Northwest, Bright, and METRO are currently not supported). Plus Zillow two-way, linked profile, assigned agent. https://help.followupboss.com/hc/en-us/articles/39713359693847-Schedule-ShowingTime-Tours-from-Follow-Up-Boss
- When eligible, confirmed tours sync to Follow Up Boss calendar, update on reschedule/cancel/reassign, future tours for synced contact auto-sync if contact selected. Same source. Prior report flagged a tension with another article on tours created outside Follow Up Boss, treat coverage as workflow-dependent until tested.

### Unknown

- No official current roster naming which Ontario boards use ShowingTime vs BrokerBay vs Touchbase in Dec 2026. Cornerstone (Hamilton-Burlington, Waterloo), Ottawa, Niagara, Central Lakes/Durham, Kingston, Oakville-Milton, OnePoint, North Bay showing vendor not verified from official board page. PropTx membership alone does not prove BrokerBay adoption for that board. Do not infer from ShowingTime market stats.
- Whether BrokerBay/Supra One is mandatory, default, or merely included opt-in for TRREB and each PropTx board in 2026. 2021 opt-in language cuts against exclusive claim.
- Whether any Canadian MLS has NextGen enabled for the Follow Up Boss workflow. Northwest, Bright, METRO named not supported does not prove they are the only unsupported, and no Canadian board is listed supported.
- Standalone Appointment Center purchase by Ontario agent on non-ShowingTime board: agent subscription marketed, official pages conflict $25/month vs $15/month, currency and Canadian eligibility not stated, Offer Manager subject to market availability. https://showingtime.com/solutions/showings-and-offers/appointment-center/offer-registration and https://showingtime.com/lp/appointment-center
- Inference: even if purchasable, standalone Appointment Center likely creates a parallel inbox for own listings, not replace board system buyer agents book through, and no official source says it unlocks PropTx/ITSO Schedule a Showing, NextGen, or Follow Up Boss sync.

### CRM integration reality

- Follow Up Boss + ShowingTime: only named native CRM to showing sync verified, conditional on four gates, Canadian eligibility unverified.
- Follow Up Boss + BrokerBay/Supra One: no official Follow Up Boss, BrokerBay, Supra, or Honeywell page found documenting native integration. No public BrokerBay API, developer portal, webhooks, or named CRM integration verified, consistent with prior report. Unknown whether private/partner/brokerage-specific integration exists.
- Documented BrokerBay bridges: MLS SSO, lockboxes, call centres, notifications, seller calendar sync, Google/Outlook/iCalendar per REcolorado. Calendar sync is not CRM sync. https://www.brokerbay.com/trreb and https://recolorado.com/brokerbay-faqs-buyers-brokers/
- ShowingTime calendar sync links documented. https://showingtime.uservoice.com/knowledgebase/articles/2011670-calendar-sync

## 4. Follow Up Boss plans: API, webhooks, custom fields, MCP

Checked Dec 25, 2026. Official pricing, help, and API docs only. This was Baku's direct question and the answer is mostly unknown, which is itself the finding.

### Verified

- Pricing comparison table covers Convert, Engage, Team Collaboration, Phone, Setup, Integrations, FUB AI. Integrations rows (IDX, Zapier, Mailchimp, Gmail, Microsoft, Facebook Lead Ads, BombBomb, 200+ more) listed without plan restriction as rendered. Integrated Calling is add-on on Grow, included Pro/Platform, the only hard phone gate. Help importing/connecting is Platform only. AI features all plans, no extra charge, many rely on Calling data. https://www.followupboss.com/pricing
- Automations/Action Plans verified on Grow. Grow list includes Automate follow up with Action Plans, shared automations all plans. Triggers include stage, tag, deal stage, property saved/viewed, inquiry, calendar date. https://www.followupboss.com/pricing and https://help.followupboss.com/hc/en-us/articles/360048951553-Automations-Overview
- API mechanics verified, tier not stated: keys in Admin, API, key carries user's login privileges, owner everything, admin cannot access webhooks, agent assigned/collaborated only. External systems must register, X-System and X-System-Key headers, customer generates key shown only at creation. https://help.followupboss.com/hc/en-us/articles/360014289393-API-Key and https://docs.followupboss.com/docs/start-here-brand-new-integration
- Webhooks verified, tier not stated: owner only create/update/delete, two per event per system, HTTPS callback, X-System required, people/tags/stage/notes/tasks/appointments/deals/calls/texts/emails, custom fields need fields=allFields follow-up, appointment webhooks only for appointments created in Follow Up Boss not synced Google/Office calendars. https://docs.followupboss.com/reference/webhooks-guide
- Rate limit verified: sliding 10-second window, 250 requests global, 125 without valid X-System-Key, 429 exceeded. https://docs.followupboss.com/reference/rate-limiting
- Endpoints verified in prior report: People, Notes, Tasks, Deals, Appointments, Custom Fields, Action Plans, Automations read/write documented. https://docs.followupboss.com/llms.txt
- Custom fields verified, tier not stated: owner-created people and deal fields, date/text/number/dropdown, 256-char limit, Smart Lists and date automations. Prior report sources, plus https://help.followupboss.com/hc/en-us/articles/12662110564503-Automations-Triggered-by-a-Date
- ChatGPT plugin/MCP verified, tier not stated: included at no added Follow Up Boss cost with user's ChatGPT account, all ChatGPT plans, owner/admin enables Admin, MCP Settings, each member own login, permissions mirror login, review-card confirmation, cannot search listings/MLS, no Zillow Pro needed, Claude coming soon. https://help.followupboss.com/hc/en-us/articles/45518279286167-Follow-Up-Boss-in-ChatGPT
- Smart Actions gated by Calling + recording + Zillow two-way + Zillow stage, no plan named. Grow plus calling add-on meets calling requirement on paper, Zillow gate is binding. https://help.followupboss.com/hc/en-us/articles/37957434220055-Smart-Actions

### Unknown, do not pitch as verified

- Is API key creation enabled on Grow, or Pro and above? Pricing table and plan breakdown do not list API at all. https://help.followupboss.com/hc/en-us/articles/4414062754071-Follow-Up-Boss-Plan-Breakdown
- Webhooks ride on owner API key, so if API is gated, webhooks are gated. Unknown.
- Custom fields on Grow, any cap. Unknown.
- MCP Settings toggle visible on Grow. Unknown. Included with your account suggests no tier gate, inference only.
- Automations 2.0 specifically by plan. Unknown.
- Inference labelled: unlimited integrations every plan plus solo-agent Open API marketing points toward Grow API access. Marketing adjacency is not a plan statement. https://www.followupboss.com/how-it-works/solo-agent

Resolution path, in order: written question set to Follow Up Boss support/sales on Grow API/webhooks/custom fields/MCP, Grow trial test of Admin API, Custom Fields, MCP Settings visibility (trial is a signup, needs Dev/Baku decision, not done here), and one Ontario Follow Up Boss team check on REALTOR.ca intake and Canadian numbers. No outreach was made for this report.

## 5. Practical verdict and wedge recommendation

### Can an Ontario team run the stack today?

**Partially, in pieces. Not verified as a complete native stack, planning assumption not at all for the Zillow-gated parts.**

Realistic Ontario stack from official sources:
- CRM: Follow Up Boss usable in Canada, USD pricing, Canadian calling/texting with address-on-file rule, API tier unknown. Other CRMs were out of scope for this assignment, no claim made about them.
- Showing record: BrokerBay/Supra One for TRREB and PropTx-default markets, ShowingTime in ITSO-choice or brokerage-overlay pockets, Touchbase elsewhere in Canada. Board-by-board roster unknown.
- Lead source: REALTOR.ca/CREA DDF integration with Follow Up Boss not verified. Email parsing or third-party IDX documented.
- Native sync between CRM and showing: not verified in Ontario. Follow Up Boss to BrokerBay none found. Follow Up Boss to ShowingTime gated behind Zillow two-way plus NextGen, both Canadian-unverified.
- Incumbent AI: Smart Actions likely dead for Ontario-sourced leads (Zillow stage required). ChatGPT plugin likely usable if MCP tier allows, no Zillow Pro needed, Canada restriction none stated, tier unknown. That remains a generic prompted assistant, not reconciliation, per prior report.

### What this does to AVA's wedge

Two-sided:
- Less native competition in Ontario: no verified native sync mirroring tours into the CRM, no Smart Actions updating criteria, BrokerBay has no public API or CRM reconciliation. The semantic conflict AVA targets is even more clearly left to human memory in Ontario than in the US stack.
- Harder integration in Ontario: AVA cannot read upcoming showings from Follow Up Boss native sync if sync does not exist there, and cannot read BrokerBay via public API because none is verified. Showing data would need calendar sync, email/notification parsing, brokerage agreement/partner access, or manual reviewer entry. Each is weaker, more brittle, or slower to sell than the US Follow Up Boss API path. Calendar feeds carry appointments, not necessarily contacts, feedback, criteria, or pipeline state.
- Follow Up Boss write-back remains AVA's best documented path, if Grow API access confirms or pilot teams are Pro/Platform. Notes, tasks, people, custom fields, appointments endpoints plus owner webhooks fit the human-confirm design. Owner-only webhooks and system registration are onboarding friction to plan for, not blockers.
- Published pricing does not prove paid demand, in either country. Grow $69 USD/user plus calling, Pro $499 USD/10 users, BrokerBay dues-included for TRREB, ShowingTime Appointment Center $15 to $25 conflict. AVA pricing must be tested against reviewer time saved per team, not incumbent prices.

### Recommendation

**Adjust wedge to Canada reality for an Ontario pilot. Keep US as benchmark and alternative market. Do not pivot away from reconciliation, and do not keep the unadjusted Follow Up Boss + ShowingTime Ontario pitch.**

Adjusted Ontario wedge, if Dev and Baku choose Ontario:
1. Buyer-agent teams on Follow Up Boss (Pro/Platform until Grow API confirms) in BrokerBay/Supra One markets, TRREB/PropTx first because showing system is verified there.
2. Intake changed buyer instructions, flag conflicts against Follow Up Boss CRM fields/notes/tasks/deals and upcoming showings obtained via calendar feed, notification/email parsing, or reviewer-confirmed showing list, with source and freshness cited on every flag. State plainly where showing data is incomplete.
3. Human confirm card, write back to Follow Up Boss first via API, create Manage in BrokerBay/Supra One task for the showing change. No live BrokerBay or ShowingTime write adapter, no promise of native sync.
4. Sell measured reviewer time saved and wasted tours avoided, benchmark must include incumbent reality in Ontario: BrokerBay notifications, calendar sync, Follow Up Boss automations, and ChatGPT plugin if available on their plan. Smart Actions and native ShowingTime sync are not the Ontario benchmark unless a pilot team proves they have them.
5. Before building adapter work, resolve in writing: Follow Up Boss Grow API/webhooks/custom fields/MCP, Zillow two-way Canadian eligibility, NextGen Canadian MLS list, BrokerBay partner API existence. One vendor email each beats another month of public-source research. Outreach needs Dev/Baku go-ahead, none made here.

US alternative, if pilot access is easier there: original narrow wedge stands, buyer teams on Follow Up Boss plus ShowingTime with Zillow two-way, where native sync and Smart Actions are the benchmark to beat and showing records arrive in Follow Up Boss. That market has stronger incumbent AI and stronger integration rails at the same time.

Either market, pilot must prove conflicts are frequent, costly, and caught accurately enough that time saved clearly exceeds review time. If not, narrow to one high-cost conflict type or pivot, per prior report. This research proves access constraints, not willingness to pay.

## Explicit unknowns to resolve before selling or building

1. Follow Up Boss API keys, webhooks, custom fields, MCP on Grow vs Pro/Platform.
2. Zillow two-way, Premier Agent, Preferred, Real-Time Touring eligibility for Ontario-only brokerage, in writing from Zillow/Follow Up Boss.
3. ShowingTime NextGen-enabled Canadian MLS/board list for Follow Up Boss workflow.
4. Current showing vendor by Ontario board, especially Cornerstone, Ottawa, Niagara, Central Lakes, Kingston, Oakville-Milton, OnePoint, North Bay, Brantford.
5. BrokerBay/Supra One partner API, webhooks, named CRM integration, mandatory vs opt-in status by board in 2026.
6. REALTOR.ca/CREA DDF lead intake into Follow Up Boss.
7. Ontario tax/total CAD cost, signup/trial terms, Canadian number provisioning and area code inventory, data residency/PIPEDA posture.
8. Standalone ShowingTime Appointment Center purchase in Ontario, price, currency, MLS integration.
9. Whether any Ontario team actually runs Follow Up Boss + Zillow two-way + ShowingTime NextGen today. No official example found.

## Sources

Official sources checked Dec 25, 2026, grouped. Full URLs in sections above.

- Follow Up Boss: followupboss.com/pricing, help.followupboss.com Canada, calling, Zillow two-way, Smart Actions, ChatGPT, API key articles, docs.followupboss.com integration, webhooks, rate limiting.
- Zillow: zillow.com/premier-agent, zillow.com/preferred/faq, zillow.help Premier Agent, Canadian listings, free profiles, ShowingTime tours, investors.zillowgroup.com Canada listings 2018 and ShowingTime acquisition 2021, zillow.mediaroom.com Follow Up Boss acquisition 2023.
- ShowingTime: showingtime.com NextGen update, MLS page, Appointment Center pages, zillow.help ShowingTime products.
- BrokerBay/Supra One and boards: trreb.ca BrokerBay release, FAQ, fall 2025 Q&A, brokerbay.com/trreb, itsosystems.ca, LSTAR 2021 review, NCRMLS Supra One rename notice.

Prices keep stated currency: Follow Up Boss USD plus tax where applicable, ShowingTime dollar figures as stated with conflict noted, BrokerBay TRREB dues-included with answering separate. No currency conversion performed.
