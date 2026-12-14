# Shallows — Offline multimodal ingestion

**Checkpoint:** Final delivery / Open Sea reached. The official Shallows CLI remains unchanged; optional temporal store, expanded evaluation and physical replay are implemented below. This code reads source files, not the Shore annotations. All materials are confidential.

## Run (official interface)

Target: Ubuntu 24.04 with Python 3.12. Install dependencies before the offline run. On that distribution:

```bash
cd work/shallows-ingest
sudo apt-get update
sudo apt-get install -y $(cat apt.txt)
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python ingest.py /absolute/path/to/original/data /absolute/path/to/output.csv
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -q
```

The `data/` directory belongs to the original assessment archive and is not included here. Do not pass the project repository or its `work/` directory as input. Use a distinct output path. `--verbose` gives additional parser diagnostics on stderr. No API credentials, downloads, paid services or online model calls occur during ingestion. Python packages and system OCR binaries must already be installed.

For the **complete target verification**, including OS/Python checks, the 99-test suite, original-data ingestion, reference/provenance/visual audits and the synthetic hold-out with 1,000 label permutations, run:

```bash
bash verify_target.sh /absolute/path/to/original-assessment/data /absolute/path/to/new-empty-output
```

This builds the Ubuntu 24.04 image, then runs every test/ingestion container with `--network none`. The output directory must be new or empty and must be separate from the input directory. It retains all logs and writes `target-summary.json`. Step-by-step instructions for Linux, macOS and Windows/WSL are in `../../DOCKER-VERIFICATION.md`.

**Latest attempt (14 Dec 2026): NOT VERIFIED.** The candidate's macOS Docker Desktop/Engine were available, but BuildKit received HTTP 403 from Docker Hub while resolving the `ubuntu:24.04` manifest. The failure occurred before the Dockerfile ran; no in-container tests or ingestion were executed. See `../../work/deep-final-evidence/docker-target-attempt-2026-12-14/` for the log and retry guidance.

A manual CLI-only Docker run is also possible, but it is **not** the final acceptance check:

```bash
docker build --pull -t lumera-ingest:final .
docker run --rm --network none \
  -v /absolute/path/to/original-assessment/data:/input:ro \
  -v /absolute/path/to/output-dir:/output \
  lumera-ingest:final /input /output/facts.csv
```

## Verify the supplied-set result

From this directory:

```bash
python evaluate.py ../shore-facts.csv ../shallows-results.csv \
  --aggregates ../shore-expected-aggregates.csv
```

For a new run replace `../shallows-results.csv` with your own output. The evaluator is separate from the ingestion program; it reports nine-field occurrence matches, structural source-locator coverage, file summary consistency and posted-volume aggregates. It never feeds expected values into extraction. `../shallows-evaluation.json` is the recorded supplied-set comparison, not a held-out test result.

## Architecture

```text
CLI -> discovery / format routing -> source adapter -> typed assertions
     -> per-file validation / atomic commit -> limited evidence projection
     -> deterministic CSV writer (10 columns + exactly one summary per file)
```

| Module | Responsibility |
|---|---|
| `ingest.py` | Required positional CLI, exit codes, logging |
| `src/lumera/contracts.py` | Fact/Emitter, dates, Decimal, validation, explicit Refusal |
| `src/lumera/pipeline.py` | Discovery, magic bytes, isolation, basic cross-source projection, atomic export |
| `src/lumera/adapters/ocr.py` | Local Tesseract/Poppler calls, hard process-group timeouts, bounded OCR candidate comparison, batch PDF page rendering |
| `src/lumera/adapters/bills.py` | Invoice grammar, meter deltas, read types, charge and period reconciliation |
| `src/lumera/adapters/maintenance.py` | Work-order grammar, measurements, energy notes and dated handwritten evidence |
| `src/lumera/adapters/packing.py` | Header/delimiter discovery, posting date and quantity normalization, duplicate/conflict flags |
| `src/lumera/adapters/prices.py` | Header and terms discovery, explicit merged cells, price basis, unsigned updates |
| `src/lumera/adapters/chat.py` | Timestamp/actor parsing, scoped semantic rules, conservative verbatim fallback |
| `evaluate.py` | Reference comparison and independent grouping of predicted ERP rows |
| `tests/` | Synthetic variant and regression cases; no original filename/value lookup in runtime |

## Data and failure contract

The output is UTF-8 CSV with the exact ordered Shore header. Each supported regular input yields source-attributed assertions and exactly one `file, N, ..., read` summary. A refused file produces no assertion rows and a `file, 0, ..., refused` summary with a reason in `source_place`. Individual refusals do not abort the batch; fatal input-root/output errors return nonzero. Output writes are atomic. Symlinks and the requested output are excluded. Read means that the supported parser completed, not that every human statement is true or every possible semantic claim was understood. Unmapped, timestamped chat statements may be retained verbatim as `chat.unparsed_assertion` with `unverified_claim`; the file summary counts these. Unsupported structural formats are refused. No inferred payment, physical production timestamp, signed contract amendment, or repair completion is created.

## Supported format variations and boundaries

- ERP: UTF-8/BOM, semicolon/comma/tab/pipe, reordered recognized headers, day-first and ISO dates, decimal dot/comma with ambiguous grouped numbers refused. The day-first convention is a documented assumption for slash dates; arbitrary US-style date exports are not guaranteed. Non-litre quantities and unrecognized headers fail closed. Cross-file production identity and split postings are Phase 4 concerns; within-file changes of the same identity are flagged.
- Excel: OOXML `.xlsx`, recognized commercial headings and column labels, actual merged ranges, renamed sheets and shifted headers; USD and recognized price units. Formula prices, missing values, missing agreement metadata and unsupported units are refused. Unsigned notices stay unapproved; no latest-wins overwrite.
- Images: supported local raster encodings, EXIF orientation and a header-recognized orientation, followed by base OCR, one bounded 2-degree deskew candidate and a sparse-layout (`--psm 11`) candidate. Every distinct successfully parsed candidate is compared on meter/bill identity, numeric/unit/scope fields and required invoice identity; disagreements fail closed. Optional customer text is compared when present in both successful readings. Core invoice rows must satisfy dates, units, read-type legend, meter deltas and exact cent arithmetic; optional text may be unavailable. Arbitrary supplier layouts, taxes, multi-invoice pages and non-US number formats are not guaranteed. OCR text such as account numbers can still be wrong despite arithmetic checks.
- PDF: text layer when recognizable; otherwise Poppler renders the required page range in one bounded process and Tesseract OCRs each page locally. Printed page counters and maintenance report sections are validated. Supported maintenance report work-order/measurement vocabulary and energy-note sections, or a supported single-page invoice. Arbitrary report layouts, novel asset/action language, unrecognized measurements and difficult handwriting are not guaranteed. OCR normalization is limited to structural separators and known joined asset labels; it never inserts a guessed numeric digit or decimal point.
- Chat: supported timestamped exports, multiline continuation, membership events and explicit semantic patterns. Unknown wording is not converted into invented typed facts. Context-dependent language, incomplete clause coverage, unrecognized questions and role attribution remain limitations. Name resolution can inspect the complete input chat; a strict as-of replay must restrict context in Phase 4/6.

The official CSV snapshot resolver marks narrow contradictions and links an unscoped chat invoice amount only to a unique matching documented invoice by amount and interval. Persistent memory is provided separately by the knowledge CLI; neither path claims comprehensive conflict resolution. See `../shallows-notes.md` for measured results and blockers.

## Phase 4 knowledge layer (implemented)

The official `ingest.py` path remains the original snapshot CSV interface. `knowledge.py` is an optional separate raw-data-to-SQLite path, with cutoff-scoped resolution and evidence-bearing queries. See `../shallows-knowledge.md` for commands, schedule and actual validation. The bundled `../shallows-knowledge.sqlite` is a private historical proxy scenario, not the current physical plant state. `evaluate_knowledge.py` checks the scenario; `tests/test_knowledge.py` covers synthetic cases. The earlier limitations of the Phase 3 snapshot resolver do not describe the new knowledge path. Causal chat mode rejects out-of-order input and avoids future speaker lookups. No network or new packages are needed for queries. To run `knowledge.py` within the provided Docker image, override its official `ingest.py` entrypoint (target image still unverified).

## Phase 5 reliability checkpoint

`tests/test_reliability.py` adds regressions for changed line/SKU under one posting identity, overlapping ERP exports, blocked evidence in price/bill policies, formulas/currency, output-in-input, printed page counters, OCR candidate disagreement and joined maintenance labels. `tests/test_knowledge.py` now verifies that reviewed corrections require three distinct assertions and an independent third document with matching key/value/unit and effective-date coverage. Snapshot cross-file duplicates are projected conservatively; the causal store still resolves against the visible prefix. `evaluate_reliability.py`, `audit_provenance.py`, `audit_visual.py`, and the `evaluation/` scripts are offline evaluation utilities, never imported by runtime. Current automated suite: **99/99 passed** locally. `verify_target.sh` is a target verification recipe, not evidence that Docker/Ubuntu 24.04 has run.

## Phase 6 — physical replay and retention

`replay.py` runs a fresh physical weekly experiment using the existing adapters and causal store. It streams chat prefixes, appends losslessly archived arrivals, and logs state, runtime, storage and revalidation suggestions. `evaluate_replay.py` checks all three runs against the original data and Phase 4 snapshot. See `../open-memory.md` for exact commands, schedule assumptions and annual projections. `tests/test_replay.py` adds eleven replay regressions. The current suite has 99 tests. No new runtime dependencies; the official CLI signature and CSV schema are unchanged.

## Final release checks

Run `bash verify_target.sh /absolute/path/to/data /absolute/path/to/new-empty-output` on a Docker-enabled host. This builds the specified Ubuntu image, runs with `--network none`, and checks the final test suite, CSV and reference audits. The target remains **not verified** here. See `../deep-final-verification.md`. The independent synthetic hold-out is reproducible with `python evaluation/run_holdout.py --input evaluation/fixtures/input --output-dir evaluation/results --permutations 1000`; see `evaluation/README.md` and `../shallows-holdout-evaluation.md`. The local verification wrapper `verify_local_offline.py` is optional Linux-only test tooling (requires `libseccomp.so.2`), not a runtime dependency. It blocks socket syscalls before executing a Python command and is used only for evidence of a local offline run.


For the exact target-verification procedure and troubleshooting, see [`../../DOCKER-VERIFICATION.md`](../../DOCKER-VERIFICATION.md).
