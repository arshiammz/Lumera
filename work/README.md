# Work index — Phase 3

Official Shore: `shore-facts.csv`, `shore-statuses.md`, `shore-spec-review.md`. The frozen reference has 396 assertions. Run `python work/shore-validate-gold.py /path/to/original-pack.zip` from repository root to verify it.

Shallows: `shallows-ingest/` and `shallows-notes.md`. Follow the ingestion README for installation, the CLI and tests. The recorded supplied-set output is `shallows-results.csv`; `shallows-evaluation.json` is the reproducible nine-field comparison, separate from runtime. The official clean target remains unverified.

The other documents record earlier design decisions and later-phase plans. Persistent temporal storage, complete query policy, Deep Water and Open Sea are not implemented yet.
