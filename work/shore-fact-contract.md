# Fact contract v1.1

Design baseline for manual Shore and automatic Shallows, updated after the supplied-set Shore review. `shore-statuses.md` is the authoritative annotation convention and `shore-facts.csv` the frozen reference. Do not modify the official public schema to accommodate internal metadata.

## 1. Public CSV

Exact header, order and spelling:

```csv
fact,value,unit,period_start,period_end,status,source_file,source_place,stated_by,stated_on
```

UTF-8, comma-delimited, standard CSV quoting, header exactly once, LF newline. All columns serialize as strings. Use decimal point, no grouping separators, no scientific notation, no NaN/Inf; preserve significant financial precision and normalize negative zero. Dates are ISO `YYYY-MM-DD` or empty when unsupported. Empty is not zero, and not a literal "N/A". Do not invent dates, people or units to fill cells.

| Field | Contract |
|---|---|
| fact | Lowercase dotted canonical key identifying metric and entity/context; reserved `file` for Shallows summaries only |
| value | One atomic numeric, categorical, boolean (`true`/`false`) or short text assertion; blank for explicitly unknown value |
| unit | Canonical unit for numeric values, including denominator; blank for text or unstated units; never assume missing units |
| period_start/end | Inclusive calendar dates of the event, observed interval or explicitly effective policy; point event uses same date; unknown/open boundary blank |
| status | One token from the vocabulary below; no compound strings |
| source_file | Input-relative POSIX path, no absolute paths; same convention for Shore and Shallows |
| source_place | Precise page/section/row/cell/message; include qualifier if needed; no generic filename-only references |
| stated_by | Explicit issuer, author or attributed speaker; for ERP the Entered by identifier (not necessarily observer); blank if unknown |
| stated_on | Date of statement, report or issue; blank if absent. ERP posting date is a recorded transaction date, not guaranteed statement date |

For data/ as input root, use `IMG_4471.jpg`, not `data/IMG_4471.jpg`. Nested relative names retained. Use physical CSV row/line range (header line 1), worksheet name plus A1 addresses, 1-indexed PDF page plus label/row, image page 1 plus section and row label, chat message timestamp plus line number when useful. Preserve original date/time text in provenance or internal record. When a single fact uses multiple locations within the same source, list all in source_place; cross-file evidence remains separate rows in CSV and linked internally.

## 2. Identity and granularity

A fact is an atomic usable assertion, not a document summary or an LLM conclusion. Extract all material business data (quantities, identifiers as scope, policy, observations, actions, schedules, claims, missing records, roles, dates and terms). Do not emit greetings or duplicate boilerplate. Do not use a fixed list of question keys as an extraction filter. Unknown concepts may be represented as safe attributed text or refused if not understood; do not infer a semantic label without evidence.

Key pattern: `<domain>.<entity/context>.<metric>`; use lowercase ASCII slugs and preserve exact identifiers internally. Namespace scope prevents conflation. Period belongs in columns, not a month-only key. Event/record identity (meter, bill, batch, work order, supplier item) belongs in scope or internal identity; deterministic escaping/collision checks required. Examples (illustrative, not complete gold):

| Domain | Example canonical key | Meaning |
|---|---|---|
| Electricity | `electricity.meter.el-7730-1182.bill.26-110-0412.total_due` | Invoice liability, not payment |
| Electricity | `electricity.meter.el-7730-1182.day.consumption` | Interval consumption; read type per field |
| Production | `production.line.b.sku.cl-p15.order.po-26-41200.batch.b01130.packed_quantity` | Posted packed litres; row-specific scope |
| Equipment | `equipment.ro.permeate_flow.nominal` / `equipment.ro.permeate_flow.observed` | Nominal and observed never merged |
| Maintenance | `maintenance.work_order.wo-2611-05.status` | Documented open/closed state, not equipment health |
| Procurement | `procurement.halvorsen.can-330-b.unit_price` | Distinct versions scoped by supplier, item, unit, validity, agreement and evidence |
| Policy | `inventory.glass.cover_target` / `inventory.glass.replenishment_policy` | Target and policy separate |
| Changeover | `production.line.b.changeover.cl-p15.le-p10.observed_duration` | Only if product mapping is explicit/verified; otherwise preserve source wording |
| Staff | `staff.line-b.late-shift.lead` | Role assignment, not universal source authority |

ERP: one packed quantity per distinct logical order/batch/line/SKU event, with metadata in scope and source; extract independently useful attributes when needed (e.g. product descriptions), avoid inflating a row into meaningless repeated fields. Preserve exact repeated rows as `duplicate` evidence in the CSV; exclude from totals. Similar quantities alone are not duplicate evidence. Same business identity with changed content requires review rather than blind merge. If unseen export has split postings, do not assume one batch = one event. Group weekly by ISO Monday–Sunday and posting date, label as posted quantities, not physical production. Materialized weekly totals are optional derived rows, never added back to raw sums.

## 3. Status vocabulary (frozen for supplied-set review)

| Status | Meaning | Example |
|---|---|---|
| documented | Source explicitly records an assertion, not independent proof | Total due, work order status |
| actual | Source labels meter reading actual or explicitly measured and not estimated | October energy |
| remote_read | Source labels meter reading remotely read | Demand kW |
| estimated | Source labels value estimated, or attributed numeric estimate | November consumption; annual estimate |
| reported | Attributed human report, not independently validated | Four batches reported by Kasia |
| planned | Future intent, due date or schedule, not completion | Membranes due Dec 4 |
| unverified_claim | Unsubstantiated performance claim, hearsay or unclear basis | Pilot cooling saving |
| unapproved_update | Announced commercial revision lacking evidence of acceptance | December price notice |
| conflicted | Same semantic scope and incompatible evidence; not merely different dates | Disputed policy history when applicable |
| superseded | Explicitly corrected/withdrawn assertion; history retained | Prior statement when actual replacement is supported |
| duplicate | Repeated logical record that must not contribute again | Exact repeated ERP row |
| derived | Deterministic calculation from cited inputs, not a new observation | Sum of posted litres |
| unknown | Source explicitly says value unknown or evidence necessary to state it absent; blank numeric value | Daily blending capacity not known |
| read / refused | File summary only | Shallows file disposition |

Internal dimensions are independent: evidence_kind, resolution_state, temporal_state, extraction_validation and derivation/dependencies. A fact may be documented and conflicted, or derived from estimated inputs. CSV projection precedence for assertion rows: duplicate > superseded > conflicted > unapproved_update > unknown > planned > unverified_claim > estimated > remote_read > actual > derived > reported > documented. A derived result with estimated input projects `estimated`, retains derivation internally. A pending price remains `unapproved_update` when its conflict is between different authority types, recorded as a conflict relation rather than a symmetric same-authority contradiction. Do not use a blanket rule to mark every row in a file estimated. Staleness is query-time, not destructive mutation. Status is a classification of evidence, not a numeric confidence score. Gold must use the same projection as CLI for evaluation.

## 4. Time semantics

Valid/event time, source stated time, ingestion/knowledge time and query as-of time are distinct. Store real knowledge time when available; distinguish actual ingestion wall clock from historical replay proxy. For queries use `(valid_at or interval, known_as_of)`. Only evidence known by the cutoff can participate. An October bill issued Nov 5 cannot be used to answer an as-known-on Oct 31 question. A past event mentioned later is not available before the statement. In replay, proxy availability is explicitly marked and never passed off as actual receipt.

- Bill consumption and amounts: full billing period, issue date as stated_on; current/previous register readings use their endpoint if supported, otherwise record relation to interval, not invented timestamp. Due date is a separate planned/obligation fact; payment not inferred. Day/night tariff window scope retained.
- Maintenance: event date from row or explicit relative time; report date as stated_on (handwritten date is date of check, not proven date of note); open work order is a reported state at report date, not indefinitely valid health.
- Contract: 2026-04-01–2027-03-31 inclusive; unsigned update effective from 2026-12-01, end unknown. Stated_on empty when document issue/signing date not shown. Chat Nov 13 reports receipt of a new sheet but does not conclusively identify the embedded update.
- Chat: stated_on from timestamp; explicit relative dates resolved against local message calendar (yesterday, next Monday etc.) only when unambiguous. Do not invent timezone or correct display time silently. Policy date = stated effective date if explicit; if no effective date, use statement date only as documented prospective planning instruction, flag assumption; never retroactively rewrite historical facts. For recurring rules preserve recurrence as value/context, not fake continuous observations.
- ERP: period_start=end=posting date for posted quantity; stated_on empty unless actual statement/entry date explicitly supported (do not duplicate posting date by default). Preserve original timestamp/locale if known.
- No date for nominal reference if unknown. Unknown start/end blank, with internal boundary meaning `unknown` versus `open`. No future event becomes completed just because its due date passes.

## 5. Units and numeric validation

Use `Decimal` for money, tariffs, litres and calculations. Unit vocabulary includes `USD`, `kWh`, `kW`, `L`, `m3/h`, `degC`, `min`, `h`, `day`, `week`, `%`, `batch`, `item`, `USD/kWh`, `USD/kW`, `USD/day`, `USD/1000_items`, `USD/label`, `USD/kg`, `kg`, `person`, `result`, `year`, `L/day`. `%` values are percentage points in the range of the metric (60 means 60%, not 0.6); no blind universal clipping. Preserve currency and scale; compare only compatible units. Parse dates per field and locale evidence, with explicit ambiguity handling. Parse decimal separators based on layout and source schema; ambiguous strings like `1,234` without context are not guessed. Excel numeric cells use decimal conversion and justified precision, e.g. normalize binary float artifacts without rounding away 0.0415 USD/label. Check bill component totals, reading deltas, quantity × rate with cent rounding (provisional half-up, tolerance one cent per line, report differences); never silently repair printed amounts. Minimum orders use actual component count or kg only where supported, otherwise original value and unknown unit. A chat temperature of 84 without explicit unit, or 4.8 stated only as degrees without a scale, is not automatically degrees Celsius.

## 6. File summary and refusal contract

Exactly one summary per discovered regular input file (including unsupported type), `fact=file`; value is the number of emitted assertion rows for this file, including flagged duplicate/unknown rows, excluding summary and separately computed cross-file aggregates. `unit` and dates blank, `source_file` as above, `stated_by` blank. On success status `read`, source_place blank or concise coverage note. On refusal status `refused`, value `0`, source_place stable reason code plus detail, no assertions committed for that file. File-level atomicity is a deliberate conservative choice: if any material required section is unreadable, structurally ambiguous or unsupported, refuse the file rather than claim complete extraction. Optional explicitly absent fields may be blank/unknown with explanation. Explicit semantic ambiguity in a readable source is recorded as uncertainty, not a parser failure. Unknown text outside supported domain is retained only if it can be faithfully attributed without inventing interpretation; otherwise material unknown content triggers refusal. Nonmaterial chatter ignored under documented coverage rules. Per-file exception isolation; fatal CLI/output failures exit nonzero, individual refusals do not abort the batch. No hidden partial success. Diagnostics go to stderr (not CSV columns); failed files do not contaminate the store. Source names sorted; within-file order deterministic; conflict projection applied after all eligible assertions are collected. Re-run identical inputs yields byte-identical CSV (runtime not exported). Do not follow symlinks or traverse outside root; output placed outside input root or explicitly excluded.

## 7. Worked examples (not a complete dataset)

```csv
fact,value,unit,period_start,period_end,status,source_file,source_place,stated_by,stated_on
electricity.meter.el-7730-1182.bill.26-110-0412.total_due,56238.89,USD,2026-10-01,2026-10-31,documented,IMG_4471.jpg,p1 Total due,Kestrin Energy,2026-11-05
electricity.meter.el-7730-1182.day.consumption,293600,kWh,2026-11-01,2026-11-30,estimated,IMG_4502.jpg,p1 Charges Day energy; Meter readings Day E,Kestrin Energy,2026-12-03
equipment.ro.permeate_flow.observed,2.3,m3/h,2026-11-23,2026-11-23,documented,scan_20261130_0912.pdf,p1 Measurements RO permeate flow 23/11/2026,Imre Kader,2026-11-30
procurement.halvorsen.end-202-t.unit_price,22.60,USD/1000_items,2026-04-01,2027-03-31,documented,Halvorsen_price_list_2026.xlsx,Price list 2026!A10;D9:D10 merged;A3;A23,Halvorsen Packaging; Lumera Drinks,
procurement.halvorsen.end-202-t.unit_price,25.31,USD/1000_items,2026-12-01,,unapproved_update,Halvorsen_price_list_2026.xlsx,Price update Dec!A9:D9;A1:A3,Halvorsen Packaging pricing team,
```

These demonstrate the contract, not all facts or final annotation choices. The report's measurements are `documented` unless explicit measurement method warrants `actual`; the word “Measurements” alone does not establish a meter read type. See `shore-statuses.md` for reconciled edge cases and the explicit projection choices.
