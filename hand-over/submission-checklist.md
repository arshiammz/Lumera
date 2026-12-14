# Private submission checklist

The technical package is assembled through Open Sea and the post-review hardening pass, not yet a fully cleared submission. This checklist is for the candidate and the receiving reviewer; it records what is actually verified.

| Brief requirement | Evidence / status |
|---|---|
| Shore: facts, status definitions, draft review | Present; 396 reference rows, 9/9 source hashes, seven audit groups pass |
| Shallows: exact CLI, code, tests, dependencies, status README, refusal notes | Present; current local run 396 facts + six summaries, 99 tests; separate synthetic hold-out 68/68 with leakage and label-shuffle controls |
| Clean run on original data | Local isolated venv and kernel socket denial passed; **official clean installation on Ubuntu 24.04 / Python 3.12 remains open** |
| Deep Water: one-page design with tests and measured source failures | Present, `work/deep-design.pdf` |
| Open Sea: lifecycle, actual weekly cost log, annual estimate | Present; ten weeks, measured logs, proxy arrival dates disclosed |
| Come Ashore: hand-over first line states depth; owner note <=200 words | Present |
| AI record: every full chat plus ten-line statement or walkthrough | **OPEN — full chat(s) must be added**; proposed ten-line statement and session index included, not a substitute for transcript |
| One-page root README, run line, private ideas | Present; candidate should review `your-ideas.md` and AI statement |
| Actual hidden-set / independent human review | Not available, not claimed; not a condition the candidate can independently certify |
| Interview | Candidate must review and be able to walk through one file without AI; practice below |
| Hand-in form | Not submitted; candidate completes privately before the deadline in the company's message |

## Close before hand-in

- Run on a Docker-enabled host from `work/shallows-ingest/`: `bash verify_target.sh /absolute/path/to/original/data /absolute/path/to/new-empty-target-output`. Confirm the actual environment reports Ubuntu 24.04 and Python 3.12, then inspect the metrics and logs. If successful, retain its logs in `work/deep-final-evidence/target-attempt.log` and the target build/ingestion logs, update the target status and refresh the package manifest. If not, report the failure honestly; do not mark it verified. Dependencies are installed during Docker build, runtime is network-disabled. Native clean Ubuntu is an alternative (see ingestion README).
- Add all readable full chat transcripts under `ai-record/`, review `how-i-used-ai.md` and `your-ideas.md`, and update this checklist and root README to reflect the actual state. Do not share a public link to confidential material.
- Keep original assessment separate, ensure the archive opens, and use the hand-in form from Brief p4: https://forms.gle/FtAB5uWsV39kzer56 . The date/time deadline is in the employer's message, not the pack. No form has been submitted by the assistant.

## Five-minute interview practice (candidate, without AI)

Choose `work/shallows-ingest/src/lumera/query.py` and trace `QueryEngine.bill` or `packed` in the actual file. Explain the business question in 30 seconds; show visible-prefix selection, exact interval/identity, conflicting evidence and refusal conditions in 2 minutes; show one existing test and one real case in 1 minute; explain the two scope mismatches, OCR/layout limitation and target environment gap in the remaining time. Be able to run the code, modify a test, and explain why a new value does not automatically override an older claim. Do not claim independent coding or human verification that did not occur.
