#!/bin/bash
# Offline and verification only. Never re-acquire or replace the historical targets.
set -euo pipefail
cd "$(dirname "$0")"
root="$(realpath ../../../..)"
python="${QA_PYTHON:-$root/.venv/bin/python}"
export OPENBLAS_NUM_THREADS=1
export PYTHONDONTWRITEBYTECODE=1
date -u '+%d/%m/%Y %T UTC'
for check in common us input_check policy brazil grades filings priner ledger statistics_audit economic_audit market_check investor_audit mechanisms_audit primary_audit embedded skill_audit guide_checks; do
  printf '\n%s\n' "$check"
  case "$check" in
    brazil) "$python" -B brazil.py verify ;;
    filings) "$python" -B filings.py check ;;
    market_check) PYTHONPATH="${QA_ARROW:-../../cycle-20/.work/lib}" "$python" -B market_check.py ;;
    *) "$python" -B "$check.py" ;;
  esac
done
date -u '+%d/%m/%Y %T UTC'
