# Synthetic hold-out evaluation

**Scope:** curated synthetic fixtures for supported parser grammars; not hidden-set or production accuracy.

- Exact match: **68/68** (100.0% precision, 100.0% recall).
- Files: **6** total; 5 read, 1 refused.
- Label shuffle: 1,000 permutations; mean 1.185, p95 3, max 6; empirical p=0.000999.
- Opaque filenames: pass (68/68 semantic occurrences).
- Reference leakage: pass; gold canary emitted: False.
- Overall: **PASS**.

The label permutation is an evaluator negative control, not a model-training experiment. The parser is deterministic and has no learned language model.
