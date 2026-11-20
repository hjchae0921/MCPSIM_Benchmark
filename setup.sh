#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
if ! command -v micromamba >/dev/null 2>&1; then
  echo 'Install micromamba before running this setup.' >&2
  exit 1
fi
micromamba create -y -n mcpsim-benchmark -f environment-linux-64.lock
micromamba run -n mcpsim-benchmark python -m pip install --no-deps -r requirements-runtime.txt
micromamba run -n mcpsim-benchmark python -B pipeline/check.py
