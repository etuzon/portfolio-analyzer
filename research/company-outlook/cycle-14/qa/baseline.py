"""Independent local preservation audit. No production imports or grading."""

from pathlib import Path
from hashlib import sha256
from itertools import combinations
from collections import Counter, defaultdict
import csv, gzip, json, subprocess, sys
from datetime import datetime
from math import isclose, sqrt

assert __debug__, "run without -O"
Q = Path(__file__).resolve().parent
C = Q.parent
P = C.parent
B = P.parents[1]
R = B / ".runtime"


def digest(raw):
    return sha256(raw).hexdigest()


def read(file):
    with (C / file).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def same(r, **expected):
    for k, v in expected.items():
        val = r[k]
        good = (
            (val == v)
            if isinstance(v, str)
            else (
                val == ""
                if v is None
                else bool(val) and isclose(float(val), v, abs_tol=1e-10, rel_tol=1e-10)
            )
        )
        assert good, (k, v, val, list(r.values())[:7])


def contents(d):
    return {
        p.resolve()
        for p in d.rglob("*")
        if p.is_file()
        and not p.is_relative_to(C)
        and "__pycache__" not in p.parts
        and p.suffix != ".pyc"
    }


def verify(m):
    seen = set()
    for row in m.read_text().splitlines():
        d, rel = row.split("  ", 1)
        path = (m.parent / rel).resolve()
        assert path not in seen and digest(path.read_bytes()) == d, path
        seen.add(path)
    return seen


def files():
    verify(Q / "oracle.sha256")
    assert (Q / "revision.txt").read_text() == subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=B, text=True
    )
    before = verify(Q / "prior.sha256")
    soft = verify(Q / "software.sha256")
    assert before == contents(P), before ^ contents(P)
    assert soft == set().union(
        *(contents(B / d) for d in ["app", "web", "tests", ".agents/skills"])
    )
    for name in [
        "cycle-12/forward/" + f
        for f in ["design", "membership", "registration", "followup"]
    ] + ["cycle-13/forward", "cycle-13/handoff"]:
        verify(P / (name + ".sha256"))
    print(
        "All",
        len(before),
        "prior and",
        len(soft),
        "software, test and skill files match initial snapshot. HEAD unchanged.",
    )
    if "--final" in sys.argv:
        lines = (B / "BACKLOG.md").read_bytes().splitlines(keepends=True)
        old = iter((Q / "backlog-lines.txt").read_text().splitlines())
        tab = {b"| F-011 |", b"| F-012 |"}
        prev = next(old)
        sections = set()
        allowed = False
        for raw in lines:
            if raw[:9] in tab:
                tab.remove(raw[:9])
            elif digest(raw) == prev:
                prev = next(old, None)
                if raw.startswith(b"### F-01"):
                    allowed = (
                        raw[4:9]
                        if raw.startswith((b"### F-011 ", b"### F-012 "))
                        else False
                    )
                elif raw.startswith((b"### ", b"## ")):
                    allowed = False
            else:
                assert allowed, raw
                if b"cycle-14/" in raw or b"Cycle 14" in raw:
                    sections.add(allowed)
        assert not tab and prev is None and sections == {b"F-011", b"F-012"}
        print(
            "Original backlog lines retained except for the two permitted summaries. Additional lines confined to F-011 / F-012."
        )


def old_calls():
    prior = read(P / "cycle-12/prior_calls.csv")
    n = len(prior)
    assert n == 409
    assert sorted(Counter(r["panel"] for r in prior).values()) == sorted(
        [95, 50, 3, 3, 29, 31, 11, 4, 62, 27, 5, 29, 31, 26, 3]
    )
    by = defaultdict(list)
    evidence = set()
    for r in prior:
        path = P / r["source"]
        assert digest(path.read_bytes()) == r["sha256"]
        by[path].append(int(r["row"]))
        raw = read(path)[int(r["row"]) - 2]
        panel = r["panel"]
        due = (
            "06/03/2028"
            if panel.startswith("annual")
            else "30/04/2027"
            if panel.startswith("guidance")
            else "30/09/2027"
            if panel.lower().startswith("q2")
            else "30/06/2027"
        )
        same(
            r,
            cik=raw["cik"],
            peers=raw.get("peers", ""),
            alternate=raw.get("alternate", ""),
            status="pending",
            deadline=due,
            announcement="31/03/2027" if panel.startswith("guidance") else "",
            v6=raw.get("v6", ""),
            third=raw.get("third", ""),
            midpoint_m=raw.get("raw_m", ""),
        )
        assert raw.get("deadline", raw.get("by", due)) == due
        assert raw.get("status", "pending") == "pending"
        assert raw.get("panel", panel) in (panel, panel.split("-")[-1])
        evidence.update([r["cik"], *r["peers"].split(), *r["alternate"].split()])
    for path, rowids in by.items():
        assert sorted(rowids) == list(range(2, len(read(path)) + 2))
    assert len(evidence) == 592
    print(
        "Earlier",
        len(by),
        "source files,",
        n,
        "rows in 15 panels. 592 distinct identifiers including alternatives.",
    )
    recent = read(P / "cycle-12/forward/forecasts.csv")
    assert len(recent) == 1702
    groups = defaultdict(list)
    pairs = set()
    for r in recent:
        groups[r["panel"]].append(r)
        assert len({r["cik"], *r["peers"].split()}) == len(r["peers"].split()) + 1 >= 3
        assert (r["cik"], r["horizon"]) not in pairs
        pairs.add((r["cik"], r["horizon"]))
        h, y = r["horizon"].split("_")
        opening, deadline = {
            "Q1": ("01/04/", "30/06/"),
            "Q2": ("01/07/", "30/09/"),
            "Q3": ("01/10/", "31/12/"),
            "FY": ("01/01/", "30/06/"),
            "Q4": ("01/01/", "30/06/"),
        }[h]
        year = str(int(y) + (h in ("FY", "Q4")))
        same(
            r,
            as_of="13/12/2026",
            status="pending",
            open=opening + year,
            deadline=deadline + year,
            primary=r[r["primary_method"]],
            benchmark=r[r["benchmark_method"]],
            neutral="neutral",
        )
        assert year in ("2027", "2028")
    panelrows = read(P / "cycle-12/forward/panels.csv")
    assert len(groups) == len(panelrows) == 127
    for p in panelrows:
        calls = groups[p["panel"]]
        same(
            p,
            calls=len(calls),
            companies=sum(1 + len(r["peers"].split()) for r in calls),
            v6=sum(bool(r["v6"]) for r in calls),
            changes=sum(r["primary"] != r["benchmark"] for r in calls),
        )
        for r in calls:
            same(
                r,
                deadline=p["deadline"],
                open=p["open"],
                horizon=p["horizon"],
                primary_method=p["primary"],
                benchmark_method=p["benchmark"],
            )
    assert n + len(recent) == 2111
    print(
        "Cycle 12",
        len(recent),
        "rows in",
        len(groups),
        "cells. Total",
        n + len(recent),
        "pending as registered. No settlement check or regrading.",
    )
    supp = read(P / "cycle-13/forward.csv")
    assert len(supp) == 2534 and sum(bool(r["call"]) for r in supp) == 2176
    assert len({(r["horizon"], r["cik"], r["indicator"]) for r in supp}) == len(supp)
    q1 = {r["cik"] for r in prior if r["deadline"] == "30/06/2027"} | {
        c for c, h in pairs if h == "Q1_2027"
    }
    fy = {c for c, h in pairs if h == "FY_2027"}
    for r in supp:
        assert r["cik"] in {"q1": q1, "fy": fy}[r["horizon"]]
        same(
            r,
            **(
                {"open": "01/04/2027", "deadline": "30/06/2027"}
                if r["horizon"] == "q1"
                else {"open": "01/01/2028", "deadline": "30/06/2028"}
            ),
        )
    assert len({r["cik"] for r in supp}) == 181
    print(
        "Supplemental 181 × 2 × 7 slots fully overlap. 2,176 calls, 358 withheld, zero additional periods."
    )
    z = 1.959963984540054

    def lower(h):
        p = h / 30
        return (p + z * z / 60 - z * sqrt(p * (1 - p) / 30 + z * z / 3600)) / (
            1 + z * z / 30
        )

    assert lower(27) < 0.75 < lower(28)
    print(
        f"Wilson lower bound at 27 and 28 of 30 = {lower(27):.4%} and {lower(28):.4%}."
    )


if __name__ == "__main__":
    files()
    old_calls()
