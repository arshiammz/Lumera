#!/usr/bin/env bash
# Build and verify the release on Ubuntu 24.04 / Python 3.12.
# Runtime containers have no network; only the image build needs network access.
set -euo pipefail

if [[ $# != 2 ]]; then
  echo 'Usage: bash verify_target.sh ORIGINAL_DATA_DIR EMPTY_OUTPUT_DIR' >&2
  exit 2
fi
command -v docker >/dev/null || { echo 'TARGET NOT VERIFIED: docker not installed/available.' >&2; exit 2; }
command -v realpath >/dev/null || { echo 'TARGET NOT VERIFIED: realpath is required.' >&2; exit 2; }

input=$(realpath "$1")
mkdir -p "$2"
output=$(realpath "$2")
[[ -d "$input" && -d "$output" ]] || { echo 'Input and output must be directories.' >&2; exit 2; }
[[ "$input" != "$output" ]] || { echo 'Input and output directories must differ.' >&2; exit 2; }
case "$output/" in "$input/"*) echo 'Output must not be inside the read-only input directory.' >&2; exit 2;; esac
case "$input/" in "$output/"*) echo 'Output must not be a parent of the input directory.' >&2; exit 2;; esac

required=(
  ERP_export_packing_Nov2026.csv
  Halvorsen_price_list_2026.xlsx
  IMG_4471.jpg
  IMG_4502.jpg
  scan_20261130_0912.pdf
  shift-leads-group-chat.txt
)
for name in "${required[@]}"; do
  [[ -f "$input/$name" ]] || { echo "Missing original assessment input: $name" >&2; exit 2; }
done
if [[ -n $(ls -A "$output") ]]; then
  echo 'Output directory must be empty. Use a new directory or move the previous logs first.' >&2
  exit 2
fi

cd "$(dirname "${BASH_SOURCE[0]}")"
work=$(realpath ..)
image=lumera-ingest:final

echo '== 1/6 Build Ubuntu 24.04 image =='
docker build --pull -t "$image" . 2>&1 | tee "$output/build.log"

run=(
  docker run --rm --network none
  --user "$(id -u):$(id -g)"
  -e HOME=/tmp
  -e PYTEST_DISABLE_PLUGIN_AUTOLOAD=1
  -e PYTHONDONTWRITEBYTECODE=1
  -v "$input:/input:ro"
  -v "$output:/output"
  -v "$work:/reference:ro"
)

echo '== 2/6 Verify OS, Python, OCR binaries and automated tests =='
"${run[@]}" --entrypoint sh "$image" -c 'set -e; . /etc/os-release; test "$ID" = ubuntu; test "$VERSION_ID" = 24.04; cat /etc/os-release; python -V; python -c "import sys; assert sys.version_info[:2] == (3,12)"; tesseract --version; python -m pytest -q -p no:cacheprovider' 2>&1 | tee "$output/environment-tests.log"

echo '== 3/6 Run the original six-file ingestion offline =='
"${run[@]}" "$image" /input /output/facts.csv 2>&1 | tee "$output/ingest.log"

echo '== 4/6 Evaluate original reference and source audits =='
"${run[@]}" --entrypoint python "$image" evaluate.py /reference/shore-facts.csv /output/facts.csv --aggregates /reference/shore-expected-aggregates.csv --json /output/evaluation.json > "$output/evaluation.log"
"${run[@]}" --entrypoint python "$image" /reference/shallows-ingest/audit_provenance.py /input /output/facts.csv /output/provenance.csv 2>&1 | tee "$output/provenance.log"
"${run[@]}" --entrypoint python "$image" audit_visual.py /output/facts.csv /output/visual.csv 2>&1 | tee "$output/visual.log"

echo '== 5/6 Run synthetic hold-out, leakage, filename and 1,000 label-shuffle controls =='
"${run[@]}" --entrypoint python "$image" evaluation/run_holdout.py \
  --input evaluation/fixtures/input \
  --output-dir /output/holdout-results \
  --permutations 1000 2>&1 | tee "$output/holdout.log"

echo '== 6/6 Enforce all release gates =='
"${run[@]}" --entrypoint python "$image" -c '
import json, sys
from pathlib import Path
p = Path("/output")
r = json.loads((p / "evaluation.json").read_text())
v = json.loads((p / "visual.json").read_text())
a = json.loads((p / "provenance.json").read_text())
h = json.loads((p / "holdout-results" / "holdout-report.json").read_text())
checks = {
  "original_summary_contract": r["summary_contract_pass"],
  "original_files_read": r["read_files"] == 6 and r["refused_files"] == 0,
  "original_precision_recall": r["precision"] >= .98 and r["recall"] >= .95,
  "erp_weekly_aggregates": r["erp"]["weekly_groups_exact"],
  "visual_audit": v["passed"] == v["total"] == 56,
  "provenance_audit": a["passed"] == a["total"] == 396,
  "synthetic_holdout": h["overall_pass"] and h["exact_match"]["exact_matches"] == 68,
  "label_permutation": h["label_permutation_negative_control"]["repetitions"] == 1000 and h["label_permutation_negative_control"]["negative_control_pass"],
  "runtime_reference_leakage": h["runtime_reference_leakage_audit"]["passed"] and h["gold_canary_in_input_test"]["canary_test_pass"],
  "opaque_filename_invariance": h["opaque_filename_invariance"]["semantic_occurrences_equal"],
}
summary = {"target": "Ubuntu 24.04 / Python 3.12", "checks": checks, "passed": all(checks.values())}
(p / "target-summary.json").write_text(json.dumps(summary, indent=2) + "\n")
print(json.dumps(summary, indent=2))
sys.exit(0 if summary["passed"] else 1)
' 2>&1 | tee "$output/target-summary.log"

echo 'TARGET VERIFICATION PASSED. Preserve the complete output directory as evidence.'
