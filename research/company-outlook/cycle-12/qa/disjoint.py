"""Exact company packing by memoized recursion against each graded support."""

from functools import cache
from collections import defaultdict
from estimates import check, hist
from support import *


def solve(sets):
    labels = defaultdict(set)
    for i, s in enumerate(sets):
        for name in s:
            labels[name].add(i)
    joins = [set().union(*(labels[n] for n in s)) for s in sets]
    components = 0
    remaining = set(range(len(sets)))
    total = 0

    @cache
    def best(items):
        if not items:
            return 0
        v = max(items, key=lambda i: len(items & joins[i]))
        return max(1 + best(items - joins[v]), best(items - {v}))

    while remaining:
        component = {next(iter(remaining))}
        while True:
            larger = component.union(*(joins[i] for i in component))
            if larger == component:
                break
            component = larger
        remaining -= component
        components += 1
        total += best(frozenset(component))
    return components, total


def test():
    h = hist()
    records = read("no_reuse.csv")
    for r in records:
        panel, method = r["sample"].split("_", 1)
        rows = [
            x for x in h[panel] if x["year"] >= "2020" and x["actual"] and x[method]
        ]
        sets = {
            frozenset(
                [
                    x["cik"],
                    *x["peers"].split(),
                    *x.get(
                        {"peer": "text_peers", "expert": "proposed"}.get(method, ""), ""
                    ).split(),
                ]
            )
            for x in rows
        }
        components, n = solve(list(sets))
        check(
            r,
            rows=len(rows),
            companies=len(set().union(*sets)),
            unique_sets=len(sets),
            connected=components,
            max_without_company_reuse=n,
        )
    print(
        len(records),
        "additional historical disjoint ceilings by exact company packing.",
    )
    for n in ["following", "following_metrics"]:
        current = read(n + ".csv")
        by_key = {x.get("method", (x.get("year"), x.get("cik"))): x for x in current}
        early = read("diagnostics/first_annual_lags/" + n + ".csv")
        for row in early:
            final = by_key[row.get("method", (row.get("year"), row.get("cik")))]
            assert all(row[k] == final[k] for k in row)
        print("Preserved", len(early), "original rows for", n)


if __name__ == "__main__":
    test()
