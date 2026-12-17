"""Reproduce cycle 6 from frozen extracts, with optional archive and browser checks."""

from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from subprocess import run
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def check():
    for n in range(2, 7):
        folder = HERE.parent / f"cycle-{n}"
        manifest = folder / "checksums.sha256"
        listed = set()
        for line in manifest.read_text().splitlines():
            expected, name = line.split("  ", 1)
            path = folder / name
            if path in listed or sha256(path.read_bytes()).hexdigest() != expected:
                raise ValueError(f"Duplicate file or digest mismatch for {path}")
            listed.add(path)
        if folder == HERE:
            files = {
                p for p in folder.rglob("*")
                if p.is_file() and p != manifest
                and "__pycache__" not in p.parts and p.suffix != ".pyc"
            }
            if files != listed:
                raise ValueError(f"Cycle 6 inventory mismatch: {files ^ listed}")


def execute(script, *args):
    print("Checking", script, *args, flush=True)
    run([sys.executable, "-B", str(HERE / (script + ".py")), *args], cwd=ROOT, check=True)


def replay(sources, browser):
    if not __debug__:
        raise RuntimeError("Enable Python assertions")
    check()
    mode = "archives" if sources else "replay"
    archived = ["--sources"] if sources else []
    execute("control")
    execute("conditions_check", *archived)
    execute("forward")
    execute("../cycle-4/events/forward/record")
    execute("annual6", mode)
    execute("coverage")
    execute("interim/study", mode)
    execute("interim/transfer")
    execute("interim/diagnostics")
    for name in ("study", "scope", "forward/record"):
        execute("events/" + name, *archived)
    if sources:
        execute("../cycle-4/events/forward/evidence", ".runtime/f011-cycle4-events/forward")
        execute("finance/documents")
    for name in ("opportunity", "review", "recording"):
        execute("finance/" + name)
    for name in ("gaps", "outlays", "prior", "guidance", "quarterly", "interim", "examples"):
        execute("finance/" + name, *(["--archives"] if sources else []))
    for name in ("controls", "pending", "snapshots", "accounting", "decisions", "overlap",
                 "transfer", "eligibility"):
        execute("qa/" + name)
    for name in ("quarterly", "scope", "open_quarters", "interim", "finance_check"):
        execute("qa/" + name, *archived)
    if sources:
        execute("qa/archives")
    for script in ("../cycle-2/check_followup", "../cycle-3/check_settlement", "../cycle-3/qa/recovery"):
        execute(script)
    execute("report/build", "--check")
    if browser:
        execute("report/check")
        execute("qa/offline")
    check()
    print("Cycle 6 replay passed. No new observation requested.")


if __name__ == "__main__":
    parser = ArgumentParser()
    parser.add_argument("--sources", action="store_true", help="verify the local public archives")
    parser.add_argument("--browser", action="store_true", help="check offline English and Hebrew with Chrome")
    options = parser.parse_args()
    replay(options.sources, options.browser)
