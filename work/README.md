Run: `cd work/shallows-ingest && python ingest.py /path/to/data /path/to/facts.csv` after installing the dependencies.

# Work index — final delivery

Official Shore: `shore-facts.csv`, `shore-statuses.md`, `shore-spec-review.md`. The frozen reference has 396 assertions. Run `python work/shore-validate-gold.py /path/to/original-pack.zip` from repository root to verify it.

Shallows: `shallows-ingest/` and `shallows-notes.md`. Follow the ingestion README for installation, the official CLI and tests. The recorded supplied-set output is `shallows-results.csv`; `shallows-evaluation.json` is the reproducible nine-field comparison. The official clean target remains unverified.

Phase 4: `shallows-knowledge.md` is the implementation guide, `shallows-knowledge.sqlite` the private proxy snapshot, `shallows-knowledge-schedule.json` the scenario assumptions, `shallows-knowledge-build.json`/`shallows-knowledge-run.json` build and repeat evidence, `shallows-knowledge-evaluation.json` query regressions and `shallows-knowledge-graph.json` the cutoff-specific relation graph. The optional CLI is `shallows-ingest/knowledge.py`.

From `work/shallows-ingest`, run `python knowledge.py domain ../shallows-knowledge.sqlite ro_flow --valid-at 2026-12-08 --known-as-of 2026-12-08` to inspect the bundled snapshot without raw files or OCR. No new dependencies are needed for queries. Deep Water design, Open Sea replay and the final hand-over are included; official clean-target verification remains outstanding.

Phase 5: `deep-design.pdf` (one page), `deep-evaluation-report.md`, `deep-evaluation.json`, `deep-evidence/`. From `shallows-ingest`, run `python evaluate_reliability.py /path/to/data /tmp/empty-results` and the audit scripts as documented.

Phase 6: official `open-memory.md` and `open-replay-log.csv`; `open-sensitivity-schedule.json`, `open-replay-evaluation.json`, `open-evidence/` contain measured comparisons, weekly state, archive indexes and databases. Use `shallows-ingest/replay.py` and `evaluate_replay.py` as described in `open-memory.md`. The replay evidence remains 23/23 checks, 10/10 repeated digests, 26 reasoning cases and 27 aggregates.

Final verification: `deep-final-verification.md` and `deep-final-evidence/` record the current 99-test local suite, 394/396 supplied-set matches, 26/26 reasoning cases, 27/27 groups and the earlier 23/23 replay checks / 10/10 weekly digests. The separate synthetic evaluation is in `shallows-holdout-evaluation.md` and `shallows-ingest/evaluation/`; it records 68/68 curated hold-out matches plus label permutation, filename and leakage controls. The official environment is unverified. See the root README and `../hand-over/submission-checklist.md` for open submission gates.

## Three quick query examples (from shallows-ingest)

```sh
python knowledge.py bill ../shallows-knowledge.sqlite --start 2026-10-01 --end 2026-10-31 --known-as-of 2026-11-05
python knowledge.py fact ../shallows-knowledge.sqlite procurement.halvorsen.can-330-b.unit_price --valid-at 2026-12-08 --known-as-of 2026-12-08
python knowledge.py domain ../open-evidence/baseline/memory.sqlite ro_flow --valid-at 2026-12-13 --known-as-of 2026-12-13
```


Docker target verification: follow `../DOCKER-VERIFICATION.md`. The candidate attempted the script on macOS; Docker Hub returned HTTP 403 while resolving the `ubuntu:24.04` manifest, before any container tests ran. The target remains **NOT VERIFIED**. The exact log and host metadata are in `deep-final-evidence/docker-target-attempt-2026-12-14/`; retry guidance is in the root runbook.
