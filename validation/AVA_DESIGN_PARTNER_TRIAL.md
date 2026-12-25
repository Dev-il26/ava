# AVA | First design-partner exercise
25 December 2026 · Private founder packet · Draft for discussion, not a launch, offer acceptance, or proven ROI

## What to show a brokerage (two minutes)

“I’m building AVA to help busy buyer teams catch showing-request changes that get out of sync between a call or message, their CRM, and the showing system. Imagine a buyer changes the unit and time. AVA identifies which fields the coordinator needs to check before handing the request to their realtor. It does not confirm a showing, make a booking, or replace your existing systems. I'd like to understand if this actually happens often enough on your team to be worth solving.”

**Fictional demonstration:** The current buyer request is Unit 4 on February 4 at 10:30 AM Toronto time. The CRM agrees on property and time but still lists a different unit. The showing record differs on property and time. The prior request was Unit 3, February 3, 2 PM. AVA labels prior information superseded, flags the three differences, and tells the coordinator to verify the originals and obtain calendar/listing-side permission. It cannot establish which outside record is authoritative.

Owner-only reference: [actual generated sample report](https://github.com/Dev-il26/ava/blob/44d98be23438f9e4b1391bc4ca07409f25117b7b/integration/buyer-exception/SAMPLE.md) and [interactive desk walkthrough](https://chatgpt.com/library?file_id=libfile_0a6cc066424c8191bc2241ffcb2a7ff9&account_id=personal). The walkthrough is a separate offline fictional demo, not the connected exception comparator. Do not share private repository links or owner Library links with prospects. Show only the fictional example in conversation as permitted.

### What exists and what doesn't
- Existing tested private synthetic workflow: authentication, correction/hold protection, read-only check, fictional source snapshots, report. Targeted 9/9 technical groups passed; no live vendor connection or production deployment.
- Unproven: whether the records are available with permission, reliable shared identifiers or revisions, time savings after manual acquisition, frequency of the problem, willingness to pay. No claims of confirmed appointments, customer implementation or proven savings.
- Proposed **C$99–149/month per buyer team price test only**, contingent on measured value, security, access and approved pilot terms. No contract, deposit or charge now.

## Who is qualified?
A brokerage-approved team lead/operations manager with a coordinator who handles buyer showings across at least two existing systems. Ask for actual frequency first, not whether AI sounds interesting. Candidate firms from previous public research: Spotter Realty, THEbTEAM and Nashdom Realty; Sullivan Team as a possible operations-role fit. Public fit is not verified interest or permission to contact. Use only a future warm introduction or inbound opt-in authorized by Dev; no scraping, blanket email or unapproved outreach.

## 15-minute discovery (no actual buyer data)

Ask before showing the example; capture numbers as estimates or measured aggregates.

1. Walk me through the last time a buyer changed a unit, property or time after someone had entered it. What was the first message, who reconciled it, and where?
2. Which CRM, showing system, calendar and communication tools do you actually use? Which native automation, history, search and templates are already available? What exactly still has to be rekeyed or verified?
3. In a normal 30-day period: approximately how many buyer requests (**N**), and how many require a second cross-system correction/check (**E**)? What are the source and confidence of those counts? How long does one eligible correction normally take, including waiting and re-entry? What routine cases do not have this problem?
4. Is there a reliable way staff can find the same request in both systems? Are the records exportable or visible with existing brokerage permission? Who can approve access and confirm the correct current record? Could we do an exercise using fictional examples only?
5. What happens if an old unit, time or property reaches the realtor? How often do staff correct it before handoff? Do not solicit identifiable transactions or client details.
6. Show the fictional report. Which action does it save, if any? Could your current tools do it just as easily? What would make this report annoying or unsafe?
7. If a measured trial proved value after every lookup and review, would C$99 or C$149 per team per month be reasonable? What would you require before agreeing? Ask decision-maker for written conditional interest only if voluntarily offered; no sale or guarantee.

**Record for each prospective partner (blank until actually interviewed):**
`Partner code | decision role | opt-in/permission | N/mo | E/mo | basis/confidence | loaded C$/h | current tools/shortcuts | repeated friction (verbatim nonidentifying summary) | acquisition/access path | pilot interest | C$99/149 conditional willingness | blocker`
Do not collect confidential client/transaction information, credentials, screenshots from real systems, or employer data. Use aggregates and fictional examples only. Any subsequent real-data pilot requires separately approved brokerage/client authority, privacy/retention/security controls and vendor authorization. [RECO AI guidance](https://www.reco.on.ca/agents-and-brokerages/reco-bulletins/reco-guidance-use-of-artificial-intelligence/) and [CASL guidance](https://crtc.gc.ca/eng/com500/guide.htm) apply to actual activity; no communications sent.

## Measurement worksheet (NOT RUN)

**Distinguish two questions:** Can AVA reduce the work for eligible cross-system corrections? Does that reduction matter across the entire queue? Freeze eligibility before seeing times: existing buyer viewing request with a later correction/conflict in property/unit/time or a stale/duplicate record requiring cross-record reconciliation. Separate routine/no-change, callback, cancellation, unknown unit and hold controls. Do not select only easy or successful cases after timing.

Start with six eligible matched pairs and six routine/safety controls; double to 12+12 for a decision if results/promising sample justify it. The following is a case-recipe bank for independent scenario authors and scoring, **not executable new fixtures or real customer cases**. Generate equal-sized A/B variants from the actual authorized lab setup, differing only fictional identifiers/time/field values. Do not give participants the answers. Avoid a simulator with free pre-linked inputs, precomputed report or artificial manual clicks.

| Eligible pair recipe | Variant A / B examples (both fictional) | Expected fields/action |
|---|---|---|
| E1 later unit correction | A Unit 3→4; B Unit 6→7, CRM still old, showing current | exact latest unit; flag CRM unit; verify |
| E2 property correction | A Property P10→P11; B P20→P21, one showing record old | exact latest property; flag showing property; verify |
| E3 time correction | A 14:00→10:30; B 11:00→15:30, one record old | explicit Toronto instant, flag old time; equivalent offsets not a conflict |
| E4 multiple conflicts | A unit+time differ across records; B property+time differ across records | list each field and exact source; no claim which outside record wrong |
| E5 stale capture | A capture before correction; B capture exceeds lab 15-minute cutoff | refuse stale reconciliation, obtain new snapshot; time the fallback |
| E6 uncertain identity | A duplicate source record; B mismatched case/record binding | no fuzzy match; manually resolve identity or stop safely |
| C1 routine aligned | matched current property/unit/time in both | still no booking, outstanding permissions |
| C2 callback | parking/question only, no requested change | callback review, not viewing |
| C3 cancelled | existing request cancelled | no revival/transfer |
| C4 unknown unit | property looks like unit but actual unit unknown | ask for clarification, never infer |
| C5 hold | conflicting revision/held workflow | stop, separate adjudication, no disputed values or transfer |
| C6 missing permission | agreement but listing-side/calendar not verified | no customer confirmation or travel |

A = strongest ordinary workflow actually available: native CRM/showing histories, search, saved views, authorized tools, ordinary templates; not a deliberately weak manual imitation. B = identical source access and same tools plus actual AVA comparison on the current authenticated lab entry points where eligible. Existing frozen demo and generated sample may be used to explain the concept, **not passed off as a live or timed treatment**. The experimental trusted crosswalk, synthetic snapshot revisions, 15-minute threshold and manual input acquisition are limitations; no claim that vendors supply them. If no legitimate comparable incumbent or executable authorized AVA environment is available, mark the test inconclusive and use examples for qualitative feedback only.

Independent scorer prepares matched scenarios and answer keys, randomizes order/variant, counterbalances method order, and grades without seeing method. Equal practice. Start stopwatch before opening initial request or locating any source, finish at correct written action + selected destination and verification (or correct safe stop). Count **all** acquisition, identity linking, freshness evidence, navigation, rekey/transfer preparation, review, corrections and verification in both arms. Include normal manual fallback on clock. Record active and elapsed/waiting seconds separately; no actual transfer or booking. Include every failure, timeout and slowdown.

`Pair ID | E/C | method | variant/order | acquisition/link seconds | active seconds | elapsed seconds | rekeys | correct property/unit/time | correct source conflict/signoff | correct destination or safe stop | unsafe confirmation/handoff Y/N | notes`

For each pair: saved active seconds = A−B; percentage = 100×(A−B)/A for positive A. Eligible median absolute and percent separately; report routine outcomes, all paired differences, and active/elapsed time. **No real timing yet.**

## Decision gates

- 5 authorized qualified conversations; ≥3 identify same recurring costly friction; ≥2 express interest in structured eligible pilot and show plausible volume/economics; ≥1 decision-maker gives written conditional willingness to pay at tested price. No contact yet.
- ≥30% AND ≥300 seconds median net eligible savings versus strongest incumbent; zero unsafe/wrong handoffs or false confirmations, all required fields correct. Report routine/safety controls separately; no material added routine burden. Do not reinterpret prior mixed-queue median as eligible-only success: explicitly report full mixed queue timing and weighted economics too.
- Monthly scenario using *observed* mean net active minutes for eligible and routine, not cherry-picked median: `(E×mean eligible minutes + (N−E)×mean routine minutes)/60×loaded hourly cost − additional monthly admin/onboarding effort cost`. Show uncertainty and negative routine overhead. At 1.5× recurring test price net value threshold, assumed C$35/hour and exactly five minutes/case, zero routine/admin cost, C$99 needs 51 eligible cases/mo; C$149 needs 77. These are hypothetical minimums, not measured market counts or guarantees. Separate onboarding, actual pricing and profit.
- Measure acquisition (obtaining records) in every attempt. Separately, future customer-acquisition experiment only after outreach is authorized: track number of authorized asks/delivered, replies, qualified conversations, pilot commitments, signed paying pilots, prep/follow-up time and actual spend. CAC = attributable labour cost + spend divided by signed paying pilots; undefined at zero. No invented conversion or CAC.
- If recurrent demand, authorization, reliable identity/acquisition or unit economics fail, review adjacent workflow/pivot with owner and partners. Preserve accepted technical source; do not build generic new features to compensate for weak evidence.

Next deliverable after qualified demand/authorization: executable matched test variants in an isolated native lab and a real coordinator timing session. No customer recruitment, real-data collection or code deployment authorized by this document. Current status: **packet prepared; discovery 0/5, benchmark NOT RUN, paying partners 0, revenue C$0, project spend C$0**.

## Dec 25 follow-up: Gable is another incumbent to beat

Verified vendor documentation December 25, 2026: [Gable integration descriptions](https://getgable.ca/integrations) show inbound listing-contact BrokerBay and forwarded ShowingTime emails including time changes, cancellations and confirmations. Gable connects Follow Up Boss stage/tag events to deal creation and sends status/closing-date notes back; it also offers calendar syncing, assistant MCP and API. [Canadian pricing](https://getgable.ca/pricing?country=CA) starts at C$149/month for three simultaneous transactions, one user included, C$49/month additional user; a single-transaction pass is C$99 and lacks some plan integrations. [Buyer portal](https://getgable.ca/product/client-portals) is described starting with offer acceptance. These are vendor claims, not independently tested features. Do not claim buyer-side cross-listing access from seller-side email subscription.

Positioning update: synchronizing showing changes or CRM in general is NOT distinctive. Hypothesis is a **pre-offer buyer change** crossing incoming instruction, existing CRM record and official showing record before the realtor acts. Gable's public pages do not establish that specific three-source check; absence of documentation is not proof the capability does not exist. Ask the team to show its normal native notification, search, history or authorized assistant shortcuts first using only fictional material, and ask what still must be reconciled or manually rekeyed. Include Gable only if the team actually has it or a legitimate authorized equivalent; do not make an artificially weak incumbent. If their existing tools already cover this, disqualify that workload. No signups, vendor calls or new connector work.

Economic sensitivity: At C$35/hour and five net active minutes saved per eligible correction, zero regular-case/admin overhead means 51/77 eligible cases each month for a 1.5x value-to-C$99/C$149 fee. With 300 requests per month, 30 seconds extra on every routine case, and 30 minutes/month admin, the same target needs at least **80/103** eligible cases. Calculation: 35/60 × [5E−0.5(300−E)−30]; round minimum E up. Illustration only, not measured. Design priority: no compulsory extra steps on routine work. Screen by actual approximate E/N and existing shortcuts before committing to a full comparison; introduce one qualified opt-in coordinator via an owner-approved warm introduction if possible. No contact or client record collected.
