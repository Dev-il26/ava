# AVA | Supplier invoice & credit review
**FICTIONAL SAMPLE — not a client audit, payment request or evidence of actual losses.**  
Supplier: FICT-SUP-01 · Review period: December 1–25, 2026 · All amounts CAD.

## What needs attention
We reviewed 25 fictional invoices against the available purchase orders, receiving records, supplier statement, accounts-payable postings and payment/credit allocations. In this example, the supplier statement shows a **$95 credit**, while the AP ledger shows a **$30 credit**. The **$65 difference** is explained below. Neither balance is money recovered.

| Priority | Finding | Amount | Evidence | Recommended next action |
|---|---|---:|---|---|
| High | Two distinct payment references for one invoice, supported by fictional supplier receipts | $100 | I18, P18/P18B, TX18/TX18B, SP18/SP18B, L18/L18B | Verify both actual bank settlements before requesting a refund or credit. |
| High | Duplicate invoice posting, only one payment reference | $100 | I16, A16/A16-D, P16/SP16 | Bookkeeper to review and reverse duplicate posting if appropriate. Not evidence of two payments. |
| High | Statement debit without an invoice or AP entry | $55 | SI-X / X-55 | Ask supplier for supporting invoice; do not approve the charge without evidence. |
| Review | Issued supplier credit missing in AP | $20 | CN13, SCN13; AP ledger | Bookkeeper to check whether credit should be recorded. |
| Review | Recorded credit not allocated | $30 | CN14, SCN14, AC14; allocation ledger | Confirm outstanding balance and agree authorized allocation. |
| Review | Approved return credit not issued in sample | $25 | RET12, I12; credit list, due Dec 20 | Request credit note after confirming return and terms. |
| Review | Invoice price exceeds agreed price | $10 | I04, PO04 | Check agreed pricing and request correction if applicable. |
| Review | Quantity billed exceeds received | $20 | I07, PO07, R07 | Confirm receipt discrepancy before requesting correction. |
| Review | Freight charge not supported by agreed terms | $15 | I10, PO10 | Verify shipping terms before disputing charge. |

**Routine checks, no correction proposed:** $10 credit CN15 was applied (SCN15, AC15, LC15). P19 and P19-copy share the same $100 payment reference TX19, one supplier receipt SP19 and allocation L19; this is a duplicate export row, not evidence of another payment.

## Reconciliation
| Record | Calculation | Closing credit |
|---|---|---:|
| Supplier statement | $2,580 debits − $2,675 credits/payments | $95 |
| Accounts payable | $2,585 net posted charges − $2,615 posted payments | $30 |

In signed-balance terms: −$95 − (−$30) = −$65. Reconciliation items: +$55 unsupported statement-only debit, −$20 supplier credit missing from AP, −$100 duplicate AP posting = −$65. These overlap with the findings above. Do **not** add them or add all findings together as recoverable dollars.

## Suggested supplier message (draft for client review only)
Could you please send a copy of statement invoice X-55, confirm the credit status of return RET12, and clarify the price, receiving and freight discrepancies on I04, I07 and I10? We are also checking the allocations on CN13/CN14 and the two payment references for I18. Please confirm your records so we can reconcile the account.

## Review limits
The input was a fixed, normalized, entirely fabricated source pack, not original PDFs, bank evidence or a live ledger. Evidence references identify sample rows; all findings require human verification before any real correction, payment, supplier communication or accounting entry. HST/tax **not checked**. No assurance, tax advice, measured savings or recovery claim. No real customer record or timing test. The review covers only supplied records; no completeness guarantee.
