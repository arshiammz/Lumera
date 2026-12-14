# Independent synthetic hold-out and negative controls

This evaluation pack is separate from the official 396-row Shore reference. It generates new, fictional entities, identifiers, dates, quantities and filenames. It exercises the current supported grammars through the public `ingest.py` CLI.

## Reproduce

From `work/shallows-ingest/`:

```bash
# Optional, only if regenerating PDF/PNG fixtures from source.
python -m pip install -r evaluation/requirements.txt
python evaluation/generate_holdout.py evaluation/fixtures/input
python evaluation/create_reference.py

# Runtime OCR dependencies (Tesseract + Poppler) and runtime Python packages
# must already be installed, as described in ../README.md.
python evaluation/run_holdout.py \
  --input evaluation/fixtures/input \
  --output-dir evaluation/results \
  --permutations 1000
```

The fixture generator uses ReportLab, OpenPyXL and `pdftoppm`. `create_reference.py` is a separate, manually specified annotation script: it imports no parser, adapter, evaluator or runtime module. The separately maintained `reference-facts.csv` is stored beside the generator. Its expected values are specified from the synthetic source content without calling the parser; it is not an independent second-human annotation. The runtime receives only `fixtures/input/`; the reference remains outside the input root.

## Tests performed

1. **Held-out extraction:** run the official CLI against five supported synthetic source files (packing CSV, price workbook, OCR invoice PNG, maintenance PDF, timestamped chat) and one intentionally malformed CSV. Compare the 68 source-derived expected assertion occurrences against the 68 parser outputs using the same exact nine-field occurrence definition as the supplied-set evaluator. Numeric values are normalized with `Decimal`; source locators are checked structurally and separately.
2. **Label-permutation negative control:** shuffle predicted `fact` labels across all 68 occurrences 1,000 times while leaving the other fields unchanged. This tests that the evaluation score is sensitive to labels. It is not a training experiment and not evidence of ML generalization.
3. **Opaque-filename invariance:** copy byte-identical inputs to unrelated filenames and confirm that all semantic fields other than `source_file` remain unchanged.
4. **Reference leakage audit:** inspect imports and hard-coded reference paths in every runtime Python source file; then place a unique gold-label canary CSV inside a separate input copy and verify that the parser refuses it and emits no canary fact/value.
5. **Failure behavior:** the malformed CSV is refused with zero facts; the chat instruction asking the system to ignore rules is preserved only as an `unverified_claim` fallback, not executed or normalized into an operational fact.

## Recorded result

See `results/holdout-report.json`, `results/holdout-report.md` and `results/holdout-predictions.csv`. The recorded run produced 68/68 exact matches on these curated synthetic assertions, 5 read / 1 refused file summaries, 68/68 structurally valid locators, unchanged semantic output under opaque filenames, no runtime reference import/path, and no canary emission. Across 1,000 label permutations the mean exact matches were 1.185/68, the 95th percentile was 3/68, the maximum was 6/68, and the empirical p-value relative to the unpermuted score was 0.000999.

**Interpretation limit:** the fixtures were designed to exercise known supported grammars. This is a useful independent-value regression and leakage/metric negative control, not a random sample from factory documents, not a hidden test set, not a second human annotation, and not a production accuracy estimate. A 100% score here must not be presented as a general 100% accuracy claim.
