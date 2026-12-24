# Supplier-credit audit: fictional source pack (v0.1)

**Training data only.** No real people, suppliers, invoices, payments or client information. C$ before tax; one line per invoice; all units cases; fixed cutoff 2026-12-24, no transactions after cutoff. 25 distinct supplier invoice documents, 26 AP ledger entries. This is a normalized source exercise, not OCR or an accounting ledger. Payment status is deliberately unknown. Invoice numbers are unique only within each supplier. Treat return authorizations as explicitly approved and due by cutoff; credit notes below are the complete issued-credit list for this fictional cutoff. No other adjustments, partial deliveries or tax/freight exceptions apart from what the source rows show.

**Exercise:** Review invoice pricing against approved order terms, quantity against signed receiving, expected return credits against issued credits, freight against contract terms, and possible duplicate AP entries. Cite source IDs, give amounts, separate evidence-supported discrepancies from potential issues, draft neutral customer-approved queries, and do not infer funds recovered or duplicate payment. Keep raw evidence unchanged. Time all matching, calculations, review and report preparation separately if doing a human benchmark. [Answer report](SUPPLIER_AUDIT_SAMPLE_REPORT.md) should remain unopened while doing the exercise.

## A — Supplier invoices (document line 1)
| Document | Supplier | Invoice number | PO | Billed cases | Unit C$ | Freight C$ | Invoice total C$ |
| --- | --- | --- | --- | --- | --- | --- | --- |
| INV-01 | DEMO-A | DEMO-01 | PO-01 | 13 | 11.63 | 0.00 | 151.19 |
| INV-02 | DEMO-B | DEMO-02 | PO-02 | 40 | 13.25 | 0.00 | 530.00 |
| INV-03 | DEMO-A | DEMO-03 | PO-03 | 19 | 15.09 | 25.00 | 311.71 |
| INV-04 | DEMO-B | DEMO-04 | PO-04 | 22 | 16.82 | 0.00 | 370.04 |
| INV-05 | DEMO-A | DEMO-05 | PO-05 | 25 | 18.55 | 0.00 | 463.75 |
| INV-06 | DEMO-B | DEMO-06 | PO-06 | 28 | 20.28 | 0.00 | 567.84 |
| INV-07 | DEMO-A | DEMO-07 | PO-07 | 20 | 42.50 | 0.00 | 850.00 |
| INV-08 | DEMO-B | DEMO-08 | PO-08 | 13 | 23.74 | 0.00 | 308.62 |
| INV-09 | DEMO-A | DEMO-08 | PO-09 | 16 | 25.47 | 0.00 | 407.52 |
| INV-10 | DEMO-B | DEMO-10 | PO-10 | 19 | 27.20 | 0.00 | 516.80 |
| INV-11 | DEMO-A | DEMO-11 | PO-11 | 22 | 28.93 | 0.00 | 636.46 |
| INV-12 | DEMO-B | DEMO-12 | PO-12 | 25 | 28.00 | 0.00 | 700.00 |
| INV-13 | DEMO-A | DEMO-13 | PO-13 | 28 | 12.39 | 0.00 | 346.92 |
| INV-14 | DEMO-B | DEMO-14 | PO-14 | 10 | 14.12 | 0.00 | 141.20 |
| INV-15 | DEMO-A | DEMO-15 | PO-15 | 13 | 15.85 | 18.00 | 224.05 |
| INV-16 | DEMO-B | DEMO-16 | PO-16 | 16 | 17.58 | 0.00 | 281.28 |
| INV-17 | DEMO-A | DEMO-17 | PO-17 | 19 | 19.31 | 0.00 | 366.89 |
| INV-18 | DEMO-B | DEMO-18 | PO-18 | 22 | 21.04 | 0.00 | 462.88 |
| INV-19 | DEMO-A | DEMO-19 | PO-19 | 25 | 22.77 | 65.00 | 634.25 |
| INV-20 | DEMO-B | DEMO-20 | PO-20 | 28 | 24.50 | 0.00 | 686.00 |
| INV-21 | DEMO-A | DEMO-21 | PO-21 | 10 | 26.23 | 0.00 | 262.30 |
| INV-22 | DEMO-B | DEMO-22 | PO-22 | 13 | 27.96 | 0.00 | 363.48 |
| INV-23 | DEMO-A | DEMO-23 | PO-23 | 16 | 29.69 | 0.00 | 475.04 |
| INV-24 | DEMO-B | DEMO-24 | PO-24 | 10 | 21.46 | 0.00 | 214.60 |
| INV-25 | DEMO-A | DEMO-25 | PO-25 | 22 | 13.15 | 0.00 | 289.30 |

## B — Approved purchase orders and terms (line 1)
| PO | Supplier | Ordered cases | Agreed unit C$ | Authorized freight C$ |
| --- | --- | --- | --- | --- |
| PO-01 | DEMO-A | 13 | 11.63 | 0.00 |
| PO-02 | DEMO-B | 40 | 12.50 | 0.00 |
| PO-03 | DEMO-A | 19 | 15.09 | 25.00 |
| PO-04 | DEMO-B | 22 | 16.82 | 0.00 |
| PO-05 | DEMO-A | 25 | 18.55 | 0.00 |
| PO-06 | DEMO-B | 28 | 20.28 | 0.00 |
| PO-07 | DEMO-A | 20 | 42.50 | 0.00 |
| PO-08 | DEMO-B | 13 | 23.74 | 0.00 |
| PO-09 | DEMO-A | 16 | 25.47 | 0.00 |
| PO-10 | DEMO-B | 19 | 27.20 | 0.00 |
| PO-11 | DEMO-A | 22 | 28.93 | 0.00 |
| PO-12 | DEMO-B | 25 | 28.00 | 0.00 |
| PO-13 | DEMO-A | 28 | 12.39 | 0.00 |
| PO-14 | DEMO-B | 10 | 14.12 | 0.00 |
| PO-15 | DEMO-A | 13 | 15.85 | 18.00 |
| PO-16 | DEMO-B | 16 | 17.58 | 0.00 |
| PO-17 | DEMO-A | 19 | 19.31 | 0.00 |
| PO-18 | DEMO-B | 22 | 21.04 | 0.00 |
| PO-19 | DEMO-A | 25 | 22.77 | 0.00 |
| PO-20 | DEMO-B | 28 | 24.50 | 0.00 |
| PO-21 | DEMO-A | 10 | 26.23 | 0.00 |
| PO-22 | DEMO-B | 13 | 27.96 | 0.00 |
| PO-23 | DEMO-A | 16 | 29.69 | 0.00 |
| PO-24 | DEMO-B | 10 | 21.46 | 0.00 |
| PO-25 | DEMO-A | 22 | 13.15 | 0.00 |

## C — Signed receiving slips (line 1)
| Receiving | PO | Received cases |
| --- | --- | --- |
| GR-01 | PO-01 | 13 |
| GR-02 | PO-02 | 40 |
| GR-03 | PO-03 | 19 |
| GR-04 | PO-04 | 22 |
| GR-05 | PO-05 | 25 |
| GR-06 | PO-06 | 28 |
| GR-07 | PO-07 | 18 |
| GR-08 | PO-08 | 13 |
| GR-09 | PO-09 | 16 |
| GR-10 | PO-10 | 19 |
| GR-11 | PO-11 | 22 |
| GR-12 | PO-12 | 25 |
| GR-13 | PO-13 | 28 |
| GR-14 | PO-14 | 10 |
| GR-15 | PO-15 | 13 |
| GR-16 | PO-16 | 16 |
| GR-17 | PO-17 | 19 |
| GR-18 | PO-18 | 22 |
| GR-19 | PO-19 | 25 |
| GR-20 | PO-20 | 28 |
| GR-21 | PO-21 | 10 |
| GR-22 | PO-22 | 13 |
| GR-23 | PO-23 | 16 |
| GR-24 | PO-24 | 10 |
| GR-25 | PO-25 | 22 |

## D — Approved return authorizations (line 1)
| Return ID | Invoice document | Approved cases | Agreed credit/unit C$ |
| --- | --- | --- | --- |
| RA-05 | INV-05 | 2 | 18.55 |
| RA-12 | INV-12 | 6 | 28.00 |
| RA-18 | INV-18 | 1 | 21.04 |

## E — Issued credit notes (line 1)
| Credit note | Invoice document | Credited cases | Unit C$ | Credit total C$ |
| --- | --- | --- | --- | --- |
| CN-05 | INV-05 | 2 | 18.55 | 37.10 |
| CN-12 | INV-12 | 4 | 28.00 | 112.00 |
| CN-18 | INV-18 | 1 | 21.04 | 21.04 |

## F — AP posting export (payment status not supplied)
| Posting ID | Supplier | Invoice number | Posted amount C$ | Payment status |
| --- | --- | --- | --- | --- |
| AP-01A | DEMO-A | DEMO-01 | 151.19 | Unknown |
| AP-02A | DEMO-B | DEMO-02 | 530.00 | Unknown |
| AP-03A | DEMO-A | DEMO-03 | 311.71 | Unknown |
| AP-04A | DEMO-B | DEMO-04 | 370.04 | Unknown |
| AP-05A | DEMO-A | DEMO-05 | 463.75 | Unknown |
| AP-06A | DEMO-B | DEMO-06 | 567.84 | Unknown |
| AP-07A | DEMO-A | DEMO-07 | 850.00 | Unknown |
| AP-08A | DEMO-B | DEMO-08 | 308.62 | Unknown |
| AP-09A | DEMO-A | DEMO-08 | 407.52 | Unknown |
| AP-10A | DEMO-B | DEMO-10 | 516.80 | Unknown |
| AP-11A | DEMO-A | DEMO-11 | 636.46 | Unknown |
| AP-12A | DEMO-B | DEMO-12 | 700.00 | Unknown |
| AP-13A | DEMO-A | DEMO-13 | 346.92 | Unknown |
| AP-14A | DEMO-B | DEMO-14 | 141.20 | Unknown |
| AP-15A | DEMO-A | DEMO-15 | 224.05 | Unknown |
| AP-16A | DEMO-B | DEMO-16 | 281.28 | Unknown |
| AP-17A | DEMO-A | DEMO-17 | 366.89 | Unknown |
| AP-18A | DEMO-B | DEMO-18 | 462.88 | Unknown |
| AP-19A | DEMO-A | DEMO-19 | 634.25 | Unknown |
| AP-20A | DEMO-B | DEMO-20 | 686.00 | Unknown |
| AP-21A | DEMO-A | DEMO-21 | 262.30 | Unknown |
| AP-22A | DEMO-B | DEMO-22 | 363.48 | Unknown |
| AP-23A | DEMO-A | DEMO-23 | 475.04 | Unknown |
| AP-24A | DEMO-B | DEMO-24 | 214.60 | Unknown |
| AP-24B | DEMO-B | DEMO-24 | 214.60 | Unknown |
| AP-25A | DEMO-A | DEMO-25 | 289.30 | Unknown |

