"""Verify local cycle 3 artifacts, then regenerate and compare all annual outputs."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from subprocess import run
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PREVIOUS = HERE.parent / "cycle-2"


def check(folder):
    for line in (folder / "checksums.sha256").read_text().splitlines():
        expected, filename = line.split("  ", 1)
        if sha256((folder / filename).read_bytes()).hexdigest() != expected:
            raise ValueError("Unexpected change to " + filename)


def execute(script, *args):
    print("Checking", script, *args, flush=True)
    run([sys.executable, str(HERE / script), *args], cwd=ROOT, check=True)


if __name__ == "__main__":
    parser = ArgumentParser()
    parser.add_argument("--source-check", action="store_true", help="also reconstruct annual extracts from local SEC archives")
    opts = parser.parse_args()
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    check(PREVIOUS)
    check(HERE)
    execute("../cycle-2/check_followup.py")
    if opts.source_check:
        execute("../cycle-2/followup.py")
    execute("controls.py", "freeze")
    execute("controls.py", "check")
    execute("freeze.py")
    if opts.source_check:
        execute("panel.py", "baseline")
    execute("calls.py")
    for group in ("early", "final"):
        if opts.source_check:
            execute("panel.py", group)
        execute("study.py", group)
    execute("diagnostics.py", *(["--source-check"] if opts.source_check else []))
    execute("screened.py")
    execute("prospective.py", "check-sources" if opts.source_check else "replay")
    execute("settle.py")
    execute("check_settlement.py")
    execute("events/compare.py")
    execute("events/diagnostics.py")
    execute("finance/filings.py")
    execute("finance/review.py")
    execute("finance/revenue.py", *(["--sources"] if opts.source_check else []))
    for check_name in ("checks", "annual", "statistics_check", "ledgers", "recovery"):
        execute(f"qa/{check_name}.py")
    if opts.source_check:
        execute("qa/archive.py")
        execute("qa/checks.py", "--archives")
        execute("qa/ledgers.py", "--archives")
    check(PREVIOUS)
    check(HERE)
    print("Reproduction passed, including the two forward ledgers and independent checks.")
