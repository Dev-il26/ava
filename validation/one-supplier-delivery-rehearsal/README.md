# One supplier: 25-invoice fictional delivery rehearsal
Dec 26, 2026, 05:00 ET. **Training data only.** FICT-SUP-01, fixed as-of Dec 25, 2026 23:59 Toronto; opening AP and statement zero. No earlier/later transactions, real people, client data, tax fields, OCR, bank records or actual recovery. Normalized source tables are generated, not authentic invoice PDFs. This fixes only the previous sample's two-supplier and missing-ledger limitations.

## Reproduce
Run `node fixture.js > generated.json` (no dependencies, no network). Exact worker assertion body executed by worker and independently rerun by Baku using V8 on Dec26; 17/17 groups true, 25/25 formula checks. The included generated.json is the actual independent run output. This is a fixed known-answer fixture, not an independent generic ingestion engine, source authenticity check, human time test or production audit service. The supplier uniqueness and routine count groups are fixture construction checks; they do not prove input validation. Invoice arithmetic derives from the same construction formula. Simulated settlement relies on two distinct synthetic supplier receipts, not independent bank evidence.

## Source schema
All amounts integer CAD cents, one supplier. invoices: explicit PO/receipt references, agreed/billed unit (unit/price), qty (ordered/billed), received, billed freight (agreed zero). All approval/receiving explicit; matching invoice/PO/receipt date = day number Dec 2026. AP arrays [posting ID, source ref, signed charge cents], supplier arrays [statement ID, source ref, signed charge cents]; payments [payment ID, invoice ID, cents, settlement reference, method]. allocations [entry ID, payment/AP-credit ID, AP invoice posting or UNALLOCATED, positive amount]. returns [approved return ref, invoice, expected cents, due date]; credits [issued credit ID, invoice, cents]. Invoice/payment/AP/statement dates are invoice date, except P18B/SP18B/L18B Dec19, SI-X Dec24; P19-copy repeats original date/ref; explicit RET12 due Dec20. CN13–15 issued and statement-listed on corresponding dates. Complete issuer credit list assumption; no hidden items.

## Evidence-linked findings (do not aggregate heterogeneous values)
| Finding | Evidence | CAD | Next step |
|---|---|---:|---|
| Price difference | I04, PO04 | 10 | Review agreed price before requesting correction |
| Short receipt | I07, PO07, R07 | 20 | Confirm receiving discrepancy |
| Freight | I10, PO10 | 15 | Verify contract/charge |
| Approved credit not issued | RET12, I12; complete credit list | 25 | Request issuance after review |
| Issued credit absent in AP | CN13, SCN13; AP ledger | 20 | Confirm recognition with bookkeeper |
| Recorded but unapplied | CN14, SCN14, AC14; allocation ledger | 30 | Review and apply if authorized |
| Applied credit, routine | CN15, SCN15, AC15, LC15 | 10 | No issue |
| Duplicate AP posting | I16/A16/A16-D, one P16/SP16 | 100 | Verify/reverse duplicate posting, NOT double payment |
| Distinct synthetic duplicate payments | I18/P18/P18B, TX18/TX18B, SP18/SP18B, L18/L18B | 100 | Verify against actual bank settlement in real case, then approve resolution |
| Duplicate export row only | P19/P19-copy identical TX19, one SP19/L19 | 100 | Check duplicate export; NOT confirmed second payment |
| Statement-only debit | SI-X/X-55, no invoice/AP | 55 | Request supporting invoice; unresolved |
| HST/tax | No tax fields | N/A | NOT CHECKED |

## Reconciliation
Statement debits C$2,580, credits/payments C$2,675 → C$95 credit. AP charges net credit C$2,585 less posted payments C$2,615 → C$30 credit. Statement less AP = −C$65 = +55 statement-only invoice −20 unrecorded credit −100 duplicate AP posting. Balances do not mean cash recovered. Fifteen unaffected invoice rows plus applied credit control; no human time or measured ROI. One normalized source pack does not prove 25 real PDF documents in 90 minutes. Before actual engagement require authorized secure intake, agreed scope, statement, AP and credit-allocation ledger, payment records and PO/receipts as applicable; unsupported fields explicitly NOT CHECKED. No real data, contact, spending or deployment.
