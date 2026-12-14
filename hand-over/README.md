Stopped at Open Sea (Depth 4): all four technical deliverables implemented and measured locally. The candidate attempted Docker verification on macOS, but Docker Hub returned 403 for the Ubuntu 24.04 manifest before container tests could run; target remains NOT VERIFIED. Full AI-chat record also remains open.

# Hand-over | Interaction designer

## What you inherit

A small offline evidence pipeline, not a finished conversational product. It reads supported electricity bills, maintenance reports, ERP exports, packaging price workbooks and timestamped chat. The official CSV interface is fixed. The optional SQLite store preserves competing assertions and dates; a typed query engine returns `supported`, `qualified` or `abstain`, a value if permitted, evidence IDs, source locations, validity scope, `known_as_of`, availability basis and a reason. The actual interface can be inspected with `work/shallows-ingest/knowledge.py`. Free-form question routing, visual UI, authentication and autonomous plant actions are not implemented.

## What the assistant can say / must not say yet

The examples below use the documented baseline receipt scenario. All numbers are source-recorded or calculated from visible records, not independent confirmation of physical events.

| User intent | Safe response and source | Do not say |
|---|---|---|
| Electricity in October | The October bill states **USD 56,238.89 due**, covering Oct 1–31, issued Nov 5. Cite `IMG_4471.jpg`, p1 total due. | It was paid in October; all annual energy cost is known. |
| Electricity in November | **USD 54,956.00 due**; day/night readings are estimated, maximum demand remotely read. Cite `IMG_4502.jpg`, p1. | The estimated consumption is actual or the bill is settled. |
| Packaging price in December | Signed baseline **USD 96.40 per 1,000 CAN-330-B**, versus unsigned **USD 106.04 per 1,000**. Cite both sheets of `Halvorsen_price_list_2026.xlsx`; ask Tomas before purchase. | The latest price is automatically approved; a contract's legal effect is settled. |
| November packed volume | **1,521,652 L** from 107 distinct visible ERP posting identities; 5 repeated occurrences excluded. Cite `ERP_export_packing_Nov2026.csv` and contributing rows. | All production, actual shift output, saleable stock, or sales equal this figure. |
| Current RO capacity | Last recorded flow **2.3 m³/h on Nov 23** vs nominal 14. Current flow not established. Cite maintenance p1 §2 and chat on Nov 23; ask maintenance for new measurement. | Membranes arrived or repair completed on Dec 4; daily blending capacity follows from flow × 24. |
| Glass stock policy | Latest prospective instruction is make-to-order/no cover target; earlier two-week policy and later denial dispute the past. Cite chat Oct 14 and Nov 11. | Glass never had a cover target, or the conflicting history can be deleted. |
| Energy savings / tank / quality | Report the claims with attribution and date; request measured cooling data, heater runtime or sign-off/line-stop logs. | Pilot's one-third saving is verified; timer setting proves no heating; a universal quality delay/line-stop conclusion. |

## Interaction contract

- **Supported** — show “Recorded for [period]” plus amount/unit and source. Do not label it independently proven. Show when the record was stated and the availability basis; never substitute the invoice date for the billing period.
- **Qualified** — use “Estimated”, “Last recorded”, “Unapproved change” or “Reported” in the primary answer, not hidden in a tooltip. Show conflicting alternatives side by side and the next responsible person. Do not turn a qualified amount into an action recommendation.
- **Abstain** — clearly explain what is missing or disputed, show relevant evidence, and offer a concrete question to the appropriate person. No numeric placeholder, no “0” for missing data, no confidence percentage fabricated by the interface.
- **Source view** — every answer opens the original file at its page, cell, row or message time where possible. Keep both versions and the identity of the speaker. Explain `known_as_of` as “what was available by this date”; if dates are proxies, display “reconstructed scenario”, not actual historical visibility. The original source pack must be retained privately by the plant.
- **Correction flow** — display competing claims, require an authorized reviewer to confirm the evidence, scope, effective date and reason. Reviewed corrections are append-only links. No automated supplier order, machine control, quality release, or message to staff. Revalidation suggestions are a queue, not proof that an issue is resolved.

## Measured results

| Check | Result | Scope |
|---|---|---|
| Automated tests, current local rerun | 99/99 | Debian 13 / Python 3.13.5; target OS still not verified |
| Extraction | 394/396 nine-field exact matches; 396 assertions + 6 file summaries | Supplied set; two scope differences kept in score |
| Provenance / critical visual spot checks | 396/396 location alignments; 56/56 selected visual fields | AI-assisted, not independent human annotation |
| Synthetic hold-out / negative controls | 68/68 exact matches; 1,000 label permutations (max 6/68); opaque filenames invariant; gold canary refused | Curated synthetic suite; not hidden-set accuracy |
| Earlier transformed/adverse controls | 394/396 matches across six transformed files; 11/11 expected outcomes; real truncated PDF refused | Phase 5 curated cases |
| Reasoning / ERP | 26/26 cases; 27/27 weekly line/SKU totals | Rechecked final baseline store |
| Replay | 23/23 checks; 10/10 repeated weekly digests | Proxy receipt schedule, three audited runs and final baseline repeat |
| Target clean installation | **Not verified — build blocked** | Docker Desktop/Engine available on macOS; Docker Hub returned 403 while resolving `ubuntu:24.04`; no container tests ran. Exact log and retry steps are in `work/deep-final-evidence/docker-target-attempt-2026-12-14/` and `DOCKER-VERIFICATION.md`. |

The two conservative mismatches are the unscoped electricity total in the maintenance report and an attributed acknowledgment without assuming the speaker's job role. The new synthetic pack tests new values, entities, filenames and supported document forms, but its grammar is curated; performance on arbitrary new formats is not established. A timestamped but unmapped chat message may be stored verbatim and unverified. Read status means a supported parser completed, not that every claim is true. Hidden evaluation and independent human review are unavailable.

## First next step

Run the three example queries in `work/README.md`, design the three answer states, and use the refusal and ambiguity examples for usability testing. Ask the plant to provide a trusted receipt-time log, invoice payments, measured equipment runtime/flow, contract approval records, stock/orders and quality release events before expanding into operational recommendations.
