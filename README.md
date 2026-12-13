# Lumera — Trustworthy Multimodal Fact Intelligence

**Checkpoint: Phase 3 / Shallows working implementation.** This confidential working repository includes the completed Phase 1 design and Phase 2 Shore deliverables, plus the first offline ingestion engine. It is not yet the final hiring submission: the official clean-target run, later temporal store, Deep Water evaluation/design, Open Sea replay and final handover remain outstanding.

## Quick start

Keep the original assessment ZIP separately and extract its `data/` folder. Install the system and Python dependencies listed in `work/shallows-ingest/apt.txt` and `requirements.txt` (see its README). Then:

```bash
cd work/shallows-ingest
python ingest.py /path/to/original/data /path/to/facts.csv
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -q
python evaluate.py ../shore-facts.csv /path/to/facts.csv --aggregates ../shore-expected-aggregates.csv
```

No network, API key or paid model is needed for runtime. The target is Ubuntu 24.04/Python 3.12. The supplied-set run and tests were executed in an isolated local Debian 13/Python 3.13.5 environment; target-environment installation and execution are not yet verified.

## Measured supplied-set checkpoint

| Metric | Result |
|---|---:|
| Sources read | 6/6 |
| Assertions + file summaries | 396 + 6 |
| Exact nine-field occurrence matches | 394/396 (99.49% precision and recall) |
| Synthetic test suite | 31 passed |
| ERP weekly line/SKU totals | 27/27 |
| Repeated execution | byte-identical |

The two strict mismatches are deliberate narrower identity choices. This is an in-sample reference comparison, not held-out or independently annotated accuracy. Provenance locator structure is checked separately. See `work/shallows-notes.md` for methodology, actual timings, failure analysis and limitations.

## Repository map

| Location | Purpose |
|---|---|
| `work/shore-facts.csv`, `shore-statuses.md`, `shore-spec-review.md` | Official Shore deliverables (unchanged) |
| `work/shore-validation.md`, `shore-validate-gold.py`, `shore-expected-aggregates.csv`, `shore-source-manifest.csv` | Reference checks and source fingerprints |
| `work/shore-requirements.md`, `shore-fact-contract.md`, `shore-decisions.md` | Phase 1 contract and decision register |
| `work/shallows-ingest/` | Official Shallows code, README, statuses, dependencies and tests |
| `work/shallows-notes.md` | Official Shallows notes, results and refusal policy |
| `work/shallows-results.csv`, `shallows-evaluation.json` | Actual automatic output and detailed reference comparison |
| `work/shallows-architecture.md`, `shallows-evaluation-plan.md`, `open-replay-design.md` | Design records, not evidence that future modules are implemented |

To verify the reference against the original archive (from root):

```bash
python work/shore-validate-gold.py /path/to/original-pack.zip
```

Next: Phase 4, temporal evidence store and reasoning. Keep all materials private until CoverTech ends the hiring round. The original raw sources are deliberately not redistributed in this working archive.
