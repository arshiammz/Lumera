# Final verification | Phase 7

**Release status:** all four depth artifacts and final hand-over are assembled. The local verification gates passed. The official clean target installation and full readable AI transcripts remain open; this is not a claim of full submission clearance. Confidential.

## Final measured rerun

A fresh Python virtual environment with no inherited site packages was populated from locally installed distribution files (versions in `deep-final-evidence/environment.log`). No package installer or official target image was available; this is an isolated local run, **not** a fresh pip installation on Ubuntu. The runtime environment is Debian 13, Python 3.13.5, Tesseract 5.5.0 and Poppler 25.06.0. `verify_local_offline.py` applies a Linux seccomp filter that denies socket creation and connection-related calls (including io_uring setup), checks that an IPv4 socket fails with `PermissionError`, and executes the command; child OCR processes inherit the filter. This is a local offline verification, not a production security boundary or general sandbox. Commands ran without external credentials, paid models or networking. Runtime metrics are local single-run measurements, not target benchmarks.

| Gate | Final result | Evidence |
|---|---|---|
| Original source identity / frozen reference | 9/9 file hashes; all seven audit groups | `gold.log` |
| Full automated suite | 89 passed, 0 failed (0.78 s) | `tests.log` |
| Official ingestion | 6/6 files read, 396 assertions + 6 file rows; 21.98 s wall, 92,820 KiB max RSS reported by GNU time | `ingestion.log`, `facts.csv` |
| Repeatability | Final CSV byte-identical to recorded Shallows CSV | `final-summary.json` |
| Strict occurrence comparison | 394/396 = 99.49% precision and recall; exact nine fields, location separately | `extraction.json` |
| ERP | 112 occurrences, five repeats, 107 eligible, 1,521,652 L; 27/27 groups | `extraction.json` |
| Location and selected visual checks | 396/396 and 56/56; AI-assisted alignment/spot transcription, not independent human accuracy | `provenance.csv`, `visual.csv` and JSON summaries |
| Reasoning and historical isolation | 26/26 supplied cases; 27/27 aggregates; five ancillary checks | `knowledge.json` |
| Replay repeat | New compact baseline, 10/10 weekly digests and selected non-timing fields equal recorded baseline; 22.183 s cumulative weekly work | `replay-repeat.json`, `replay-repeat.csv` |
| Physical archive and three-run audit | 23/23 groups passed on previously measured physical runs; all source bytes reconstructed | `replay-audit.json`, `replay-audit.log` |
| Architecture | One landscape A4 page, rendered and visually inspected | `deep-design.pdf` |
| Target Ubuntu 24.04 / Python 3.12 | **NOT VERIFIED**; Docker executable absent, no target Python installed | `target-attempt.log` |
| Full AI record | **OPEN**; no account conversation export or sharing action available | `../ai-record/README.md` |

All recorded evidence is under `deep-final-evidence/`. The evaluator never feeds gold into runtime. The two mismatches remain the conservative meter and speaker-role scopes; the gold is unchanged. Earlier results remain available, including six transformed inputs (394/396 matches), 11/11 adverse/control outcomes, actual truncated PDF refusal and synthetic 10,000-assertion scaling. A new baseline replay is not a new held-out extraction evaluation. Runtime and physical database bytes can vary; logical weekly digests are the repeatability contract. Earlier full archive objects are excluded from this package; the original confidential assessment can reproduce them using `open-memory.md`.

## Reproduction

Use the required install and CLI from `shallows-ingest/README.md`. The optional local wrapper uses an installed `libseccomp.so.2` (not needed by normal ingestion):

```sh
export PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 PYTHONDONTWRITEBYTECODE=1
python verify_local_offline.py -m pytest -q -p no:cacheprovider
python verify_local_offline.py ingest.py /path/to/data /tmp/facts.csv
python evaluate.py ../shore-facts.csv /tmp/facts.csv --aggregates ../shore-expected-aggregates.csv
python audit_provenance.py /path/to/data /tmp/facts.csv /tmp/provenance.csv
python audit_visual.py /tmp/facts.csv /tmp/visual.csv
```

On an actual Docker host run `bash verify_target.sh /absolute/path/to/data /absolute/path/to/new-empty-output`. The revised target script validates OS and interpreter, executes tests and the official CLI with `--network none`, and checks the supplied-set comparison, ERP and both spot audits. The shell script syntax was checked, but target execution cannot be asserted until a real run passes. If the gate fails, keep the actual logs and report the failure. See `../hand-over/submission-checklist.md` for the remaining candidate actions.
