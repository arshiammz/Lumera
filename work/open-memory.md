# Open Sea | Memory over months

**Historical Phase 6 replay report.** Its 89-test count is the checkpoint at replay time; the current expanded suite has 99 tests. The replay measurements remain the earlier measured physical runs and are not represented as a new replay in the post-review pass. See `deep-final-verification.md`.

**Depth 4 — measured local replay.** The assistant keeps traceable historical evidence, not a single mutable current value. The official replay is `open-replay-log.csv` (ten Monday–Sunday rows); detailed state and measurement records are in `open-evidence/`. All times of receipt below are explicit proxy assumptions, except the stated chat timestamps themselves. The pack does not contain authoritative receipt times. This is not a reconstruction of actual plant knowledge at a past date.

## 1. Memory policy and its implementation

| Decision | Implemented rule | Example from the supplied data |
|---|---|---|
| Keep | Append immutable document versions, normalized assertions, validity intervals, known-on date, source hash and precise locator. Keep disagreements, corrections, evidence references, and financial/production history. Use the existing SQLite ledger and visible-prefix query policies; do not overwrite history. | The October electricity invoice stays a documented amount due, even after the November estimated invoice arrives. The signed price agreement and unsigned December notice remain separate. |
| Compact physical evidence | Content-address raw arrivals by SHA-256; store one object per byte-identical chunk, compress using gzip only when smaller, and keep an append-only index. Verify decompression and every reconstructed file against the original. Chat versions use prefix hashes and reconstruct from chunks, not repeated copies of the entire chat. | JPEGs/PDF are already compressed, so savings are small. ERP and text can benefit more. No evidence is deleted or replaced by a lossy summary. |
| Compact logical views | Preserve every ERP occurrence, count the same posting identity once, and materialize an evidence-linked weekly aggregate view in each replay snapshot. Preserve the input assertion IDs so totals can be reproduced. Repeated follow-up prompts with identical topic, reason and recipient are merged, retaining every citation. | 112 ERP occurrences, five duplicates, 107 logical records, 1,521,652 L posted; the two reports of the RO membrane delivery date yield one confirmation request. |
| Forget disposable state | Temporary OCR images, extracted text and chat-prefix scratch files are scoped to a temporary directory, removed after use; no persistent OCR cache is written. Nonoperational acknowledgments/greetings produce no fact, but the original message remains in the lossless archive. | The rotated November bill needs temporary OCR images; the farewell and bare acknowledgments need not enter operational retrieval. Three chat events contribute zero assertions. |
| Ask again when stale | Point measurements are historical; if no observation covers the requested date, return last-known only with a stale marker, or abstain on a current-value request. Generate a follow-up when such evidence exists. A past planned date triggers confirmation, not a presumed outcome. | On Dec 6/13, 2.3 m³/h RO flow is a last observation, not current capacity. The Dec 4 membrane due date does not establish receipt, installation or restored flow. Ask Maintenance to measure and confirm. |
| Ask again when disputed or consequential | Keep alternatives, preserve common lineage, and request approval/independent evidence instead of resolving based on recency. Follow-ups are suggestions, not messages sent to people. | Ask Finance to confirm the new packaging prices; ask Production about the disputed historic Glass policy; ask Maintenance for measured cooling savings, actual Sunday heating and RO evidence; ask Finance for complete energy costs. |
| Retain uncertainty | An estimated value remains estimated; a plan stays a plan; no record is not zero. Eligibility is evaluated for the query scope and cutoff. | The November invoice is a qualified amount due; the missing September gas bill and unknown blending capacity stay unknown. |

**Longer-term lifecycle proposal (not a deployed background service):** retain source evidence and all unresolved, financial, safety and contractual assertions until a plant-approved retention period expires; do not set an arbitrary legal retention period. Review retention quarterly, restrict access, record approvals and legal holds, and delete or redact only through an auditable process that identifies dependent views. Keep digest + change log for routine weeks rather than full cumulative evaluation dumps; keep selected checkpoints and regenerate views from the ledger. Refresh time-sensitive measurements at the point of consequential use; do not invent a universal TTL for different asset types. Real-time monitoring, automatic reminders, backup scheduling, encryption/key management, erasure workflows, and policy-driven physical deletion of historical evidence are outside this prototype. The replay deliberately performs no destructive archival pruning.

## 2. Arrival assumptions and causal experiment

| Arrival | Baseline availability | Evidence / limitation |
|---|---|---|
| Shift leads chat | Each of 51 timestamped events, Oct 5–Nov 28 | Statement timestamps as receipt proxy; process the actual message bytes in order, preserving multiline context and original line numbers. No future messages enter the parser or database before their arrival. |
| `IMG_4471.jpg` | Nov 5 | Issue date and chat mention of October bill; actual image receipt unconfirmed. |
| `IMG_4502.jpg` | Dec 3 | Issue date, not billing period or earlier expected receipt. |
| `scan_20261130_0912.pdf` | Nov 30 | Report date, not underlying maintenance event dates. |
| `ERP_export_packing_Nov2026.csv` | Dec 8 | Full-file receipt absent; pack version date is conservative proxy. Posting dates are not delivery dates. |
| `Halvorsen_price_list_2026.xlsx` | Dec 8 | Nov 13 chat mentions a price sheet but does not prove that the workbook in this pack is that exact version. |

The chat's Dec 8 schedule entry bounds its finished export; it is not an extra incoming event. All calendar weeks use Monday–Sunday, Oct 5 through Dec 13 inclusive. Date-only files follow timed messages on the same day; ties use source path and ordinal. This is a deterministic convention, not a claimed actual order or timezone. The planner inspects chat timestamp boundaries to make the schedule, not future semantic facts. Each weekly run starts with the previous week's physical SQLite contents; it parses only arrivals, checks visibility, materializes state, and writes a new snapshot. The final store has 53 document versions (48 fact-bearing chat events and 5 files), rather than six whole-file versions in the Phase 4 snapshot. There are 56 arrival events, including the three messages with no facts. Assertion IDs differ for streamed chat versions, so equivalence is checked using all ten fact fields, not IDs. The lineage grouping treats a chat stream as shared, not independent confirmations per prefix.

The experiment uses the existing raw-file adapters, `EvidenceStore` and `QueryEngine`; it does not read the golden reference when ingesting. Chat prefix reparsing is a deliberately simple bounded-sample implementation that preserves context and tests whether older annotations change; it is quadratic in the length of a growing chat and should be replaced with a validated incremental context state before a year-long high-volume deployment. The fixed operational query probes and 27 weekly aggregate views are supplied-set evaluation instrumentation, not a general natural-language planner.

## 3. Actual weekly replay (baseline, compact archive)

| Week starting | Files | Chat events | Added assertions | Total assertions | Store + archive bytes | Wall seconds | Conflict edges | Follow-ups |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 2026-10-05 | 0 | 8 | 19 | 19 | 61,290 | 0.032 | 1 | 0 |
| 2026-10-12 | 0 | 7 | 11 | 30 | 85,151 | 0.040 | 1 | 2 |
| 2026-10-19 | 0 | 5 | 6 | 36 | 91,567 | 0.035 | 1 | 2 |
| 2026-10-26 | 0 | 6 | 10 | 46 | 98,506 | 0.042 | 1 | 3 |
| 2026-11-02 | 1 | 7 | 41 | 87 | 599,167 | 1.893 | 1 | 3 |
| 2026-11-09 | 0 | 7 | 18 | 105 | 618,951 | 0.077 | 2 | 4 |
| 2026-11-16 | 0 | 6 | 11 | 116 | 646,396 | 0.078 | 3 | 7 |
| 2026-11-23 | 0 | 5 | 8 | 124 | 652,819 | 0.071 | 3 | 7 |
| 2026-11-30 | 2 | 0 | 77 | 201 | 1,895,463 | 19.799 | 3 | 8 |
| 2026-12-07 | 2 | 0 | 195 | 396 | 2,109,383 | 0.186 | 16 | 9 |

At the last cutoff: **396 assertions, 355 distinct fact keys, 52 evidence relations, 16 conflict edges, 14 unapproved-update assertions, 9 distinct follow-up suggestions.** Conflict edges count recognized pairwise relations, not independently resolved cases or a complete count of all possible semantic disagreements. There were zero refused files on this supplied set; refusal and an empty week are also tested with synthetic inputs. The official log stores every week's counts, bytes, wall time, digest and selected query results. Its `snapshot` path is relative to `open-evidence/baseline/`. Each referenced snapshot includes the full visible fact inventory, source and prefix hashes, status distribution, relation edges, follow-ups, arrival list and query decisions with evidence IDs; no timestamp later than its cutoff is present. Audit snapshots exclude volatile `recorded_at` to make memory digests reproducible. The SQLite database retains actual run recording times.

Observed milestones: by Nov 8 the October bill is available; at Nov 22 last RO observation is 2.5 m³/h; at Nov 29 it is 2.3; at Dec 6 the November invoice is documented with estimated consumption, but ERP/contract workbook are not yet visible under baseline; at Dec 13 the total of visible postings is 1,521,652 L (qualified, not actual production or stock). The December price answer is the documented $96.40 per thousand baseline with the $106.04 announced change unapproved. The nine follow-up suggestions at the final cutoff include RO repair, current flow and membrane receipt, blending capacity, cooling savings, Sunday heating, annual energy, price approval and historical Glass policy. No outbound actions are taken.

## 4. Compaction and arrival sensitivity — separate executions

| Run | Weeks | Final assertions | DB bytes | Archive objects | Archive index | Total retained bytes | Weekly wall-time sum |
|---|---:|---:|---:|---:|---:|---:|---:|
| baseline | 10 | 396 | 471,040 | 1,617,106 | 21,237 | 2,109,383 | 22.252 s |
| raw | 10 | 396 | 471,040 | 1,646,129 | 21,237 | 2,138,406 | 22.245 s |
| sensitivity | 10 | 396 | 483,328 | 1,617,106 | 21,245 | 2,121,679 | 22.921 s |

Baseline compact and raw are independent physical runs with identical arrival schedules and byte-identical weekly memory digests. Both archives reconstruct all six input files byte-for-byte, including all 51 chat event chunks and the chat header. Compact stores **29,023 fewer bytes**: 1.76% of object bytes, or 1.36% of combined DB + archive storage. The raw comparison is already content-addressed, so it isolates compression rather than inventing hypothetical deduplication savings. The observed timings are single-run wall-clock results and do not establish a statistically significant speedup. Five ERP duplicates are removed from arithmetic, not physically deleted. The archive index is counted in storage; it preserves every occurrence even if identical content shares an object. Source files are not copied into the submitted ZIP; the reproduced archive is generated at run time, while index, database and measured results are included. Keep the original ZIP private.

The sensitivity run moves the workbook to Nov 13 (assumes the mentioned price sheet is the supplied workbook) and ERP to Nov 30 (month-end proxy). On the week ending Nov 15 the December price query changes from abstain (baseline) to qualified $96.40 (sensitivity). On the week ending Dec 6 the November posting total changes from abstain to qualified 1,521,652 L. Final facts and aggregates agree; knowledge dates legitimately differ. The final sensitivity week has zero arrivals, zero new assertions and unchanged memory digest. This demonstrates that availability assumptions matter even when the final snapshot is identical in content. It does not prove earlier arrival. Minor DB size differences reflect insert order and SQLite page allocation.

### Measurement contract

- Environment: local Debian 13, Python 3.13.5, SQLite 3.46.1, Tesseract 5.5.0, installed Pillow 12.3.0 and openpyxl 3.1.5. CPU exposed as AMD EPYC 9V74, five logical CPUs; Tesseract subprocesses use the existing one-thread limit. No runtime network calls or API key. Three independent fresh stores/directories; OS file cache not flushed, no forced cold-cache claim. This phase was executed with installed dependencies, not on the required Ubuntu/Python target.
- `ingestion_ms` includes arrival reading, OCR/parsing, evidence insertion, archive compression and verification. `runtime_ms` additionally includes the query probes, aggregate materialization, DB integrity and checkpoint checks, and writing the weekly audit snapshot; it excludes initial planning/DB setup and final whole-source reconstruction/log writing. Planning and final reconstruction are separately measured in `run.json`. Runtime is elapsed wall time, not CPU-seconds. SQLite data files and any present journal sidecars are counted after checkpoint. Sizes are file lengths, not allocated filesystem blocks, and exclude interpreter, dependencies, OS cache and transient peak/RSS. `cache_bytes=0` refers to no persistent scratch cache, not zero RAM.
- Combined retained storage = database file lengths + compressed/raw object file lengths + index length + persistent cache. The measurement excludes the experiment's cumulative JSON snapshots and log artifacts, and the original source folder (archive is its lossless replacement for this accounting). The final compacted store is 471,040 bytes, archive objects 1,617,106, index 21,237; total 2,109,383 bytes (2.01 MiB). Full audit snapshots total 1,037,229 additional bytes over ten weeks; do not retain all growing snapshots indefinitely as routine production memory. Optional backups, log retention and filesystem overhead need a separate budget.
- Local Tesseract OCR has no tokenized LLM interface and no paid usage meter. Generative model calls, input/output tokens and external model API charges are zero (not applicable); assumed provider rate $0 for the local OCR, no paid calls. Runtime includes local OCR compute. Electricity, labor and hardware amortization are not measured; no claim that compute is free. No paid model or internet is introduced.

## 5. One-year cost (projection, not measured annual performance)

Assume 52 weeks with the same average mix and arrival rate as the observed 10-week experiment, each new period has distinct source content, no destructive retention deletion, same machine and comparable processing work per arrival. An empty SQLite store is 45,056 bytes; use incremental growth, not multiplying the final state by 52.

| Quantity | Calculation | Year estimate |
|---|---|---:|
| New assertions | 396 / 10 × 52 | ≈ 2,059 |
| File + chat arrivals | 56 / 10 × 52 | ≈ 291 |
| Replay wall time (compact) | (22.252006 + 0.001625 planning + 0.015925 reconstruction) × 5.2 | **115.80 s (~1.93 min)** |
| SQLite | 45,056 + (471,040 − 45,056) × 5.2 | ≈ 2,260,173 bytes |
| Compact archive + index | 1,638,343 × 5.2 | ≈ 8,519,384 bytes |
| Total retained storage (compact) | 45,056 + (2,109,383 − 45,056) × 5.2 | **10,779,556 bytes (~10.28 MiB)** |
| Total retained storage (raw) | 45,056 + (2,138,406 − 45,056) × 5.2 | 10,930,476 bytes (~10.42 MiB) |
| External model tokens / charges | 0 × 52 weeks; no provider bill | 0 / $0 |

If arrival volume were twice the observed rate, the same linear incremental-storage model would give ~21.51 MB (decimal); this is a capacity-planning illustration, not a validated throughput claim. The extrapolated runtime is **workload-equivalent** and likely optimistic if history grows: prefix reparsing, relation comparisons and full snapshot/aggregate queries grow with history (Phase 5 already measures scaling). Actual query traffic, larger source files, increased OCR workload, scheduled jobs, backups and repeated snapshots are not included in the projection. A full year of cumulative snapshots grows faster than a linear per-week budget; prefer compact digest + deltas and occasional checkpoint exports, with reproducible queries and retention policy. The ten-week sample has only five non-chat documents; seasonal load is not established. Rebenchmark at sustained production volume before sizing hardware or promising response times.

## 6. Reliability evidence and reproducibility

At the Phase 6 checkpoint, 89/89 local unit/regression tests passed (11 new). `evaluate_replay.py` independently checks 23/23 groups: physical archive reconstruction and prefix hashes, arrival order, weekly cutoffs and lineage references, integrity, exact coverage, aggregate correctness, final payload equality with the Phase 4 store, compression equivalence, changed availability and empty-week behavior. Each of the 30 weekly snapshots was rechecked against the appropriate final database cutoff. The baseline's final store passes 26/26 supplied-set query regressions and 27/27 ERP aggregate checks. The final 396 fact payloads match the Phase 4 causal snapshot exactly; this is not a new held-out extraction accuracy claim. The official ingestion CSV contract and gold are unchanged. Test evidence is in `open-evidence/` and `open-replay-evaluation.json`.

From `work/shallows-ingest`, install dependencies per README and run (use a new empty run directory; `DATA` is an absolute path to the original `data/` directory):

```bash
DATA=/absolute/path/to/data
RUNS=/tmp/lumera-open-runs
python replay.py "$DATA" "$RUNS/baseline" --schedule ../shallows-knowledge-schedule.json --scenario baseline
python replay.py "$DATA" "$RUNS/raw" --schedule ../shallows-knowledge-schedule.json --scenario raw --mode raw
python replay.py "$DATA" "$RUNS/sensitivity" --schedule ../open-sensitivity-schedule.json --scenario sensitivity
python evaluate_replay.py "$RUNS" "$DATA" --snapshot-db ../shallows-knowledge.sqlite --output "$RUNS/audit.json"
python evaluate_knowledge.py "$RUNS/baseline/memory.sqlite" --aggregates ../shore-expected-aggregates.csv --output "$RUNS/knowledge.json"
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -q
```

To inspect the bundled baseline store without OCR:

```bash
python knowledge.py domain ../open-evidence/baseline/memory.sqlite ro_flow --valid-at 2026-12-13 --known-as-of 2026-12-13
```

No new dependencies. Audit needs the regenerated archives because the raw object contents are deliberately excluded from delivery. `open-evidence/{baseline,raw,sensitivity}/run.json`, `replay-log.csv`, `weeks/`, `archive/index.jsonl`, `memory.sqlite` and console logs are recorded from the runs. Reproducible digests compare fact payloads and knowledge metadata, not physical DB timestamps or runtime. A malformed chronological chat aborts this research replay rather than retroactively rewriting accepted facts; the official Shallows CLI still uses file-level refusal semantics. No external receipt records, independent human annotation, hidden dataset or actual Ubuntu 24.04/Python 3.12 installation were available. The Phase 7 hand-over and local replay repeat are included separately; complete private AI-chat transcripts and official clean-target execution remain open. See `deep-final-verification.md`.
