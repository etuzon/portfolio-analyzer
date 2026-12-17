"""Reproduce cycle 8 with the recorded extracts, or additionally check local public archives."""

from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def check(name):
    for line in (HERE / name).read_text().splitlines():
        expected, file = line.split("  ", 1)
        if sha256((HERE / name).parent.joinpath(file).read_bytes()).hexdigest() != expected:
            raise ValueError("Different evidence at " + file)


def run(script, *options):
    print(script, *options, flush=True)
    subprocess.run([sys.executable, "-B", str(HERE / script), *options], cwd=ROOT, check=True)


def replay(sources, browser):
    if not __debug__:
        raise RuntimeError("Enable Python assertions")
    labels = ["controls", "method", "forecasts", "early", "final"]
    for label in labels:
        _, receipt, manifest = (HERE / (label + ".utc")).read_text().strip().split("  ")
        assert sha256((HERE / manifest).read_bytes()).hexdigest() == receipt
        check(manifest)
    check("finance/plan.sha256")
    full = HERE / "checksums.sha256"
    if full.exists():
        check(full)
    src = ["--sources"] if sources else []
    raw = ["--archives"] if sources else []
    run("controls8.py", "freeze")
    run("controls8.py")
    run("study8.py", "replay", *src)
    run("diagnostics8.py")
    run("follow8.py")
    run("check_follow8.py")
    for name in ("inline", "basis", "scope", "examples", "exposure", "review"):
        run("finance/" + name + ".py", *(src if name in ("inline", "basis", "examples") else []))
    run("report/build.py", "--check")
    for name in ("oracle", "evidence8", "results8", "secondary8", "financial8", "future8"):
        run("qa/" + name + ".py", *(raw if name in ("evidence8", "financial8") else []))
    if browser:
        run("report/check.py")
        run("qa/viewer8.py")
    if full.exists():
        check(full)
    print("Cycle 8 replay passed. No new observation was requested.")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument(
        "--sources", action="store_true", help="Verify the archived SEC originals as well"
    )
    parser.add_argument(
        "--browser", action="store_true", help="Run offline browser checks in both languages"
    )
    options = parser.parse_args()
    replay(options.sources, options.browser)
