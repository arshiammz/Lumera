# Review of fact-store draft v0.3 — Shore

**Decision:** retain the draft's simplicity at its external interface, but replace its overwrite-based truth model with scoped, append-only assertions and a deterministic answer policy. The examples below are from the six supplied `data/` files. References are exact file-relative locators, not citations to external sources. No automated parser is claimed at this depth.

## 1. What to change in the draft

| Draft clause | Failure on supplied evidence | Required change |
|---|---|---|
| “One clean answer for each question”; one row per key | `scan_20261130_0912.pdf`, p1 §2: nominal RO 14.0, measured 2.5 on Nov 16, 2.3 on Nov 23. One value destroys either the reference or history. | Separate entity, metric, observation and reference semantics; append assertions; materialize a query-specific view. |
| `date` means arrival | `IMG_4471.jpg`, Billing period / Bill date: Oct 1–31, issued Nov 5. `IMG_4502.jpg`: Nov 1–30, issued Dec 3. ERP `Posting date` is not actual run time. | Distinguish inclusive valid/event time, source stated time and internal knowledge/arrival time. Keep unknown arrival unknown; replay uses labeled proxies. |
| Newer replaces older | `Halvorsen_price_list_2026.xlsx`, `Price list 2026!A3,A23,D7` fixes $96.40/1000 for CAN-330-B through Mar 31 2027; `Price update Dec!A1:A3,D6` asks $106.04 from Dec 1 without shown customer acceptance. | Preserve signed baseline and pending revision. Determine authority/effective scope before replacement; ask Tomas for amendment. |
| Keep last known value if absent | Scan p1 WO-2611-05: membranes due Dec 4; still open as of Nov 30. Chat Nov 23 07:05 same plan. No delivery/installation/test after that. | Stale observations answer as “last recorded,” not current. A due date never implies completion. Ask Imre for current flow. |
| Extract numbers answering known keys | Chat Nov 11 07:55 says glass make-to-order; Oct 30 15:30 and membership events change the responsible person; Nov 17 10:45 explicitly does not know blending capacity. | Capture policies, roles, actions, qualitative claims, dates, correction and unknown information as well as numbers. Open namespace and conservative attributed fallback, not known-key filter. |
| A fact is value + unit only | November bill E energy readings and R maximum demand; invoice amount is documented, not payment. Chat Oct 6 05:55 “Hot tank at 84” lacks unit. | Field-level evidence status; typed units and missing values; retain estimate/claim and source wording. Never infer a missing unit without support. |
| Source is filename only | Workbook D9:D10 merged price; scan p2 handwritten timer check; chat Nov 2 09:14 vs 09:16. A filename does not locate the evidence. | Use exact `source_place`, `stated_by`, `stated_on` as specified by Brief; internal source hash, raw value and lineage. |
| Every new fact with same key replaces old | ERP rows 6 and 109 identical, but orders PO-26-41252 / PO-26-41253 distinct despite equal quantities. A revised bill is different from duplicate import. | Distinguish occurrence ID, logical event ID, revision and conflict. Same quantity is not identity. Exact repeats preserved but excluded from aggregation. |
| Read every new file once | New filename can contain identical content; corrected content can retain a name. Scanned report and rotated November photo require different extraction than text or tabular files. | Fingerprint content, route by structure, validate extraction, log explicit refusal for unknown material format. Repeat-safe ingestion, not filename-only tracking. |
| Always answer if a key exists | Chat Oct 5 09:02 / 09:10 disagrees about cause. November RO nominal/observed data cannot yield actual blending throughput. | Answer policy returns supported, qualified, disputed, or unknown/ask; never infer operational action from mere key existence. |
| No key match → “I do not have this yet” | Payment proof absent; cost estimate and cooling claim present but not verified. Both are different kinds of insufficient evidence. | Distinguish missing, stale, conflicting, unapproved and unverified evidence; ask the relevant person and specify what would resolve it. |
| Facts never deleted by hand, only overwritten | Historical costs and policy disputes are audit-relevant. Duplicate occurrences consume space but need lineage. | Keep evidence immutable; compact logical duplicates and discard rebuildable caches, with approved retention and an audit trail. No silent loss of prior values. |

## 2. Cross-source reasoning and expected safe answers

These are source-backed answer expectations, not measured system performance. They are intentionally phrased as claims about what was recorded. The relations and distinctions are ground truth for later evaluation, not a fixed implementation rule keyed to sample filenames.

| ID | Evidence and relation | Safe conclusion / action |
|---|---|---|
| S01 | `IMG_4471.jpg` Total due $56,238.89; Nov 5 11:02 chat same amount and October period; scan p2 October energy 368,659 kWh. Same invoice/evidence lineage. | October electricity **bill** $56,238.89 for Oct 1–31, issued Nov 5. Total energy 368,659 kWh. No proof of payment date or paid amount. Never add the chat amount as a second expense. |
| S02 | `IMG_4502.jpg` current register Day/Night E, Demand R, Total due $54,956.00. | 362,500 kWh estimated; 936 kW remotely read; $54,956 billed, subject to future consumption correction. Do not claim a measured energy reduction. |
| S03 | Both bills' previous/current registers and charges, plus ERP November export. | Arithmetic reconciles, but invoice consistency is not physical validation. November energy intensity using posted litres is only a provisional proxy, not true plant efficiency; period coverage, gas and actual production time are missing. |
| S04 | Workbook `Price list 2026!D7`, `Price update Dec!D6`, contract A3/A23; chat Nov 13 09:00 acknowledges new sheet, review planned. | Signed baseline $96.40/1000; proposed $106.04/1000 (+10%) from Dec 1. Exact receipt/version and approval not established. Do not infer the legal outcome. Ask Tomas. |
| S05 | Workbook `Price list 2026!D9:D10` merged; `C18:C20` label/film units; update lacks E/F terms. | END-202-T $22.60/1000; labels per label, film per kg. No generic forward-fill, no implicit price denominator conversion, no assumption of new minimum order/lead time. No BOM for finished SKU cost. |
| S06 | ERP all rows, repeats 109–113. | 112 source occurrences, 107 unique records; 1,521,652 L posted after removing 59,663.5 L repeat inflation. Similar rows with different IDs remain distinct. No claim of complete monthly production or saleable stock. |
| S07 | Chat Nov 3 07:20 reports 4 batches previous late shift; ERP 2 distinct line B records posted Nov 2. | Potential discrepancy, not definite contradiction: shift time and posting date differ, export completeness unknown. Ask Kasia and obtain production/ERP event timestamps. |
| S08 | Chat Oct 5 09:02 Dario filler bottleneck, 09:10 Imre waiting for tunnel/full lane; Nov 2 09:14/09:16 valves and 60%; scan p1 WO-2611-01; Nov 7 13:30 valves fitted. | Oct root cause disputed. Nov fault does not prove Oct cause. Scope correction expands from A to both A and B; A speed remains 60% as reported. Repair does not prove post-repair 100%. Do not recommend purchase without downtime/root-cause data. |
| S09 | Chat Oct 8 22:14 classic 1.5 l → lemon 1 l took 100 min on B; Oct 19 07:40 30-min plan, 07:52 Ravi disputes. | Observed event and planning assumption are distinct. Do not use 30 as measured or universal; ask Nell/Kasia for representative changeover data. |
| S10 | Chat Oct 14 07:58 two weeks all incl. glass, 08:03 owner endorsement; Nov 11 07:55 glass has no target/never had one/MTO. | Current prospective instruction is make-to-order, no glass stock build. Historical denial conflicts with prior instruction. No numerical zero substituted for “none”, no retroactive erasure. Ask Nell for effective date. |
| S11 | Chat Oct 12 08:45 timer off/no more heating; Nov 17 05:52 security says Sun Nov 15 heating from 10:00; Nov 17 07:30 Imre says timer off. Scan p1 WO-2610-07 closed Oct 12; p2 handwritten check Nov 16 off. | Timer setting and heater energy use are distinct. Check on Nov 16 cannot disprove Nov 15 heating. Security report is hearsay; actual consumption unresolved. Ask Imre/Sana/security and inspect meter/logs. |
| S12 | Chat Oct 6 15:48, Oct 15 16:22, Nov 6 16:10 after-hours result waits; Oct 21 14:35 “within the hour”, “never holds the line”. | Delayed result handling is reported; sign-off timing reference point and physical line stoppage unproven. Do not confuse result arrival, release, and line blocking. Ask Greta for timestamps and release rules. |
| S13 | Chat Oct 16 09:30 $600k annual estimate, 09:41 2% of costs; Oct 20 10:12 September gas bill missing; Nov 5 gas separate. | Two available electricity bills sum $111,194.89; illustrative annualized electricity-only $667,169.34 (2-month mean × 12), not annual total energy, especially given November estimate. Cannot establish 2% without total operating cost or validate annual estimate without full invoices. |
| S14 | Chat Oct 28 12:00 and scan p2 July 20 setpoint -2→-1 °C / bypass repair and one-third cooling saving from September assistant pilot. | Reported action supported; saving unverified and same upstream AI lineage. Need pre/post cooling-specific measurement and comparable operating conditions. Do not count repetitions as independent support. |
| S15 | Scan p1 RO normal 14, Nov 16 2.5, Nov 23 2.3 m3/h; WO-2611-04 CIP Nov 20 no gain, WO-2611-05 open; chat Nov 17 10:20, 10:31/10:45, Nov 19 15:58, Nov 23 07:05. | Last measured 2.3 m3/h Nov 23 (83.6% below nominal); report Nov 30 still open. Actual daily blend capacity unknown. Theoretical 55,200 L/day at continuous 24h flow is not output capacity. Need actual hours, stored water, recipes, competing uses. Delivery due Dec 4 is not installed/tested. |
| S16 | Chat Nov 9 07:20 4.8 degrees (scale unstated), Nov 12 14:10 warmth concern; scan p1 Nov 12 14:00 4.9 °C; Nov 13 16:30 repair/recharge and return to service. | Different timestamps and one unspecified unit; not direct numerical conflict. No product safety verdict without limit and exposure duration; no measured full-capacity restoration. |
| S17 | Chat Nov 25 11:15 PET-only B, mostly idle A; ERP week Nov 23–29 B PET SKUs, A 99,439.5 L posted in 5 unique records. | B export is consistent with PET-only plan. A output does not disprove “mostly idle” without runtime; no utilization calculation. |
| S18 | Chat Oct 22 06:05 nights only clean; Oct 6 CIP, Oct 13 Saturday compressor timer; ERP has no shift timestamps. | Do not infer zero night production/energy or continuous compressor shutdown. Ask Sana for shift/equipment logs. |
| S19 | Chat Oct 26 07:15 display still summer time; Oct 30 15:30 last day Ravi/next Monday Kasia, 16:05 departure/16:06 added. | Preserve raw local times and warning; no inferred timezone. Keep Ravi's historical evidence; ask Kasia for late-shift current information. Assignment announced Nov 2, actual continuing tenure not independently confirmed. |
| S20 | Chat Nov 28 12:40: clean starts 14:30, “Tank drained at 18:00.” | Treat both as prospective/ambiguous, not completed events. Tank identity unspecified. Ask Sana for completion if relevant. |

## 3. Replacement specification (implement incrementally)

1. Discover files, fingerprint raw bytes, select a source-aware adapter from content and format. Structured parsing for CSV/XLSX, local OCR for scan/image and rules/controlled semantic extraction for chat. No network or paid model. Keep raw source locations and author attribution.
2. Normalize atomic assertions to the official ten-column CSV. Use typed internal scope (entity, metric, period, unit, source occurrence, logical event, knowledge time). Validate numeric, date, identity and structural constraints. Keep raw evidence and refusal reasons; do not silently repair critical numbers.
3. Append evidence and relations (`duplicate`, `corroborates`, `same_upstream`, `corrects_scope`, `conflicts`, `pending_update`, `distinct_observation`, `not_comparable`). Project single CSV status from independent dimensions. Preserve history and separate observations, plans, contracts and claims. Do not blindly choose source by author or recency.
4. Query by semantic scope, valid interval and known-as-of cutoff. Aggregate only unique eligible events, explicitly label posted versus produced and estimated versus actual. Use deterministic code for arithmetic and eligibility. Any model can propose extraction or compose a grounded response, not invent facts or resolve authority without evidence.
5. Return values with units, valid period, status and exact source; qualify unsupported conditions. If evidence is insufficient, name the gap and appropriate person. Store audit/retention rules separately from query policy. Re-run must be repeat-safe. Keep memory locally; replay only when availability proxy allows evidence.

## 4. Replace the draft tests

| Draft test | Improved acceptance condition |
|---|---|
| Bill total correct | Both photos: all critical fields, reading deltas, per-field A/E/R, tariff quantity × rate with cent rounding, invoice components, issue vs billing period. Rotate/mutate fixtures; do not infer a missing digit merely to make arithmetic balance. |
| Second bill same month replaces first | Exact repeat adds no logical expense; explicit revision preserves earlier as-of answer; unrelated overlapping bills remain separate; unresolved revision conflict blocks a definitive result. No second revision in supplied pack, so test this later with labeled synthetic cases. |
| Litres per product per week | Use ISO Monday–Sunday, posting date, line+SKU, exact duplicates excluded; check every weekly group against `shore-expected-aggregates.csv`. Preserve two equal-sized distinct batches. No zero filling or physical-shift claim. |
| Same file twice gives same store | Identical file/different filename same content, repeated run produces stable logical result; changed content with same name is a new revision candidate. Preserve occurrence lineage where applicable. |
| Missing tests | Merge semantics, genuine missing cells, decimal/date locale, both scan pages and annotation, explicit unknown chat response, scope correction, authority conflict, dependent claim, stale observations, unsupported/corrupt file refusal, no future evidence, deterministic output. |

Existing strengths worth retaining: simple dotted keys, explicit units, source citation, no-answer behavior and repeat-safety intent. The append-only evidence store can still expose a small fast materialized view. The critical change is that the view is derived from evidence and query scope, not the sole historical truth.

## 5. Evidence gaps and escalation

| Missing or insufficient input | Cannot answer reliably | Who/what to ask |
|---|---|---|
| Bank settlement, full electric/gas invoices, annual operating costs | Paid amount, total energy cost, 2% share | Tomas; payment records and missing gas bill |
| Meter revisions / cooling submeter, comparable production and weather loads | Actual November consumption, validated cooling savings | Tomas, Imre; meter and pilot evidence |
| Approved supplier amendment and full contract terms, BOM | New applicable price, product cost | Tomas; signed amendment, component usage |
| Production/shift timestamps, complete ERP export, downtime/runtime | OEE, shift totals, real bottleneck, idle fraction | Nell, Kasia, Imre |
| Current stock, demand, customer orders, quality release times | Stockout, forecast, available-to-sell, physical line hold | Nell, Greta |
| RO runtime, tank levels, recipe/water uses, delivery/installation/test | Current RO health and daily blend capacity | Imre, Nell |
| Verified heater logs and safety/quality limits | Sunday heating and cold-store product safety | Imre, Sana, Greta |
| Authentic receipt timestamps, timezone | Exact historical replay, absolute event times | Plant document log and timezone; otherwise explicitly label proxy |

These gaps are not new numeric facts. Their presence defines when the assistant must qualify or abstain. No external evidence was introduced.
