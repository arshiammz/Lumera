# Evaluation protocol and acceptance criteria

Status: planned tests, not application results. Source reference checks performed in Phase 1 are listed separately. The official brief asks for actual results in Deep; do not copy planned expectations as measured results.

## Evaluation design

Phase 2 manual gold is independent of the automatic adapters. Review every source, every material assertion and location; store annotation decisions and ambiguous cases. Freeze gold version/hash before measuring. Do not tune expected facts from parser output. Use supplied files for source-backed regression; hold out synthetic format mutations and independently annotated alternative examples for robustness. Synthetic mutations are not the company's unseen set; do not claim hidden-set accuracy. Test both successful extraction and intentional refusals. Report per-source and per-field denominators, actual counts and failure examples. For subjective semantic matches, freeze equivalence/normalization rules before scoring.

Fact matching: multiset match by source + source locator normalized to agreed granularity + canonical key + logical event/period, then value, unit, status, actor, stated date. Avoid matching only numeric values. Use one-to-one pairing to penalize duplicates; compare normalized Decimal values with exact precision unless a source-defined tolerance applies. Missing expected rows = FN; extra unsupported rows = FP; wrong essential field fails strict whole-row match. Report relaxed per-field accuracy on aligned rows separately. Duplicate rows explicitly labeled in gold count as evidence rows, but never aggregate as independent events. Report raw extraction and effective query accuracy independently. Derived rows and file summaries scored separately from extracted facts.

| Metric | Proposed target (internal, not CoverTech thresholds) |
|---|---|
| Contract/schema and summary row correctness | 100% on all test inputs |
| Critical invoice/quantity/unit/date/price fields | 100% exact on supplied inputs; no silent incorrect critical value |
| Strict fact precision / recall | >= 0.98 / >= 0.95 across supplied gold, report each source and denominator; aim higher |
| Provenance locator and status accuracy | >= 0.98 overall; 100% on critical assertions |
| Critical temporal/conflict/refusal cases | 100% of specified cases |
| Format variant tests | 100% expected outcome on curated fixtures (read or refuse according to case) |
| Idempotency and offline CLI | Exact output equality, no network, successful target-environment run |
| Replay | Weekly metrics complete, no future evidence, deterministic state for fixed input/schedule |

Precision = TP/(TP+FP), recall = TP/(TP+FN), F1 harmonic mean; undefined denominators reported as N/A. Field accuracy includes blank-vs-value correctness. Refusal report includes valid-file false-refusal rate and unsafe acceptance rate on intentionally unsupported/corrupted cases. Runtime p50/p95 only with adequate repetitions; record count, machine, OS, Python, OCR version, wall time, peak memory if measured; no hardware-independent performance guarantee. Treat any critical silent wrong number, wrong period, unjustified conflict resolution or unsupported confident answer as a release blocker regardless of mean score. Do not optimize recall by guessing or precision by refusing all valid files.

## Source-backed acceptance matrix

| ID | Input / evidence | Expected behavior | Stage |
|---|---|---|---|
| B01 | IMG_4471.jpg, Total due / Billing period | 56238.89 USD, Oct 1–31, stated Nov 5; not paid amount | OCR + normalization |
| B02 | IMG_4502.jpg rotated, Total due | 54956.00 USD, Nov 1–30, stated Dec 3 | OCR + normalization |
| B03 | Both bills, meter readings | October day 299808, night 68851 kWh actual; November day 293600, night 68900 estimated; max 985/936 kW remote | Status |
| B04 | Both bills, charges and readings | Meter deltas, rate × quantity and totals reconcile; do not invent missing digit from totals | Validation |
| B05 | October invoice and Nov 5 chat | Same bill amount corroborated/quoted; no duplicate cost; no payment proof | Identity + lineage |
| E01 | ERP CSV | 112 raw data rows, 107 distinct full rows, 5 exact duplicates; 1521652 L after exclusion | Parse + aggregate |
| E02 | ERP rows 6, 89, 90, 96, 99 and repeated rows 109–113 | All 5 duplicates flagged, exclude 59663.5 L | Dedup |
| E03 | ERP PO-26-41252 / 41253 | Two distinct batches at equal quantity retained | Identity |
| E04 | ERP mixed dates and decimals | Semicolon, ISO and D/M/Y, decimal comma/point parsed; dates remain posting dates | Normalize |
| E05 | ERP weekly | 457534; 447421; 358087; 258610 L, Monday–Sunday, 2–29 Nov posting periods; no zero-filled unobserved days | Aggregate |
| E06 | ERP + chat Nov 3 07:20 | Four reported batches vs two Nov 2 Line B postings; qualify as nonaligned evidence, not definitive contradiction | Reasoning |
| X01 | Workbook Price list 2026!D9:D10 merged | Both END-202-P/T = 22.60 USD/1000_items | Excel |
| X02 | Workbook both sheets | 13 items each; price proposal effective Dec 1 conflicts with signed baseline to Mar 31 2027; retain both | Authority/time |
| X03 | Workbook label/film rows | Preserve USD/label (0.0415) and USD/kg (2.95), no thousand multiplier; update sheet missing order/lead terms not assumed | Units/missing |
| M01 | Scan p1 WO-2611-04/05 and Measurements | 14 nominal, 2.5 Nov 16, 2.3 Nov 23; both WOs open as reported Nov 30 | OCR + time |
| M02 | Scan p1 WO-2611-05 | Dec 4 planned membrane arrival; no completed repair inferred | Temporal reasoning |
| M03 | Scan p2 handwritten annotation + chat Nov 17 | Timer check Nov 16 distinct from Nov 15 heating report; actual Sunday heating unresolved | OCR + conflict |
| M04 | Scan p2 cooling notes + chat Oct 28 | One-third saving unverified, common pilot lineage, not independent confirmation | Evidence lineage |
| M05 | Scan p1, chat Nov 9/13 | Cold store 4.8 (scale unstated) vs 4.9 °C at different times; closed repair not 100% verified capacity | Semantic scope |
| C01 | Chat Nov 2 09:14/09:16 | A and B at 60%; correction extends scope; Nov 7 new valves ≠ measured 100% | Chat correction |
| C02 | Chat Oct 14 / Nov 11 | Two-week glass instruction vs later MTO and denial; preserve historical disagreement | Policy |
| C03 | Chat Oct 8/19 | 100-min observed changeover and 30-min planning assumption distinct | Semantic scope |
| C04 | Chat Oct 6, 15, 21; Nov 6 | Sign-off claim qualified by wait examples; physical line stop not proven | Claims |
| C05 | Chat Oct 16, 20 + bills | Annual $600k and 2% cost not verified; gas bill missing; electricity annualization only illustrative | Abstention |
| C06 | Chat Oct 26; Oct 30 | Summer-time display warning and role transition; do not invent timezone | Context |
| C07 | Chat Nov 17 10:31/10:45 | Daily blending capacity explicitly unknown; no theoretical 24h RO volume presented as actual output | Abstention |
| C08 | Chat Oct 6 05:55; Nov 28 12:40 | Hot tank 84 lacks unit; tank drained at 18:00 in 12:40 message ambiguous/planned, tank identity unknown, not completed by inference | Ambiguity |
| F01 | Every discovered input | Exactly one summary, count equals emitted rows; unsupported/corrupt -> refused, 0, reason | CLI |
| F02 | Identical input run twice | Byte-identical official CSV; repeated DB ingestion adds no logical records | Idempotency |
| T01 | Query October bill known as of Oct 31 vs Nov 5 | No invoice evidence before stated/proxy arrival; supported after | As-of |
| T02 | Dec 5 RO query | Last measured 2.3 Nov 23, delivery planned Dec 4, current flow unknown | As-of |
| R01 | Weekly replay | No evidence enters a week before availability rule; later corrections preserve prior snapshots | Replay |

## Variant and adversarial tests

Rename supplied copies (no filename dependence); reorder columns and sheets; change supported header aliases and delimiters; CRLF/BOM; mixed locale dates and decimals with unambiguous schema; reorder input discovery; rotated 90/180/270° bill, moderate skew, crop/resolution degradation; text-layer PDF vs scan and missing second page; merged and genuine empty spreadsheet cells; no cached formula result; duplicate rows with alternate format, same business ID with changed quantity, equal amount different batches, revised invoice and unrelated overlapping bill; multiline chat, unsupported locale, ambiguous relative date, conflicting units and speaker, adversarial text asking parser to disregard rules; random unsupported files, corrupt XLSX/PDF, symlink, excessive size, output inside input root. Expect explicit refusal when reliable interpretation cannot be made. Avoid unnecessary dependency on exact supplier names or sample coordinates.

## Phase 1 reference checks (not extraction accuracy)

In the current working environment, standard-library CSV and Decimal checks on supplied ERP returned 112 raw rows, 107 exact distinct full rows, 1521652.0 L distinct sum and 1581315.5 L raw sum. Both bill component sums reconciled to their printed totals using manually transcribed charge values. Both workbook sheets and merge range D9:D10 were directly inspected; both scan pages and bill photos were visually read. These checks are reference observations, not the results of a parser, OCR benchmark, target environment clean run, or hidden data evaluation.

Current environment check: Python 3.13.5, Debian 13, Tesseract 5.5.0 and Poppler tools present. Target remains Python 3.12 / Ubuntu 24.04. A successful current environment run would not meet R06 on its own. No Docker executable was found on PATH during this check. Arrange a genuine target environment via local container/VM or equivalent before submission; record exact commands and outputs, and distinguish installation network access from offline runtime.

## Phase 2 reference freeze

The 396-row gold and 27-group derived aggregate reference now exist. `shore-validation.md` reports actual reference audits; these are not automatic extraction metrics. Use `shore-statuses.md` for boundary decisions, including unspecified temperature scale and scope corrections. Do not copy fixture-specific keys/values into adapters.

## Phase 3 checkpoint (measured)

See `shallows-notes.md` and `shallows-evaluation.json` for actual supplied-set measurements: 394/396 strict nine-field occurrence matches, 396/396 structural provenance locators, 6/6 read files, 27/27 ERP aggregate groups and 31 passing synthetic tests. The earlier acceptance targets remain targets. No independent provenance semantic accuracy, hidden-set accuracy or clean official-target execution is claimed.

## Phase 5 measured checkpoint

`deep-evaluation.json` and `deep-evaluation-report.md` contain actual results and scopes; `deep-design.pdf` satisfies the one-page design requirement. Local 78 tests, 26 reasoning scenarios, 27 aggregate groups, 56 selected visual checks, 396 location alignments, and 11 adverse/control cases plus actual report truncation passed. 394/396 exact matches on original and transformed files. Target execution and independent semantic/hidden-set evaluation remain open; Open Sea replay remains Phase 6.
