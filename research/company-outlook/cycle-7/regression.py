"""Confirm full module coverage using the local four-group pytest records."""

from collections import Counter
from hashlib import sha256
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
SAVED = HERE.parents[2] / ".runtime/f011-cycle7/regression"


def audit(folder):
    nodes = [
        line
        for line in (folder / "nodes.log").read_text().splitlines()
        if line.startswith("tests/") and "::" in line
    ]
    assert len(nodes) == len(set(nodes)) == 5948
    counts = Counter(node.split("::")[0] for node in nodes)
    checked = set()
    total = Counter()
    for i in range(4):
        batch = folder / f"group{i}"
        selected = batch.with_suffix(".txt").read_text().splitlines()
        assert selected == sorted(counts)[i::4]
        assert checked.isdisjoint(selected)
        checked.update(selected)
        assert batch.with_suffix(".status").read_text().strip() == "0"
        lines = batch.with_suffix(".log").read_text().splitlines()
        assert re.fullmatch(r"\d+ passed, (?:1 skipped, )?\d+ warnings in .+", lines[-1])
        observed = Counter(
            {k: int(n) for n, k in re.findall(r"(\d+) (passed|skipped|warnings)", lines[-1])}
        )
        assert observed["passed"] + observed["skipped"] == sum(counts[f] for f in selected)
        if observed["skipped"]:
            assert (
                "SKIPPED [1] tests/test_risk_chat_independent_qa.py:92: Opt-in bounded local AI acceptance"
                in lines
            )
        total.update(observed)
        print(i, len(selected), "modules", lines[-1])
    assert len(checked) == 329 and checked == set(counts)
    assert total["passed"] == 5947 and total["skipped"] == 1
    print("Full collection", dict(total))
    receipt = HERE / "regression.sha256"
    for line in receipt.read_text().splitlines():
        expected, name = line.split("  ", 1)
        assert sha256((folder / name).read_bytes()).hexdigest() == expected, name


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with Python assertions enabled")
    audit(Path(sys.argv[1]) if len(sys.argv) > 1 else SAVED)
