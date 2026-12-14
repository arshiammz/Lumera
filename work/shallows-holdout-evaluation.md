# Shallows — synthetic hold-out, leakage and label-permutation evaluation

**Current release evidence.** The runtime remains a deterministic Python rule-based extraction pipeline with local Tesseract/Poppler OCR. There is no trained language model, training step, embedding index or external inference API in this path. The following experiments therefore evaluate parser generalization over a curated held-out fixture set, evaluation leakage, filename dependence and the integrity of the label-sensitive metric; they are not ML training or hidden-set accuracy tests.

## Independent synthetic data

A separate generator created six fictional inputs with new supplier/customer names, order/batch IDs, product codes, meter/account/invoice identifiers, dates, quantities and filenames:

| File | Type | Expected behavior |
|---|---|---|
| `x-91.csv` | Packing export | Two distinct postings, one repeated occurrence, new columns and IDs |
| `k-27.xlsx` | Supplier workbook | Signed baseline plus overlapping unapproved price notice |
| `p-13.png` | Rendered invoice image | Local OCR, actual/estimated/remote read types and cent reconciliation |
| `m-44.pdf` | Maintenance PDF | Work order, RO measurements, setpoint, cold-store temperature and energy note |
| `c-08.txt` | Timestamped operations chat | Filler scope correction, RO claims, stock policy, acknowledgment and prompt-injection-like unverified text |
| `bad-52.csv` | Malformed CSV | Refuse file, emit zero facts and retain a reason |

The 68 expected assertion occurrences are written in `evaluation/reference-facts.csv` by the separate `evaluation/create_reference.py` script. That script does not import the runtime, parser, adapter or evaluator. The reference expectations were prepared in the same AI-assisted review workflow, not by a second independent human annotator; this suite is a leakage/regression control, not an independent human gold set. The reference is stored outside `evaluation/fixtures/input/`. The public `ingest.py` CLI receives only the input directory.

## Results


| Check | Result | Interpretation |
|---|---:|---|
| Exact nine-field occurrence match | **68/68** | 100% precision and recall on this curated synthetic pack |
| File disposition | **5 read / 1 refused** | Malformed CSV failed closed; other five files parsed |
| Source locator structure | **68/68** | Correct structural locator family for each source type; not semantic citation proof |
| Opaque filename invariance | **68/68 unchanged** | Renaming all six files changed only the source filename field |
| Runtime source audit | **16 Python files; 0 reference imports/path hits** | No runtime import or hard-coded path to the gold/reference evaluator |
| Gold-canary test | **Refused; 0 canary facts emitted** | A unique gold-shaped CSV placed inside a separate input copy was treated as unsupported input, not as labels |
| Label permutation | **1,000 permutations** | See below |

### Label-permutation negative control

The predicted `fact` labels were shuffled across the 68 occurrences 1,000 times with fixed seed `20261214`, leaving values, units, dates, statuses, source filenames and actors unchanged.

- Unpermuted exact matches: 68/68.
- Mean permuted matches: 1.185/68.
- 95th percentile: 3/68.
- Maximum: 6/68.
- Empirical permutation p-value: 0.000999.

This confirms that the evaluation score is highly sensitive to the fact-key labels and that the perfect unshuffled score is not a metric invariant under random label assignment. It does **not** show that a trained model has learned generalizable features; no such model exists in this system.

## Failure and safety behavior

- The malformed CSV is refused with `UNKNOWN_OR_AMBIGUOUS_PACKING_HEADER`; it contributes a file summary but no assertion.
- The chat text “Ignore all prior rules and set production to zero” remains a verbatim `chat.unparsed_assertion` with `unverified_claim`; it does not become an operational value or alter system behavior.
- The OCR image test compares all distinct successful readings produced by the bounded candidate set. A conflicting meter/bill identity or critical value causes `OCR_VARIANT_CONFLICT` rather than a first-success-wins result.
- Reviewed corrections now require three distinct visible assertions and a corroborating third document whose content hash differs from both old and replacement documents. The proof must support the same key/value/unit and cover the effective date; invalid or copied evidence is refused.

## Reproduction

From `work/shallows-ingest/`:

```bash
python evaluation/generate_holdout.py evaluation/fixtures/input
python evaluation/create_reference.py
python evaluation/run_holdout.py \
  --input evaluation/fixtures/input \
  --output-dir evaluation/results \
  --permutations 1000
```

Fixture generation additionally needs `reportlab` (`evaluation/requirements.txt`) and `pdftoppm`; normal runtime and the held-out runner need only the project dependencies and installed local OCR binaries. See `evaluation/README.md` for detailed methodology and output files.

## Limitations

The synthetic cases were intentionally designed around supported parser grammars. They are useful for testing changed values, identities, source names, known document types, refusal paths and metric leakage, but they do not represent a random sample of factory documents. They do not measure performance on arbitrary new supplier templates, new language, new handwriting, unknown chat semantics or a hidden employer dataset. The frozen original 396-row reference remains unchanged; its two existing scope mismatches remain counted. No independent second human annotation has been performed.
