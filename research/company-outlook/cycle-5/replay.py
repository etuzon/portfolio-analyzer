"""Replay sealed local research. Never run either annual refresh or modify a forecast."""

from argparse import ArgumentParser
import csv
import gzip
import json
from hashlib import sha256
from pathlib import Path
from subprocess import run
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def check():
    for n in range(2, 6):
        folder = HERE.parent / f"cycle-{n}"
        listed = set()
        for line in (folder / "checksums.sha256").read_text().splitlines():
            expected, name = line.split("  ", 1)
            if sha256((folder / name).read_bytes()).hexdigest() != expected:
                raise ValueError(f"Digest mismatch for {folder/name}")
            listed.add(folder / name)
        if folder == HERE:
            expected_files = {p for p in folder.rglob("*") if p.is_file()
                              and p != folder / "checksums.sha256"
                              and "__pycache__" not in p.parts and p.suffix != ".pyc"}
            if listed != expected_files:
                raise ValueError(f"Cycle 5 inventory mismatch: {listed ^ expected_files}")


def execute(script, *args):
    print("Checking", script, *args, flush=True)
    run([sys.executable, "-B", str(HERE / (script + ".py")), *args], cwd=ROOT, check=True)


def replay(sources, browser):
    if not __debug__:
        raise RuntimeError("Enable Python assertions")
    check()
    archive = ["--sources"] if sources else []
    execute("grid")
    execute("shadow")
    execute("../cycle-4/events/forward/record")
    execute("open_periods")
    execute("annual", "archives" if sources else "replay")
    execute("diagnose")
    execute("events/compare")
    execute("events/sensitivity")
    if sources:
        with (HERE / "rejected.csv").open() as f:
            for r in csv.DictReader(f):
                path = ROOT/".runtime/f011-cycle5/rejected"/(r["cik_requested"]+".gz")
                raw = gzip.decompress(path.read_bytes())
                assert sha256(raw).hexdigest() == r["sha256"] and "cik" not in json.loads(raw)
        execute("../cycle-2/followup")
        execute("../cycle-4/events/forward/evidence", ".runtime/f011-cycle4-events/forward")
        for name in ("normalize", "originals", "inline"):
            execute("events/" + name, ".runtime/f011-cycle5-events")
    for name in ("opportunity", "recording", "coverage", "review", "guidance"):
        execute("finance/" + name)
    for name in ("capital", "forward", "filings"):
        execute("finance/" + name, *archive)
    execute("../cycle-4/finance/upcoming")
    for name in ("controls", "pending", "snapshots", "accounting", "decisions", "eligibility", "quarterly_sensitivity"):
        execute("qa/" + name)
    execute("qa/finance_check")
    for name in ("quarterly", "prior_reports"):
        execute("qa/" + name, *archive)
    execute("../cycle-4/qa/followups", *archive)
    for script in ("../cycle-2/check_followup", "../cycle-3/check_settlement", "../cycle-3/qa/recovery"):
        execute(script)
    if sources:
        execute("qa/sources_check")
    execute("report/build", "--check")
    if browser:
        execute("report/check")
        execute("qa/offline")
    check()
    print("Cycle 5 replay passed. No new observation requested.")


if __name__ == "__main__":
    parser = ArgumentParser()
    parser.add_argument("--sources", action="store_true", help="include archived public filings")
    parser.add_argument("--browser", action="store_true", help="check offline English and Hebrew with Chrome")
    options = parser.parse_args()
    replay(options.sources, options.browser)
