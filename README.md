# Lumera Drinks | AI Engineer take-home

**Stopped at Open Sea (Depth 4).** All four depth deliverables and the hand-over are included. Local verification passed; the official Ubuntu 24.04 / Python 3.12 clean-install run and complete AI-chat record are outstanding submission gates. Confidential: share only through the employer's private hand-in process.

## Run

Extract the original assessment `data/` separately. On Ubuntu 24.04, install the packages in `work/shallows-ingest/apt.txt` and `requirements.txt` as described in the ingestion README. From `work/shallows-ingest`:

```sh
python ingest.py /absolute/path/to/data /absolute/path/to/facts.csv
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -q
```

The official CSV command works locally without credentials, network or paid services. To verify the target on a Docker-enabled machine, use `bash verify_target.sh /absolute/path/to/data /absolute/path/to/new-output-directory` (dependencies are installed during image build, not runtime). See `work/README.md` for evaluation and replay commands.

| Location | Contents |
|---|---|
| `work/shore-*` | Frozen reference (396 assertions), statuses, draft-spec review and source audit |
| `work/shallows-ingest/`, `shallows-notes.md` | Offline CLI, parsers, validation, tests and dependencies; optional temporal knowledge/replay tools |
| `work/shallows-results.csv`, `shallows-knowledge*` | Recorded machine output, SQLite evidence store and query results |
| `work/deep-design.pdf`, `deep-evaluation*`, `deep-evidence/` | One-page assistant design, measured evaluation and error analysis |
| `work/open-memory.md`, `open-replay-log.csv`, `open-evidence/` | Retention rules, ten-week measured replay and annual projection |
| `work/deep-final-verification.md`, `deep-final-evidence/` | Final offline regression run and measured release gates |
| `hand-over/` | Interaction designer: answer boundaries, example responses, test results |
| `owner-note.md` | Plain-language note to Dario |
| `ai-record/` | AI use statement and session index; full private transcript must be added by candidate |
| `your-ideas.md` | Proposed plant improvements and pack feedback |

**Measured locally:** 89/89 tests, 394/396 nine-field exact occurrence matches (99.49%), 6/6 supplied data files, 26/26 reasoning scenarios, 27/27 ERP aggregates, 23/23 replay checks and 10/10 reproduced weekly digests. Not hidden-set or independent human accuracy. Arrival dates are documented proxies. Original files and archive object bytes are not redistributed; the original pack reproduces the evidence. See `hand-over/submission-checklist.md` before hand-in.
