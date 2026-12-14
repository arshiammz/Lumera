# Local re-run evidence — 2026-12-14

This evidence was generated from the final edited source tree after the Docker runbook and verification script were updated.

- Host runtime: Debian 13 / Python 3.13.5 (not the requested Docker target).
- Automated tests: 99 passed.
- Original assessment data: six files read; 394/396 exact nine-field matches; 27/27 ERP aggregate groups exact.
- Provenance audit: 396/396.
- Selected visual audit: 56/56 (AI-assisted transcription check, not independent human annotation).
- Synthetic hold-out: 68/68; 1,000 label permutations; filename invariance, runtime reference audit and gold canary all passed.
- `verify_target.sh` shell syntax: passed.
- Docker target: not run because Docker is unavailable in the authoring environment. This evidence must not be presented as an Ubuntu 24.04 / Python 3.12 Docker run.

The full output files are retained beside this note. See `../../../DOCKER-VERIFICATION.md` for the one-command target run.
