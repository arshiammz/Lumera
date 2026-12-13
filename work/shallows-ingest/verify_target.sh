#!/usr/bin/env bash
# Run on a Docker-enabled host; runtime isolated from network. Not executed in development.
set -euo pipefail
if [[ $# != 2 ]]; then echo 'Usage: bash verify_target.sh ORIGINAL_DATA_DIR EMPTY_OUTPUT_DIR' >&2; exit 2; fi
input=$(realpath "$1"); mkdir -p "$2"; output=$(realpath "$2")
cd "$(dirname "${BASH_SOURCE[0]}")"
work=$(realpath ..)
[[ -d "$input" && -d "$output" && "$input" != "$output" ]]
if [[ -n $(ls -A "$output") ]]; then echo 'Output directory must be empty' >&2; exit 2; fi
# Use caller UID so a bind-mounted directory need not be world-writable.
image=lumera-ingest:phase5
docker build -t "$image" . 2>&1 | tee "$output/build.log"
run=(docker run --rm --network none --user "$(id -u):$(id -g)" -e HOME=/tmp -e PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 -e PYTHONDONTWRITEBYTECODE=1 -v "$input:/input:ro" -v "$output:/output" -v "$work:/reference:ro")
"${run[@]}" --entrypoint sh "$image" -c 'cat /etc/os-release; python -V; tesseract --version; python -m pytest -q -p no:cacheprovider' 2>&1 | tee "$output/environment-tests.log"
"${run[@]}" "$image" /input /output/facts.csv 2>&1 | tee "$output/ingest.log"
"${run[@]}" --entrypoint python "$image" evaluate.py /reference/shore-facts.csv /output/facts.csv --aggregates /reference/shore-expected-aggregates.csv --json /output/evaluation.json > "$output/evaluation.log"
"${run[@]}" --entrypoint python "$image" -c 'import json,sys; from pathlib import Path; r=json.loads(Path("/output/evaluation.json").read_text()); sys.exit(0 if r["summary_contract_pass"] and r["read_files"]==6 and r["refused_files"]==0 and r["precision"]>=.98 and r["recall"]>=.95 and r["erp"]["weekly_groups_exact"] else 1)'
echo 'Target smoke gates passed; inspect individual critical fields and deviations in evaluation.json.'
