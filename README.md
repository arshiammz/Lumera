# Lumera Drinks | Phase 1 — Requirements & System Design

**Status:** design baseline v1.0; pre-Shore implementation. Confidential hiring material.

This is the working design package, not the final assessment submission. The official depth deliverables, executable ingestion, evaluation and replay are not yet produced. The design is grounded in CoverTech's Welcome and AI Engineer Brief v1.1 (8 December 2026), the six input files and draft fact-store spec v0.3. All design decisions below are proposed engineering choices unless identified as requirements.

## Start here

| File | Purpose |
|---|---|
| `work/shore-requirements.md` | Requirements traceability, scope and release gates |
| `work/shore-fact-contract.md` | External CSV, fact identity, statuses, time and provenance |
| `work/shallows-architecture.md` | Architecture, parser strategy, storage and technology decisions |
| `work/shallows-evaluation-plan.md` | Source-backed acceptance cases, metrics and validation protocol |
| `work/open-replay-design.md` | Preliminary weekly replay and retention policy |
| `work/shore-decisions.md` | Assumptions, decisions, risks and next-phase entry criteria |
| `work/shore-source-manifest.csv` | SHA-256 snapshot of the nine supplied files; not an ingestion output |

## Run status

No application exists at this phase. The eventual command is `cd work/shallows-ingest && python ingest.py INPUT_FOLDER OUTPUT.csv`. Paths are relative to that folder unless absolute. The design package does not include original confidential inputs; keep the supplied ZIP separately. Do not publish this package or source data before CoverTech ends the hiring round.

## Next

Phase 2 creates a manually reviewed, source-complete `shore-facts.csv`, `shore-statuses.md` and `shore-spec-review.md`. Review the contract against the golden annotations before freezing parser behavior. Keep the final submission lean; consolidate working design documents where appropriate and preserve the required official filenames.
