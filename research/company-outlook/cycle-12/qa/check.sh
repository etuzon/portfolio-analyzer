#!/usr/bin/env bash
# Offline QA from public archives, with no application or external-service access.
set -euo pipefail
cd "$(dirname "$0")/.."
P="${PYTHON:-$(cd ../../.. && pwd)/.venv/bin/python}"
export OPENBLAS_NUM_THREADS=1
for test in registration dates filings reviewers extension replay following estimates common disjoint dependence selective links browser; do
    "$P" -Bu "qa/$test.py"
done
