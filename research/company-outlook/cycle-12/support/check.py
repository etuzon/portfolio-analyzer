"""Offline supplementary support indicators for the pre-registered population."""

from collections import Counter
from decimal import Decimal as Q
from hashlib import sha256
from pathlib import Path
from statistics import median
import csv, io

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
NAMES = {"persistence": "annual", "nine": "nine", "third": "q3"}


def check(base, name):
    for item in (base / (name + ".sha256")).read_text().splitlines():
        expected, path = item.split("  ", 1)
        if sha256((base / path).read_bytes()).hexdigest() != expected:
            raise ValueError(path)


def read(path):
    with (ROOT / path).open(newline="") as f:
        return list(csv.DictReader(f))


def direction(members, key, field="net_income"):
    def amount(row):
        s, p, n = (Q(row[NAMES[key] + "_" + v]) for v in ("sales", "prior_sales", field))
        if min(s, p) <= 0:
            raise ValueError("nonpositive sales")
        return 100 * (s / p - 1), 100 * n / s

    g, m = (values[0] - median(values[1:]) for values in zip(*map(amount, members), strict=True))
    tol = Q("1e-10")
    if g > 1 + tol and m > Q("0.5") + tol:
        return "positive"
    if g < -1 - tol and m < -Q("0.5") - tol:
        return "negative"
    return "neutral"


def build():
    check(HERE, "design")
    for name in ("registration", "membership", "design"):
        check(ROOT / "forward", name)
    checks = {(r["panel"], r["cik"]): r for r in read("group_screen.csv")}
    issuers = {r["cik"]: r for r in read("forward/members.csv")}
    for r in read("forward/forecasts.csv"):
        key = r["primary_method"]
        group = checks[r["panel"], r["cik"]]
        ids = [r["cik"], *r["peers"].split()]
        if group["members"].split() != ids or len(set(ids)) != len(ids) or len(ids) < 3:
            raise ValueError("group mismatch")
        members = [issuers[i] for i in ids]
        primary = r["primary"]
        assert direction(members, key) == primary
        assert all(not r[x] or direction(members, x) == r[x] for x in NAMES)
        reason = group["status"]
        has_group = all(p[NAMES[key] + "_profit_loss"] for p in members)
        assert bool(r["strict"]) == has_group
        if has_group:
            assert r["strict"] == direction(members, key, "profit_loss")
        numerator = (
            "unknown" if not has_group else ("changed" if r["strict"] != primary else "stable")
        )
        remove = "unknown"
        if len(ids) >= 4:
            remove = (
                "stable"
                if all(
                    direction(members[:j] + members[j + 1 :], key) == primary
                    for j in range(1, len(ids))
                )
                else "changed"
            )
        other = [r[t] for t in NAMES if t != key]
        opposite = any({x, primary} == {"positive", "negative"} for x in other)
        votes = other.count(primary) if all(other) else None
        support = (
            "unknown"
            if votes is None
            else "reduced"
            if votes == 0 or opposite or "changed" in (numerator, remove)
            else "limited"
        )
        passes = reason == "limited"
        yield dict(
            panel=r["panel"],
            cik=r["cik"],
            horizon=r["horizon"],
            primary=primary,
            evidence=reason,
            support=support,
            agreed=votes,
            opposition=int(opposite) if votes is not None else None,
            deletion=remove,
            earnings_scope=numerator,
            evidence_only=primary if passes else "",
            support_only=primary if support == "limited" else "",
            joint=primary if support == "limited" and passes else "",
        )


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    rows = list(build())
    assert len(rows) == len({(r["cik"], r["horizon"]) for r in rows}) == 1702
    buf = io.StringIO(newline="")
    w = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    path = HERE / "screens.csv"
    if path.exists():
        assert path.read_text() == buf.getvalue()
    else:
        with path.open("x") as f:
            f.write(buf.getvalue())
    for field in list(rows[0])[4:]:
        print(field, Counter(r[field] for r in rows))
