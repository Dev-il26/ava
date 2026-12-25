# Supplier invoice / credit discrepancy audit: business challenge

Checked Dec 25, 2026. Official public sources only. No outreach, no paid tools, no signups, no real client data, no code.
Assignment from Baku, authorized by Dev Dec 25, 2026. AVA remains primary; this is a secondary $100-to-$100K hypothesis challenge.
Unknown means not documented on official public pages checked. It does not prove absence.
All money is CAD unless a vendor price is explicitly labelled USD or currency-unknown. Assumptions in the math section are labelled assumptions, not facts.

## Verdict first: narrow to a partner-led paid pilot, kill the broad version

**Narrow, do not pursue as stated, do not kill outright.**

Kill these versions:
- A general "we audit your supplier invoices" offer to any Ontario small business. Dext, Xero, QuickBooks, ApprovalMax, Plooto, and Ramp already cover capture, duplicate warnings, credit allocation, and approvals at software prices, and Ontario bookkeepers already have documented competency in vendor statement reconciliation.
- A pure percentage-of-recovered model for small businesses. At small AP volumes the recovery pool is too small and too uncertain to fund acquisition plus 7 to 10 hours of human review. The math is in section 7.
- Direct cold outbound as the main channel. Under realistic founder-time assumptions, acquisition cost alone can exceed the audit fee.

The only version worth a time-boxed pilot:
- **One narrow, flat-fee, human-reviewed supplier statement and credit recovery audit**, sold through bookkeepers/accountants or other trusted partners, to Ontario businesses with enough supplier spend that a 0.3% leakage is worth more than the fee, focused on the discrepancies software does not demonstrably solve: supplier statement versus ledger, unapplied/stale credits, duplicate payments across payment methods, invoiced price versus agreed price list without a PO, and HST ITC documentation gaps.
- Pilot only, with hard stop criteria in section 8. If the pilot misses, kill it and return full focus to AVA.

## 1. Strongest counterargument

The strongest case against this business, stated plainly:

1. **The obvious checks are already cheap software.** Dext Business in Canada is CAD $31.50/mo billed annually and documents supplier statement extraction and matching, duplicate rules, and credit-note capture. Xero Canada Standard is CAD $60/mo with documented duplicate bill warnings and credit allocation. QuickBooks Online Canada Essentials is $70/mo on the Canada pricing page. ApprovalMax Small is US$50/mo billed yearly with duplicate alerts, PO matching, and credit-note workflows. A human audit at $899 has to find what those tools plus a bookkeeper missed, every time, or it is a one-time cleanup, not a business.
2. **The incumbent already has the keys and the trust.** CPB Canada documents vendor account reconciliation and statement verification as bookkeeper competencies. The bookkeeper already sees the bank feed, AP subledger, and HST filings. A new vendor asking for supplier invoices, statements, and payment history is asking for sensitive financial data with no track record, and the bookkeeper can block, copy, or absorb the offer.
3. **Recovery value at small-business scale is unproven.** No official source found publishes a duplicate-payment or recoverable-leakage rate for Ontario small businesses. APQC's roughly 1% top-performer / 2.5% bottom-performer erroneous disbursement figures are large-organization benchmarking, combine duplicates with other errors, and cannot be applied to a $600K AP small business as a promise.
4. **Specialists already work on contingency at enterprise scale, and tax recovery is crowded in Canada.** PRGX has a Mississauga office, apexanalytix serves Canada, both contingency-based with unpublished percentages. Canadian indirect-tax recovery firms include Toronto-based Canada Audit Group, Ayming Canada, Ryan Canada, BGI, and Input Recovery, which publishes 50% of recovered tax for managed recovery. The gap is below their target size, but that gap exists partly because the dollars are small.
5. **It is naturally one-off.** A 12-month lookback cleans the past once. Repeat revenue requires new leakage every quarter, which good software and a good bookkeeper are supposed to prevent. Success makes the second sale harder.
6. **Finding is not collecting.** A discrepancy on paper still needs supplier agreement, a credit note, or a refund. Supplier disputes take client time, can strain supplier relationships, and some credits expire or are disputed. Fee collection on "found" money the client has not received is a dispute waiting to happen.

That counterargument kills the broad hypothesis. It does not quite kill a narrow pilot, because section 5 shows a real documented gap, and section 7 shows a price point where the math can work if acquisition is partner-led and hours are controlled.

## 2. Market context, verified and unknown

Verified:
- Ontario employer businesses Dec 2024: 418,322 total, 410,154 small (1 to 99 employees, 98.0%). ISED Key Small Business Statistics 2025, Statistics Canada Business Register. https://ised-isde.canada.ca/site/sme-research-statistics/en/key-small-business-statistics/key-small-business-statistics-2025
- Canada-wide, 16.5% of businesses expected cash flow/debt to be an obstacle in Q4 2025. Expectation, not late-payment measurement, not Ontario-only. https://www150.statcan.gc.ca/n1/pub/11-621-m/11-621-m2025016-eng.htm
- CRA ITC rules create a concrete checklist: documentation thresholds $100 / $500, required supplier GST/HST registration number at $100+, buyer name/description/terms at $500+, generally four years to claim, six-year record retention. https://www.canada.ca/en/revenue-agency/services/forms-publications/publications/news118/news118-excise-gst-hst-news-no-118.html and https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/gst-hst-businesses/calculate-prepare-report/gst-hst-records-keep.html
- PIPEDA generally governs ordinary commercial personal-information handling in Ontario. Ontario has no general private-sector privacy law equivalent; OPC lists only personal health information as substantially similar. Safeguards, third-party accountability, breach reporting/records apply where personal information is involved, e.g. sole proprietors, individual contractors, personal banking details. https://www.priv.gc.ca/en/privacy-topics/privacy-laws-in-canada/the-personal-information-protection-and-electronic-documents-act-pipeda/pipeda_brief
- Ontario construction prompt payment: owner pays proper invoice within 28 days, then 7-day downstream steps, subject to notice of non-payment. Construction-specific. https://tcp.mto.gov.on.ca/sites/default/files/2025-12/MTO%20Prompt%20Payment%20Administration%20Manual%20-%20Clean_1.pdf

Unknown, do not fill with vendor benchmarks:
- Ontario small-business duplicate-payment rate, invoice error rate, missed-ITC rate, recoverable dollars, supplier invoice volume by sector, late-payment rate. No official source found.
- APQC about 1% / 2.5% erroneous disbursements, Dec 10, 2026, is directional large-organization benchmarking with undisclosed sample. https://www.apqc.org/What-Maintenance-Practice-Sustains-Accounts-Payable-Automation
- Ardent Partners 18.4% invoice exception rate is intervention rate, not duplicate payments or supplier errors. https://payablesplace.ardentpartners.com/2026/01/state-of-epayables-part-nine-ap-benchmarks-and-best-in-class-performance/

## 3. Existing alternatives: accounting and capture software

Evidence key: D documented mechanics in official help, M marketing claim, U unknown/not found.

| Vendor | Canada pricing checked Dec 25, 2026 | Already catches | Does not demonstrably catch |
|---|---|---|---|
| Dext Business | CAD $31.50/mo billed annually, $378/yr excl. GST, 5 users, 250 docs/mo, 5 supplier statements/mo base. Payments add-on $20/client/mo annual. Practice per-client CAD U. https://dext.com/ca/business/product/dext-payments/pricing-detail | D OCR invoices/credit notes, duplicate supplier+total+reference, supplier statement extraction/matching Ready/To review/Reconciled, request missing paperwork, PO link to Xero/QBO, approval holds. https://help.dext.com/en/articles/841387-how-does-dext-decide-two-cost-items-are-duplicates https://help.dext.com/en/articles/183198-how-to-upload-and-manage-supplier-statements | U price variance vs PO/price list, bank-detail fraud, unapplied-credit aging, duplicate payment after payment, HST correctness validation |
| QuickBooks Online Canada | Lite $20, EasyStart $30, Essentials $70, Plus $110, Advanced $220/mo, Canada page, explicit CAD label U in extracted text, promos excluded. https://quickbooks.intuit.com/ca/pricing/?cid=businesswars | M receipt OCR, D-weak duplicate bill-number warning same vendor, vendor credit applied at payment, PO copy to bill Plus/Advanced, GST/HST tracking, sales-tax pre-file beta check | U supplier statement reconciliation, price variance, 3-way tolerance match, duplicate payment detection, unapplied-credit aging, supplier HST validation |
| Xero Canada + Hubdoc | Starter CAD $25, Standard CAD $60, Premium CAD $80/mo excl. tax. Starter 5 bills/mo. https://www.xero.com/ca/pricing-plans/ | D duplicate Contact+Reference+Total warning (does not block), credit allocation with prompts, Hubdoc capture, bill protection first-time payee/unusual amount/first-time currency, Canadian tax rates | U supplier statement reconciliation, PO/price-list variance, 3-way match, bank-detail change, stale unapplied alerts, duplicate payment detection |
| FreshBooks Canada | Lite CAD $26, Plus CAD $42, Premium CAD $72/mo, Select custom, team $13/person/mo. https://www.freshbooks.com/en-ca/pricing | M/D receipt capture, D duplicate expense flag date+amount+description, bills/vendors Premium/Select, tax summary | U supplier PO matching, supplier credit allocation, statement reconciliation, price variance, AP fraud controls, duplicate supplier payment detection |
| Sage Accounting Canada | Start $23, Standard $50, Plus $72/mo plus tax, Canada page. https://www.sage.com/en-ca/cp/small-business-accounting-solutions/ | M GST/HST automation, Standard purchase-invoice management, unlimited users Standard/Plus | U native duplicate/statement/PO controls in sources checked |
| Sage 50 Cloud Canada + AutoEntry | Pricing page Pro $142.25, Premium $199.58, Quantum from $734.92/mo 5 users, 1-yr commitment, conflicting annual page, applicable price U. https://www.sage.com/en-ca/products/sage-50/pricing/ | D PO convert to invoice, purchase credit notes Premium+, M AI duplicate flag, AutoEntry line capture and supplier statement matching claim https://ca-marketplace.sage.com/en-CA/apps/53294/autoentry/features | U duplicate criteria, price-variance tolerance, bank-detail fraud, stale unapplied alerts, duplicate payment detection, AutoEntry direct-buyer Canada price |

Bottom line: capture, duplicate bill warnings, and credit allocation are solved cheaply. Supplier statement reconciliation is solved in Dext/AutoEntry for businesses that actually upload statements and work the review queue. The audit cannot sell those as novel.

## 4. Existing alternatives: AP automation, payments, recovery firms, bookkeepers

| Vendor | Canada/Ontario fit | Pricing checked Dec 25, 2026 | Already catches / gap |
|---|---|---|---|
| Plooto | Yes, Canada SMB, EFT/CRA/QBO/Xero https://www.plooto.com/solutions/small-businesses | Subscription amount/currency U from official page text, transaction fees published: domestic EFT $1 Go, $0.50 Grow/Pro, CRA $7/$5/$5, card 2.9% https://www.plooto.com/pricing | D capture/approvals, M 3-way/duplicate/price flags on manufacturing page only, U credit matching, statement rec, HST validation |
| ApprovalMax | Yes approval layer, Ontario case study, Pay not Canada yet, blog says Canada 2027 https://approvalmax.com/customer-stories/ibw-surveyors-case-study | Xero/QBO Small US$50/mo yearly, Advanced US$82.50, Premium US$111.66, 100 docs/mo Small https://approvalmax.com/pricing/approvalmax-for-xero | D duplicate alert invoice/supplier/date/amount, bill-to-PO Advanced/Premium, credit-note workflow, bypass/post-approval alerts, U statement rec, HST validation |
| Stampli | Standalone Ontario SMB eligibility U, pays vendors in Canada | Quote only https://www.stampli.com/pricing/ | D duplicate warning 3 of number/vendor/date/total, semi-auto 2/3-way, credit memos negative type, U statement product, HST validation, Canada eligibility |
| Vic.ai | Canada served, mid-market/enterprise, >500 invoices/mo highlighted | Quote/demo only, no official prices | D PO line matching/tolerances/3-way, tax code prediction, M duplicate prevention, U credit matching, statement rec, HST validation |
| Ramp | Yes Ontario explicitly, not Quebec, Business Number + Canadian bank https://ramp.com/en-ca/pricing | Free CA$0/user/mo, Plus CA$15/user/mo annual plus unpublished platform fee, total Plus U | D OCR, 2-way and 3-way with plan/add-on gates, narrow duplicate vendor+invoice number, GST/HST/PST coding claim, U credit matching, statement product, ITC validation |
| BILL | Limited/phased Canada, Basic Receivables, subsidiary AP pilot for existing US customers only | Essentials $49, Team $65, Corporate $89/user/mo, currency U, do not treat as CAD or Ontario-available https://www.bill.com/product/pricing | D duplicate invoice-number warning, vendor credits at payment, Procurement 2-way/tolerances, U auto credit matching, statement product, Canadian tax validation |
| PRGX | Ontario office Mississauga, enterprise/Fortune 500 positioning https://www.prgx.com/contact/canada/ | Contingency/self-funding, % U, minimum spend U https://www.prgx.com/accounts-payable-recovery-audit-services/ | Duplicate, missed credits, pricing/contract/rebate, statement audit, tax discrepancies. Enterprise skew documented |
| apexanalytix | Serves Canada, Canadian office U | 100% contingency $0 upfront, % U, minimum U https://www.apexanalytix.com/solutions/audit-recovery/ | Duplicate, statement credits, pricing compliance, tax recovery, Canadian GST/HST scope U |
| Recovery Audit Specialists | No Canada presence found, Sarasota FL | No upfront, portion of recoveries, % U https://ras-dc.com/recovery/ | Statement audit, open credits/rebates/discounts, US tax, Canada U |
| Canada Audit Group | Toronto, Canadian sales-tax recovery https://canadaaudit.com/about-us/ | % of recovered tax, % U | GST/HST credits, duplicate/pricing/statement U |
| Ayming / Ryan / BGI Canada | Canada indirect-tax recovery | Ayming success/fixed flexible amounts U, Ryan/BGI pricing U | Missed GST/HST/PST/QST credits, broader AP discrepancy U |
| Input Recovery | Canada tax jurisdictions, managed via accounting/law partners | Managed 50% of recovered tax, no recovery no fee, self-serve OCR $0.15 CAD/page, no minimum self-serve https://inputrecovery.com/pricing | Tax recovery only documented, supplier credit/pricing/duplicate U |
| Ontario bookkeepers/accountants | Incumbent, trusted, inside workflow | Official Ontario client-fee range U. Xero Canada documents hourly/fixed/value models, no dollar range https://www.xero.com/ca/accountant-bookkeeper-guides/how-to-start-a-bookkeeping-business/ Ontario employee median wage $30/hr, not client fee https://www.jobbank.gc.ca/marketreport/wages-occupation/12562/ca | D competency bank rec, AP subledger, refunds/credits, vendor reconciliation/statement verification CPB checklist https://cpbcan.ca/wp-content/uploads/2025/11/2024-Updated-Bookkeeping-Competencies-Checklist-1.pdf Unknown whether included/priced/performed proactively in each engagement |


## 5. Gap analysis: not demonstrably solved for Ontario small businesses

| Discrepancy type | Documented software coverage | Gap that remains |
|---|---|---|
| Duplicate bill entry | Strong: Dext, Xero explicit rules, ApprovalMax, Stampli, BILL number warning | Fuzzy duplicates under new invoice number, same amount/date, credit rebilled as invoice. Rules miss missing/blurred reference fields |
| Duplicate payment across methods | Weak/U across cluster: duplicate document before payment, not duplicate payment after | Same invoice paid by EFT and cheque/card/pre-authorized debit, partial payments summing over invoice, payment to wrong supplier entity. Requires bank + ledger + supplier statement together |
| Supplier statement vs ledger | Dext and AutoEntry document statement matching. QBO/Xero/FreshBooks/Sage native U. AP automation cluster statement product U, guides only | Businesses not on Dext, not uploading statements, not working review queue. Statement lines for credits, payments, opening balances, unrecorded invoices still need human judgment and supplier follow-up |
| Unapplied / stale credits | Xero allocation prompts, QBO/Sage credit exists, ApprovalMax credit workflow | No stale-aging alert found. Credits sitting on supplier statement never entered in ledger are invisible to ledger-only tools. Expiry/terms unknown per supplier |
| Price variance without PO | PO matching where PO exists: ApprovalMax, Vic.ai, Stampli, Ramp gated. Price-list variance U across accounting cluster | Most small-business buying has no PO. Invoiced unit price vs quoted/agreed price list, contract, or prior price needs price-list extraction and judgment on substitutions, freight, surcharges |
| Quantity / receiving variance | 3-way where receipts exist, enterprise/mid-market strength | No receiving record in restaurants, trades, farms. Short shipments, returns not credited, damaged goods |
| HST ITC errors | Tax calculation/coding/default rates documented. Supplier HST correctness validation U across cluster | Wrong rate, missing supplier GST/HST number, ineligible ITC, meals 50% limit, missed ITC within 4 years, duplicate ITC on duplicate bill. Needs CRA documentation checklist, section 2 |
| Rebate / discount / terms | PRGX/apex enterprise contract/rebate audit documented | Volume rebate thresholds, early-pay discounts missed, freight terms, price protection. Small-business terms often in email/quote, not system |
| Fraud / bank-detail change | ApprovalMax bypass/post-approval alerts, Xero payee anomaly, Stampli marketing flags | Bank-detail change verification U in most SMB tools. Human audit can flag, must not promise fraud detection |

Distinction that matters: documented capability is not the same as configured, used, and reviewed. Dext statement reconciliation only helps if statements are uploaded and exceptions worked. That usage gap is the pilot hypothesis, and it is unproven. Do not claim software cannot do it where Dext documents it. Claim instead: we do the review queue, cross-source, for top suppliers, once, with recovery pack.

## 6. One narrowly paid manual service

### Name and offer
**Top-10 Supplier Statement and Credit Recovery Audit, 12-month lookback.**
Flat fee, human-reviewed, bookkeeper-ready. Not software, not ongoing AP, not tax filing, not assurance.

### Target customer, narrow
Assumption-based pilot profile, to validate, not a verified segment:
- Ontario incorporated business, 5 to 50 employees, revenue $750K to $5M, supplier AP spend $400K to $2.5M/year.
- 15 to 60 active suppliers, 50 to 300 supplier invoices/month, top 10 suppliers at least 50% of AP spend.
- Industries with repeat supplier buying and price lists: independent restaurants and food-service groups, building contractors/trades with material suppliers, auto/building-supply retailers, farms and agri-food processors with feed/seed/chemical/packaging suppliers.
- Already on QBO/Xero/Sage with a bookkeeper, but no Dext statement workflow in active use, or Dext present with unworked exceptions. If bookkeeper already reconciles supplier statements monthly, disqualify. That is a feature: fast no.
- Owner or operations manager feels supplier cost pressure and can authorize supplier contact.

Exclude: under $400K AP spend (fee math fails), enterprise ERP (PRGX/apex territory), businesses with no bookkeeper and messy records beyond audit scope, anyone wanting CRA representation or assurance opinion.

### Deliverable, fixed scope
1. Intake checklist and secure upload: AP aging, supplier list with 12-month spend, top-10 supplier statements, invoice/credit/payment exports, bank payment proof for flagged items only, agreed price lists/quotes for top SKUs, HST return ITC summary.
2. Statement-to-ledger reconciliation for top 10 suppliers, 12 months: unrecorded invoices, unrecorded/unapplied credits, payments not on statement, statement payments not in ledger, opening balance differences.
3. Duplicate payment scan across payment methods for top 10 suppliers, plus duplicate bill scan with fuzzy amount/date/reference variants.
4. Price variance sample: top 20 SKUs/services per top supplier where price list/quote exists, invoiced vs agreed, freight/surcharge exceptions.
5. HST ITC documentation gap list: missing supplier registration numbers, rate anomalies, ineligible/missed ITC candidates for bookkeeper/CPA to decide. No filing, no tax advice opinion.
6. Recovery pack: ranked findings with evidence citations, dollar amount, confidence, supplier contact draft per finding, bookkeeper adjustment list. Client approves before any supplier contact. No supplier contact without written client approval.
7. 45-minute review call with owner and bookkeeper. Findings labelled validated, probable, or needs supplier confirmation. Never label probable as recovered.

### Pricing model
- **$899 CAD flat audit fee**, paid upfront or 50% start / 50% on report delivery. Plus HST as applicable.
- **Optional success fee 20% of amounts actually collected/credited above $2,000, capped at $2,500 per audit**, invoiced only on credit note/refund evidence, 90-day collection window. This keeps incentive aligned without making revenue depend on unproven recovery.
- Partner referral fee assumption 15 to 20% of flat fee to bookkeeper partner, disclosed to client if required by partner agreement. No hidden kickback.
- Quarterly re-audit $499 only if first audit found validated leakage above fee. Do not sell subscription before repeat leakage is proven.

Why human review wins here: cross-source judgment across statement, ledger, bank proof, price list in email/PDF, and supplier terms; distinguishing legitimate surcharge/substitution from error; drafting supplier recovery ask; working with bookkeeper instead of replacing them.
Why software alone misses it: no PO, price list outside system, credits only on statement, duplicate payment across rails, stale credit with no alert, HST documentation judgment, exceptions queue nobody owns.

## 7. Acquisition friction, realistic

- **Trust and data access:** Highest friction. Invoices reveal margins, suppliers, pricing. Mitigation: bookkeeper introduction, PIPEDA-aware handling, minimum data, secure upload, retention/deletion terms, no bank login, read-only exports, NDA on request. Corporate supplier data is not automatically personal information, sole proprietor/individual data can be. See section 2.
- **Bookkeeper gatekeeper:** Bookkeeper can see audit as criticism. Position as overflow project work they do not have time for, findings go to bookkeeper, adjustments posted by bookkeeper, referral fee or white-label option. If bookkeeper says they already do statement recs, believe them and move on.
- **Sales cycle assumption:** Partner intro to paid audit 2 to 4 weeks, owner approval plus bookkeeper data pull. Cold outbound assumption 6 to 12 weeks and low close rate. Labelled assumption, validate in pilot.
- **Proof needed:** Sample redacted report, fixed scope, flat fee, no recovery guarantee, reference from pilot partner. Percentage-only competitors set expectation of no upfront fee, so flat fee needs diagnostic framing: fee buys reconciliation and evidence pack whether recovery is large or small.
- **Seasonality assumption:** Year-end, pre-tax, and cash-tight periods increase interest and decrease ability to pay. Restaurant/farm/contractor busy seasons reduce owner time. Avoid launching pilot in client peak season.
- **Payment collection:** Upfront flat fee solves most collection risk. Success fee only on evidenced credit/refund, cap and window in writing, client obligation to report credits received in window.
- **Churn/one-off:** Assume one-off until proven otherwise. Repeat only if quarterly leakage validated. Referral to next client is the real repeat mechanism.
- **Regulatory boundary:** Bookkeeping/record review and recovery support, not public accounting assurance, not CRA representation, not legal advice. CPA Ontario licence boundary needs review before marketing tax recovery claims. https://www.cpaontario.ca/members/regulations-guidance/public-accounting-licence

## 8. Break-even math, assumptions labelled

### Assumptions, not facts
- Price: $899 CAD flat fee. Expected success fee excluded from base case, shown as upside.
- Reviewer loaded cost: $35/hr assumption. Anchor: Ontario bookkeeper employee median wage $30/hr, Job Bank, not client fee. Loaded cost adds payroll/tools/supervision.
- Hours per audit: 10.0 hr first audits, 7.0 hr mature with templates. Breakdown assumption: intake 1.0, data clean/match prep 2.0, statement rec 3.0, duplicate/price/ITC checks 2.0, report/recovery pack 1.5, review call/admin 0.5.
- Direct costs: payment/software/file handling 4% of fee, $36.
- Partner channel: referral 20% of flat fee, $180. Founder selling time partner-led assumption 1.0 hr per closed audit at $40/hr opportunity cost, $40.
- Cold outbound: 1.5 hr founder time per qualified conversation at $40/hr, close rate scenarios below.
- Taxes excluded, HST charged on top where applicable. No office, insurance, legal, accounting overhead in contribution. Add fixed overhead separately before calling it profit.

### Contribution per audit
Partner-led, mature 7 hr:
$899 - $180 referral - $245 reviewer - $36 direct - $40 selling = **$398 contribution per audit**, before fixed overhead and founder delivery time if founder is reviewer.
Partner-led, first audits 10 hr:
$899 - $180 - $350 - $36 - $40 = **$293 contribution**.
If founder reviews personally and does not pay reviewer cash, cash contribution is higher, but economic contribution should still count founder hours. $100-to-$100K challenges often hide founder time. Do not.

Cold outbound acquisition cost:
CAC = founder time per qualified conversation / close rate.
At 1.5 hr x $40 = $60 per qualified conversation:
- 20% close: $300 CAC. Contribution mature: $899 - $300 - $245 - $36 = $318 before overhead, no referral fee.
- 10% close: $600 CAC. Contribution: $899 - $600 - $245 - $36 = **$18**. Effectively break-even before overhead.
- 5% close: $1,200 CAC. Contribution: **-$582**. Loss per audit.
Conclusion: cold outbound only works at close rates that must be proven, not assumed. Partner-led is the pilot channel.

### Revenue milestones, gross flat-fee revenue only
Audits needed = milestone / $899, rounded up.
- $100: 1 audit, revenue $899. First paid audit clears $100, no meaningful validation.
- $1,000: 2 audits, $1,798. Or 1 audit plus success fee.
- $10,000: 12 audits, $10,788. At 7 to 10 hr each, 84 to 120 reviewer hours.
- $100,000: 112 audits, $100,688. At 7 to 10 hr each, 784 to 1,120 reviewer hours, roughly 0.4 to 0.6 of a 1,880-hour work year for delivery alone, before selling/admin.
Pace: $100K in 12 months needs 9 to 10 audits/month. $100K in 90 days needs 38 audits/month, 266 to 380 delivery hours/month, not solo-feasible at quality. Any $100K claim must state timeframe and staffing.
With expected success fee upside assumption: validated collected recovery $1,800 median, success fee 20% above $2,000 equals $0 at that median. Success fee only matters in tail cases. Example collected $6,000: success fee 20% x ($6,000-$2,000)=$800, total revenue $1,699, audits to $100K falls to 59. Do not base plan on tail.

### Recovery needed to justify fee to client
Client ROI hurdle assumption: collected recovery at least 2x flat fee to feel clearly worth it, $1,798. At 1x, $899, client breaks even on fee but spent internal time, weak referral.
As percent of annual AP spend, collected leakage needed for 2x:
- $400K AP: $1,798 / $400,000 = 0.45%
- $600K AP: 0.30%
- $1M AP: 0.18%
- $2.5M AP: 0.07%
Pure contingency comparison: to earn $899 at 25% of collected, need $3,596 collected. At 50% tax-recovery style, need $1,798 collected, client keeps half, harder sell for supplier credits.
Sensitivity, collected recovery at leakage rates, $600K AP:
- 0.10% = $600 collected, below fee, unhappy client risk
- 0.25% = $1,500, 1.7x fee, acceptable if effort low
- 0.50% = $3,000, 3.3x fee, strong referral case
- 1.00% = $6,000, 6.7x fee, excellent, do not promise
Unknown: actual Ontario SMB leakage distribution. Pilot must measure median, not average driven by one outlier.

### Sensitivity table, contribution per audit partner-led
Rows hours, columns flat fee. Referral 20%, reviewer $35/hr, direct 4%, selling $40.
- Fee $699, 7 hr: $699-$140-$245-$28-$40=$246. 10 hr: $141. 13 hr: $36.
- Fee $899, 7 hr: $398. 10 hr: $293. 13 hr: $188.
- Fee $1,199, 7 hr: $626. 10 hr: $521. 13 hr: $416.
Higher fee helps margin, hurts close rate and recovery hurdle: 2x at $1,199 needs $2,398 collected, 0.40% of $600K AP. Pilot at $899, raise only if close rate and recovery prove demand.

## 9. Pilot design and stop criteria

Time box: 6 weeks, secondary to AVA, capped founder time assumption 6 hr/week selling plus delivery only on paid audits.
Pilot size: 3 bookkeeper/accountant partners approached through warm intros, 20 qualified owner conversations, target 5 paid audits.
Qualified means AP spend, supplier count, bookkeeper, and statement availability confirmed before pitch.

Continue criteria, all measured:
- At least 5 paid audits in 6 weeks, or at least 3 paid plus 2 signed with deposit.
- Partner-led close rate at least 25% of qualified partner introductions.
- Median validated recoverable amount at least $1,798, 2x fee, with at least 60% of audits finding at least $899 validated.
- Median delivery hours at or below 10, trending to 7, no audit above 13 without scope change fee.
- At least 2 clients/bookkeepers willing to be reference or refer another business.
- Zero privacy incidents, zero supplier-contact complaints, refund requests under 10% of paid audits.

Kill criteria, any one:
- Fewer than 2 paid audits after 20 qualified conversations or 6 weeks.
- Median validated recovery below $899, or recovery concentrated in one outlier with median near zero.
- Median hours above 13, or data cleanup dominates because records are not audit-ready.
- Bookkeepers consistently block or say statement rec already included and performed, in at least 70% of partner conversations.
- Clients refuse upfront flat fee and demand pure contingency at small AP volumes.
- Supplier collection rate below 40% of validated amount within 90 days, making findings theoretical.

Pivot criteria:
- Findings are mostly HST ITC documentation: pivot to bookkeeper-partner ITC documentation review, with CPA boundary review, compare against Input Recovery 50% managed model.
- Findings are mostly price variance in one industry: pivot to industry-specific price-list audit, e.g. restaurant food cost or contractor materials, subscription only if repeat leakage proven.
- Demand exists but hours too high: productize intake/matching with existing tools, Dext statement workflow setup plus exception review, charge setup plus monthly exception review. Do not build software before manual demand proven.

## 10. Verified versus unknown summary

Verified from official sources checked Dec 25, 2026:
- Software pricing and documented controls in sections 3 and 4, with currency labels and unknowns stated.
- Dext supplier statement reconciliation and duplicate rules documented. Xero duplicate/credit rules documented. ApprovalMax duplicate/PO/credit workflows documented. Ramp Ontario availability documented. BILL Canada limits documented.
- PRGX Ontario presence and enterprise contingency positioning. apexanalytix contingency. Input Recovery 50% managed tax recovery.
- CPB bookkeeper competency in vendor reconciliation/statement verification.
- Ontario small business count, CRA ITC documentation/claim/retention rules, PIPEDA Ontario position.

Unknown:
- Ontario SMB leakage rate, median recoverable dollars, collection rate, invoice volume by sector, bookkeeper engagement inclusion of statement rec, specialist minimum AP spend and contingency percentages except Input Recovery, several vendor prices/currencies listed as U, client willingness to pay $899 upfront, partner referral willingness, close rate, delivery hours in real messy data.

## 11. Final recommendation

**Narrow pilot only, partner-led, flat fee, hard stop. Kill broad invoice audit and pure contingency for small business.**
Strongest reason to pilot: documented gap in cross-source statement/credit/price/ITC review for businesses not using Dext statement workflow or not working exceptions, with math that works at $899 if partner acquisition and 7 to 10 hours hold.
Strongest reason to kill after pilot if metrics miss: incumbents are cheap, trusted, and already inside the ledger, and recovery dollars at small scale may simply be too small to fund human review plus acquisition.
AVA remains primary. This pilot should not consume AVA rehearsal time, should not build code, and should stop on schedule if criteria are not met.

## Sources
Exact official URLs are inline beside claims above. Key sources:
- Dext https://dext.com/ca/business/product/dext-payments/pricing-detail https://help.dext.com/en/articles/183198-how-to-upload-and-manage-supplier-statements
- QuickBooks Canada https://quickbooks.intuit.com/ca/pricing/?cid=businesswars
- Xero Canada https://www.xero.com/ca/pricing-plans/ https://central.xero.com/0/article/Review-duplicate-bills-or-credit-notes-US
- FreshBooks Canada https://www.freshbooks.com/en-ca/pricing
- Sage Canada https://www.sage.com/en-ca/cp/small-business-accounting-solutions/ https://www.sage.com/en-ca/products/sage-50/pricing/
- Plooto https://www.plooto.com/pricing https://www.plooto.com/solutions/small-businesses
- ApprovalMax https://approvalmax.com/pricing/approvalmax-for-xero
- Stampli https://www.stampli.com/pricing/ https://www.stampli.com/blog/accounts-payable/ap-duplication/
- Vic.ai https://www.vic.ai/frequently-asked-questions
- Ramp Canada https://ramp.com/en-ca/pricing
- BILL https://www.bill.com/product/pricing
- PRGX https://www.prgx.com/accounts-payable-recovery-audit-services/ https://www.prgx.com/contact/canada/
- apexanalytix https://www.apexanalytix.com/solutions/audit-recovery/
- Input Recovery https://inputrecovery.com/pricing
- CPB Canada https://cpbcan.ca/wp-content/uploads/2025/11/2024-Updated-Bookkeeping-Competencies-Checklist-1.pdf
- ISED https://ised-isde.canada.ca/site/sme-research-statistics/en/key-small-business-statistics/key-small-business-statistics-2025
- CRA ITC https://www.canada.ca/en/revenue-agency/services/forms-publications/publications/news118/news118-excise-gst-hst-news-no-118.html
- OPC PIPEDA https://www.priv.gc.ca/en/privacy-topics/privacy-laws-in-canada/the-personal-information-protection-and-electronic-documents-act-pipeda/pipeda_brief
