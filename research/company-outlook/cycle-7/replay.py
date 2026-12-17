"""Check the seventh study without polling for new results or changing the ledgers."""

from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def verify():
    for n in range(2, 8):
        directory = HERE.parent / f"cycle-{n}"
        inventory = directory / "checksums.sha256"
        seen = set()
        for row in inventory.read_text().splitlines():
            digest, name = row.split("  ", 1)
            path = directory / name
            if path in seen or sha256(path.read_bytes()).hexdigest() != digest:
                raise ValueError(f"Duplicate or changed file {path}")
            seen.add(path)
        if directory == HERE:
            actual = {
                p
                for p in directory.rglob("*")
                if p.is_file()
                and p != inventory
                and "__pycache__" not in p.parts
                and p.suffix != ".pyc"
            }
            if actual != seen:
                raise ValueError(f"Cycle 7 inventory mismatch {seen ^ actual}")


def check(script, *args):
    print("Checking", script, *args, flush=True)
    command = [sys.executable, "-B", str(HERE / (script + ".py")), *args]
    subprocess.run(command, cwd=ROOT, check=True)


def studies(sources, browser):
    mode = "archives" if sources else "replay"
    extra = ["--sources"] if sources else []
    check("controls")
    check("macro_check", *extra)
    check("forecast7", mode)
    check("outcomes", mode)
    check("supplement", *extra)
    check("components")
    check("follow")
    check("check_follow")
    check("../cycle-4/events/forward/record")
    check("../cycle-6/events/forward/record", *extra)
    if sources:
        check("../cycle-4/events/forward/evidence", ".runtime/f011-cycle4-events/forward")
    for name in ("study", "issuer_audit"):
        check("events/" + name, *extra)
    for name in ("oversight", "debt"):
        check("finance/" + name, *extra)
    if sources:
        check("finance/worked")
    for name in ("guidance", "review", "intervals", "definitions"):
        check("finance/" + name)
    for name in ("contracts", "cases", "decisions", "future", "financial"):
        check("qa/" + name)
    check("qa/guidance", *extra)
    if sources:
        check("qa/evidence7")
    check("report/build", "--check")
    if browser:
        check("report/check")
        check("qa/report")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with Python assertions enabled")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument(
        "--sources", action="store_true", help="verify original archived public documents"
    )
    parser.add_argument(
        "--browser", action="store_true", help="exercise both languages in local Chrome"
    )
    options = parser.parse_args()
    verify()
    studies(options.sources, options.browser)
    verify()
    print("Cycle 7 replay passed. All future outcomes remain untouched.")
