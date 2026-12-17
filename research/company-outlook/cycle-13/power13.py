"""Paired independent planning only. Integrate the conditional exact McNemar test."""

from math import ceil, sqrt
from statistics import NormalDist

import numpy as np
from scipy.stats import binom

from files13 import read, save


def power(n, p, d, alpha):
    # Discard at most 2e-13 of binomial mass. No normal approximation in this calculation.
    a, b = binom.ppf([1e-13, 1 - 1e-13], n, p).astype(int)
    m = np.arange(a, b + 1)
    crit = binom.ppf(alpha / 2, m, 0.5).astype(int)
    crit -= binom.cdf(crit, m, 0.5) > alpha / 2
    q = (1 + d / p) / 2
    return float(binom.pmf(m, n, p) @ (binom.cdf(crit, m, q) + binom.sf(m - crit - 1, m, q)))


def solve(k, n, pp, alpha):
    if not n or k * 100 < n * pp:
        return ("",) * 4
    p, d = k / n, pp / 100
    z = NormalDist().inv_cdf
    approx = ceil(((z(1 - alpha / 2) * sqrt(p) + z(0.8) * sqrt(p - d * d)) / d) ** 2)
    lo, hi = 1, 2 * approx + 60
    while hi - lo > 1:
        j = (hi + lo) // 2
        if power(j, p, d, alpha) < 0.8:
            lo = j
        else:
            hi = j
    before, at = [power(t, p, d, alpha) for t in (lo, hi)]
    assert before < 0.8 <= at
    return approx, hi, before, at


def main():
    forward = read("forward.csv")
    rows = []
    for r in read("metrics.csv"):
        if r["control"] != "season":
            continue
        k, n = int(r["wins"]) + int(r["losses"]), int(r["graded"])
        count = sum(
            bool(s["call"] and s["season"])
            for s in forward
            if all(s[x] == r[x] for x in ["horizon", "indicator"])
        )
        for d in [1, 3, 5, 10]:
            approx, exact, before, at = solve(k, n, d, 0.05)
            _, adjusted, ab, aa = solve(k, n, d, 0.025)
            rows.append(
                dict(
                    indicator=r["indicator"],
                    horizon=r["horizon"],
                    discordant=k,
                    n=n,
                    pp=d,
                    approx=approx,
                    exact=exact,
                    before=before,
                    at=at,
                    initial_holm=adjusted,
                    before_adjusted=ab,
                    at_adjusted=aa,
                    paired_pending=count,
                    origins_if_full_yield=ceil(adjusted / count) if adjusted and count else "",
                )
            )
    save("power.csv", rows)
    for row in rows:
        if row["indicator"] == "operating" and row["pp"] == 3:
            print(row)


if __name__ == "__main__":
    main()
