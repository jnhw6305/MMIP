#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")"
PYTHON_BIN="${PYTHON_BIN:-python3}"
"$PYTHON_BIN" verify.py
"$PYTHON_BIN" run_all.py
printf '\nRun completed. See results/all_assignments_summary.json for details.\n'

