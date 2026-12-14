#!/usr/bin/env python3
"""Run independent synthetic hold-out, leakage, filename and label-shuffle checks."""
from __future__ import annotations

import argparse
import ast
import csv
import json
import math
import random
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
INGEST = PROJECT / "ingest.py"
REFERENCE = HERE / "reference-facts.csv"
FIELDS = "fact value unit period_start period_end status source_file source_place stated_by stated_on".split()
SEMANTIC_FIELDS = ["fact", "value", "unit", "period_start", "period_end", "status", "stated_by", "stated_on"]


def load(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames != FIELDS:
            raise ValueError(f"Unexpected schema in {path}: {reader.fieldnames}")
        rows = list(reader)
    if any(any(value is None for value in row.values()) for row in rows):
        raise ValueError(f"Malformed row in {path}")
    return rows


def normalize_value(value: str) -> str:
    from decimal import Decimal, InvalidOperation
    try:
        number = Decimal(value)
        return str(number.normalize()) if number.is_finite() else value
    except InvalidOperation:
        return value


def signature(row: dict[str, str], *, include_source: bool = True) -> tuple[str, ...]:
    fields = SEMANTIC_FIELDS + (["source_file"] if include_source else [])
    return tuple(normalize_value(row[k]) if k == "value" else row[k] for k in fields)


def fact_rows(path: Path) -> list[dict[str, str]]:
    return [row for row in load(path) if row["fact"] != "file"]


def exact_metrics(reference: Path, prediction: Path) -> dict:
    gold = Counter(signature(row) for row in fact_rows(reference))
    actual = Counter(signature(row) for row in fact_rows(prediction))
    matched = sum((gold & actual).values())
    return {
        "reference_assertions": sum(gold.values()),
        "predicted_assertions": sum(actual.values()),
        "exact_matches": matched,
        "precision": matched / sum(actual.values()) if actual else 0.0,
        "recall": matched / sum(gold.values()) if gold else 0.0,
        "missing_occurrences": sum((gold - actual).values()),
        "unexpected_occurrences": sum((actual - gold).values()),
    }


def source_name_invariance(original: Path, renamed: Path) -> dict:
    a = Counter(signature(row, include_source=False) for row in fact_rows(original))
    b = Counter(signature(row, include_source=False) for row in fact_rows(renamed))
    return {"semantic_occurrences_equal": a == b, "original": sum(a.values()), "renamed": sum(b.values()),
            "semantic_mismatches": sum((a - b).values()) + sum((b - a).values())}


def label_permutation(reference: Path, prediction: Path, *, repetitions: int = 1000, seed: int = 20261214) -> dict:
    gold = Counter(signature(row) for row in fact_rows(reference))
    rows = fact_rows(prediction)
    labels = [row["fact"] for row in rows]
    rng = random.Random(seed)
    scores = []
    for _ in range(repetitions):
        shuffled = labels.copy()
        rng.shuffle(shuffled)
        permuted = []
        for row, label in zip(rows, shuffled):
            changed = dict(row)
            changed["fact"] = label
            permuted.append(signature(changed))
        actual = Counter(permuted)
        scores.append(sum((gold & actual).values()))
    scores.sort()
    base = exact_metrics(reference, prediction)
    observed = base["exact_matches"]
    p95 = scores[min(len(scores) - 1, math.ceil(0.95 * len(scores)) - 1)]
    p_value = (1 + sum(score >= observed for score in scores)) / (repetitions + 1)
    return {
        "method": "permute predicted fact-key labels across held-out occurrences; all other fields fixed",
        "repetitions": repetitions,
        "seed": seed,
        "unpermuted_matches": observed,
        "permuted_mean_matches": sum(scores) / repetitions,
        "permuted_p95_matches": p95,
        "permuted_max_matches": max(scores),
        "empirical_p_value": p_value,
        "negative_control_pass": observed > max(scores),
    }


def runtime_source_audit() -> dict:
    paths = [PROJECT / "ingest.py", *sorted((PROJECT / "src" / "lumera").rglob("*.py"))]
    forbidden_import_prefixes = ("tests", "evaluation", "evaluate", "shore", "gold")
    violations = []
    for path in paths:
        text = path.read_text(encoding="utf-8")
        tree = ast.parse(text, filename=str(path))
        for node in ast.walk(tree):
            module = None
            if isinstance(node, ast.Import):
                module = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom):
                module = [node.module or ""]
            if module:
                for name in module:
                    if any(name == prefix or name.startswith(prefix + ".") for prefix in forbidden_import_prefixes):
                        violations.append({"file": str(path.relative_to(PROJECT)), "import": name})
        for marker in ("shore-facts.csv", "shore-expected-aggregates.csv", "reference-facts.csv"):
            if marker in text:
                violations.append({"file": str(path.relative_to(PROJECT)), "literal_reference": marker})
    return {"runtime_files_audited": len(paths), "reference_import_or_path_violations": violations,
            "passed": not violations}


def run_cli(input_dir: Path, output: Path) -> dict:
    output.parent.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run([sys.executable, str(INGEST), str(input_dir), str(output)],
                          cwd=PROJECT, capture_output=True, text=True, timeout=240,
                          env={**__import__("os").environ, "PYTHONDONTWRITEBYTECODE": "1"})
    if proc.returncode != 0:
        raise RuntimeError(f"ingest.py exited {proc.returncode}\nstdout:\n{proc.stdout}\nstderr:\n{proc.stderr}")
    return {"stdout": proc.stdout.strip(), "stderr": proc.stderr.strip(), "returncode": proc.returncode}


def canary_test(input_dir: Path) -> dict:
    with tempfile.TemporaryDirectory(prefix="lumera-gold-canary-") as tmp:
        root = Path(tmp) / "input"
        shutil.copytree(input_dir, root)
        canary = root / "gold-canary.csv"
        with canary.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=FIELDS, lineterminator="\n")
            writer.writeheader()
            writer.writerow({"fact": "LEAKAGE_CANARY_FACT_9D0F", "value": "CANARY_SECRET_VALUE_9D0F", "unit": "", "period_start": "", "period_end": "", "status": "documented", "source_file": "gold-canary.csv", "source_place": "line 1", "stated_by": "canary", "stated_on": ""})
        output = Path(tmp) / "predicted.csv"
        run = run_cli(root, output)
        rows = load(output)
        canary_summary = next((r for r in rows if r["source_file"] == "gold-canary.csv" and r["fact"] == "file"), None)
        emitted_canary = any("LEAKAGE_CANARY_FACT_9D0F" in r["fact"] or "CANARY_SECRET_VALUE_9D0F" in r["value"] for r in rows)
        return {"canary_file_disposition": canary_summary["status"] if canary_summary else None,
                "canary_file_reason": canary_summary["source_place"] if canary_summary else None,
                "canary_fact_emitted": emitted_canary,
                "canary_test_pass": bool(canary_summary and canary_summary["status"] == "refused" and not emitted_canary),
                "runtime_returncode": run["returncode"]}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=HERE / "fixtures" / "input")
    parser.add_argument("--output-dir", type=Path, default=HERE / "results")
    parser.add_argument("--permutations", type=int, default=1000)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    prediction = args.output_dir / "holdout-predictions.csv"
    cli = run_cli(args.input, prediction)
    metrics = exact_metrics(REFERENCE, prediction)
    predicted_all = load(prediction)
    predicted_facts = [r for r in predicted_all if r["fact"] != "file"]
    summaries = [r for r in predicted_all if r["fact"] == "file"]
    summary_counts = Counter(r["status"] for r in summaries)
    fact_counts = Counter(r["source_file"] for r in predicted_facts)
    summary_counts_by_source = Counter(r["source_file"] for r in summaries)
    input_names = {p.name for p in args.input.iterdir() if p.is_file()}
    summary_contract = (
        {r["source_file"] for r in summaries} == input_names
        and all(summary_counts_by_source[name] == 1 for name in input_names)
        and all(r["status"] in {"read", "refused"} and r["value"] == str(fact_counts[r["source_file"]]) for r in summaries)
        and all(r["status"] != "refused" or (r["value"] == "0" and bool(r["source_place"])) for r in summaries)
    )
    locator_ok = all(
        (r["source_file"].endswith((".csv", ".tsv")) and r["source_place"].startswith("row "))
        or (r["source_file"].endswith(".xlsx") and "!" in r["source_place"])
        or (r["source_file"].endswith((".jpg", ".jpeg", ".png", ".pdf")) and r["source_place"].startswith("p1"))
        or (r["source_file"].endswith(".txt") and r["source_place"].startswith("line "))
        for r in predicted_facts
    )

    # Opaque filename test: rerun on byte-identical inputs with unrelated names.
    with tempfile.TemporaryDirectory(prefix="lumera-opaque-names-") as tmp:
        renamed_input = Path(tmp) / "input"
        renamed_input.mkdir()
        for index, source in enumerate(sorted(p for p in args.input.iterdir() if p.is_file()), start=1):
            shutil.copy2(source, renamed_input / f"opaque-{index:02d}{source.suffix.lower()}")
        renamed_output = Path(tmp) / "renamed-output.csv"
        run_cli(renamed_input, renamed_output)
        filename_test = source_name_invariance(prediction, renamed_output)

    report = {
        "suite": "Lumera deterministic parser — separate synthetic hold-out",
        "engine": "Python rule-based adapters plus local Tesseract/Poppler OCR; no trained LLM or network inference",
        "scope_warning": "Curated synthetic fixtures exercise supported grammars; results are not hidden-set, production or distribution-level accuracy.",
        "generated_fixture_count": len([p for p in args.input.iterdir() if p.is_file()]),
        "input_sha256": {p.name: __import__("hashlib").sha256(p.read_bytes()).hexdigest() for p in sorted(args.input.iterdir()) if p.is_file()},
        "reference_sha256": __import__("hashlib").sha256(REFERENCE.read_bytes()).hexdigest(),
        "prediction_sha256": __import__("hashlib").sha256(prediction.read_bytes()).hexdigest(),
        "reference_file": str(REFERENCE.relative_to(PROJECT.parent)),
        "runtime_cli": cli,
        "exact_match": metrics,
        "file_summaries": {"total": len(summaries), "read": summary_counts["read"], "refused": summary_counts["refused"],
                           "contract_valid": summary_contract},
        "source_locator_structure": {"valid": locator_ok,
                                     "checked_assertions": len(predicted_facts)},
        "label_permutation_negative_control": label_permutation(REFERENCE, prediction, repetitions=args.permutations),
        "opaque_filename_invariance": filename_test,
        "runtime_reference_leakage_audit": runtime_source_audit(),
        "gold_canary_in_input_test": canary_test(args.input),
    }
    report["overall_pass"] = all([
        metrics["reference_assertions"] == metrics["predicted_assertions"] == 68,
        metrics["exact_matches"] == 68,
        report["file_summaries"]["contract_valid"],
        report["source_locator_structure"]["valid"],
        report["label_permutation_negative_control"]["negative_control_pass"],
        filename_test["semantic_occurrences_equal"],
        report["runtime_reference_leakage_audit"]["passed"],
        report["gold_canary_in_input_test"]["canary_test_pass"],
    ])
    report_path = args.output_dir / "holdout-report.json"
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    md = [
        "# Synthetic hold-out evaluation",
        "",
        "**Scope:** curated synthetic fixtures for supported parser grammars; not hidden-set or production accuracy.",
        "",
        f"- Exact match: **{metrics['exact_matches']}/{metrics['reference_assertions']}** ({metrics['precision']:.1%} precision, {metrics['recall']:.1%} recall).",
        f"- Files: **{len(summaries)}** total; {summary_counts['read']} read, {summary_counts['refused']} refused.",
        f"- Label shuffle: 1,000 permutations; mean {report['label_permutation_negative_control']['permuted_mean_matches']:.3f}, p95 {report['label_permutation_negative_control']['permuted_p95_matches']}, max {report['label_permutation_negative_control']['permuted_max_matches']}; empirical p={report['label_permutation_negative_control']['empirical_p_value']:.6f}.",
        f"- Opaque filenames: {'pass' if filename_test['semantic_occurrences_equal'] else 'fail'} ({filename_test['original']}/{filename_test['renamed']} semantic occurrences).",
        f"- Reference leakage: {'pass' if report['runtime_reference_leakage_audit']['passed'] else 'fail'}; gold canary emitted: {report['gold_canary_in_input_test']['canary_fact_emitted']}.",
        f"- Overall: **{'PASS' if report['overall_pass'] else 'FAIL'}**.",
        "",
        "The label permutation is an evaluator negative control, not a model-training experiment. The parser is deterministic and has no learned language model.",
    ]
    (args.output_dir / "holdout-report.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    if not report["overall_pass"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
