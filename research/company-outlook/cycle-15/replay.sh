#!/bin/sh
set -eu
cd "$(dirname "$0")"
ROOT=$(cd ../../.. && pwd -P)
PY=${PYTHON:-"$ROOT/.venv/bin/python"}
case "$*" in
    "") ;;
    --archives) ;;
    *) echo 'Usage: sh replay.sh [--archives]' >&2; exit 2 ;;
esac
for seal in protocol scenario skill finance/design finance/extension qa/plan qa/scope; do
    (cd "$(dirname "$seal")" && sha256sum --quiet -c "$(basename "$seal").sha256")
done
if [ -e checksums.sha256 ]; then
    sha256sum --quiet -c checksums.sha256
fi
if [ "$#" -eq 1 ]; then
    "$PY" -B capacity.py
fi
for script in planning simulate cases leases custody; do
    "$PY" -B "$script.py"
done
"$PY" -B finance/audit.py "$@"
for script in finance/cases finance/ratios finance/verify; do
    "$PY" -B "$script.py"
done
"$PY" -B - <<'PY'
from report.build import generate, HERE
from hashlib import sha256
expected = (HERE / "index.html").read_bytes()
if generate().encode('utf-8') != expected:
    raise SystemExit("HTML replay differs")
print("Reproduced embedded report",sha256(expected).hexdigest())
PY
