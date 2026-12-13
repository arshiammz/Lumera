# Lumera — Trustworthy Multimodal Fact Intelligence

**Current checkpoint: Shore (Depth 1), Phase 2 completed.** Requirements and design (Phase 1) retained. This is the working repository for the confidential CoverTech assessment, not yet the final hiring submission. No executable ingestion engine or automated extraction results exist yet.

## Start here

| File | Purpose |
|---|---|
| `work/shore-facts.csv` | Official Shore deliverable: 396 atomic source assertions, exact ten-column contract, six input files |
| `work/shore-statuses.md` | Official Shore deliverable: final status vocabulary, scope and annotation rules |
| `work/shore-spec-review.md` | Official Shore deliverable: draft failures, source examples, safe answers and replacement tests |
| `work/shore-validation.md` | Coverage ledger, numerical checks, actual audit results and limitations |
| `work/shore-validate-gold.py` | Reproducible, standard-library reference audit (not an ingestion program) |
| `work/shore-expected-aggregates.csv` | Separate reference for 27 week × line × SKU posted-volume groups |
| `work/shore-source-manifest.csv` | SHA-256 of all nine original assessment files |
| `work/shore-requirements.md`, `shore-fact-contract.md`, `shore-decisions.md` | Requirements, design contract and decision register |
| `work/shallows-architecture.md`, `shallows-evaluation-plan.md`, `open-replay-design.md` | Subsequent-phase designs and planned tests, not measured software results |

## Verify this checkpoint

Keep the original assessment ZIP separately. From this repository root, run:

```bash
python work/shore-validate-gold.py /path/to/original-pack.zip
```

The audit can also take an extracted original directory. It verifies the source fingerprint and reference data, not OCR performance or generalization. All six sources are covered, five duplicate ERP occurrences are retained but excluded from aggregation, and the distinct posted quantity is 1,521,652 L. See the validation report for exact denominators and limitations.

## Next

Phase 3: implement the offline ingestion engine from the frozen contract without hardcoding the gold or using expected reference values as extraction rules. The official command will be `cd work/shallows-ingest && python ingest.py INPUT_FOLDER OUTPUT.csv`. A clean Ubuntu 24.04 / Python 3.12 run remains required. Deep design, replay, final handover, owner note, AI record and final submission checks are subsequent work. Keep all materials private until CoverTech ends the hiring round.
