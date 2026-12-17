"""Exploratory following calendar year on only the previously exposed Cycle 7 archive."""

import gzip
import json
from statistics import median
from math import isfinite
from collections import Counter
from checkpoint12 import D, read, write
from experiments12 import sign
from inline12 import REV
from stats12 import measure
from independence11 import bound


def filing(r, y):
    if not r or not r.get("accession"):
        return "no_original"
    if (
        r["report_date"] != f"{y}-12-31"
        or r["fiscal_year"] != y
        or not f"{y + 1}-01-01" <= r["filed"] <= f"{y + 1}-06-30"
    ):
        return "window"
    support = set(REV) - {"RevenueFromContractWithCustomerIncludingAssessedTax"}
    sales = []
    for a in (y, y - 1):
        facts = [(t, v) for t, s, e, v in r["facts"] if (s, e) == (f"{a}-01-01", f"{a}-12-31")]
        if any(
            type(v) not in (int, float) or not isfinite(v)
            for t, v in facts
            if t in REV or t == "NetIncomeLoss" and a == y
        ):
            return "invalid"
        amt = {v for t, v in facts if t in REV}
        if len(amt) != 1 or min(amt) <= 0:
            return "sales"
        support.intersection_update(t for t, _ in facts)
        sales.append(amt.pop())
        if a == y:
            net = {v for t, v in facts if t == "NetIncomeLoss"}
            if len(net) != 1:
                return "earnings"
    if not support:
        return "basis"
    s, p = sales
    return (100 * (s - p) / p, 100 * net.pop() / s, r["accession"])


def outcome(data, y, r):
    ids = [r["cik"], *r["peers"].split()]
    group = [data.get((y, k), "missing_roster") for k in ids]
    problems = " ".join(k + "_" + v for k, v in zip(ids, group, strict=True) if isinstance(v, str))
    if problems:
        return "", problems, "", "", ""
    growth, margin, acc = zip(*group, strict=True)
    g, m = [v[0] - median(v[1:]) for v in (growth, margin)]
    return sign(g, m), "graded", " ".join(acc), g, m


def run():
    with gzip.open(D.parent / "cycle-7/final-annual.jsonl.gz") as f:
        data = {(r["year"], r["cik"]): filing(r, r["year"]) for r in map(json.loads, f)}
    assert len(data) == 850
    lag = {(r["year"], r["cik"]): r for r in read(D / "lag_calls.csv") if r["horizon"] == "q1"}
    cohort = []
    checked = 0
    for r in read(D / "experiments.csv"):
        if r["horizon"] != "annual" or int(r["year"]) < 2020:
            continue
        y = int(r["year"])
        curr = outcome(data, y, r)
        if r["actual"]:
            assert curr[0] == r["actual"], (y, r["cik"], r["actual"], curr)
            checked += 1
        if y >= 2025:
            continue
        label, status, acc, g, m = outcome(data, y + 1, r)
        earlier = lag[r["year"], r["cik"]]
        assert earlier["peers"] == r["peers"] and earlier["previous"] == r["previous"]
        cohort.append(
            dict(
                r,
                horizon="following_year",
                actual=label,
                disposition=status,
                accessions=acc,
                observed_growth=g,
                observed_margin=m,
                reference=r["nine"],
                **{k: earlier[k] for k in ("first", "lag_mean", "three_mean", "deseason")},
            )
        )
    assert checked == 723
    write(D / "following.csv", cohort)
    stats = []
    for method in "persistence v6 third nine neutral growth margin both peer normalized verified verified_group combined expert expert_both first previous lag_mean three_mean deseason two_avg".split():
        scope = cohort if "expert" not in method else [r for r in cohort if r["reviewed"] == "1"]
        a = measure("following_year", method, scope)
        stats.append(a)
        print(
            *(
                a[k]
                for k in [
                    "method",
                    "attempted",
                    "n",
                    "hits",
                    "reference_hits",
                    "severe",
                    "cross_low",
                    "cross_high",
                ]
            )
        )
    write(D / "following_metrics.csv", stats)
    print(bound("future_year", [{r["cik"], *r["peers"].split()} for r in cohort if r["actual"]]))
    print(Counter("graded" if r["actual"] else r["disposition"].split()[0][11:] for r in cohort))


if __name__ == "__main__":
    run()
