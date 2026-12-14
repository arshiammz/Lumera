# Docker target verification — quick runbook

This is the **one-command clean-target check** for the Shallows ingestion package. It builds the supplied image on Ubuntu 24.04, verifies Python 3.12, runs the test suite, processes the original six assessment files with container networking disabled, evaluates the original reference, and runs the synthetic hold-out plus leakage/label controls.

> **Latest observed status (14 Dec 2026): BLOCKED / NOT VERIFIED.** The candidate ran the script on macOS with Docker Desktop 4.51.0 and Docker Engine 28.5.2 (`linux/arm64`). The build stopped before executing the Dockerfile because Docker Hub returned `403 Forbidden` while resolving the `ubuntu:24.04` manifest. No container tests or ingestion ran. The exact `build.log` and host metadata are retained in `work/deep-final-evidence/docker-target-attempt-2026-12-14/`. Do not describe the target as verified until a complete retry passes.

## 1. Prerequisites

- Docker Desktop (Windows/macOS) or Docker Engine (Linux), running and healthy.
- Internet access for the **first image build** so Docker can pull `ubuntu:24.04` and install apt/Python packages. All test and ingestion containers run with `--network none`.
- Bash and `realpath` (available in Linux, macOS and WSL).
- The final project archive extracted to a directory named `Lumera/`.
- The original assessment archive extracted separately. The input directory must be its `data/` folder and contain these six files:
  - `ERP_export_packing_Nov2026.csv`
  - `Halvorsen_price_list_2026.xlsx`
  - `IMG_4471.jpg`
  - `IMG_4502.jpg`
  - `scan_20261130_0912.pdf`
  - `shift-leads-group-chat.txt`

Do **not** use the project directory, `work/`, or the reference CSV as the input directory. The original assessment `data/` directory is mounted read-only.

## 2. Run (recommended: one command)

Open a terminal with Docker available. Change into the extracted project's Shallows directory, then run `verify_target.sh` with (a) the original assessment `data/` directory and (b) a brand-new empty output directory.

### Linux

```bash
cd /absolute/path/to/Lumera/work/shallows-ingest
docker version
bash verify_target.sh /absolute/path/to/original-assessment/data /tmp/lumera-docker-output
```

### macOS (candidate's current extracted-folder layout)

The observed folder layout was `~/Desktop/Lumera/` for the final project and `~/Downloads/Lumera-take-home-ai-engineer (2)/data/` for the original source data. After Docker Hub access is restored, run:

```bash
docker login
docker pull ubuntu:24.04

cd "$HOME/Desktop/Lumera/work/shallows-ingest"
bash verify_target.sh \
  "$HOME/Downloads/Lumera-take-home-ai-engineer (2)/data" \
  "$HOME/Desktop/lumera-docker-results-retry"
```

The output path above is deliberately new because the first attempt already created a results directory containing `build.log`. If your folders are elsewhere, change only those paths.

### Windows 10/11 (recommended: Docker Desktop + WSL2)

1. Install/start Docker Desktop and enable its WSL2 integration for the Linux distribution you use.
2. Open that WSL terminal (not plain PowerShell), and confirm `docker version` shows both Client and Server.
3. Use the mounted Windows paths under `/mnt/c/` (adjust the Windows username and folders):

```bash
cd /mnt/c/Users/YOUR_USER/Downloads/Lumera/work/shallows-ingest
docker version
bash verify_target.sh \
  /mnt/c/Users/YOUR_USER/Downloads/original-assessment/data \
  /tmp/lumera-docker-output
```

Using `/tmp` for output in WSL avoids common Windows bind-mount permission issues. The output folder must not already contain files. The script creates it if it does not exist.

## 3. What the script does

1. Builds `lumera-ingest:final` from `ubuntu:24.04` (`--pull` refreshes the base image).
2. Checks `/etc/os-release`, requires Ubuntu 24.04 and Python 3.12, checks Tesseract, and runs `pytest`.
3. Runs the official `ingest.py` CLI against the six original files in a container with `--network none`.
4. Compares the resulting CSV with the frozen Shore reference and ERP aggregates.
5. Runs the provenance and selected visual audits.
6. Runs the separate synthetic hold-out: 68 expected assertions, five readable fixtures plus one refused malformed file, 1,000 label permutations, opaque-filename invariance, static runtime-reference audit and gold-canary test.
7. Writes `target-summary.json` and exits non-zero if any release gate fails.

No Python, Tesseract or Poppler installation is required on the host. Dependencies are installed inside the image during build.

## 4. Expected successful result

The last line should be:

```text
TARGET VERIFICATION PASSED. Preserve the complete output directory as evidence.
```

The `target-summary.json` file should have `"passed": true` and every entry under `checks` set to `true`. The detailed gates are:

| Check | Expected |
|---|---:|
| OS / Python | Ubuntu 24.04 / Python 3.12.x |
| Automated tests | 99 passed |
| Original input files | 6 read, 0 refused |
| Original exact comparison | precision >= 0.98; recall >= 0.95 |
| ERP weekly aggregates | exact |
| Selected visual audit | 56/56 |
| Provenance locator audit | 396/396 |
| Synthetic hold-out | 68/68 and overall pass |
| Label permutation | 1,000 runs; negative control pass |
| Runtime reference leakage / canary | pass |
| Opaque filename invariance | pass |

The exact OCR timing can vary by machine. Do not change thresholds merely to make a failed run pass.

## 5. Evidence to retain

The output directory contains the generated `facts.csv`, JSON/CSV evaluation outputs, and these logs:

- `build.log`
- `environment-tests.log`
- `ingest.log`
- `evaluation.log`
- `provenance.log`
- `visual.log`
- `holdout.log`
- `target-summary.log`

Keep the entire output directory. After a successful run, copy the logs and `target-summary.json` into `work/deep-final-evidence/docker-target/` and update `work/deep-final-verification.md`, the root README and `hand-over/submission-checklist.md` with the actual date, Docker version, image result and observed metrics. **Do not mark the target as verified based on this runbook alone.**

## 6. Common errors

- `docker: command not found`: install Docker Desktop/Engine or run from the WSL distribution integrated with Docker Desktop.
- Cannot connect to the Docker daemon / Server missing: start Docker Desktop/Engine and retry `docker version`.
- `Output directory must be empty`: choose a new output directory, or inspect and move the previous run's files first. The script intentionally refuses to overwrite evidence.
- `Missing original assessment input`: the input path is not the original archive's `data/` folder, or the archive was not extracted completely.
- **`403 Forbidden` while resolving `ubuntu:24.04` from `registry-1.docker.io`:** this occurs before the Dockerfile runs; it is a registry-access/build prerequisite failure, not an application test result. Sign in to Docker Desktop, run `docker login`, then test `docker pull ubuntu:24.04`. If it still returns 403, check network/proxy/VPN policy or retry on a network that permits Docker Hub access. Do not change the Ubuntu base image or weaken target checks just to bypass the error. After a successful pull, rerun the full script with a **new empty output directory**; the failed attempt's output directory already contains `build.log`.
- Build fails while pulling Ubuntu or installing packages for another reason: check internet/proxy access, then rerun using a **new empty output directory**. Runtime remains network-disabled after build.
- Permission denied writing output: on Windows use WSL and `/tmp/lumera-docker-output`; on macOS/Linux choose a directory writable by your account.
- Any failed metric or test: keep the full output directory and inspect the first failing log. Do not edit the reference or lower a threshold to hide a regression.

## 7. Manual ingestion only (not a substitute for full verification)

If you only want to build and run the official CLI manually:

```bash
docker build --pull -t lumera-ingest:final .
docker run --rm --network none \
  -v /absolute/path/to/original-assessment/data:/input:ro \
  -v /absolute/path/to/output-dir:/output \
  lumera-ingest:final /input /output/facts.csv
```

This manual command does **not** run the full tests, original reference audits or synthetic hold-out. Prefer `bash verify_target.sh ...` for the final acceptance check.
