"""Power for differences in accuracy. One independent *paired* observation per trial."""

from math import ceil, sqrt
from statistics import NormalDist

import numpy as np
from scipy.stats import binom

from checkpoint12 import D, write


def exact(n, p, d, alpha=0.05):
    # Conditional two-tailed exact McNemar, integrated over the number discordant.
    # Binomial coefficient symmetry makes doubling the smaller tail exact here.
    hi = int(binom.ppf(1 - 1e-14, n, p))
    m = np.arange(hi + 1)
    lo = binom.ppf(alpha / 2, m, 0.5).astype(int)
    lo -= binom.cdf(lo, m, 0.5) > alpha / 2
    q = (1 + d / p) / 2
    power = binom.cdf(lo, m, q) + binom.sf(m - lo - 1, m, q)
    return float(binom.pmf(m, n, p) @ power)


def sizes(k, n, d, alpha):
    p = k / n
    if d > p:
        return dict(asymptotic="", exact_at_asymptotic="", exact_80="", exact_power="", before="")
    z = NormalDist().inv_cdf
    a = ceil(((z(1 - alpha / 2) * sqrt(p) + z(0.8) * sqrt(p - d * d)) / d) ** 2)
    l, h = 1, 2 * a + 60
    while h - l > 1:
        m = (l + h) // 2
        if exact(m, p, d, alpha) < 0.8:
            l = m
        else:
            h = m
    before = exact(l, p, d, alpha)
    at = exact(h, p, d, alpha)
    assert before < 0.8 <= at
    return dict(
        asymptotic=a,
        exact_at_asymptotic=exact(a, p, d, alpha),
        exact_80=h,
        exact_power=at,
        before=before,
    )


def run():
    out = []
    for cohort, k, n in [
        ("annual_text", 66, 581),
        ("q1_text", 81, 619),
        ("annual_group", 21, 715),
        ("q1_group", 6, 744),
        ("q1_acceleration", 136, 1293),
    ]:
        for d in [0.01, 0.03, 0.05, 0.1]:
            for alpha in [0.05, 0.05 / 4]:
                out.append(
                    dict(
                        cohort=cohort,
                        changed_hits=k,
                        grades=n,
                        discordance=k / n,
                        delta=d,
                        alpha=alpha,
                        **sizes(k, n, d, alpha),
                    )
                )
    write(D / "power.csv", out)
    print(
        [
            (r["cohort"], r["delta"], r["asymptotic"], r["exact_80"])
            for r in out
            if r["alpha"] == 0.05
        ]
    )


if __name__ == "__main__":
    run()
