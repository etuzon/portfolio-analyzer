#!/bin/bash
set -eu
root=$(dirname "$0")
for check in evidence isolation exposure domestic register filings results robustness cases disjoint reader; do
  echo "Running $check"
  OPENBLAS_NUM_THREADS=1 ./.venv/bin/python -B -u "$root/$check.py"
done
