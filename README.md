# Lumera — Trustworthy Multimodal Fact Intelligence

**Checkpoint: Phase 5 / Deep Water design and local evaluation completed.** Confidential working repository with Shore, Shallows, temporal evidence store, and the official one-page Deep Water design. Clean official-target run is not verified; Open Sea replay and final handover are outstanding.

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
| Phase 3 test suite | 31 passed (historical checkpoint) |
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

Next: Phase 6, Long-term Memory & Replay / Open Sea. Keep all materials private until CoverTech ends the hiring round. The original raw sources are deliberately not redistributed in this working archive.

## Phase 4 checkpoint

From `work/shallows-ingest`, query the bundled private snapshot without OCR:

```bash
python knowledge.py domain ../shallows-knowledge.sqlite ro_flow --valid-at 2026-12-08 --known-as-of 2026-12-08
python evaluate_knowledge.py ../shallows-knowledge.sqlite --aggregates ../shore-expected-aggregates.csv --output /tmp/knowledge-evaluation.json
```

65 automated tests, 26 supplied-set reasoning scenarios and 27 weekly aggregate checks passed locally. The store holds 396 assertions from six documents, with no new rows after repeating the raw build. The official CSV rerun is byte-identical to Phase 3. The snapshot uses explicitly marked historical availability proxies; it is not an authoritative live plant state. See `work/shallows-knowledge.md` for full commands, evidence, architectural decisions and limitations. The remaining target-environment and hidden-set verification gaps are unchanged.

## Phase 5 checkpoint

- `work/deep-design.pdf`: official one-page design.
- `work/deep-evaluation-report.md`, `deep-evaluation.json`, `deep-evidence/`: measured reliability, defect fixes, metamorphic and adversarial checks, provenance and scaling.
- Final local suite: 78/78; 394/396 exact on original and variants; 26/26 reasoning scenarios and 27/27 aggregates. 11/11 adverse/control file cases plus actual truncated report refusal. The original CSV remains byte-identical.
- Reproduce with `python evaluate_reliability.py /path/to/data /tmp/empty-results` from `work/shallows-ingest`. Use `verify_target.sh` on Docker host for the outstanding Ubuntu/Python gate. No hidden-set claim.
