"""Complete project test inventory, disjoint batches under the repository's pytest guard."""

import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from tempfile import TemporaryDirectory

from files14 import D, sha, save as write

ROOT = D.parents[2]
LOG = ROOT / ".runtime/f011-cycle14-test"
B = D / "suites"


def test(batch):
    files = (B / (batch + ".txt")).read_bytes()
    result = LOG / (batch + ".log")
    if "--run" in sys.argv:
        with TemporaryDirectory() as temp, result.open("wb") as out:
            a = subprocess.run(
                [
                    str(ROOT / ".venv/bin/python"),
                    "-m",
                    "pytest",
                    "-p",
                    "no:cacheprovider",
                    "-q",
                    "-rs",
                    *files.decode().splitlines(),
                ],
                cwd=ROOT,
                stdout=out,
                stderr=subprocess.STDOUT,
                env={
                    **os.environ,
                    "PATH": str(D / "runner") + os.pathsep + os.environ["PATH"],
                    "CONFIG_PATH": str(ROOT / "config.example.yaml"),
                    "DATA_DIR": temp,
                    "PYTHONDONTWRITEBYTECODE": "1",
                },
            )
            print(batch, a.returncode, flush=True)
            assert not a.returncode, batch
    log = result.read_bytes()
    msg = log.decode().splitlines()[-1]
    p = re.match(r"(\d+) passed", msg)
    s = re.search(r"(\d+) skipped", msg)
    assert p and not re.search(r"failed|error|xfailed|deselected", msg), batch
    return dict(
        batch=batch,
        files=len(files.splitlines()),
        passed=int(p[1]),
        skipped=int(s[1]) if s else 0,
        inventory_sha256=sha(files),
        log_sha256=sha(log),
    )


if __name__ == "__main__":
    assert __debug__
    if "--run" in sys.argv:
        from datetime import UTC, datetime

        LOG = LOG / datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
        LOG.mkdir(exist_ok=False, parents=True)
    else:
        LOG = LOG / "20261214T200121472435Z"
    batches = ["part" + str(i) for i in range(6)] + ["last-files"]
    selected = sorted(
        t for b in batches for t in (B / (b + ".txt")).read_text().splitlines()
    )
    assert selected == sorted(
        str(p.relative_to(ROOT)) for p in (ROOT / "tests").rglob("test_*.py")
    )
    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(test, batches))
    write((LOG if "--run" in sys.argv else D) / "regression.csv", results)
    print({k: sum(r[k] for r in results) for k in ["files", "passed", "skipped"]})
