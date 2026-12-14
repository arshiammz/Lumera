# Shallows — Implementation and test notes (Phase 3)

**Historical Phase 3 development record.** Current hardening, tests and synthetic hold-out results are in `deep-final-verification.md` and `shallows-holdout-evaluation.md`.

## Scope and decision record

Implemented the official two-positional-argument CLI and independent adapters for every supplied source type. Kept the frozen Phase 2 reference unchanged. A deterministic baseline using local OCR and explicit semantic rules was chosen over a generative model because the exact monetary, date and identity fields can be checked with code. There is no model download or external service at runtime. The implementation is a first working version, not a general document-understanding service. The full persistent temporal store, query-time eligibility, complete conflict graph, evidence lineage, replay and the one-page Deep Water design are not claimed here.

The parser reads source files directly. The evaluator alone reads `shore-facts.csv` and the optional aggregate reference. No file name, expected invoice amount, known batch count, known date or source-row index is used as a lookup for facts. Domain-specific patterns are intentionally visible and auditable; their development was informed by the supplied set, so the supplied-set score is in-sample, not a measure of hidden-set performance.

## Actual execution results

Development runtime: Debian 13, Python 3.13.5, Tesseract 5.5.0, Poppler 25.06.0, Pillow 12.3.0, openpyxl 3.1.5, pytest 9.0.2. The original source SHA-256 reference audit was rerun and passed. A separate virtual environment with only the required installed packages copied from the local environment was used for the final tests and two full CLI runs. The attempted offline fresh package installation failed because the packages were not in the wheel/uv cache. No Python 3.12 installation, Ubuntu 24.04 environment or Docker daemon was available. Therefore the official clean-target installation/run gate remains **unverified**. The provided Dockerfile is a reproducibility recipe, not evidence that the official environment has been tested. Before final submission, execute it on Ubuntu 24.04/Python 3.12 and run the original data end-to-end.

| Source | Reference | Emitted | Exact occurrence matches |
|---|---:|---:|---:|
| ERP packing CSV | 123 | 123 | 123 |
| Packaging XLSX | 72 | 72 | 72 |
| October invoice JPG | 28 | 28 | 28 |
| November invoice JPG | 28 | 28 | 28 |
| Maintenance PDF | 49 | 49 | 48 |
| Shift leads TXT | 96 | 96 | 95 |
| **Total** | **396** | **396** | **394** |

- File coverage: six read, zero refused on the supplied data; six summary rows, correct counts, 402 total data rows. All 396 assertion rows passed the contract validation and structural source-locator check.
- Exact nine-field occurrence match precision and recall: 394/396 = 99.49%. F1 equals the same value because denominators match. `source_place` wording is not part of this equality score; its structural checks do not prove semantic citation accuracy. Numeric representations are compared as Decimal; the other eight matched fields are exact. No independent second human annotation or hidden-set evaluation has been performed.
- ERP: 112 quantity records, five duplicate occurrences, 107 eligible distinct records, 1,521,652 L deduplicated versus 1,581,315.5 L raw. All 27 week × line × SKU reference totals match exactly. These are posted quantities, not physically timestamped production.
- Both invoice totals, energy quantities and demand readings match the reference; actual/estimated/remote distinction and bill period preserved. All 26 supplier prices match, including the merged price and unapproved updates.
- The two sequential full runs in the isolated local environment took 22.50 s and 22.29 s wall clock (not a benchmark on the target OS) and produced byte-identical CSVs. The recorded result is `shallows-results.csv`; the detailed comparison is `shallows-evaluation.json`.
- Test suite: 31 parameterized tests passed in 0.13 s in the separate environment (0.22 s in the original environment). The tests generate synthetic changed values and layouts; they do not prove broad generalization.

## Two intentional differences from the frozen reference

1. Maintenance page 2 states October electricity consumption of 368,659 kWh but does not state a meter ID. The program emits `electricity.total_consumption`; the reference emits `electricity.meter.el-7730-1182.total_consumption`. Keep the broader scope until an explicit meter/document relation is supported. The value, unit, period, status, author and source date agree.
2. The chat message “Good” follows the all-products cover instruction. The program emits `inventory.cover_policy.acknowledgement`; the reference uses `inventory.cover_policy.owner_endorsement`. The CLI is given only `data/`, not the brief containing staff roles. Do not assert the role from the chat alone. The content, author and dates agree.

Both differences are counted as mismatches, not hidden by changing the gold or relaxing the evaluator.

## What the tests check

`tests/test_ingestion.py` covers date variants, ambiguous numeric strings, reordered headers and four CSV delimiters, legitimate similar batches, repeated normalized occurrences, changed identity conflicts, invalid/missing packing fields, merged versus actually missing prices, unsigned notices, invoices with changed amounts and mixed read types, inconsistent charges/meter deltas/payment periods/read codes, a changed maintenance order and measurement, chat correction and relative dates, verbatim fallback, unsupported/invalid file isolation, the ten-column file summary contract, byte-identical repeated CLI outputs at pipeline level, and invalid intervals. The real six-file CLI run exercises image rotation, both PDF pages, OCR and the source-specific adapters end-to-end. Golden evaluation separately checks the supplied source comparison and weekly aggregates.

## What happens to unreadable inputs

The pipeline stages an entire file's facts before adding them to the batch. A structural parse or material validation failure produces only its `refused` summary (value `0`, reason code and detail in `source_place`) and a warning on stderr. Other files continue. Unknown encodings/layouts, unsupported extensions, impossible dates, ambiguous grouping, missing contract prices and inconsistent bill arithmetic are not guessed. Unexpected adapter exceptions are isolated and labeled `PROCESSING_ERROR` rather than silently ignored. A successful file can still contain an explicitly reported unknown or a verbatim attributed chat statement. A raw fallback is not a normalized fact and is excluded from automatic decisions in the future query layer. Output is written via a temporary file then atomically replaced; fatal path/export failures return nonzero.

## Observed failure analysis and remaining risks

- Initial OCR recognized only 25 invoice facts in the rotated November photo. Bicubic deskew variants recovered the missing customer/contact/support fields; the correct numerical values came from OCR and arithmetic checks, never reference substitution.
- An early lower-resolution scan reading produced `49°C` instead of `4.9°C` and a table separator caused refusal. Higher-resolution OCR plus bounded structural normalization recovered the source reading and all six work orders. The engine cannot guarantee all future decimal points/handwriting are read correctly; OCR consensus/confidence and a review path are important next improvements.
- Maintenance and chat grammars recognize domain-specific wording; novel phrasings and partial clause coverage can be missed. A file marked read does not prove complete semantic understanding. Unknown formats must be refused; unsupported text inside a recognized chat can be retained as an attributed, unverified verbatim fallback. Source-locator semantic correctness still requires human review.
- No broad signed amendment parser, foreign-currency/US-style ambiguous date support, generalized supplier invoice grammar, or full cross-document deduplication has been established. A role registry and independently supported meter mapping are not present in the CLI input.
- Basic conflicts are projected for the whole supplied batch, and name resolution may consult later messages in the same file. Phase 4/6 must preserve assertion history and prevent future information from entering historical queries/replay. No as-of answer claims are made here.
- OCR and rule patterns were iteratively tuned on the provided sources; hidden evaluation may differ. The reference itself was AI-assisted and not independently double-annotated.

## Next checkpoint

Phase 4: persist immutable assertions and source hashes, model evidence relationships, distinguish valid time from knowledge time, handle cross-file identity, correction, corroboration and conflict, and implement evidence-aware as-of queries/abstention. Revalidate the Shallows contract after those changes and run the official clean environment before submission.

## Phase 5 historical regression update

At that checkpoint, the five additional defect classes, 13 new tests, 6-file metamorphic run, 11-file adverse/control run, actual truncated report refusal, and fresh memory/critical field evaluation were documented in `deep-evaluation-report.md`. The 78/78 result is historical, not the current suite. Clean official target execution remained blocked.

## Final delivery update (current)

The current 96-test suite and original six-file CLI were rerun locally under a seccomp filter that denied socket creation and connection calls. Two final outputs are byte-identical to each other; the current output differs from the older archived CSV only in OCR locator text and normalized work-order OCR text. The supplied-set exact score remains 394/396, with both scope mismatches counted. A separate 68-assertion synthetic hold-out, 1,000 label permutations, opaque-filename test, static reference audit and gold-canary test are documented in `shallows-holdout-evaluation.md`. The official Ubuntu 24.04 / Python 3.12 target run and full AI transcripts remain open.

## Docker target attempt update — 14 December 2026

The candidate ran `verify_target.sh` on macOS with Docker Desktop 4.51.0 / Docker Engine 28.5.2 (`linux/arm64`). Docker was available, but BuildKit failed before executing the Dockerfile: the Docker Hub manifest request for `ubuntu:24.04` returned HTTP 403. No container OS/Python check, pytest run, original-data ingestion, reference audit or synthetic evaluation ran in this attempt. The Docker target remains **NOT VERIFIED**. The exact `build.log`, host metadata and retry procedure are in `deep-final-evidence/docker-target-attempt-2026-12-14/`.
