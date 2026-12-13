#!/usr/bin/env bash
# Build dependencies first, then test on Ubuntu 24.04 with network-disabled runtime.
set -euo pipefail
if [[ $# != 2 ]]; then echo 'Usage: bash verify_target.sh ORIGINAL_DATA_DIR EMPTY_OUTPUT_DIR' >&2; exit 2; fi
command -v docker >/dev/null || { echo 'TARGET NOT VERIFIED: docker not installed/available.' >&2; exit 2; }
input=$(realpath "$1"); mkdir -p "$2"; output=$(realpath "$2")
cd "$(dirname "${BASH_SOURCE[0]}")"
work=$(realpath ..)
[[ -d "$input" && -d "$output" && "$input" != "$output" ]]
if [[ -n $(ls -A "$output") ]]; then echo 'Output directory must be empty' >&2; exit 2; fi
image=lumera-ingest:final
docker build -t "$image" . 2>&1 | tee "$output/build.log"
run=(docker run --rm --network none --user "$(id -u):$(id -g)" -e HOME=/tmp -e PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 -e PYTHONDONTWRITEBYTECODE=1 -v "$input:/input:ro" -v "$output:/output" -v "$work:/reference:ro")
"${run[@]}" --entrypoint sh "$image" -c 'set -e; . /etc/os-release; test "$ID" = ubuntu; test "$VERSION_ID" = 24.04; cat /etc/os-release; python -V; python -c "import sys; assert sys.version_info[:2] == (3,12)"; tesseract --version; python -m pytest -q -p no:cacheprovider' 2>&1 | tee "$output/environment-tests.log"
"${run[@]}" "$image" /input /output/facts.csv 2>&1 | tee "$output/ingest.log"
"${run[@]}" --entrypoint python "$image" evaluate.py /reference/shore-facts.csv /output/facts.csv --aggregates /reference/shore-expected-aggregates.csv --json /output/evaluation.json > "$output/evaluation.log"
# Reference-dependent audits execute from the read-only work mount. They are never used by ingestion.
"${run[@]}" --entrypoint python "$image" /reference/shallows-ingest/audit_provenance.py /input /output/facts.csv /output/provenance.csv 2>&1 | tee "$output/provenance.log"
"${run[@]}" --entrypoint python "$image" audit_visual.py /output/facts.csv /output/visual.csv 2>&1 | tee "$output/visual.log"
"${run[@]}" --entrypoint python "$image" -c 'import json,sys; from pathlib import Path; p=Path("/output"); r=json.loads((p/"evaluation.json").read_text()); v=json.loads((p/"visual.json").read_text()); a=json.loads((p/"provenance.json").read_text()); sys.exit(0 if r["summary_contract_pass"] and r["read_files"]==6 and r["refused_files"]==0 and r["precision"]>=.98 and r["recall"]>=.95 and r["erp"]["weekly_groups_exact"] and v["passed"]==v["total"]==56 and a["passed"]==a["total"]==396 else 1)'
echo 'Target smoke gates passed; inspect individual differences in evaluation.json.'
