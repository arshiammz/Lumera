# Decision and assumption register

Design baseline v1.0. All rows below are engineering choices, not additional CoverTech requirements. Review any change with rationale and update contract/gold/tests together.

| ID | Decision | Rationale / cost |
|---|---|---|
| A01 | Two-layer contract: exact ten-column CSV plus richer internal assertions | Meets evaluator interface without discarding lineage/time; projection must be tested |
| A02 | Evidence-first, append-only assertion history; SQLite only in memory/query stage | Prevents latest-wins overwrite, minimal local dependencies; derived views require careful versioning |
| A03 | Deterministic parsing and validation; local OCR; no generative LLM in baseline | Offline compliance, reproducibility, numerical correctness; chat generalization limited and must be measured |
| A04 | File-level atomic refusal for material failures | Exact read/refused contract avoids misleading partial data; risk of false refusal, measure it and improve parser rather than guess |
| A05 | Preserve exact duplicate evidence but exclude from aggregation | Traceability, avoids 59663.5 L inflation; fact counts include flagged rows |
| A06 | Source-type and claim-specific authority, explicit correction links, as-of cutoff | Supplier notice, RO, Filler and pilot examples; no universal hierarchy or confidence threshold |
| A07 | ISO dates, local wall-clock text, unknown dates blank; use posting date only for posted quantity | No timezone or statement date invention; downstream must handle unknowns |
| A08 | Explicit proxy replay schedule, conservative workbook/ERP availability | Receipt timestamps not available; report sensitivity rather than claim true arrival order |
| A09 | English engineering deliverables and private full-chat transcripts | Assessment and reviewer-facing docs in English; user conversation Persian; avoid public links during confidential hiring round |
| A10 | No UI, API server, vector DB, forecasting or production optimization by default | Assessment asks for small program and whole-assistant design, not platform bloat |
| A11 | Planned internal quality gates; P0 before optional extensions | Official quality-over-depth guidance; no official numeric rubric |
| A12 | Minimum scope source file names relative to actual input root; no source-path hardcodes | Evaluator may rename files; source traceability remains exact |

## Risks and mitigations

| Risk | Severity | Mitigation / verification |
|---|---|---|
| Rotated/scanned OCR silently misreads digits or misses annotation | High | Multiple orientations, labels/boxes, cross-field checks, visual gold, refusal if material ambiguity |
| Chat semantics not handled by rules | High | Explicit attributed fallback and uncertainty, varied fixtures, quantify missed facts; consider local model only after evidence of need |
| Golden annotation not exhaustive or biased by implementation | High | Manual Phase 2 before parsers, source coverage checklist, freeze gold, document disagreements |
| Unknown-format hidden tests | High | Content-based routing, variants, no known-value hardcodes; honest refusal; unseen set unavailable |
| Target environment mismatch | High | Current Python 3.13.5 Debian 13, not target; clean 3.12 Ubuntu 24.04 run remains outstanding; no Docker found on PATH |
| Unknown document arrival | High for replay | Explicit proxy schedule and sensitivity, no future evidence |
| Overwriting price/operation history | High | Immutable assertions and scoped relations, as-of tests |
| Financial unit or decimal precision error | High | Decimal, per-unit parsing, merge metadata and exact critical tests |
| Five-day scope pressure | High | Gate P0 first; reserve Come Ashore time; no promise of all depths before validated |
| Confidentiality or incomplete AI record | High | Private files, no public GitHub or external model; preserve all chats, record actual mistakes with user review |

## Unresolved items and assumptions to revisit

- Exact hiring deadline exists in CoverTech message, not supplied ZIP. Time plan is relative.
- Factory timezone, reliable arrival times, source revision semantics beyond supplied examples, contract amendment acceptance, operational retention policy and complete ERP export status unknown. Do not infer them.
- Gold completeness and status edge cases (blank units/dates, conflicting policy history, attributable fallback, explicit unknowns) must be reviewed in Phase 2. The contract is versioned baseline, not an immutable truth.
- Dependency pinning, resource/time limits, actual OCR results, semantic pattern coverage, target run, query behavior, replay metrics, annual cost all remain unverified. No code implemented in Phase 1.
- Actual final handover, owner note, AI-record and walkthrough must reflect work actually done and user's own verified decisions; do not fabricate an AI mistake or claim user actions not taken.

## Phase 2 entry criteria

Ready to start manual fact extraction: requirements mapped, schema and status projection specified, source examples and evidence policies documented, stack chosen, test plan and risk register established. Build source-complete annotations under `shore-facts.csv`, explain statuses and draft changes using examples. Independently validate the golden output (columns, dates, arithmetic, duplication, provenance, coverage), then freeze v1 gold before automating. Do not claim Shore complete until these three official deliverables are finished and reviewed.

## Phase 2 decisions and manifest correction (v1.1)

| ID | Decision / correction | Reason |
|---|---|---|
| A13 | Freeze 396 source assertion rows separately from derived weekly group reference | Avoid scoring aggregates as extraction and avoid double counting. Keep exact repeat occurrence provenance. |
| A14 | Previous bill register status documented unless separate read type explicit; charge amount documented despite estimated basis | Distinguish recorded liability and estimated measurement. |
| A15 | Unknown chat temperature scale left blank (84 and 4.8 degrees); minimum-order unit inferred with explicit qualifier | Avoid silent unit guessing; verify order units before operational use. |
| A16 | No forced supersession for scope-expanding filler correction; glass prospective MTO retained, history disputed | Preserve assertion scope and uncertainty. |
| A17 | Manifest now references original ZIP bytes for both guide PDFs | Earlier manifest fingerprinted repackaged copies; extracted text comparison identical. All six raw data files and draft spec unchanged. |
| A18 | Separate reference-audit script, never imported by ingestion | Direct structured comparison and visual anchors; passing checks are not independent semantic annotation or automated extraction accuracy. |

Actual Shore audit and coverage: `shore-validation.md`. Final status semantics: `shore-statuses.md`. No assumptions resolve the underlying missing evidence.

## Phase 3 decisions and open gates

- Keep the frozen Shore reference unchanged and count conservative identity differences explicitly. Report-wide electricity use remains unscoped to a meter without explicit identity; an acknowledgement is not elevated to an owner-role endorsement using only the data directory.
- Local deterministic parsers + Tesseract/Poppler are the first baseline. Ingestion reads raw files only; evaluator is a separate command. File-level atomic refusal and bounded OCR preprocessing are implemented.
- The current `resolve_basic` is deliberately not the Phase 4 temporal engine. Full assertion relations, cross-file identity, known-as-of queries and replay-context restriction are future work.
- Ubuntu 24.04/Python 3.12 clean installation/run remains an open release gate. Isolated local Debian/Python 3.13 execution succeeded using copied installed packages after the offline dependency cache attempt failed. Dockerfile supplied but not run here.

## Phase 4 implementation decisions

- Keep official snapshot projection and historical knowledge paths separate. Persist pre-projection source assertions with causal chat identity handling; do not use full-corpus conflicts in earlier historical answers.
- Use immutable document versions keyed by path + content SHA, transactional SQLite writes, stable assertion IDs, and explicit availability basis. A separate DB is required for a changed historical schedule. Preserve first live-ingest availability on repeated identical content.
- Resolve evidence on demand over the visible prefix. Use a typed query API, not a generative or unrestricted natural-language assistant. Review corrections explicitly; no unapproved update or planned event becomes a verified fact. Same-order/batch incompatibilities block aggregation.
- For the supplied historical scenario use the earlier documented proxy schedule and identify every assertion's basis; intraday cutoff is not supported. The first-name-only staff appointment is intentional, avoiding future name resolution.
- Actual Phase 4 checks and known limits are in `shallows-knowledge.md`, `shallows-knowledge-evaluation.json`, and `shallows-knowledge-run.json`. The official target environment remains unverified.
