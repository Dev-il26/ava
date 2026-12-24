# Supplier-credit check — example customer report
**Fictional demonstration, not a real customer, payment claim, financial advice or recovery guarantee.** Evidence cutoff 24 December 2026, all amounts C$ pre-tax. Source: [25-invoice fictional exercise](SUPPLIER_AUDIT_SOURCE_PACK.md).

## Results at a glance
- 25 unique invoice documents reviewed; 26 AP postings; 20 documents without a flagged exception.
- **C$236.00 evidence-supported discrepancies** across four documents. Request review/corrections; no payment or recovery verified.
- **C$214.60 potential duplicate exposure** on one document. Payment status unknown; do not claim it was paid twice or request a credit until verified.
- C$450.60 total flagged exposure, not confirmed savings. The C$100 pilot would not promise this result for actual clients.

| Case | Issue | Evidence and calculation | Amount C$ | Status / proposed next action |
| --- | --- | --- | ---: | --- |
| INV-02 | Unit price | INV-02 line 1: 40 × 13.25; PO-02 line 1: 40 × 12.50; GR-02: 40 received. 40 × (13.25−12.50). | 30.00 | Ask supplier to verify price and correct if agreed. |
| INV-07 | Quantity | INV-07: 20 × 42.50; PO-07: 20 ordered; GR-07: 18 received. 2 × 42.50. | 85.00 | Confirm whether missing two cases were later delivered or adjusted. |
| INV-12 | Return credit | RA-12: approved 6 × 28; CN-12: issued 4 × 28. (6−4) × 28. | 56.00 | Ask for missing two-case credit or adjustment explanation. |
| INV-19 | Freight | INV-19 freight 65; PO-19 authorized freight 0. | 65.00 | Ask supplier to reconcile freight with written terms. |
| INV-24 | Possible duplicate AP entry | INV-24 total 214.60, DEMO-B invoice DEMO-24; AP-24A and AP-24B each posted 214.60. Both payment status unknown. | 214.60 | Customer's bookkeeper should inspect posting/payment history. Potential only. |

**Draft queries for customer approval, not sent:**
- Could you please check invoice DEMO-02 against PO-02? The agreed unit price was C$12.50, while the invoice shows C$13.25 for 40 cases. Please confirm whether a C$30 line adjustment is appropriate.
- For DEMO-07, receiving slip GR-07 lists 18 cases compared with 20 billed. Were two cases delivered later or credited separately? If not, please review the C$85 difference.
- Return RA-12 approves six cases at C$28; credit CN-12 covers four. Could you confirm the status of the remaining C$56?
- PO-19 specifies zero freight, but the invoice includes C$65. Could you confirm the reason or issue an adjustment if appropriate?
- Internal only: Please inspect AP-24A and AP-24B, both for same supplier, invoice number and amount. Verify whether both are distinct legitimate postings, reversals, or duplicate entries; don't assume a duplicate payment.

## Validation receipt
Baku constructed independent normalized source tables and compared the computed list (join by supplier + invoice/PO IDs; integer cents) against the fixed five expected case IDs/types/amounts. Exact comparison PASS 5/5; 20 clean invoice documents not flagged. Matching an invoice number across two different suppliers (DEMO-08) did not produce a duplicate; fully credited approved returns RA-05/RA-18 and authorized freight on PO-03/PO-15 were not flagged. Evidence-supported subtotal 30+85+56+65 = 236; possible duplicate 214.60 separate. Total 450.60. This is a synthetic structured arithmetic fixture with planted cases, NOT a blinded independent audit, OCR test, human timing, customer savings, payment or live deployment. No real records used. C$0.

## Scope of first offer (internal draft)
C$100 for up to 25 invoices, matching approved price/order, receiving, returns/credits and a statement or ledger export. Deliver a human-reviewed, evidence-linked exception sheet and draft queries for customer's review. No account access, sending, payments, collections, tax/accounting advice, guaranteed recovery or automated live integrations. Confirm exact documents, authorization and deadline before engagement. At least two paid pilots and evidence of repeatable value before building software; no outreach without explicit authorization.
