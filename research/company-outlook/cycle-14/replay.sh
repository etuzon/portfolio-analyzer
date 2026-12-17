#!/bin/sh
# Deterministic local research replay. No fetching, pending outcomes or live stores.
set -eu
cd "$(dirname "$0")"
root="$(cd ../../.. && pwd)"
python="${PYTHON:-$root/.venv/bin/python}"
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
case "${1:-}" in
    ''|--qa|--tables) ;;
    *) echo "Usage: sh replay.sh [--qa|--tables]" >&2; exit 2 ;;
esac

if [ -f checksums.sha256 ]
then
    sha256sum --check --quiet checksums.sha256
fi
if [ "${1:-}" = --tables ]
then
    steps='boundaries factors forecast mixes score results checks quality simulate'
else
    steps='boundaries screen extract factors forecast mixes score results checks quality simulate regress14'
fi
for step in $steps
do
    printf '\nReplaying %s\n' "$step"
    "$python" -B "$step.py"
done
(
    cd earnings
    "$python" -B study.py
    "$python" -B challenge.py
    if [ "${1:-}" != --tables ]
    then
        "$python" -B sources.py
    fi
    sha256sum --check --quiet protocol.sha256 inputs.sha256 checksums.sha256
)
(
    cd finance
    "$python" -B analyze.py
    if [ "${1:-}" != --tables ]
    then
        "$python" -B audit.py "$root/.runtime/f011-cycle14-finance"
    fi
    sha256sum --check --quiet design.sha256 files.sha256
)
(
    cd links
    "$python" -B evaluate.py
    "$python" -B challenge.py
    if [ "${1:-}" != --tables ]
    then
        "$python" -B read_reports.py
        "$python" -B challenge.py --archive
    fi
    sha256sum --check --quiet protocol.sha256 inputs.sha256 challenge.sha256 checksums.sha256
)
sha256sum --check --quiet protocol.sha256 calls.sha256 mixes.sha256 scored.sha256 analysis.sha256 checks.sha256 generator.sha256 qualityplan.sha256 qualitycalls.sha256 quality.sha256
"$python" -B - <<'PY'
import sys, hashlib
sys.path.insert(0, "report")
import build
page = build.generate().encode("utf-8")
assert page == (build.HERE / "index.html").read_bytes()
print("Verified offline HTML",hashlib.sha256(page).hexdigest())
PY
if [ "${1:-}" = --qa ]
then
    "$python" -B qa/checks.py --final
fi
echo "Cycle 14 replay complete."
