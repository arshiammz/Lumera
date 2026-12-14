# Phase 4 — Temporal evidence and reasoning implementation

**Checkpoint:** Shallows plus an implemented evidence-centric knowledge layer. This is not the final Deep Water deliverable (Phase 5) or the measured Open Sea replay (Phase 6). No claim of independent hidden-set accuracy or verified target environment is made.

## Run locally

From `work/shallows-ingest/`, follow its README for the existing OCR dependencies. The knowledge layer adds no external dependencies; query-only use is SQLite and the Python standard library. The official command and CSV interface remain unchanged.

```bash
# Build a fresh historical scenario from the original, private raw data.
python knowledge.py build /path/to/data /tmp/lumera-replay.sqlite --schedule ../shallows-knowledge-schedule.json
# Without schedule, availability is the observed ingestion UTC calendar date.
python knowledge.py build /path/to/data /tmp/lumera-live.sqlite

# Use the shipped snapshot without rerunning OCR:
python knowledge.py bill ../shallows-knowledge.sqlite --start 2026-10-01 --end 2026-10-31 --known-as-of 2026-11-05
python knowledge.py fact ../shallows-knowledge.sqlite procurement.halvorsen.can-330-b.unit_price --valid-at 2026-12-08 --known-as-of 2026-12-08
python knowledge.py domain ../shallows-knowledge.sqlite ro_flow --valid-at 2026-12-08 --known-as-of 2026-12-08
python knowledge.py packed ../shallows-knowledge.sqlite --start 2026-11-01 --end 2026-11-30 --known-as-of 2026-12-08
python knowledge.py history ../shallows-knowledge.sqlite equipment.ro.permeate_flow.observed --known-as-of 2026-12-08
python knowledge.py graph ../shallows-knowledge.sqlite --known-as-of 2026-12-08
python evaluate_knowledge.py ../shallows-knowledge.sqlite --aggregates ../shore-expected-aggregates.csv --output /tmp/knowledge-evaluation.json
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -q
```

`fact` supports `--last-known`, `bill` supports `--payment`, `packed` supports `--line` and `--sku`. `domain` supports `ro_flow`, `glass_policy`, `blending_capacity`, `ro_repaired`, `cooling_savings`, `sunday_heating`, `quality_delay`, `line_b_changeover`, and `annual_energy`. This is a typed query API, not a free-text chatbot. Some domain commands are deliberately abstention guards for unsupported inferences; they are not general-purpose physical-process or legal reasoning.

## Architecture and invariants

```mermaid
flowchart TD
  A[Raw input] --> B[Source adapters + validation]
  B --> C[Phase 3 snapshot projection]
  C --> D[Official ten-column CSV]
  B --> E[Independent knowledge ingest]
  E --> F[(SQLite immutable versions and assertions)]
  E --> R[Document disposition and refusal reason]
  F --> G[Visible prefix by known_as_of]
  G --> H[Read-time relations and reviewed corrections]
  H --> I[Validity + authority + query eligibility]
  I --> J[Supported / qualified / abstain + evidence]
```

- **Store:** one immutable document version per input-relative path and SHA-256, with assertion IDs derived from the exact serialized payload and document ID. A transaction commits a whole document or no assertions; refused documents retain reason and zero assertions. Indexes on fact key and availability date. SQLite foreign keys enabled. Re-importing identical version/metadata is a no-op; a changed document is a new version, not a replacement. An incompatible historical schedule requires a separate scenario DB. A repeated live ingest of identical content preserves first observed availability.
- **Availability:** `period_start/end` are source valid/event bounds; `stated_on` is when the statement was made; `known_on` is actual observed/declared availability or an explicitly marked proxy; `recorded_at` is actual UTC insertion timestamp. `known_as_of` filters first, before any relation or inference. Day-granularity only; no fictitious factory timezone. `valid_at` can precede the cutoff (retrospective question) or follow it (prospective policy question). An open end is qualified unless stronger bounded terms are present. Unknown start cannot establish valid-time membership.
- **No future knowledge:** the official Phase 3 CSV is a whole-corpus projection, so it is NOT used as the input to historical storage. The new builder routes raw files directly and invokes chat in causal mode. It rejects nonchronological exports in causal mode and restricts identity context to previous/current messages. In the supplied chat, the Oct 30 lead announcement is stored with first name `Kasia` only rather than using her later messages to infer surname. The whole-export snapshot remains unchanged for the official CLI. The document fingerprint and insertion time refer to the collected full export, not a historical observation; they are audit metadata, not content available at past cutoffs.
- **Evidence relations:** `resolve.py` computes relations over the visible prefix rather than storing a globally resolved graph. Separate matching assertions, same-posting candidates, historical observations, conflicting values, authority conflicts, shared lineage, scoped corrections and potential invoice references. No arbitrary numerical confidence or universal source authority ranking. A match between documents is not proof of independent corroboration. Pilot references explicitly share an upstream lineage; unrelated assertions in the same document are conservatively grouped by document hash. Different observed dates do not alone imply conflict.
- **Corrections:** `record_reviewed_correction(old_id,new_id,evidence_id,effective_on,known_on,rationale)` is a programmatic, human-reviewed relation, not an automatic permission to revise facts. It requires three distinct visible assertions; the corroborating assertion must come from a third source path and a different content hash from both the old and replacement documents, support the same fact key/value/unit, have an accepted evidence status, and cover the effective date. The replacement and old assertion must also cover the effective date; the review cannot be known before its effective date. Duplicate IDs, same-document/byte-identical proof, mismatched values, unsupported proof status, missing intervals, branching and cycles are refused. The old assertion stays in history; queries apply the replacement only when knowledge and effective dates allow. The reviewer must still verify authority and rationale outside the API. No reviewed correction is fabricated for the supplied set. Filler scope expansion and Glass prospective instruction are separate relation types, not destructive supersession.
- **Queries:** each result has a decision, value/unit when safe, validity scope, cutoff, provenance with stable IDs, availability basis, and lineage groups. `supported` means an explicitly recorded value within the question's scope, not independently established truth. `qualified` is limited reported/estimated/last-known data or a conditional baseline; it is not permission to act. `abstain` means insufficient, disputed, or unsupported evidence; no value fabricated. The price policy exposes the signed baseline with an unsigned overlapping update and requires finance confirmation. Payment is unsupported by invoices. RO nominal, historical flow, planned repair and current capacity remain separate. Glass policy before/after the denial preserves both versions. Domain guards identify missing evidence and responsible roles; they do not prove physical conditions.
- **Production aggregates:** group by order/batch and require same line, SKU, posting date, actor, unit and numeric quantity across visible occurrences; preserve each occurrence and cite selected inputs in the result. Incompatible group content causes abstention rather than a misleading partial total. Legitimate similar quantities with different identities are retained. Split postings or inconsistent identities require review. Results mean sum of visible ERP posting records, not physically produced or sellable stock. A blank export interval is not a zero.

## Supplied-set historical scenario

The schedule is an experiment, not actual plant receipt history. It is the Phase 1 baseline (`open-replay-design.md`):

| Source | Availability basis | Date |
|---|---|---|
| Chat | Each message statement proxy | 5 Oct–28 Nov 2026 |
| October invoice | Issue proxy | 5 Nov 2026 |
| Maintenance report | Report proxy | 30 Nov 2026 |
| November invoice | Issue proxy | 3 Dec 2026 |
| ERP / workbook | Pack proxy | 8 Dec 2026 |

No backdating to ERP posting date or contract effective date. Workbook/ERP before Dec 8 may be invisible under this conservative schedule even when their valid dates are earlier. These assumptions can be changed only by constructing a separate scenario. Weekly arrival/replay and sensitivity, memory retention and annual cost measurements are reserved for Phase 6. This builder parses the full collected files once and simulates visibility at read time; it does not claim to have performed incremental weekly arrival replay.

## Actual validation

- Historical Phase 4 checkpoint: 65 automated tests passed (31 Phase 3 plus 34 new parameterized cases) in 0.57 s on the local Debian 13 / Python 3.13.5 environment. The current expanded suite has 99 tests; see `deep-final-verification.md` and the Shallows README. Tests cover synthetic changed values and layouts, persistence, transaction isolation of invalid rows, idempotency, cutoffs, corrections, scope, units, staleness, duplicate/changed posting identities, refusal, and causal name handling. `tests/test_knowledge.py` is separate from the supplied data evaluation.
- The raw build read 6/6 sources and persisted 396 assertion occurrences, 6 document versions, and zero manually reviewed corrections. The bundled snapshot is 479,232 bytes on disk; this single snapshot size is NOT the annual memory estimate. `shallows-knowledge-build.json` records its actual first insertion.
- Rebuilding from raw inputs under the same schedule inserted zero additional rows. The official Phase 3 rerun was byte-identical to the frozen automatic output (SHA-256 in `shallows-knowledge-run.json`). The two OCR runs were concurrent, so their times are not isolated latency benchmarks.
- 26/26 supplied-set query scenarios and 27/27 weekly line/SKU group sums matched expectations; SQLite integrity, foreign keys, cutoff filtering, no early Glass conflict, and shared pilot lineage checks passed. The evaluator is independent of runtime, but these cases are derived from the supplied pack and are not held-out generalization metrics. Timings are local single-run query measurements in the JSON, excluding OCR, CLI startup and serialization.
- Query output contains 112 original ERP quantity occurrences and 107 selected logical records, totaling 1,521,652 L. No destructive deduplication. The graph JSON includes 52 typed relation instances, not 52 independently verified facts or conflicts. All reported query values and decisions are in the evaluation JSON with full citations.

### Representative outcomes

| Question / cutoff | Decision | Evidence-grounded outcome |
|---|---|---|
| October invoice on Oct 31 | Abstain | Not yet visible under schedule |
| October invoice on Nov 5 | Supported | USD 56,238.89 total due, not payment |
| November invoice on Dec 8 | Qualified | USD 54,956.00 due; consumption estimated |
| Glass target on Oct 20 as known Oct 20 | Qualified | Reported two weeks |
| Glass target on Oct 20 as known Dec 8 | Abstain | Subsequent denial disputes history |
| Glass after Nov 11 | Qualified | Latest prospective instruction: no cover target |
| CAN-330-B price on Dec 8 | Qualified | USD 96.4/1,000 baseline; USD 106.04/1,000 pending |
| RO current flow on Dec 8 | Abstain | Current measurement unavailable |
| RO last recorded flow on Dec 8 | Qualified | 2.3 m3/h on Nov 23, stale |
| Cooling saving / actual payment / restored RO | Abstain | Insufficient evidence for claim |

## Limitations and next work

- Official Ubuntu 24.04 / Python 3.12 installation and execution remain unverified. No paid model, API key or external services are introduced. Hidden inputs are unavailable; original parser limitations remain (OCR/layouts, rules, unsupported formats). The new query layer has no generative model.
- SQL tables are append-only by the public application API, not a hardened tamper-proof ledger or multi-user authorization system. The database and evaluation JSON contain confidential derived data. Original raw bytes stay outside the package; hashes and locators support retrieval, not reconstruction. Preserve the original pack securely. Use separate DBs for schedule changes and different parsing versions; schema migration/versioned model registries are future work.
- Relation rules are intentionally bounded by explicit semantic keys and source wording. General entity linking, arbitrary units, interval ambiguity, legal authority, intraday as-of, speech coreference, changed export semantics and human identity resolution remain limitations. The graph is computed in memory over the visible set; pairwise comparisons can be expensive in large same-key groups. This is a small-assessment architecture, not a validated large-scale knowledge graph.
- Evidence type from Phase 3's adapter output is retained as a status; full orthogonal validation/confidence/derivation schema and generic evidence ranking were not implemented. Corrections can be explicitly reviewed and linked; not every relation implies automatic supersession. Same-day distinct observations with different values cannot safely be reduced to a single value without more time granularity. Query results include supporting evidence, and correction proofs can be inspected through graph/history.
- Phase 5 must exercise clean-target execution, deeper out-of-sample and failure analysis and official one-page design. Phase 6 must implement real incremental weekly replay and retention/cost measurement. Do not treat this snapshot as completion of those official depth requirements.
