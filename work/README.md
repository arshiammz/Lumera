Run the Shore reference audit from the repository root: `python work/shore-validate-gold.py /path/to/original-pack.zip` (standard library only).

The three official Shore deliverables are `shore-facts.csv`, `shore-statuses.md`, and `shore-spec-review.md`. `shore-validation.md` documents the audit and coverage; `shore-expected-aggregates.csv` is a separate derived test reference, not a source assertion file. The remaining files are design records from Phase 1, updated where Shore clarified their assumptions. No automatic ingestion program has been implemented yet.
