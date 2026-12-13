# Requirements and scope

## Objective

Turn heterogeneous plant records into traceable, time-aware facts that an assistant can safely use. Preserve evidence and distinguish what a source states from what is verified about the plant. A supported historical statement is not necessarily a current fact. The core product is a reliable ingestion and knowledge substrate, not an autonomous production optimizer.

## Requirements traceability

| ID | Requirement (official unless marked design) | Source | Verification / final artifact |
|---|---|---|---|
| R01 | Read every file in `data/`; one row per usable fact; ten exact columns; ISO dates; source file and place; explain statuses | Brief p2, Shore | Golden review and schema test; `work/shore-facts.csv`, `work/shore-statuses.md` |
| R02 | Identify draft spec failures using supplied examples | Brief p2 | `work/shore-spec-review.md` |
| R03 | Small, structured program with tests; run on unseen files of similar kinds and varying formats | Brief p2 | `work/shallows-ingest/`; format mutation and held-out fixtures |
| R04 | `python ingest.py INPUT_FOLDER OUTPUT.csv`, from ingestion directory; identical Shore columns | Brief p2 | CLI end-to-end contract test |
| R05 | One file summary row per input: `fact=file`, number of facts, `read` or `refused`; refusal reason in `source_place`; do not guess unknown formats | Brief p2 | File-level accounting and refusal tests |
| R06 | Free tools only; no paid model, API key or internet; Python 3.12 / Ubuntu 24.04; declare pip and system dependencies or Dockerfile; clean run on data before delivery | Brief pp2–3 | Network-disabled target-environment integration run; README, dependency files |
| R07 | Code, tests, requirements, statuses and test-running README; explain tests and unreadable files | Brief p3 | `work/shallows-ingest/`, `work/shallows-notes.md` |
| R08 | One-page whole assistant design, memory, code/model decisions, tests for each part, actual measured results and source-specific breaking cases | Brief p3 | `work/deep-design.md` or `.pdf`; one-page layout check |
| R09 | Define keep/compact/forget/ask-again rules, each grounded in supplied examples | Brief p3 | `work/open-memory.md` |
| R10 | Weekly replay in arrival order, log memory and actual runtime/storage; tokens/dollars if model used; annual extrapolation with assumptions | Brief p3 | `work/open-replay-log.csv`, `work/open-memory.md` |
| R11 | Wherever stopping, handover to interaction designer begins with depth reached; can say / must not say / test results | Brief p3 | `hand-over/` |
| R12 | Plain-language owner note <=200 words | Brief pp3–4 | `owner-note.md` |
| R13 | Every AI chat readable; ~3-minute Persian/English walkthrough or ~10-line file covering first action, decision, AI mistake, stop depth | Brief p4; Welcome p2 | `ai-record/` with full transcripts (private delivery) and `how-i-used-ai.md` or walkthrough-link |
| R14 | One-page root README with contents and stop depth, depth-prefixed lower-case hyphenated work names, run instruction at top of work, own ideas, hand-in form | Brief p4 | Final package audit; `README`, `work/README`, `your-ideas.md` |
| R15 | Five days; quality over depth; record reasonable assumptions; confidentiality; explain own work without AI in interview | Welcome p2; Brief p1 | Scope gates, decision log, private hand-in, user walkthrough |
| D01 | Preserve historical assertions and their provenance; do not overwrite by recency | Draft spec failure; engineering choice | Temporal/revision tests |
| D02 | Deterministic evidence eligibility and query demonstrations | Engineering extension supporting Deep design | Golden query cases; no requirement for a full chatbot |
| D03 | Append-only local evidence store, measurable replay, deterministic output | Engineering choice supporting Open Sea | SQLite and replay tests |

## Scope and priorities

P0: Shore and Shallows, including every input type, exact CLI contract, graceful refusal, and reproducible target-environment tests. P1: measured Deep design, temporal reasoning with a minimal query interface, then Open Sea replay and memory policy. P0 also includes mandatory Come Ashore and AI record regardless of depth reached. Stop advancing if an earlier gate fails; report the actual depth reached.

Non-goals: forecasting sales, optimizing production schedules, equipment purchase recommendations, verifying legal enforceability, real-time monitoring, full conversational UI, public deployment, vector DB or multi-agent orchestration. Missing sales, inventory, BOM, runtime and payment evidence make many such decisions unsupported. No external service is required. No model is assumed for semantic extraction; local OCR is the baseline model component.

## Phase gates

- Phase 1: reviewed requirements, versioned data contract, architecture, risks, planned acceptance tests; no claim of implementation.
- Phase 2 / Shore: every input covered; exact schema; manual source-level verification and status vocabulary; review draft spec with evidence; gold frozen for evaluation.
- Phase 3 / Shallows: all six source types handled or explicitly refused with reason; target environment passes CLI, schema and refusal tests; coverage and limitations reported. Aim to read all supplied files, not refuse difficult known cases by default.
- Phase 4: repeat-safe evidence storage and conflict/temporal query cases pass; no unsupported current value promoted as fact.
- Phase 5 / Deep: real per-stage metrics, failure cases and one-page design; clean environment verification complete.
- Phase 6 / Open: replay runs, per-week metrics measured, availability assumptions disclosed, annual estimate reproducible.
- Phase 7: required submission files, private handover, AI record, owner note, and final clean run; report deepest completed depth.

The original deadline timestamp is not in the supplied pack. The five-day allowance is official; any daily schedule is internal planning, not the company deadline.
