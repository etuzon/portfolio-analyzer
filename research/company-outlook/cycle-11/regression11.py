"""Check that the seven application regression batches cover every test file once."""

import hashlib
import re
from pathlib import Path

from inputs11 import dump

ROOT = Path(__file__).resolve().parents[3]
BATCHES = ROOT / ".runtime/f011-cycle10"
LOGS = ROOT / ".runtime/f011-cycle11/tests"


def summary():
    files = []
    for line in (LOGS / "status").read_text().splitlines():
        name, status = line.split()
        assert status == "0"
        paths = (BATCHES / (name + ".txt")).read_bytes()
        log = (LOGS / (name + ".log")).read_bytes()
        line = log.decode().splitlines()[-1]
        passed = int(re.match(r"(\d+) passed", line).group(1))
        skipped = re.search(r"(\d+) skipped", line)
        skipped = int(skipped.group(1)) if skipped else 0
        assert not re.search(r"failed|error|xfailed|deselected", line)
        batch = paths.decode().splitlines()
        files.extend(batch)
        yield dict(
            batch=name + ".txt",
            files=len(batch),
            collected=passed + skipped,
            passed=passed,
            skipped=skipped,
            file_list_sha256=hashlib.sha256(paths).hexdigest(),
            log_sha256=hashlib.sha256(log).hexdigest(),
        )
    expected = sorted(
        str(p.relative_to(ROOT)) for p in (ROOT / "tests").rglob("test_*.py")
    )
    assert sorted(files) == expected and len(files) == len(set(files)) == 329


if __name__ == "__main__":
    rows = list(summary())
    print(
        sum(r["passed"] for r in rows),
        "passed,",
        sum(r["skipped"] for r in rows),
        "skipped",
    )
    dump("regression.csv", rows)
