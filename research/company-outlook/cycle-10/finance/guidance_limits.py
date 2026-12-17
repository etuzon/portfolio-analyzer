"""Issuer and issue-quarter sensitivity on four known sales panels."""

from collections import defaultdict
from statistics import mean

import numpy as np
from checks import HERE, records, save


def bounds():
    rows = records(HERE / "guidance-cases.csv")
    for n in "4567":
        for a, b in (("raw", "issuer"), ("raw", "donor"), ("donor", "issuer")):
            matched = [r for r in rows if r["cycle"] == n and r[a + "_ape"] and r[b + "_ape"]]
            for by in ("symbol", "quarter"):
                clusters = defaultdict(list)
                for r in matched:
                    y, m, _ = r["issue"].split("-")
                    key = r["symbol"] if by == "symbol" else (y, (int(m) - 1) // 3)
                    clusters[key].append(float(r[a + "_ape"]) - float(r[b + "_ape"]))
                counts, totals = zip(*[(len(v), sum(v)) for _, v in sorted(clusters.items())])
                size = len(counts)
                sample = np.random.default_rng(1102).integers(0, size, (5000, size))
                draws = np.asarray(totals)[sample].sum(axis=1) / np.asarray(counts)[sample].sum(axis=1)
                lo, hi = np.percentile(draws, [2.5, 97.5])
                yield {
                    "cycle": n,
                    "reference": a,
                    "candidate": b,
                    "count": len(matched),
                    "grouping": by,
                    "groups": size,
                    "gain_pp": mean([v for xs in clusters.values() for v in xs]),
                    "lower_pp": lo,
                    "upper_pp": hi,
                }


if __name__ == "__main__":
    save("guidance-limits.csv", bounds())
