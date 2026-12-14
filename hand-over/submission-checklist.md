# Private submission checklist

The technical package is assembled through Open Sea and the post-review hardening pass, not yet a fully cleared submission. This checklist is for the candidate and the receiving reviewer; it records what is actually verified.

| Brief requirement | Evidence / status |
|---|---|
| Shore: facts, status definitions, draft review | Present; 396 reference rows, 9/9 source hashes, seven audit groups pass |
| Shallows: exact CLI, code, tests, dependencies, status README, refusal notes | Present; current local run 396 facts + six summaries, 99 tests; separate synthetic hold-out 68/68 with leakage and label-shuffle controls |
| Clean run on original data | Local isolated venv and kernel socket denial passed. Candidate attempted Docker on macOS; Docker Hub returned 403 for the `ubuntu:24.04` manifest before container tests. **Ubuntu 24.04 / Python 3.12 remains NOT VERIFIED.** Evidence: `work/deep-final-evidence/docker-target-attempt-2026-12-14/`. |
| Deep Water: one-page design with tests and measured source failures | Present, `work/deep-design.pdf` |
| Open Sea: lifecycle, actual weekly cost log, annual estimate | Present; ten weeks, measured logs, proxy arrival dates disclosed |
| Come Ashore: hand-over first line states depth; owner note <=200 words | Present |
| AI record: every full chat plus ten-line statement or walkthrough | **OPEN — full chat(s) must be added**; proposed ten-line statement and session index included, not a substitute for transcript |
| One-page root README, run line, private ideas | Present; candidate should review `your-ideas.md` and AI statement |
| Actual hidden-set / independent human review | Not available, not claimed; not a condition the candidate can independently certify |
| Interview | Candidate must review and be able to walk through one file without AI; practice below |
| Hand-in form | Not submitted; candidate completes privately before the deadline in the company's message |

## Close before hand-in

- Retry the complete Docker target verification using `DOCKER-VERIFICATION.md`. The latest macOS attempt failed before image build because Docker Hub returned 403 for the `ubuntu:24.04` manifest; this is not an application test result. First sign in to Docker Desktop, run `docker login` and `docker pull ubuntu:24.04`. If the pull succeeds, rerun `bash verify_target.sh` from `work/shallows-ingest/` with the original `data/` directory and a **new empty output directory** (the previous attempt already contains `build.log`). Confirm the actual container reports Ubuntu 24.04 and Python 3.12, inspect `target-summary.json` and every log, and retain the complete output. Only then change the status to verified. If 403 persists, check network/proxy/VPN policy or use a network that permits Docker Hub access. Runtime test/ingestion containers remain network-disabled.
- Add all readable full chat transcripts under `ai-record/`, review `how-i-used-ai.md` and `your-ideas.md`, and update this checklist and root README to reflect the actual state. Do not share a public link to confidential material.
- Keep original assessment separate, ensure the archive opens, and use the hand-in form from Brief p4: https://forms.gle/FtAB5uWsV39kzer56 . The date/time deadline is in the employer's message, not the pack. No form has been submitted by the assistant.

## Five-minute interview practice (candidate, without AI)

Choose `work/shallows-ingest/src/lumera/query.py` and trace `QueryEngine.bill` or `packed` in the actual file. Explain the business question in 30 seconds; show visible-prefix selection, exact interval/identity, conflicting evidence and refusal conditions in 2 minutes; show one existing test and one real case in 1 minute; explain the two scope mismatches, OCR/layout limitation and target environment gap in the remaining time. Be able to run the code, modify a test, and explain why a new value does not automatically override an older claim. Do not claim independent coding or human verification that did not occur.
