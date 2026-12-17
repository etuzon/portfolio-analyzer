"""Seal distinct USD fixtures with independent decimal answers before execution."""

from datetime import date
from decimal import Decimal as D
from itertools import product
import sys

from model8 import calculate, store, compare, amounts, score, TAGS
from control import raw, statement

ANNUAL = [
    (8000, 0, 10, -5, 60, 400),
    (9000, 6, 10, 0, 60, 400),
    (9800, 8, 10, 6, 45, 1200),
    (9900, 9, 10, 10, 30, 400),
    (10000, 10, 10, 10, 30, 1200),
    (10100, 11, 10, 10, 30, 2000),
    (10200, 12, 10, 14, 15, 1200),
    (11000, 14, 10, 20, 0, 2000),
    (12000, 20, 5, 25, 0, 2000),
]
G = [-40, -20, -15, -6, -2, -1, 0, 1, 2, 6, 15, 20, 40]
M = [-20, -10, -6, 2, 8, 9.5, 10, 10.5, 12, 18, 26, 30, 40]


def flows(prior, g, m):
    now = D(prior) * (100 + D(g)) / 100
    return dict(q_prior=prior, q_sales=now, q_net=now * D(m) / 100)


def category(gap, margin):
    if gap > 1 and margin > D("10.5"):
        return "positive"
    if gap < -1 and margin < D("9.5"):
        return "negative"
    return "neutral"


def expected(base, g, m):
    # With these fixed peers the median YoY growth is 0 and net margin is 10%.
    s0, n0, s, n, ocf, outlay, debt, assets, liabilities = map(D, base.values())
    growth, earnings, mar = 100 * (s - s0) / s0, 100 * (n - n0) / n0, 100 * n / s

    def limit(z, w):
        return round(min(D(w), max(D(0), z)), 1)

    annual = sum(
        [
            limit(6 + D("0.3") * growth, 12),
            limit(5 + earnings / 6, 10),
            limit(5 + (mar - 10) / 4, 10),
            limit(D("2.5") + (100 * (ocf - abs(outlay)) / s - 10) / 6, 5),
            limit(2 - 100 * debt / s / 30, 2),
            limit((assets / liabilities) * 5 / 8 - D("0.25"), 1),
            limit(D("2.5") + (mar - 100 * n0 / s0) / 2, 5),
        ]
    )
    x = limit(6 + D(g) * 3 / 10, 12)
    y = limit(D("2.5") + D(m) / 4, 10)
    out = dict(
        annual_points=annual,
        growth_points=x,
        margin_points=y,
        third=category(g, m),
        persistence=category(growth, mar),
    )
    for name, added, w in [
        ("v6", 0, 45),
        ("growth", x, 57),
        ("margin", y, 55),
        ("both", x + y, 67),
        ("flat_growth", 6, 57),
        ("flat_margin", 5, 55),
        ("flat_both", 11, 67),
    ]:
        value = round(100 * (annual + added) / w, 1)
        out[name + "_score"] = value
        out[name] = "negative" if value < 35 else "positive" if value >= 65 else "neutral"
    return {"expected_" + k: v for k, v in out.items()}


def fixtures():
    peers = [
        dict(cik=str(i), **raw(*a), **flows(*f))
        for i, (a, f) in enumerate(
            zip(
                [
                    (9800, 8, 10, 6, 15, 400),
                    (10000, 10, 10, 10, 30, 1200),
                    (10200, 12, 10, 14, 45, 2000),
                ],
                [(500000, -5, 7), (900000, 0, 10), (1250000, 5, 13)],
                strict=True,
            ),
            2,
        )
    ]
    trials = []
    for i, (a, g, m) in enumerate(product(ANNUAL, G, M), 1):
        base = raw(*a)
        trials.append(dict(case=i, **base, **flows(1000000, g, m), **expected(base, g, m)))
    store.write("simulation-peers.csv", peers)
    store.write("simulations.csv", trials)
    store.seal(
        "controls.sha256",
        [
            "controls8.py",
            "model8.py",
            "../cycle-6/control.py",
            "simulation-peers.csv",
            "simulations.csv",
        ],
    )
    print(len(trials), store.stamp("controls", "controls.sha256"))


def synthetic(r):
    return dict(
        fiscal_year=2020,
        accession="synthetic",
        facts=[
            [TAGS[0], "2019-07-01", "2019-09-30", float(r["q_prior"])],
            [TAGS[0], "2020-07-01", "2020-09-30", float(r["q_sales"])],
            ["NetIncomeLoss", "2020-07-01", "2020-09-30", float(r["q_net"])],
        ],
    )


def run():
    store.recorded("controls", "controls.sha256")
    peers = list(store.entries("simulation-peers.csv"))
    reports = {r["cik"]: statement(r["cik"], r) for r in peers}
    keys = ["1", *reports]
    values = [amounts(synthetic(r), "third") for r in peers]
    tested, unique = [], set()
    for r in store.entries("simulations.csv"):
        unique.add(tuple(v for k, v in r.items() if k != "case" and not k.startswith("expected_")))
        reports["1"] = statement("1", r)
        label, g, m = compare([amounts(synthetic(r), "third"), *values])
        actual = calculate(reports, keys, date(2020, 12, 12), g, m)
        actual.update(third=label)
        for key, v in r.items():
            if key.startswith("expected_"):
                z = actual[key.removeprefix("expected_")]
                assert z == (v if isinstance(z, str) else float(v)), (r["case"], key, z, v)
        tested.append(dict(case=r["case"], **actual, passed=True))
    assert len(tested) == len(unique) == 1521
    reports["1"] = statement("1", dict(r, debt=None))
    assert calculate(reports, keys, date(2020, 12, 12), 0, 0) is None
    assert score(28.8, 10, 4)["both_score"] == 65.4
    for v in (None, True, float("nan"), float("inf")):
        assert score(23, v, 0) is score(23, 0, v) is score(v, 0, 0) is None
        for i in range(3):
            source = synthetic(r)
            source["facts"][i][-1] = v
            assert isinstance(amounts(source, "third"), str)
    assert compare([*values, "missing"]) is None
    store.write("simulation-results.csv", tested)
    print(len(tested), "distinct complete profiles and negative checks passed")


if __name__ == "__main__":
    fixtures() if sys.argv[1:] == ["freeze"] else run()
