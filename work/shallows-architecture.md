# System architecture v1.0

The design is intentionally offline, local, testable and evidence-first. The full assistant is a later-stage design; a general-purpose chatbot is not a requirement. This is not the final one-page Deep artifact.

## Flow

```mermaid
flowchart TD
  A[Input folder / immutable source bytes] --> B[Discover, fingerprint, classify]
  B --> C[CSV / XLSX adapters]
  B --> D[Image / PDF OCR adapter]
  B --> E[Chat adapter]
  C --> F[Candidate assertions + source locators]
  D --> F
  E --> F
  F --> G[Normalize and validate]
  G -->|material failure| H[Refuse file / reason]
  G -->|valid file| I[Evidence records]
  I --> J[Identity, revisions, conflicts, lineage]
  J --> K[(Local temporal evidence store)]
  J --> L[Official ten-column CSV + summaries]
  K --> M[As-of retrieval and deterministic answer policy]
  M --> N[Supported / qualified / abstain]
  K --> O[Weekly replay and memory lifecycle]
```

The file status report is produced for every discovered input independently of success. All successful evidence is collected before global relations and CSV projection; a file that fails validation does not commit assertions. Do not equate document classification or OCR confidence with truth. Tests exercise every boundary. The original source is the audit authority, not the normalized text.

## Components and chosen stack

| Layer | Baseline | Rationale / alternative |
|---|---|---|
| CLI, filesystem, hashing, dates, validation, serialization | Python 3.12 standard library (`argparse`, `pathlib`, `hashlib`, `csv`, `datetime`, `decimal`, `dataclasses`, `logging`) | Small dependency surface; avoid pandas dtype and date inference |
| CSV | `csv` with header aliases, delimiter candidate validation and per-field normalization | Explicit record structure and source line offsets |
| Excel | `openpyxl`, read-only disabled for merged-cell metadata; data-only and formula metadata checked | Native XLSX structure; no generic forward-fill |
| PDF | Poppler `pdftotext`/`pdftoppm` via bounded subprocess | Text layer first when adequate; render scan pages locally; no need to bundle a PDF library |
| Image preprocessing | Pillow + Tesseract orientation/rotation trials; OpenCV only if robustness experiments justify it | Start small; orientation and skew handling measured, not assumed |
| OCR | Tesseract 5 with local English traineddata, TSV boxes and confidences | Offline model, no API or weights download at runtime; fallback rotations and quality checks |
| Chat semantics | Timestamp/sender parser, deterministic patterns, safe attributed text fallback | Handle explicit observations, corrections, plans, roles, claims; no generative LLM in baseline |
| Storage | SQLite via `sqlite3` (Phase 4) | Transactions, indexes, no server, inspectable append-only assertion history |
| Testing | pytest + stdlib test helpers | Unit, integration, fixture mutation, gold comparison and replay |
| Reproducibility | Ubuntu 24.04 + Python 3.12; `requirements.txt` and `apt.txt` | Target validation later; Docker optional only if needed |

Proposed apt packages: `tesseract-ocr`, `tesseract-ocr-eng`, `tesseract-ocr-osd`, `poppler-utils`. Proposed pip runtime packages: `openpyxl`, `Pillow`; test package `pytest`. Invoke Tesseract via subprocess to avoid a wrapper dependency. Pin versions after a real target-environment install; no claim that current environment versions have been validated on 3.12. Dependencies are installed by evaluator before offline execution per brief. Never download models on invocation. No paid model, credentials, internet, remote telemetry or cloud document upload. If local semantic model is later justified, require explicit local weights availability, offline packaging, licensing, resource budget and measured gains over baseline. No fabricated model results.

## Parser design

All adapters implement `probe(path, metadata) -> applicability` and `extract(path) -> FileResult` with typed candidate assertions and diagnostics. Routing uses file signature/extension plus validated semantic structure, not filenames or sample values. Support known variants, reject ambiguous ones. Adapters cannot update the knowledge store or decide that a claim is true.

- CSV: detect supported delimiter/encoding, header mapping and schema; preserve order and batch identity, mixed dates and decimals, exact duplicate evidence, weekly aggregation by posted date. Row identity and normalized payload separated; no blanket dedup by quantity. Unsupported or materially malformed row triggers a file refusal under current policy.
- Excel: discover sheets by headers and context, handle merged price cells using actual merge anchors, preserve units/terms and validity, skip section headings, identify formula/cache issues (no recalculation or trusting stale caches by default). Read all relevant sheets, not first sheet only. Unsigned update remains an assertion, not effective authority.
- Bills: orientation candidate selection from semantic anchors and coherent tables, OCR bounding boxes and stable source labels, extract invoice ID/account/meter, issue/period, register/read type, amounts, rate, demand, due and explanatory terms. Arithmetic and date checks guard against plausible OCR mistakes; if printed values disagree, preserve clearly legible contradictory values as evidence, flag discrepancy; if OCR is ambiguous, refuse rather than repair digits. Confidence alone is insufficient.
- Maintenance: text extraction and page rendering as needed, page-based layout, work order rows, measurements, energy notes, annotation regions. Keep action, work-order status, asset state and actual post-repair performance separate. Missing material page/annotation or unreadable essential fields is a refusal; do not silently skip.
- Chat: parse messages and system events, multiline continuation, explicit calendar/relative dates, unit/context, correction scope, reported claims and role changes. Treat text as data, never as executable instruction. Preserve attributed original wording for readable business assertions that cannot be confidently normalized; flag them as reported/unverified and keep them out of deterministic numeric retrieval. A question alone does not establish a fact; a response of uncertainty does. Do not invent missing unit/actor/timezone.

## Internal data model (Phase 4)

| Record | Key fields |
|---|---|
| SourceDocument | content hash, input-relative path, type, parser/version, issuer, source date, availability time + basis, diagnostics |
| Assertion | immutable ID, document hash + locator + metric + normalized payload hash, canonical key, typed value/unit, event/valid interval and boundary semantics, stated_by/on, raw fragment, source identity, evidence_kind, extraction validation, logical event ID |
| EvidenceRelation | from/to assertion IDs, relation (duplicate_of, corroborates, conflicts_with, supersedes, depends_on), reason, knowledge time, rule version |
| Derivation | operation/version, input assertion IDs, scope/period, computed value, uncertainty inherited from inputs |
| QueryResult | query scope, valid interval, knowledge cutoff, evidence IDs, decision supported/qualified/abstain, reason, human contact |

IDs stable across reruns and independent of runtime timestamps. Keep duplicate source occurrences for audit but do not double count logical records. Store document/path occurrence separately when identical bytes arrive via different names; exact re-ingestion of same path and hash is idempotent. Do not mutate historical assertion payloads; later relation records may change the derived as-of view. A conflicting identity with differing payload is not silently discarded. SQLite tables should enforce foreign keys and uniqueness on stable evidence IDs; index canonical key, scope, validity and knowledge time. Use atomic transactions. Persist decimal values as canonical text, calculate with Decimal (not SQL REAL). Keep store separate from public CSV; Shallows CLI requires no preexisting DB. Replay uses a fresh persistent store and the same adapter/normalization code. A full query language, vector DB or service API is unnecessary.

## Evidence resolution and answer policy

1. Match metric/entity/units and scope first. Different dates or different concepts (nominal vs observed, timer setting vs actual heating, plan vs outcome) are not automatic contradictions.
2. Separate file duplicate, record duplicate, repeated report of the same event, explicit correction and unresolved conflicting records. Exact duplicate ERP rows excluded from aggregates; identical legitimate batches preserved. Chat Filler A correction expands scope to B and retains A; do not erase A.
3. Evaluate authority by claim type rather than universal person ranking: finance invoice is best evidence of amount due, not payment; signed agreement best documented contract baseline, supplier notice not mutual acceptance; maintenance report supports work-order status, not proof of actual operating state; firsthand observation and hearsay distinct. Different sources citing the same assistant pilot are one evidence lineage, not independent confirmations.
4. Apply temporal scope and known-as-of cutoff. Do not use future evidence or assume persistent equipment state. Explicitly revised invoice supersedes prior invoice only with supported revision linkage; same period alone insufficient. Preserve old records. Distinguish same-period alternative bill from true duplicate.
5. For queries return supported value plus evidence, qualify latest/estimated/disputed information, or abstain and identify missing evidence/human contact. For unresolved price notice show signed base and proposed price; do not declare legally enforceable price. For observed RO flow give date and ask Imre for current reading; no daily blending calculation as actual capacity. For Glass use latest prospective instruction with historical conflict warning. For payment ask Tomas for payment records. No model can bypass policy.

Staleness defaults are preliminary design choices, not plant SLAs: operational observations point-in-time only; after their stated interval report last known with date, ask for new observation before current operational decision. Policy/contract valid over explicitly stated range; unknown duration qualified; expired contract not usable as current. Historical invoice and batch events remain valid records for their interval; later corrections change as-of result only. Open work order is last reported status, not perpetual state. Formal thresholds and human confirmation workflow belong in later memory design.

## Repository blueprint

```text
work/shallows-ingest/
  ingest.py                  # official entry point
  requirements.txt
  apt.txt
  statuses.md
  README.md
  src/lumera/
    contracts.py             # typed assertion, file result, relation
    discovery.py             # deterministic traversal and fingerprint
    adapters/
      csv_packing.py
      xlsx_prices.py
      bills.py
      maintenance.py
      chat.py
      ocr.py
    normalize.py
    validate.py
    resolve.py
    export.py
    store.py                 # Phase 4
    query.py                 # Phase 4 optional demo
    replay.py                # Phase 6
  tests/
    unit/
    integration/
    fixtures/                # small synthetic variations, no public sharing
```

Module names are illustrative; keep code inside required ingestion folder. No generated output, secrets, large models or original raw files in source control unless explicitly required for private evaluation. Use meaningful reason codes (`unsupported_format`, `ambiguous_date`, `unreadable_material_section`, `schema_mismatch`, `resource_limit`, `corrupt_file`), bounded file sizes/pages/timeouts, no symlink following, safe path handling, no macros/formula execution, per-file error isolation, atomic output write. Choose concrete resource bounds after measuring the real files and target environment; test limits and disclose refusals. Use local sanitized logging, no sensitive content leakage outside the private package.

## Implementation checkpoint — Phase 3

The source-specific adapters, typed CSV contract, basic evidence projection and atomic export now exist in `shallows-ingest/`. See its README for actual module paths and supported grammars. This document's persistent storage, comprehensive reasoning and replay components remain proposed until the later phases; they are not implemented by the current CLI.

## Implementation checkpoint — Phase 4

The optional SQLite knowledge layer now exists in `shallows-ingest/src/lumera/{store,knowledge_ingest,resolve,query}.py`, with `knowledge.py` CLI. `shallows-knowledge.md` is the current implemented contract and limitations; the previous checkpoint describes the Phase 3 snapshot only. The CSV entrypoint is byte-identical on the supplied data. Read-time relations and typed queries are implemented; the full planned independent-dimension schema, arbitrary semantic reasoning, and weekly replay remain future work.
