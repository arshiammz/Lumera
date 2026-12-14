# Post-review hardening changelog — 14 December 2026

This change log describes the final review pass applied to the submitted Lumera take-home package.

## Runtime changes

- Invoice OCR now evaluates the bounded distinct candidates produced for the first header-recognized orientation instead of stopping at the first successful parse. Critical meter/bill identity, numeric/unit/scope fields and required identity fields must agree; material disagreement is refused.
- Local OCR/Poppler processes run without a shell, with hard process-group timeouts and descendant cleanup.
- Scanned PDF pages are rendered in one Poppler process at a fixed 2,100-pixel scale before page-wise OCR, avoiding repeated page-render process launches.
- Maintenance OCR normalization handles the joined `AandB` asset label and stable fault-description capitalization without changing numeric tokens or inventing digits.
- Reviewed corrections require three distinct assertions and an independently sourced, byte-distinct corroborating document with matching key/value/unit and effective-date coverage.

## New verification

- Automated suite: **99/99 passed** locally, including OCR disagreement, bounded tool timeout, maintenance OCR normalization and correction-proof negative cases.
- Original source pack: **394/396** exact nine-field matches, 6/6 files read, 396/396 structural locator alignments and 56/56 selected visual checks. The two existing scope mismatches remain visible in the score.
- New synthetic pack: **68/68** exact matches across five supported file types; one malformed file refused.
- Negative controls: 1,000 fact-label permutations (mean 1.185 matches, p95 3, max 6, empirical p=0.000999); 68/68 semantic filename invariance; no runtime gold/reference import/path; gold canary refused and not emitted.

## Explicitly unresolved submission gates

- The official Ubuntu 24.04 / Python 3.12 Docker verification was not run because Docker and Python 3.12 are unavailable in the current environment.
- The full readable AI conversation transcripts were not available to reconstruct. The AI-use statement, session index and latest review-session summary are present, but the candidate must export and attach the complete transcripts.
- The employer's hand-in form remains the candidate's responsibility.

The synthetic hold-out is curated around supported grammars. It is not a hidden-set or production accuracy estimate. No new generative model was trained or used in runtime; this is a deterministic parser with local OCR.
