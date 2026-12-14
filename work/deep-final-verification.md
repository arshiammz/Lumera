# Final verification | Phase 7 plus post-review hardening

**Release status:** all four depth artifacts, the hand-over and the post-review evaluation pack are assembled. Local checks pass. The candidate attempted the official Docker target run on macOS, but image build was blocked by Docker Hub `403 Forbidden` for the `ubuntu:24.04` manifest before any container tests ran. Ubuntu 24.04 / Python 3.12 therefore remains **NOT VERIFIED**. The candidate's full readable AI-chat transcripts also remain open. This is not a claim of full submission clearance. Confidential.

## Current environment and execution

- OS: Debian 13 (not Ubuntu 24.04).
- Python: 3.13.5 (not Python 3.12).
- Tesseract: 5.5.0; Poppler: 25.06.0.
- Pillow 12.3.0; OpenPyXL 3.1.5; pytest 9.0.2.
- The local verification wrapper successfully applied a Linux seccomp filter denying socket creation/connection syscalls and verified that an IPv4 socket could not be created. The filter was inherited by child OCR processes. This is a local offline check, not a production sandbox.
- The candidate's Mac has Docker Desktop 4.51.0 and Docker Engine 28.5.2 (`linux/arm64`). Docker is available, but the build fails before Dockerfile execution because the Docker Hub manifest request for `ubuntu:24.04` returns HTTP 403. The container's OS/Python version and all in-container checks remain unverified. See `deep-final-evidence/docker-target-attempt-2026-12-14/`.

## Current measured gates

| Gate | Current result | Scope / evidence |
|---|---:|---|
| Original source identity / frozen Shore reference | 9/9 source hashes; 396/396 annotation rows validated | `deep-final-evidence/gold.log` |
| Automated tests | **99 passed, 0 failed** | Local Debian/Python 3.13.5; seccomp socket denial; `deep-final-evidence/tests.log` |
| Official Shallows ingestion | 6/6 files read; 396 assertions + 6 file summaries; about 29.8 s wall | Original raw assessment data, local offline run; `facts.csv`, `ingestion.log` |
| Supplied-set exact comparison | **394/396 = 99.49%** precision and recall | Exact nine-field occurrence comparison, Decimal-normalized numeric strings; `extraction.json` |
| Source locator structure | 396/396 | Structural alignment only; not independent semantic entailment; `provenance.csv/json` |
| Selected visual transcription | 56/56 | AI-assisted selected fields, not independent human annotation; `visual.csv/json` |
| ERP | 112 occurrences, 5 repeats, 107 eligible, 1,521,652 L; 27/27 groups | Posted quantities only, not physical production; `extraction.json` |
| Temporal/query regression | 26/26 cases; 27/27 aggregates | Existing SQLite snapshot; `knowledge.json` |
| Synthetic hold-out | **68/68 exact matches**, 5 read / 1 refused | New fictional CSV/XLSX/PNG/PDF/chat inputs; `shallows-ingest/evaluation/results/` |
| Label permutation negative control | 1,000 permutations; mean 1.185/68, p95 3/68, max 6/68; empirical p=0.000999 | Metric-sensitivity test, not ML model training |
| Leakage / filename controls | 16 runtime files, no gold imports/path; canary refused; 68/68 semantic filename invariance | Static source audit + black-box canary; evaluation report |
| Replay | 23/23 checks; 10/10 repeated weekly digests | Earlier measured three-run physical replay and final repeat; proxy arrival schedule, not actual receipt history |
| Deep Water design | One landscape A4 page | Updated `deep-design.pdf` |
| Target Ubuntu 24.04 / Python 3.12 | **NOT VERIFIED — build blocked** | Docker Desktop/Engine available; Docker Hub `ubuntu:24.04` manifest returned 403 before build; see `docker-target-attempt-2026-12-14/build.log` |
| Full AI conversation record | **OPEN** | Current review note is not a replacement for full transcripts; candidate export required |

## Code changes in this hardening pass

1. **OCR disagreement checks:** image invoices no longer stop at the first complete OCR parse. The parser compares distinct successful candidates for meter/bill identity, numeric/unit/scope fields and required identity fields. Optional customer text is compared when present in both candidates. A material disagreement fails closed. Candidate work is bounded to the first header-recognized orientation, one small deskew and a sparse-layout pass.
2. **PDF OCR reliability:** required PDF pages are rendered in one Poppler process at a fixed 2,100-pixel scale and OCRed page by page. This avoids repeated Poppler process launches that intermittently stalled on the scanned two-page report in this environment. Local OCR tools run without a shell and have a hard process-group timeout, including cleanup of descendants. A joined OCR asset label (`AandB`) is normalized as a structural separator, and the leading letter of a fault description is normalized for stable output. No guessed numeric digit is inserted.
3. **Correction proof:** a reviewed correction requires three distinct assertions, an independent third source path and content hash, matching fact key/value/unit, a proof status accepted for corroboration, and a proof interval covering the effective date. It rejects same-ID, same-document, byte-identical-copy, mismatched-proof and impossible temporal cases.
4. **New tests:** regression coverage increased from 89 to 99 tests, including OCR variant disagreement, maintenance OCR normalization and correction proof/temporal negative cases.
5. **Independent synthetic evaluation:** a new 68-assertion reference was authored separately from the runtime. Label shuffle, opaque filenames, static reference audit and gold-canary tests are included and reproducible.

## Exact differences and repeatability

The frozen original Shore reference was not edited. The two previously documented scope mismatches remain:

- Maintenance report electricity total is emitted as `electricity.total_consumption`; the reference scopes it to a meter without an explicit meter ID in that report.
- The chat acknowledgment “Good” is emitted as `inventory.cover_policy.acknowledgement`; the reference labels it as an owner endorsement, which requires role evidence not supplied to the CLI.

The final current output was run twice, including once under the local seccomp wrapper, and the two final outputs are byte-identical (SHA-256 `4b95f291e9c0f27b995597a252b31d2c9f6a69574f08c36eb8e2b18f1cf5f93b`). It is not byte-identical to the earlier archived output because OCR source-locator text was normalized and the joined work-order asset/fault text was stabilized. The nine-field comparison remains 394/396. The two scope mismatches were not concealed by relaxing the evaluator.

The evaluator is separate from runtime; the gold is not fed into extraction. The synthetic hold-out is curated around supported grammars and is not hidden-set or production accuracy. The reference itself has not received a second independent human annotation. Arrival dates in Open Sea remain documented proxies. No paid model or external network inference is used.

## Reproduction

From `work/shallows-ingest/`:

```bash
export PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 PYTHONDONTWRITEBYTECODE=1
python verify_local_offline.py -m pytest -q -p no:cacheprovider
python verify_local_offline.py ingest.py /path/to/original/data /tmp/facts.csv
python evaluate.py ../shore-facts.csv /tmp/facts.csv --aggregates ../shore-expected-aggregates.csv
python audit_provenance.py /path/to/original/data /tmp/facts.csv /tmp/provenance.csv
python audit_visual.py /tmp/facts.csv /tmp/visual.csv
python evaluation/run_holdout.py --input evaluation/fixtures/input --output-dir evaluation/results --permutations 1000
```

On a Docker-enabled host, run `bash verify_target.sh /absolute/path/to/data /absolute/path/to/new-empty-output`. Only update the target status after the actual image reports Ubuntu 24.04 / Python 3.12 and the tests plus original CLI succeed. If it fails, retain the actual log and report the failure. Before hand-in, the candidate must add all readable full AI chat transcripts privately under `ai-record/`, review the AI-use statement, remove no disclosure of AI assistance, and complete the employer's hand-in form personally. See `../hand-over/submission-checklist.md`.


## Fresh local re-run after documentation and target-script updates

A fresh re-run was completed on the authoring host and retained under `deep-final-evidence/local-rerun-2026-12-14/`:

- Automated suite: **99 passed**.
- Original six-file ingestion: **6 read / 0 refused**, approximately 31 seconds on this host.
- Frozen reference: **394/396** exact nine-field matches; precision and recall 99.49%; ERP aggregates **27/27** exact.
- Provenance locator audit: **396/396**.
- Selected visual audit: **56/56** (AI-assisted; not independent human annotation).
- Synthetic hold-out: **68/68**, 1,000 label permutations, filename invariance, runtime reference audit and gold canary all passed.
- Target script syntax: `bash -n verify_target.sh` passed.

This fresh local run is still Debian 13 / Python 3.13.5. It does **not** close the Ubuntu 24.04 / Python 3.12 Docker gate.

## Docker target attempt (14 December 2026)

`work/shallows-ingest/verify_target.sh` is intended to perform the complete target acceptance run: fresh Ubuntu 24.04 image build, Python 3.12 assertion, automated tests, offline ingestion of the original six files, frozen-reference and ERP checks, 56-field visual audit, 396-row provenance audit, and the 68-assertion synthetic hold-out with 1,000 label permutations, filename invariance and leakage/canary controls.

The candidate ran the command on macOS. Docker Desktop 4.51.0 / Engine 28.5.2 (`linux/arm64`) were available. The build failed at the first `FROM ubuntu:24.04` metadata request: Docker Hub returned HTTP **403 Forbidden**. This happened before any Dockerfile `RUN` instruction, so Python 3.12, pytest, ingestion and all subsequent target gates did not execute. No `target-summary.json` was generated. The exact log and machine-readable metadata are retained in `deep-final-evidence/docker-target-attempt-2026-12-14/`.

**Status remains NOT VERIFIED (external registry access blocker).** Retry after Docker Hub access is restored: sign in to Docker Desktop, run `docker login` and `docker pull ubuntu:24.04`, then rerun `bash verify_target.sh` with the original `data/` directory and a new empty output directory. Detailed macOS steps and troubleshooting are in `../DOCKER-VERIFICATION.md`. Do not claim target success until the script prints `TARGET VERIFICATION PASSED.` and `target-summary.json` reports `passed: true`.
