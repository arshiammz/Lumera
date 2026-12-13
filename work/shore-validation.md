# Shore reference validation and coverage — v1.1

## Scope and method

This is the completed **manual Shore reference set**, assisted by AI. All six original data files were reopened. The two bill images (November rotated for viewing) and both scan pages were visually annotated; ERP values were read directly with the standard-library CSV parser and Decimal, and workbook values/merges directly from the OOXML cell structure. The chat was annotated message by message. No automatic OCR or semantic ingestion output was used as the gold target. The separate audit checks the frozen artifact against the original pack and source-backed anchors. It is not a second independent human annotation, an OCR accuracy measurement, or an unseen-file evaluation.

The uploaded Phase 1 repository ZIP did not contain original inputs. The original take-home ZIP remained available separately. Its six data files and draft spec were byte-identical to the Phase 1 manifest. The two welcome/brief PDF copies used by the earlier manifest had different binary representations; `pdftotext -layout` comparison with the original ZIP produced identical text for both. The manifest now fingerprints original ZIP members, including the two corrected PDF hashes. No source file was altered or included in the repository. This correction makes the reference reproducible from the actual received pack.

## Coverage and granularity

| Source | Assertion rows | What was reviewed |
|---|---:|---|
| `ERP_export_packing_Nov2026.csv` | 123 | 112/112 quantity occurrences, 11 distinct SKU descriptions; ID, unit, posting date and entered-by in each quantity fact |
| `Halvorsen_price_list_2026.xlsx` | 72 | 2/2 sheets; 26 prices, 13 descriptions, 13 minimum orders, 13 lead times, 7 agreement/update terms |
| `IMG_4471.jpg` | 28 | Account/customer/supply, bill identity/period/issue, day/night registers, rates, units, read types, all charges, demand, due and supplier correction instructions |
| `IMG_4502.jpg` | 28 | Same coverage; rotation corrected for inspection, field-specific estimated versus remote read retained |
| `scan_20261130_0912.pdf` | 49 | 2/2 pages, 6/6 work orders including open/closed and actions, all measurements, July job, pilot claim, October energy, handwritten note |
| `shift-leads-group-chat.txt` | 96 | 51/51 events reviewed; 48 events with assertions and 3 nonassertion exclusions detailed below |
| **Total** | **396** | **6/6 sources** |

A row is a material source assertion, not a unique truth. More than one row may refer to a logical event; the output keeps its occurrence provenance. Nonmaterial headings/boilerplate and redundant workbook description repetitions are not independent facts. The gold contains neither derived aggregate rows nor Shallows `file` summaries. The supplemental aggregate CSV is a separate calculation reference and must not be ingested as evidence.

## Numerical cross-checks

### Bills

| Check | October | November |
|---|---:|---:|
| Day register delta (kWh) | 299808 | 293600 |
| Night register delta (kWh) | 68851 | 68900 |
| Total energy (derived kWh) | 368659 | 362500 (estimated) |
| Day + night + standing + demand charges (USD) | 56238.89 | 54956.00 |
| Maximum demand (kW) | 985 | 936 |

All printed charge amounts reconcile with Decimal rate × quantity and cent rounding. Both periods have the stated day count and the due date is 21 days after issue. November starts at October's ending register values. A financially consistent estimated invoice is not an actual meter measurement or proof of payment.

### ERP

112 raw rows; 107 distinct complete records; 5 exact repeat occurrences. Raw volume 1,581,315.5 L; distinct volume 1,521,652 L; duplicate inflation 59,663.5 L (3.92% relative to distinct volume). Each repeat is retained in the gold with `duplicate` status; consumers must filter these rows before summing. The 107 distinct records have 107 distinct production orders and batches; this observation does not establish a universal one-batch/one-posting invariant for new files. Coverage of posting dates is Nov 2–27, with no evidence that the file covers all physical production. Missing dates are not imputed as zero.

| Repeat row | Original row | Production order | Batch | Litres |
|---:|---:|---|---|---:|
| 109 | 6 | PO-26-41204 | B01134 | 19880.5 |
| 110 | 89 | PO-26-41287 | B01689 | 9937.5 |
| 111 | 90 | PO-26-41288 | B01690 | 9937.5 |
| 112 | 96 | PO-26-41294 | B01409 | 9931.5 |
| 113 | 99 | PO-26-41297 | B01437 | 9976.5 |

| Week (Monday start) | Line A (L) | Line B (L) | Total (L) |
|---|---:|---:|---:|
| 2026-11-02 | 179,022.5 | 278,511.5 | 457,534.0 |
| 2026-11-09 | 109,387.0 | 338,034.0 | 447,421.0 |
| 2026-11-16 | 99,444.5 | 258,642.5 | 358,087.0 |
| 2026-11-23 | 99,439.5 | 159,170.5 | 258,610.0 |
| **Total** | **487,293.5** | **1,034,358.5** | **1,521,652.0** |

`shore-expected-aggregates.csv` contains the 27 nonempty week × line × SKU groups, generated from distinct raw rows with Decimal arithmetic. Week bounds are inclusive Monday–Sunday; quantities remain posting-date totals. No absent group is represented as a proven zero.

### Workbook

All 13 items appear in each sheet. Price units are maintained exactly as commercial bases; both END-202-P/T use the D9:D10 merged anchor in the signed sheet. Binary float tails in D7 and update D13 are normalized to the commercial precision (two decimal places except labels, up to four); no rounding of quantities to integer. Minimum-order units are inferred from the corresponding component/price basis; confirm before acting. The December sheet contains no new minimum or lead terms, no customer sign-off, and no document issue date. The signed baseline is not replaced.

| Item | Signed | December notice | Unit |
|---|---:|---:|---|
| CAN-330-B | 96.40 | 106.04 | USD/1000_items |
| CAN-500-B | 121.80 | 133.98 | USD/1000_items |
| END-202-P | 22.60 | 25.31 | USD/1000_items |
| END-202-T | 22.60 | 25.31 | USD/1000_items |
| CRN-26 | 9.85 | 10.64 | USD/1000_items |
| PRE-28-1L | 71.20 | 79.03 | USD/1000_items |
| PRE-28-1G | 71.20 | 79.03 | USD/1000_items |
| PRE-38-15 | 89.50 | 99.35 | USD/1000_items |
| CAP-28 | 11.40 | 12.43 | USD/1000_items |
| LBL-G33 | 0.0415 | 0.0448 | USD/label |
| LBL-P15 | 0.0620 | 0.0670 | USD/label |
| FILM-S | 2.95 | 3.30 | USD/kg |
| BTL-G33 | 248.00 | 270.32 | USD/1000_items |

## Chat coverage ledger

Line numbers include the title and blank line. The counts below are actual emitted rows by source event. Questions are not evidence of their answers. Acknowledgements are retained only when operationally meaningful (Dario's endorsement of the cover instruction); the answer to Nell's blending question is recorded as an explicit unknown. This ledger verifies that all events were considered, not that every possible semantic paraphrase was emitted.

| Source line | Local timestamp | Rows | Disposition |
|---:|---|---:|---|
| 3 | 05/10/2026, 07:31 | 2 | Annotated |
| 4 | 05/10/2026, 09:02 | 3 | Annotated |
| 5 | 05/10/2026, 09:10 | 2 | Annotated |
| 6 | 06/10/2026, 05:55 | 3 | Annotated |
| 7 | 06/10/2026, 15:48 | 2 | Annotated |
| 8 | 07/10/2026, 11:20 | 2 | Annotated |
| 9 | 08/10/2026, 22:14 | 3 | Annotated |
| 10 | 09/10/2026, 10:05 | 2 | Annotated |
| 11 | 12/10/2026, 08:45 | 2 | Annotated |
| 12 | 13/10/2026, 13:50 | 2 | Annotated |
| 13 | 14/10/2026, 07:58 | 2 | Annotated |
| 14 | 14/10/2026, 08:03 | 1 | Annotated |
| 15 | 15/10/2026, 16:22 | 2 | Annotated |
| 16 | 16/10/2026, 09:30 | 1 | Annotated |
| 17 | 16/10/2026, 09:41 | 1 | Annotated |
| 18 | 19/10/2026, 07:40 | 1 | Annotated |
| 19 | 19/10/2026, 07:52 | 1 | Annotated |
| 20 | 20/10/2026, 10:12 | 1 | Annotated |
| 21 | 21/10/2026, 14:35 | 2 | Annotated |
| 22 | 22/10/2026, 06:05 | 1 | Annotated |
| 23 | 26/10/2026, 07:15 | 3 | Annotated |
| 24 | 28/10/2026, 12:00 | 2 | Annotated |
| 25 | 30/10/2026, 15:30 | 3 | Annotated |
| 26 | 30/10/2026, 15:41 | 0 | Farewell only; no operational assertion |
| 27 | 30/10/2026, 16:05 | 1 | Annotated |
| 28 | 30/10/2026, 16:06 | 1 | Annotated |
| 29 | 02/11/2026, 09:14 | 2 | Annotated |
| 30 | 02/11/2026, 09:16 | 3 | Annotated |
| 31 | 02/11/2026, 09:30 | 1 | Annotated |
| 32 | 03/11/2026, 07:20 | 2 | Annotated |
| 33 | 05/11/2026, 11:02 | 2 | Annotated |
| 34 | 06/11/2026, 16:10 | 1 | Annotated |
| 35 | 07/11/2026, 13:30 | 2 | Annotated |
| 36 | 09/11/2026, 07:20 | 2 | Annotated |
| 37 | 09/11/2026, 08:15 | 5 | Annotated |
| 38 | 11/11/2026, 07:55 | 4 | Annotated |
| 39 | 11/11/2026, 08:02 | 0 | Acknowledgement only; no explicit new policy |
| 40 | 12/11/2026, 14:10 | 2 | Annotated |
| 41 | 13/11/2026, 09:00 | 2 | Annotated |
| 42 | 13/11/2026, 16:30 | 3 | Annotated |
| 43 | 17/11/2026, 05:52 | 2 | Annotated |
| 44 | 17/11/2026, 07:30 | 2 | Annotated |
| 45 | 17/11/2026, 10:20 | 3 | Annotated |
| 46 | 17/11/2026, 10:31 | 0 | Question only; explicit unknown response recorded at line 47 |
| 47 | 17/11/2026, 10:45 | 2 | Annotated |
| 48 | 19/11/2026, 15:58 | 2 | Annotated |
| 49 | 23/11/2026, 07:05 | 2 | Annotated |
| 50 | 24/11/2026, 09:40 | 1 | Annotated |
| 51 | 25/11/2026, 11:15 | 2 | Annotated |
| 52 | 27/11/2026, 16:20 | 1 | Annotated |
| 53 | 28/11/2026, 12:40 | 2 | Annotated |

## Actual audit execution

From the repository root, against the original ZIP (or its extracted directory):

```bash
python work/shore-validate-gold.py /path/to/original-pack.zip
```

This standard-library audit verifies the nine input hashes, public CSV contract, every ERP row and aggregate, all workbook pricing/minimum/lead fields, bill anchors and arithmetic, chat event provenance, and scan anchor checks. It is deliberately dataset-specific reference verification; the Shallows parser must generalize and must never import these fixed annotations or expected values.

Environment for this execution: Python 3.13.5 on Linux. No external services used. The required Ubuntu 24.04 / Python 3.12 clean ingestion run remains a later-phase gate.

```text
PASS source integrity: 9/9 original files
PASS schema, dates, status vocabulary, nonempty provenance and source coverage: 396/396 rows, 6/6 sources
PASS ERP: 112/112 source occurrences, 11/11 SKU descriptions, 5 repeats, 107 unique; 27 weekly line/SKU groups; 1521652.0 L
PASS workbook: 26/26 prices, 13/13 descriptions, 13/13 minimum orders, 13/13 lead times, merged-cell provenance and validity
PASS bill anchors: 2 totals, 4 consumption fields, 2 demand fields, 4 register deltas and 8 charge calculations
PASS chat provenance: 96 rows, 48 annotated events, 3 documented nonassertion exclusions
PASS scan anchors: 6/6 work orders, both pages, RO readings, handwritten check and pilot claim
SOURCE COUNTS: {'ERP_export_packing_Nov2026.csv': 123, 'Halvorsen_price_list_2026.xlsx': 72, 'IMG_4471.jpg': 28, 'IMG_4502.jpg': 28, 'scan_20261130_0912.pdf': 49, 'shift-leads-group-chat.txt': 96}
STATUS COUNTS: {'actual': 4, 'conflicted': 6, 'documented': 267, 'duplicate': 5, 'estimated': 5, 'planned': 17, 'remote_read': 2, 'reported': 66, 'unapproved_update': 14, 'unknown': 1, 'unverified_claim': 9}
GOLD SHA256: 31e774a42e4f862100ef8e06167d7f76dbefd95a3fe7b2c1b3760c6bb5b55008
PASS all reference audits; not an automated extraction or independent annotation accuracy score
```

## Limitations and unresolved review items

- This is a manually annotated reference set, not independently adjudicated double annotation. The structured comparisons and anchor checks passing do not imply 100% semantic or OCR accuracy. Reviewers should inspect the source locators, especially free-text scope and validity choices, before using it as a final scoring reference.
- Some source assertions remain unresolved; the `status` vocabulary and spec review preserve these distinctions. No assumption of verified RO repair, valid new prices, paid electricity, true annual cost, measured cooling saving or fully recovered filler/chiller capacity.
- True document arrival times and plant timezone are absent. The manifest proves the supplied bytes, not historical receipt dates. The replay schedule in Phase 1 is a proposed proxy only.
- The original source documents are intentionally kept separate. The audit needs the original pack. The official executable ingestion, unknown-format behavior, target-environment test, unseen-file evaluation, memory/query runtime and replay have not yet been implemented.
- Freeze this version using the SHA-256 above. Changes after human review should be versioned and recorded before evaluating parser output; do not silently tune the reference to match a parser.
