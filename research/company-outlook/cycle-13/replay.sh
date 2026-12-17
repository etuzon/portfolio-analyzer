#!/usr/bin/env bash
# Local replay. No automatic acquisition, new registration or grading.
set -euo pipefail
cd "$(dirname "$0")"
P="${PYTHON:-$(cd ../../.. && pwd)/.venv/bin/python}"
export OPENBLAS_NUM_THREADS=1
case "${1:-}" in ""|--archives) ;; *) echo "Use bash replay.sh [--archives]" >&2; exit 2;; esac
if [[ -f checksums.sha256 ]]; then sha256sum --quiet -c checksums.sha256; fi
sha256sum --quiet -c protocol.sha256 inputs.sha256 train.sha256 forward.sha256 hindcasts.sha256 known.sha256 controls.sha256 handoff.sha256 diagnostics/reader_initial/files.sha256
"$P" -B inventory13.py
if [[ "${1:-}" == --archives ]]; then
    "$P" -B checkpoint13.py
    "$P" -B extract13.py
fi
for stage in register13 score13 stats13 reversal13 power13 simulate13 stress13; do
    "$P" -B "$stage.py"
done
"$P" -B -m pytest -q -p no:cacheprovider test_cycle13.py
(
    cd finance
    sha256sum --quiet -c plan.sha256 second.sha256 controls.sha256 files.sha256
    if [[ "${1:-}" == --archives ]]; then
        "$P" -B archive.py
        "$P" -B second.py
        "$P" -B scope_check.py --originals
        "$P" -B forward_check.py
    fi
    for stage in controls assess notes scope_check challenge; do
        "$P" -B "$stage.py"
    done
    "$P" -B -m pytest -q -p no:cacheprovider test_finance.py
)
(
    cd peers
    sha256sum --quiet -c selection.sha256 challenge.sha256 review.sha256
    "$P" -B select_groups.py | cmp - sample.csv
    "$P" -B test_peers.py
    "$P" -B review.py
    if [[ "${1:-}" == --archives ]]; then
        "$P" -B review.py --archive
        "$P" -B -c "from evidence import screen; from review import read; assert [{k:str(v) for k,v in x.items()} for x in screen()] == read('screen.csv')"
    fi
)
"$P" -B report/build.py --check
