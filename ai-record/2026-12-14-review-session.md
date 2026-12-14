# AI-assisted review session — 14 December 2026

**This is a work summary, not a full conversation transcript.** The employer's requirement for full readable AI conversations is still open; the candidate must export and attach the complete conversation, including prompts and responses.

The user asked for a complete technical review of the submitted Lumera implementation, then requested implementation of worthwhile improvements, new independently generated test data, leakage and label-permutation tests, current documentation, and a final package.

The assistant inspected the submitted implementation archive and the original assessment files, reran the original CLI and test suite, then made the following code and evaluation changes:

- Changed invoice image parsing to compare distinct successful OCR readings for meter/bill identity, numeric/unit/scope values and required invoice identity. A critical disagreement now refuses the invoice instead of accepting the first complete OCR result. The bounded candidate set uses the header-recognized orientation, a small deskew and a sparse-layout pass.
- Changed scanned-PDF processing to render the required page range in one Poppler process and OCR pages locally. Added safe normalization for joined `AandB` maintenance asset text and a stable leading character in work-order fault descriptions. No guessed numeric digits are inserted.
- Hardened `record_reviewed_correction`: three distinct assertions are required; the corroborating evidence must come from a third source path with a different content hash, support the same key/value/unit and cover the effective date. Added negative tests for reused IDs, same-document proof, byte-identical copies, mismatched evidence and invalid timing.
- Added a synthetic hold-out pack with five supported file types and one malformed CSV. Its 68 expected assertion occurrences are authored separately from the runtime.
- Added 1,000 fact-label permutations, opaque-filename invariance, a runtime import/path audit and a gold-canary-in-input test.
- Updated the one-page Deep Water design, technical README, test/evaluation reports, hand-over results and final verification notes.

Recorded local results: 99/99 automated tests; 394/396 exact nine-field matches on the supplied 396-row reference; 68/68 exact matches on the curated synthetic hold-out; 1,000 label permutations with maximum 6/68 matches; 68/68 semantic filename invariance; no runtime reference import/path violations; and the gold canary was refused without emitting a canary fact. The synthetic result is curated regression evidence, not hidden-set or production accuracy.

The assistant could not run Ubuntu 24.04 / Python 3.12 because Docker and Python 3.12 were unavailable. It did not create or reconstruct transcripts from earlier sessions. Full AI-chat export and actual target verification remain candidate actions.

## Follow-up: candidate Docker attempt — 14 December 2026

This is a factual work summary, not a verbatim transcript. The candidate ran the documented verification command on macOS. Docker Client/Engine 28.5.2 and Docker Desktop 4.51.0 were available (`darwin/arm64` host, `linux/arm64` Docker server). BuildKit returned HTTP 403 Forbidden when requesting the Docker Hub manifest for `ubuntu:24.04`. The failure occurred at the `FROM` image metadata stage; no Dockerfile `RUN`, container test, Python 3.12 check, original-data ingestion or evaluation step ran. The uploaded build log is preserved at `work/deep-final-evidence/docker-target-attempt-2026-12-14/build.log`. The target remains not verified. Retry guidance is in `DOCKER-VERIFICATION.md`. This summary does not replace the required full AI conversation export.
