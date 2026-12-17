"""Independent sizing, distribution checks and trial replay. No live evidence."""

from fractions import Fraction as F
from itertools import product
from math import ceil, floor, sqrt

import numpy as np
from preserve import C, P, check_manifest, rows
from scipy.stats import binom, norm

ALPHA = norm.isf(0.0125)
BETA = norm.isf(0.2)
RATE = 81 / 201


def controls():
    archive = rows(P / "cycle-14/own.csv")
    for term in ("q1", "fy"):
        base = [
            r
            for r in archive
            if r["horizon"] == term
            and all(r[k] for k in ("actual", "q3", "season", "reverse", "flat", "mode"))
        ]
        supported = [r for r in base if r["finished"]]
        v = "season" if term == "fy" else "q3"

        def right(k, supported=supported):
            return sum(r[k] == r["actual"] for r in supported)

        if term == "q1":
            assert (len(supported), right("finished"), right(v)) == (201, 99, 106)
            changes = [r for r in supported if r["finished"] != r[v]]
            wins = sum(r["actual"] == r["finished"] for r in changes)
            losses = sum(r["actual"] == r[v] for r in changes)
            assert (len(changes), wins, losses) == (97, 37, 44)
            print(
                "Exposed Q1, 97 differing labels. 37 wins, 44 losses and 16 both wrong. Nonzero differences 81 of 201."
            )
        else:
            assert (len(base), len(supported), right("finished"), right(v)) == (509, 165, 86, 75)
            make = [r for r in supported if 2000 <= int(r["sic"]) < 4000]
            assert (
                sum(int(r["finished"] == r["actual"]) - int(r[v] == r["actual"]) for r in make)
                == 11
            )
            y = [r for r in supported if r["year"] == "2021"]
            assert [
                len(y),
                sum(r["finished"] == r["actual"] for r in y),
                sum(r[v] == r["actual"] for r in y),
            ] == [35, 13, 17]
    old = [r for r in rows(P / "cycle-14/earnings/evaluated.csv") if r["sample"] == "main"]
    assert len(old) == 15
    assert [sum(abs(int(r[k]) - int(r["actual"])) for r in old) / 15 for k in ("A", "P", "R")] == [
        40.2,
        33.8,
        46.0,
    ]
    fall = [r for r in old if int(r["actual"]) < int(r["G"])]
    assert len(fall) == 5 and sum(int(r["P"]) < int(r["G"]) for r in fall) == 1
    assert sum(int(r["P"]) > int(r["G"]) for r in fall) == 3
    print(
        "Cycle 14 controls, 509 annual base rows, 165 supported. Fifteen previously evaluated EPS pairs, four of five declines missed."
    )


def needed(kind, effect, spread):
    d = int(effect)
    s = float(spread)
    if kind == "eps":
        h0 = h1 = s
    else:
        d /= 100
        p = s / 100
        assert 0 < d <= p <= 1
        h0, h1 = sqrt(p), sqrt(p - d * d)

    # Find the first integer where the one-sided tail of interest reaches 80%.
    def ok(n):
        return d * sqrt(n) - ALPHA * h0 >= BETA * h1

    lo, hi = 0, 1
    while not ok(hi):
        hi *= 2
    while hi - lo > 1:
        m = (lo + hi) // 2
        if ok(m):
            hi = m
        else:
            lo = m
    return hi


def sizing():
    plan = rows("power.csv")
    assert {(r["method"], int(r["effect"]), float(r["spread"])) for r in plan} == (
        set(product(["q1"], (2, 3, 5), (10, 25, 8100 / 201, 60)))
        | set(product(["eps"], (1, 2, 5), (10, 20, 40)))
    )
    for r in plan:
        pairs = needed(r["method"], r["effect"], r["spread"])
        attempts = ceil(pairs * F(5, 4))
        assert [int(r[k]) for k in ("pairs", "attempts80", "both80")] == [
            pairs,
            attempts,
            2 * attempts,
        ]
    declines = rows("declines.csv")
    assert len(plan) == 21 and len(declines) == 18
    assert {
        (int(r["gain_pp"]), int(r["discordance_pct"]), int(r["decline_pct"])) for r in declines
    } == set(product((3, 5, 10), (10, 25, 40), (20, 40)))
    for r in declines:
        n = needed("q1", r["gain_pp"], r["discordance_pct"])
        attempts = ceil(n * F(5, 4) * F(100, int(r["decline_pct"])))
        assert [int(r[k]) for k in ("independent_declines", "attempted80", "both80")] == [
            n,
            attempts,
            2 * attempts,
        ]
    print(
        "Minimum integer under the stated normal approximation verified for 21 sizes and 18 decline sensitivities."
    )


def expected_independent(n, d):
    # Exact finite-sample binomial mixture for this stylized normal cutoff.
    # M discordant pairs, K wins among them. The net gain is (2K − M) / n.
    m = np.arange(n + 1)
    mass = binom.pmf(m, n, RATE)
    cutoff = floor(ALPHA * sqrt(n * RATE)) + 1
    result = []
    for threshold in (cutoff, max(cutoff, ceil(F(n * 3, 100)))):
        kmin = (m + threshold + 1) // 2
        chance = binom.sf(kmin - 1, m, (1 + d / RATE) / 2)
        result.append(float(np.dot(mass, chance)))
    return result


def trials():
    assert check_manifest(C / "scenario.sha256") == 3
    source = rows("simulations.csv")
    assert len(source) == 105
    random = np.random.default_rng(150215)
    scenarios = [
        "independent",
        "retained80",
        "reused_twice",
        "shared",
        "shared_more_origins",
        "shared_retained80",
        "selective",
    ]
    sequence = iter(source)
    total = 0
    for method, counts, gains in [
        ("q1", (500, 4254, 5318), (0, 3, 5)),
        ("eps", (500, 951, 1189), (0, 2)),
    ]:
        unit, p = (100, RATE) if method == "q1" else (20, 1)
        for nominal, amount, name in product(counts, gains, scenarios):
            row = next(sequence)
            assert (row["method"], row["scenario"]) == (method, name)
            count = 5000
            total += count
            origins = 9 if name == "shared_more_origins" else 3
            reps = 2 if name == "reused_twice" else 1
            n = nominal // reps
            assert [
                int(row[k])
                for k in (
                    "trials",
                    "origins",
                    "sectors",
                    "issuer_groups",
                    "attempted_rows",
                    "true_gain",
                )
            ] == [count, origins, 8, n, n * reps, amount]
            shock = (0.05 if method == "eps" else 0.03) if name.startswith("shared") else 0
            d = amount / unit
            same = 0.8 if name.endswith("80") else 1
            w, l = (0.9, 0.7) if name == "selective" else (same, same)
            assert [float(row[k]) for k in ("per_axis_shock", "retain_win", "retain_loss")] == [
                shock * unit,
                w,
                l,
            ]
            # Use the declared random source and order to recover the trials. Build
            # counts by cyclic assignment and variance from other pairs per cluster.
            pop = np.bincount(np.arange(n) % (origins * 8)).reshape(origins, 8)
            origin = random.choice([-shock, shock], (count, origins, 1))
            industry = random.choice([-shock, shock], (count, 1, 8))
            m = random.binomial(pop, p, (count, origins, 8))
            wins = random.binomial(m, ((p + (d + origin + industry)) / 2) / p)
            loss = m - wins
            kept_w = random.binomial(wins, w)
            kept_l = random.binomial(loss, l)
            kept_other = random.binomial(pop - m, (w + l) / 2)
            perm = kept_w + kept_l + kept_other
            assert np.all((perm >= 0) & (perm <= pop))

            def sumall(x, count=count):
                return np.sum(x.reshape(count, -1), axis=1)

            kept = sumall(perm)
            net = sumall(kept_w - kept_l)
            true = (2 * sumall(wins) - sumall(m)) / n
            left = net / kept
            worst = (net - n + kept) / n
            best = (net + n - kept) / n
            assert np.all(worst <= true) and np.all(true <= best)
            ordered = np.zeros(count, dtype=int)
            for axis in (1, 2):
                size = perm.sum(axis=axis)
                ordered += sumall(size * (size - 1))
            null_var = p * kept + shock**2 * ordered
            positive = net > ALPHA * np.sqrt(null_var)
            naive = net > ALPHA * np.sqrt(p * kept / reps)
            assert np.all(~positive | naive)
            checks = {
                "full_gain": unit * true.mean(),
                "observed_gain": unit * left.mean(),
                "worst_gain": unit * worst.mean(),
                "mean_graded_groups": kept.mean(),
                "observed_sd": unit * left.std(ddof=1),
                "naive_positive": naive.mean(),
            }
            if w == l:
                checks["design_positive"] = positive.mean()
                if method == "q1":
                    checks["design_and_3pp"] = (positive & (100 * net >= 3 * kept)).mean()
            for key in ["design_positive", "design_and_3pp"]:
                if key not in checks:
                    assert row[key] == ""
            for key, result in checks.items():
                assert abs(result - float(row[key])) < 5.0001e-7, (
                    name,
                    nominal,
                    key,
                    result,
                    row[key],
                )
            # Analytic expectation tests, independent of the chosen seed.
            expected = (w * (p + d) - l * (p - d)) / (w + l + d * (w - l))
            assert abs(left.mean() - expected) < 5 * left.std() / sqrt(count)
            assert abs(true.mean() - d) < 5 * true.std() / sqrt(count)
            if name == "independent" and method == "q1":
                exact = expected_independent(n, d)
                for prob, key in zip(exact, ("design_positive", "design_and_3pp")):
                    assert abs(checks[key] - prob) < 5 * sqrt(prob * (1 - prob) / count) + 1 / count
                if d == 0.03:
                    print(
                        f"Known-variance illustration, {n} independent pairs and +3 points. Exact positive tail {exact[0]:.3%}, also meeting the floor {exact[1]:.3%}."
                    )
    print(
        f"Verified {len(source)} designs and {total:,} synthetic studies. Expected selected gain under null: {100 * RATE / 8:.4f} points or {20 / 8:g} cents."
    )


if __name__ == "__main__":
    controls()
    sizing()
    trials()
