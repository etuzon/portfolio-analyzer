"""Verify original evidence and rerun this research without refreshing any ledger."""

import sys
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from subprocess import run

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def check():
    for directory in (HERE.parent / "cycle-2", HERE.parent / "cycle-3", HERE):
        for line in (directory / "checksums.sha256").read_text().splitlines():
            expected, name = line.split("  ", 1)
            path = directory / name
            if sha256(path.read_bytes()).hexdigest() != expected:
                raise ValueError(f"Unexpected change to {path}")


def execute(script, *args):
    print("Checking", script, *args, flush=True)
    run([sys.executable, "-B", str(HERE / script), *args], cwd=ROOT, check=True)


def replay(sources, browser):
    if not __debug__:
        raise RuntimeError("Enable Python assertions")
    check()
    # The frozen annual runner also imports the older cycle 3 controls through
    # its shared evidence modules. Run this cycle's grid by path in its own process.
    execute("controls.py")
    execute("annual.py", "archives" if sources else "replay")
    execute("audit.py", *(["--archives"] if sources else []))
    execute("lineage.py")
    for script in ("compare", "transfer", "forward/record"):
        execute(f"events/{script}.py")
    if sources:
        execute("events/normalize.py", ".runtime/f011-cycle4-events")
        execute("events/forward/evidence.py", ".runtime/f011-cycle4-events/forward")
        execute("../cycle-2/followup.py")
    execute("../cycle-2/check_followup.py")
    execute("../cycle-3/settle.py")
    execute("../cycle-3/check_settlement.py")
    execute("../cycle-3/qa/recovery.py")
    for name in ("review", "economic", "filings", "guidance", "upcoming"):
        execute(f"finance/{name}.py")
    for name in ("controls_check", "financial", "outcomes", "sensitivities", "economics", "revenue"):
        execute(f"qa/{name}.py")
    for name in ("guidance", "followups"):
        execute(f"qa/{name}.py", *(["--sources"] if sources else []))
    if sources:
        execute("qa/sources_check.py")
    execute("report/build.py", "--check")
    if browser:
        execute("report/check.py")
        execute("qa/offline.py")
    check()
    print("Cycle 4 checks passed. The annual and quarterly ledgers remain separate.")


if __name__ == "__main__":
    parser = ArgumentParser()
    parser.add_argument("--sources", action="store_true", help="also require original SEC archives")
    parser.add_argument("--browser", action="store_true", help="also open both offline Chrome checks")
    options = parser.parse_args()
    replay(options.sources, options.browser)
