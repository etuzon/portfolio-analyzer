"""Challenge custody as an isolated fictional black box and inspect the existing test receipts."""

import re
import sys
from collections import Counter
from copy import deepcopy
from itertools import product

from preserve import ROOT, C, P, digest, rows


def custody():
    sys.path.insert(0, str(C))
    import custody as test

    sys.path.pop(0)
    assert test.examples() == rows("custody.csv")
    assert len(test.examples()) == 24
    base = {
        "roles": {
            v: "person-" + v
            for v in ("selector", "developer", "custodian", "reviewer", "second", "grader")
        },
        "prior": ["closed"],
        "edges": [
            ["parent", "sibling"],
            ["parent", "child"],
            ["child", "merged"],
            ["holdco", "closed"],
        ],
        "selection": "1996-01-03",
        "cohorts": [
            {
                "review": name,
                "members": [target],
                "as_of": f"{y}-12-12",
                "frozen": f"{y}-12-12",
                "evidence": f"{y}-12-12",
                "opens": f"{y + 1}-04-01",
                "closes": f"{y + 1}-06-30",
            }
            for name, target, y in [("origin", "merged", 1996), ("replication", "external", 1999)]
        ],
        "roster": ["origin", "replication"],
        "benchmark": ["origin", "replication"],
        "challenger": ["replication", "origin"],
        "method": "QA-only",
    }
    slip = {
        "review": "origin",
        "original": "1997-04-01",
        "amended": False,
        "first": True,
        "independent_checks": ["match", "match"],
        "release": "1997-07-01",
    }
    counts = Counter()

    def check(expected, plan=base, locked=False, **changes):
        result = test.evaluate(plan, test.digest(base if locked else plan), dict(slip, **changes))
        assert result == expected, (result, expected)
        counts[result] += 1

    for raw, first, amend, review in product(
        ["1997-03-31", "1997-04-01", "1997-06-30", "1997-07-01", None],
        [True, False, None],
        [True, False, None],
        [["match", "match"], ["match"], ["unknown", "match"]],
    ):
        valid = (
            raw in ("1997-04-01", "1997-06-30")
            and first is True
            and amend is False
            and review == ["match", "match"]
        )
        check(
            "eligible_fixture" if valid else "unknown",
            original=raw,
            first=first,
            amended=amend,
            independent_checks=review,
        )
    for role, other in product(base["roles"], repeat=2):
        if role == other:
            continue
        p = deepcopy(base)
        p["roles"][role] = p["roles"][other]
        check("roles", p)
    for other in ("holdco", "external"):
        for ordered in (True, False):
            p = deepcopy(base)
            edge = ["sibling", other]
            p["edges"].append(edge if ordered else edge[::-1])
            check("overlap", p)
            check("changed_lock", p, locked=True)
    for field in ("benchmark", "challenger"):
        p = deepcopy(base)
        p[field] = ["origin", "origin"]
        check("unequal", p)
    for kind in ("as_of", "evidence", "frozen", "opens"):
        p = deepcopy(base)
        p["cohorts"][0][kind] = "1998-01-01"
        check("time", p)
    for date in ["1997-01-01", "1997-06-30"]:
        check("early_join", release=date)
    check("wrong_case", review="unregistered")
    check("eligible_fixture", review="replication", original="2000-06-30", release="2000-07-01")
    print(
        "24 original fictional fixtures and",
        sum(counts.values()),
        "additional boundary combinations:",
        dict(counts),
    )


def regression():
    workspace = ROOT / ".runtime/f011-cycle14-test/20261215T064054773110Z"
    assert (workspace / "regression.csv").read_bytes() == (C / "regression.csv").read_bytes()
    manifest = rows("regression.csv")
    files, tests, skips = [], 0, 0
    for item in manifest:
        testset = P / "cycle-14/suites" / (item["batch"] + ".txt")
        log = workspace / (item["batch"] + ".log")
        assert digest(testset.read_bytes()) == item["inventory_sha256"]
        assert digest(log.read_bytes()) == item["log_sha256"]
        names = testset.read_text().splitlines()
        assert len(names) == int(item["files"])
        files += names
        body = log.read_text()
        last = body.splitlines()[-1]
        assert re.search(r"\b" + item["passed"] + " passed", last) and not re.search(
            r"failed|errors?", last
        )
        tests += int(item["passed"])
        if int(item["skipped"]):
            assert "1 skipped" in last and "Opt-in bounded local AI acceptance" in body
            skips += 1
        else:
            assert "skipped" not in last
    assert set(files) == {str(f.relative_to(ROOT)) for f in (ROOT / "tests").rglob("test_*.py")}
    assert (len(files), len(set(files)), tests, skips) == (330, 330, 5962, 1)
    print(
        "Coordinator’s regression evidence: seven receipts for 330 distinct files, 5,962 passes, one optional local AI skip."
    )


if __name__ == "__main__":
    custody()
    regression()
