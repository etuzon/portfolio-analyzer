#!/usr/bin/env bash
# Offline replay in the original workspace with the public filing archives mounted.
set -euo pipefail
cd "$(dirname "$0")"
P="${PYTHON:-$(cd ../../.. && pwd)/.venv/bin/python}"
export OPENBLAS_NUM_THREADS=1
(cd ../../.. && sha256sum --quiet -c research/company-outlook/cycle-12/prior.sha256)
sha256sum --quiet -c study.sha256 overlay.sha256 controls.sha256 extended.sha256 lag_design.sha256 future_year.sha256
for group in support forward peers finance finance/extension; do
    (cd "$group" && sha256sum --quiet -c ./*.sha256)
done
for program in checkpoint12 archive12 crossborder12 reserve12 originals12 legacy12 panel12 q2_12 inline12 coverage12 exposure12 experiments12 stats12 supplemental12 lags12 following12 recheck12 mistakes12 power12 overlap12 oracle12 extend12 simulate12 links12 support/check; do
    echo "Verifying ${program}"
    "$P" -B "${program}.py"
done
(
    cd finance
    "$P" -B supplement.py
    "$P" -B verify.py
    "$P" -B assess.py
    "$P" -B review12.py
    "$P" -B -m pytest -q -p no:cacheprovider test_finance.py
    cd extension
    "$P" -B ledger.py
    "$P" -B screen.py
    "$P" -B -m pytest -q -p no:cacheprovider test_extension.py
)
(
    cd peers
    "$P" -B reproduce.py --originals
    "$P" -B verify.py --originals
    "$P" -B historical_check.py /tmp/c12-expert
)
(
    cd forward
    "$P" -B collect12.py
    "$P" -B selection12.py
    "$P" -B evidence12.py
    "$P" -B register12.py
    "$P" -B observe12.py
    "$P" -B recruitment12.py
    "$P" -B -m pytest -q -p no:cacheprovider test_forward12.py
)
"$P" -B report/build.py --check
