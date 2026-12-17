"""Post-experiment feasibility bound using filing index rows only. Does not retrieve values."""

import collections
import csv
from pathlib import Path

from prior11 import subs


def remaining_pools():
    blocked = set(Path("excluded.txt").read_text().split())
    for name in ("blind", "quarter"):
        with Path(name, "population.csv").open() as handle:
            blocked.update(r["k"] for r in csv.DictReader(handle))
    pools = collections.defaultdict(lambda: collections.defaultdict(set))
    for r in subs():
        form = r["form"]
        period = r["period"]
        cik = r["cik"].zfill(10)
        sic = r["sic"].zfill(4)
        if (
            cik in blocked
            or r["nciks"] != "1"
            or len(period) != 8
            or not ("0100" <= sic < "6000" or "7000" <= sic < "9000")
        ):
            continue
        if form in ("10-K", "20-F", "40-F") and r["fp"] == "FY":
            # Leave six months after the following year-end.
            if period > "20250613":
                continue
            name = "10-K" if form == "10-K" else "foreign"
        elif form == "10-Q" and r["fp"] in ("Q1", "Q2"):
            if period > "20260630":
                continue
            name = "10-Q"
        else:
            continue
        if r["filed"] <= period:
            continue
        pools[name][period, r["fp"], sic].add(cik)
    return pools


def capacity():
    pools = remaining_pools()
    both = set()
    yield [
        "form",
        "issuers",
        "possible_groups_with_3plus",
        "identifiers_in_those",
        "upper_bound_disjoint_triples",
    ]
    for form, entries in sorted(pools.items()):
        candidates = set().union(*(v for v in entries.values() if len(v) >= 3))
        both.update(candidates)
        yield [
            form,
            len(set.union(*entries.values())),
            sum(len(v) >= 3 for v in entries.values()),
            len(candidates),
            len(candidates) // 3,
        ]
    yield [
        "All",
        len(set.union(*(v for p in pools.values() for v in p.values()))),
        sum(len(v) >= 3 for p in pools.values() for v in p.values()),
        len(both),
        len(both) // 3,
    ]


if __name__ == "__main__":
    with Path("capacity.csv").open("w") as output:
        csv.writer(output).writerows(capacity())
