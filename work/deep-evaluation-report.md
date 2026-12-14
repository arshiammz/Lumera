# Deep Water — evaluation and reliability report (Phase 5)

**Historical Phase 5 checkpoint.** Its 78-test result predates the post-review 96-test suite and independent synthetic hold-out. Current release evidence is in `deep-final-verification.md` and `shallows-holdout-evaluation.md`.

**Scope:** original six files, transformations of these same files, curated negative tests, synthetic store scaling. This is a development-set evaluation, not independent hidden-set accuracy. `deep-design.pdf` is the official one-page deliverable. The frozen Shore annotations and the official CLI are unchanged. The supplied-set runtime has no access to the gold; all reference lookups in the audit scripts are evaluator-only.

## Results and release gates

| Gate | Actual result | Disposition |
|---|---|---|
| Reference integrity | All 9 source hashes and seven reference-audit groups verified; gold SHA unchanged | Pass |
| Original source coverage and CSV contract | 6/6 read; 396 assertions + 6 correct summaries; 396 valid structural locators | Pass |
| Exact extraction (nine fields, multiset, Decimal-normalized numeric representation; locator scored separately) | 394/396 = 99.49% precision, recall and F1 | Pass internal 98% precision / 95% recall targets; 2 scope mismatches remain |
| Critical visual spot checks | 56/56 AI-assisted manual source transcriptions agree in key, value, unit, status, interval, stated date and locator anchor | Pass selected checks; not independent human accuracy |
| Source-location alignment | 396/396 align to frozen annotation locations and raw structured anchors where applicable | Pass alignment; not comprehensive semantic provenance accuracy |
| ERP | 107 unique from 112; 5 duplicate occurrences; 1,521,652 L; 27/27 week-line-SKU groups | Pass |
| Metamorphic variants | 6/6 read, 394/396 exact matches after evaluator-only filename remapping | Pass selected transformations, not unseen formats |
| Negative + positive controls | 11/11 end-to-end file outcomes; 9 deliberately invalid files refused, 2 supported controls read; 0 unsafe acceptances and 0 false refusals | Pass curated cases |
| Truncated report | Actual page 1 of 2 alone refused with zero facts | Pass after fix |
| Knowledge policies | 26/26 real-data scenario checks; 27/27 grouped totals; all 5 ancillary temporal/lineage/integrity checks | Pass on proxy schedule |
| Regression | 78/78 tests (65 inherited + 13 new) | Pass local |
| Repeatability | Original runs 23.2293 and 23.0230 s, byte-identical to Phase 4; final run after page guard also byte-identical | Pass local |
| Clean official environment | Ubuntu 24.04 / Python 3.12 not available here | **BLOCKED / NOT VERIFIED** |
| Independent semantic review and hidden set | Unavailable | Not claimed |

## Method and evidence

From `work/shallows-ingest`, run:

```sh
python evaluate_reliability.py /path/to/original/data /tmp/lumera-deep-empty
python audit_provenance.py /path/to/original/data /tmp/lumera-deep-empty/facts.csv /tmp/provenance.csv
python audit_visual.py /tmp/lumera-deep-empty/facts.csv /tmp/visual.csv
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -q -p no:cacheprovider
```

The first command verifies hashes, launches CLI subprocesses, records times, runs the test suite, generates transformations and adversarial inputs in temporary folders, rebuilds memory from raw sources and exercises the query and scaling paths. The original filenames in evaluation code select fixtures, not runtime parser inputs. `deep-evaluation.json` is the consolidated measured report; `deep-evidence/` contains actual detailed outputs and logs. The initial local suite reported 76 tests; two tests for printed page counters were added after the initial runs. The final 78-test suite, truncated PDF, full original rerun and fresh database build are recorded separately. No historical metric was silently replaced. The rebuilt DB has the same logical facts but a different ingestion timestamp; the earlier bundled Shallows DB and its graph/results are retained as a coherent Phase 4 snapshot.

The location audit uses multiset-compatible nine-field signatures and explicit anchor comparisons. The two narrower-scope mismatches are aligned **only** for the location audit; exact extraction remains 394/396. ERP checks directly compare identity, raw quantity, posting date, unit and actor to the cited row. Workbook audit reads actual cells, merged ranges and the frozen sheet/anchor; direct numeric and description checks are used where applicable. Chat validates actual line, timestamp and speaker plus annotated message alignment. Images and scan check page/section anchors; 56 selected fields were separately visually transcribed from the source images and matched. During audit development, range endpoints (A1:A3 includes A2) and the two distinct same-day 2.3 m3/h statements required anchor-aware matching; initial naive checks flagged them incorrectly. A second human reviewer has not verified every statement. The location check is not independent proof of semantic entailment.

## Transformations and failure cases

Each transformed input retains its original semantics. The complete set is rerun, not individual mocked OCR strings. All six file names changed; ERP became a BOM/CRLF tab-separated export with reversed columns; Excel sheets were renamed and reordered with the merge preserved; October and November photographs rotated by an additional 180° and 90° respectively and stored as PNG; the scan was renamed without changing content; chat converted to BOM/CRLF. The evaluator maps transformed filenames back to the original for comparison and excludes locator text from the exact-match metric. 396 assertions, 394 exact matches, 27 exact groups in 24.7284 s. This does not establish robustness to new report language or a different invoice design.

The negative suite includes unsupported binary, unknown header, ambiguous number with an otherwise valid row, unreadable image, truncated PDF bytes, invalid UTF-8, corrupt XLSX, genuinely missing price, and cropped invoice. All nine produced zero facts, explicit refusal reasons, and did not block the valid CSV and the valid timestamped chat control. The adversarial chat text was kept verbatim as an unverified claim, never interpreted as an instruction. An additional real truncation check extracted only p1 with `pdfseparate -f 1 -l 1 original-report.pdf report-%d.pdf`; the printed `page 1 of 2` mismatch now triggers refusal. This check is not guaranteed when the printed counter is absent or unreadable.

## Defects found and repaired

| Defect | Consequence before fix | Fix and evidence |
|---|---|---|
| ERP identity included line and SKU, so same order/batch with changed line or SKU escaped within-file conflict | Wrong total / conflicting attribution | Group by order + batch; two new parameterized regression checks |
| Multiple overlapping ERP files could each mark the same posting documented in snapshot CSV | Duplicate totals | Cross-file conservative projection; retain occurrences and mark duplicate or conflict; three new tests |
| Pending price branch could mask a third blocked/conflicted assertion | Inappropriately qualified purchase baseline | Return no baseline if any other active status exists; one test |
| Reported-bill fallback could ignore an explicit conflicting claim | Inappropriately qualified bill | Require all active candidates to be agreeing reports if no invoice; one test |
| A partial report with legible printed page count could pass | Missing page silently treated as full file | Validate printed sequence/total; two tests and actual one-page input refusal |

Additional regressions cover formula price, unsupported currency, output inside input root, and adversarial chat. The five defect classes were identified by inspection and targeted tests; the original supplied set remains byte-identical. Cross-file dedup uses normalized order/batch, date, unit, value, scope and actor; the CSV schema does not expose a complete original-row fingerprint, so semantic identity across systems is not proven. The stronger query path still checks temporal visibility separately.

## Error analysis and critical answer behavior

- Two extraction mismatches are kept in the score: scan October consumption does not name a meter, and the chat acknowledgement does not independently establish the speaker's organizational role. Avoid silently enriching either from context not present in the input folder.
- Invoice arithmetic guards do not prove all OCR text correct, especially meter/account identifiers. OCR confidence, multi-read disagreement and review of critical non-arithmetic fields are outstanding. Invoices with more complex taxes, credits, prior balances, currencies or layouts may refuse. The current bill parser may stop after the first complete result; variant disagreement is only checked among successfully attempted parses.
- Novel chat phrasing may fall back to unverified text; a recognized line may contain additional clauses not extracted. Maintenance vocabulary and workbook grammar are bounded. Missing data is not zero. A signed contract is not legal proof of the effect of a later amendment.
- Query scenarios show October bill unavailable before issue proxy, November total qualified due to estimates, payment unknown, price baseline versus unapproved update, glass policy disagreement with cutoff isolation, RO 2.3 m3/h only a last observation, no blending capacity or confirmed repair, no verified cooling savings, and no global annual energy cost. No natural-language answer generator is deployed: typed query policies are the measured answer layer.
- Availability dates for ERP/workbook and other documents are proxies, not observed arrival timestamps. The 26 scenarios establish correctness under those assumptions. Weekly replay and retention/compaction measurements are Phase 6, not yet performed.

## Scaling and resource profile

The synthetic stress case inserts N unique posting assertions (12.5 L each) into a fresh SQLite DB, queries the whole group five times, and re-adds the exact document. Correct totals and zero inserted on repeat are required. No OCR, filesystem source ingest, concurrent clients, JSON serialization, or large conflict groups are included. Five timings per size are illustrative local medians and maxima, not service p95.

| N | Insert s | Query median ms | Query max ms | Database bytes | Total L |
|---:|---:|---:|---:|---:|---:|
| 1,000 | 0.03801 | 20.6095 | 23.5238 | 1,064,960 | 12,500 |
| 5,000 | 0.13301 | 111.6596 | 115.7766 | 5,160,960 | 62,500 |
| 10,000 | 0.28341 | 233.4856 | 272.5141 | 10,276,864 | 125,000 |

All 3/3 sizes passed; query time and storage increase with count. On the supplied 396-assertion database (479,232 bytes), the median of 26 heterogeneous queries is 2.837 ms, max 5.664 ms (not p95). Raw DB rebuild took 23.0742 s. No token usage or paid API calls; Tesseract is a local OCR engine, not a trained or generative language model. No energy/dollar extrapolation or measured weekly memory cost is claimed. Next: use prefix-scoped indexes and aggregate materialization if load requires it; full graph generation can be quadratic for large same-key groups. Evidence pagination, performance on hot keys, and concurrent writer behavior remain unbenchmarked.

## Reproduction on required target (open gate)

Current measured environment: Debian 13, Python 3.13.5, Tesseract 5.5.0, installed Poppler, Pillow 12.3.0, openpyxl 3.1.5, pytest 9.0.2. A new venv with no inherited site packages was populated from locally available installed dependency files (not a fresh pip install). No Python 3.12, Docker or Podman executable was available; `unshare -n` was denied. The runtime has no network calls by design, but OS-level network isolation has not been demonstrated locally. Do not claim the official clean environment requirement has been met. `verify_target.sh` (shell syntax checked only) automates Docker build, offline test and official ingest with the original input, captures versions and enforces smoke gates. On a Docker-enabled machine run `bash work/shallows-ingest/verify_target.sh /absolute/path/to/data /absolute/path/to/empty-output`. Docker build may download free dependencies during installation; runtime uses `--network none`. Review critical fields and exact differences after run; smoke gates alone do not prove full correctness. Phase 7 must retain this blocker unless the actual target run succeeds.
