#!/usr/bin/env bash
# Local evidence only. No application entry point or collection.
set -euo pipefail
cd "$(dirname "$0")/.."
P="${PYTHON:-$(cd ../../.. && pwd)/.venv/bin/python}"
export OPENBLAS_NUM_THREADS=1
"$P" -B -c 'import sys, numpy, scipy, websockets; print("Python",sys.version.split()[0], "NumPy",numpy.__version__, "SciPy",scipy.__version__,"websockets",websockets.__version__)'
for part in audit raw measure metrics statements challenge origins sidecar links browser
do
    "$P" -Bu "qa/$part.py"
done
