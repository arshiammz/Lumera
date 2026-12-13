# Lumera — Trustworthy Multimodal Fact Intelligence

**Checkpoint: Phase 6 / Open Sea replay and local evaluation completed.** All four official depth deliverables are present. Final handover, owner note, AI record, and official clean-target verification remain outstanding (Phase 7). Confidential — do not publish publicly.

## Run

Extract the original assessment `data/` separately. Install `work/shallows-ingest/apt.txt` and `requirements.txt` per its README; from `work/shallows-ingest`:

```bash
python ingest.py /path/to/data /path/to/facts.csv
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -q
python evaluate.py ../shore-facts.csv /path/to/facts.csv --aggregates ../shore-expected-aggregates.csv
python knowledge.py domain ../open-evidence/baseline/memory.sqlite ro_flow --valid-at 2026-12-13 --known-as-of 2026-12-13
python replay.py /path/to/data /tmp/lumera-replay --schedule ../shallows-knowledge-schedule.json
```

Runtime is local, with no paid model, API key or internet dependency. Target Ubuntu 24.04/Python 3.12 is not yet verified; local tests run on Debian 13/Python 3.13.5. See `verify_target.sh` for the target check. Arrival times use documented proxies, not actual plant receipt logs.

## What is included

| Location | Purpose |
|---|---|
| `work/shore-facts.csv`, `shore-statuses.md`, `shore-spec-review.md` | Shore reference, validity taxonomy, draft review |
| `work/shore-*` | Requirements, source hashes, validation, expected aggregates, decisions |
| `work/shallows-ingest/`, `shallows-notes.md` | Official CLI, adapters, OCR, tests, dependencies and refusal behavior; optional knowledge/replay CLI |
| `work/shallows-results.csv`, `shallows-evaluation.json`, `shallows-knowledge*` | Actual fact extraction, persistent temporal knowledge and regression evidence |
| `work/deep-design.pdf`, `deep-evaluation*`, `deep-evidence/` | One-page Deep Water design and reliability evaluation |
| `work/open-memory.md`, `open-replay-log.csv` | Official Open Sea rules, actual weekly cost, annual projection |
| `work/open-evidence/`, `open-replay-evaluation.json`, `open-sensitivity-schedule.json` | Three fresh replay runs, state inventories, databases, archive indexes and independent checks |
| `work/README.md` | Detailed map and execution instructions |

## Measured checkpoints

Original-set nine-field exact occurrence matching 394/396 (99.49% precision/recall; not hidden-set or independent human accuracy); 6/6 sources read, 27/27 weekly ERP aggregates, 26/26 supplied-set reasoning scenarios. Final local suite 89/89. Open Sea: 10 weeks, 56 arrivals, 396 assertions, 23/23 replay checks across three measured runs; compact memory 2,109,383 bytes, 22.252 s cumulative weekly wall time, lossless reconstruction of six files. The archive object contents are intentionally not redistributed; the original assessment can reproduce them. See `work/open-memory.md` for cost accounting, limits, and full commands. Raw source material and derived outputs are confidential. Next: Phase 7 final delivery and handover.
