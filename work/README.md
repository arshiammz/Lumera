# Work index — Phase 5

Official Shore: `shore-facts.csv`, `shore-statuses.md`, `shore-spec-review.md`. The frozen reference has 396 assertions. Run `python work/shore-validate-gold.py /path/to/original-pack.zip` from repository root to verify it.

Shallows: `shallows-ingest/` and `shallows-notes.md`. Follow the ingestion README for installation, the official CLI and tests. The recorded supplied-set output is `shallows-results.csv`; `shallows-evaluation.json` is the reproducible nine-field comparison. The official clean target remains unverified.

Phase 4: `shallows-knowledge.md` is the implementation guide, `shallows-knowledge.sqlite` the private proxy snapshot, `shallows-knowledge-schedule.json` the scenario assumptions, `shallows-knowledge-build.json`/`shallows-knowledge-run.json` build and repeat evidence, `shallows-knowledge-evaluation.json` query regressions and `shallows-knowledge-graph.json` the cutoff-specific relation graph. The optional CLI is `shallows-ingest/knowledge.py`.

From `work/shallows-ingest`, run `python knowledge.py domain ../shallows-knowledge.sqlite ro_flow --valid-at 2026-12-08 --known-as-of 2026-12-08` to inspect the bundled snapshot without raw files or OCR. No new dependencies are needed for queries. Deep Water design is now included; clean-target verification, Open Sea replay and final handover remain outstanding.

Phase 5: `deep-design.pdf` (one page), `deep-evaluation-report.md`, `deep-evaluation.json`, `deep-evidence/`. From `shallows-ingest`, run `python evaluate_reliability.py /path/to/data /tmp/empty-results` and the audit scripts as documented.
