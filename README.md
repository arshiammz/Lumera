# Lumera Drinks | AI Engineer take-home

**Stopped at Open Sea (Depth 4).** All four depth deliverables and the hand-over are included. Local verification passed; the official Ubuntu 24.04 / Python 3.12 clean-install run and complete AI-chat record are outstanding submission gates. Confidential: share only through the employer's private hand-in process.

## Run

Extract the original assessment `data/` separately. On Ubuntu 24.04, install the packages in `work/shallows-ingest/apt.txt` and `requirements.txt` as described in the ingestion README. From `work/shallows-ingest`:

```sh
python ingest.py /absolute/path/to/data /absolute/path/to/facts.csv
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -q
```

The official CSV command works locally without credentials, network or paid services. The candidate attempted the complete Ubuntu 24.04 / Python 3.12 Docker verification on macOS, but the image build was blocked before the Dockerfile ran: Docker Hub returned `403 Forbidden` for the `ubuntu:24.04` manifest. Therefore the target is **NOT VERIFIED**; no Docker test or ingestion result exists. The exact log and retry guidance are in [`DOCKER-VERIFICATION.md`](DOCKER-VERIFICATION.md) and `work/deep-final-evidence/docker-target-attempt-2026-12-14/`. The 99-test and other recorded metrics are local/synthetic results, not Docker results.

| Location | Contents |
|---|---|
| `work/shore-*` | Frozen reference (396 assertions), statuses, draft-spec review and source audit |
| `work/shallows-ingest/`, `shallows-notes.md` | Offline CLI, parsers, validation, tests and dependencies; optional temporal knowledge/replay tools |
| `work/shallows-results.csv`, `shallows-knowledge*` | Recorded machine output, SQLite evidence store and query results |
| `work/shallows-holdout-evaluation.md`, `work/shallows-ingest/evaluation/` | Synthetic inputs/reference, 1,000 label permutations, filename and leakage controls |
| `work/deep-design.pdf`, `deep-evaluation*`, `deep-evidence/` | One-page assistant design, measured evaluation and error analysis |
| `work/open-memory.md`, `open-replay-log.csv`, `open-evidence/` | Retention rules, ten-week measured replay and annual projection |
| `work/deep-final-verification.md`, `deep-final-evidence/` | Final offline regression run and measured release gates |
| `POST-REVIEW-CHANGELOG.md` | Code hardening, synthetic evaluation results and remaining submission gates |
| `DOCKER-VERIFICATION.md` | Copy-paste Docker instructions for Linux, macOS and Windows/WSL; expected gates and troubleshooting |
| `hand-over/` | Interaction designer: answer boundaries, example responses, test results |
| `owner-note.md` | Plain-language note to Dario |
| `ai-record/` | AI use statement and session index; full private transcript must be added by candidate |
| `your-ideas.md` | Proposed plant improvements and pack feedback |

**Measured locally (current release):** 99/99 tests; 394/396 nine-field exact matches on the supplied 396-assertion reference (99.49%); 26/26 reasoning scenarios; 27/27 ERP aggregates; 23/23 replay checks; 10/10 reproduced weekly digests; and a separate curated synthetic hold-out with 68/68 exact matches. The hold-out also passed 1,000 label-shuffle negative controls, opaque-filename invariance and two reference-leakage checks. These are not hidden-set, production or independent human accuracy claims. Arrival dates are documented proxies. Original files and archive object bytes are not redistributed; the original pack reproduces the evidence. See `work/shallows-holdout-evaluation.md` for the synthetic test scope and `hand-over/submission-checklist.md` before hand-in.
