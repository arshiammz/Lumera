# Memory and weekly replay — preliminary design

Official Open Sea output is due in Phase 6, after measured execution. This file defines the proposed experiment and its limitations; it contains no fabricated runtime/storage results.

## Availability and ordering

The pack does not provide authoritative receipt timestamps for most files. Do not treat file modification timestamps, billing period, ERP posting date or maintenance event date as actual arrival. Use a documented conservative proxy schedule for baseline replay; explicitly record `availability_basis` on every source/occurrence and distinguish source stated time from proxy arrival. Calendar weeks Monday–Sunday; process events in local calendar order with date-only times after timed chat events on the same day as a deterministic convention, not a known actual order. Break remaining ties by stable path/hash. No invented timezone.

| Source | Proxy baseline | Caveat |
|---|---|---|
| Chat | Each message's timestamp, not entire TXT at first week | Preserve multiline/system events; no future messages in earlier memory |
| October bill | 2026-11-05 | Issue date and chat receipt match amount, not proven exact image arrival |
| November bill | 2026-12-03 | Issue date only; earlier expected date is not receipt |
| Maintenance report | 2026-11-30 | Report date, not July or individual work-order dates |
| ERP November export | 2026-12-08 (pack version date) | Export arrival unknown; conservative pack availability for full file, not daily posting stream |
| Workbook | 2026-12-08 (pack version date) | Nov 13 chat refers to a new sheet, but embedded workbook version and exact receipt not proven; effective date not arrival |

Pack date is a design proxy for initial visibility, not claimed actual plant receipt. Replay first week containing Oct 5 to week containing Dec 8; include zero-input weeks. Sensitivity scenario: move workbook availability to Nov 13 if explicitly assuming it is the mentioned sheet, and ERP to Nov 30 as month-end proxy; report effect on query visibility and memory. Do not backfill evidence before chosen arrival. For retrospective factual queries, distinguish what was later documented about prior periods from what was available at that time. Keep a separate all-files snapshot for Shore.

## Memory policy

| Rule | Proposed treatment | Example |
|---|---|---|
| Keep | Raw evidence hash, source locator, assertion, history, relation and derivation dependencies; immutable historical financial/production records | October bill, posted batches |
| Compact | Repeated source occurrences share content; keep audit pointers and unique logical event. Materialize weekly totals with dependencies, not as substitute for history. | Duplicate ERP rows |
| Forget | Discard disposable OCR intermediate images and caches after successful validation/rebuildability check, not original evidence; drop nonmaterial greetings; do not delete financially or safety-relevant historical records without agreed retention policy | Rotated bill intermediate, farewell chatter |
| Ask again | For current operating conditions, stale point observation is last-known only; unresolved ambiguity routed to responsible person | RO flow after expected membrane date; Imre |
| Ask again | Revalidate disputed policy or authority before consequential use | Tomas confirms December price amendment; Nell confirms Glass history |
| Keep uncertainty | Do not convert a date passing to completion; retain unresolved source disagreement | Sunday heating and timer checks; planned membrane delivery |

Retention beyond assessment is a proposal, not legal retention advice; real plant policy must define access, retention, privacy and deletion approvals. Raw evidence kept locally under restricted access; no public publishing. Compaction never removes evidence required to reproduce a reported number or resolve a dispute. Record compaction decisions and measure actual physical storage after checkpoint; do not claim savings without baseline comparison.

## Replay experiment

Use same ingestion adapters, assertion schema, resolution and storage as Shallows/Phase 4. Fresh store per scenario; feed only newly available messages/documents; include empty weeks. Persist a snapshot or digest plus summary each week; checkpoint SQLite consistently, record physical DB/WAL and retained source/cache bytes separately. Use monotonic wall-clock timing for ingestion+resolution+compaction; report source processing and query costs separately if measured. Record hardware, software versions, OCR workload, repetitions, warm/cold cache policy. Do not count file summary rows as business facts. Record refusal counts and reasons.

Proposed weekly log columns: week_start, week_end, documents_received, messages_received, assertions_added, assertions_total, logical_active_records, duplicate_occurrences, unresolved_conflicts, pending_updates, refused_files, runtime_ms, db_bytes, retained_source_bytes, cache_bytes, memory_digest, availability_policy, model_calls, input_tokens, output_tokens, model_api_cost_usd. Add fields only to replay log (not official facts CSV). Baseline has local OCR model, no generative LLM/tokenized API calls; token and API charges zero/not applicable, CPU/runtime and storage still measured. If later adding local/remote model, disclose assumed prices, calls and measured tokens where applicable; paid/API models remain disallowed for Shallows. A local model does not imply free compute.

Annual estimate after measured run: forecast observed weekly runtime under stated arrival-volume assumption, including fixed per-week overhead where measured; separate one-time ingestion from recurring work. For storage use net incremental bytes per representative week plus fixed baseline, compare compacted/uncompacted variants and show sensitivity to source mix; do not multiply final total storage by 52. Record assumptions about file rate, retention and future query traffic. Compute-energy/dollar estimates only with explicit measured or assumed power/prices; no unsupported cost figures. The sample covers a short period, not seasonal full-year workload; extrapolation is uncertain.
