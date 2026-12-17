"""Independent incremental P&L oracle on all synthetic paths. No observed financial outcomes."""

from baseline import *
from random import Random

PLANT = {
    "component": (46, 19, 23000, 1.5, 0.65),
    "brand": (34, 14, 33000, 0.6, 0.2),
    "commodity": (63, 10, 18500, 3.2, 0.85),
}
NEG = {"finished", "charge", "maintenance", "rates", "collections", "returns", "rush"}
CHANNELS = "raw wip finished price volume organic deal fx charge gain maintenance increment execution productivity retention orders supplier cycle rates collections returns rush aid".split()


def direction(x):
    if abs(x) <= 0.5000000001:
        return "flat"
    return "up" if x > 0 else "down"


def path(r, expected):
    kind, k, i, scenario = r["industry"], r["channel"], int(r["draw"]), r["scenario"]
    a, b, fixed, elastic, floating = PLANT[kind]
    growth, mats, payroll, s = expected
    same(r, quantity_shock=growth, input_shock=mats, wage_shock=payroll, pulse=s)
    old = 100 - a - b - (fixed + 1800) / 1000
    units = 1000 + 1000 * growth
    part = a + a * mats
    labor = b + b * payroll
    unit_profit = 100 - part - labor
    ref_sales = 100 * units
    ref_profit = unit_profit * units - (fixed + 1800)
    ref_margin = 100 * ref_profit / ref_sales

    # tuple = additional units as share, uplift in realized price per unit,
    # uplift in unit cost, fixed profit change, sales separate from organic business.
    def vol(k):
        return (k * s, 0, 0, 0, 0)

    def cost(k):
        return (0, 0, k * s, 0, 0)

    def net(k):
        return (0, 0, 0, k * s, 0)

    priceq = (1 + s) ** (-elastic) - 1
    table = {
        "raw": (vol(1), cost(0.8 * part)),
        "wip": (vol(1.25), cost(2 * labor)),
        "finished": ((0, -45 * s, 0, -5000 * s, 0), vol(1.2)),
        "price": ((priceq, 100 * s, 0, 0, 0), (priceq, 100 * s, 130 * s, 0, 0)),
        "volume": (vol(1), (s, -70 * s, 0, 0, 0)),
        "organic": (vol(1), vol(-1 - 2 * s)),
        "deal": ((0, 0, 0, 34000 * s, 100000 * s), (0, 0, 0, -2500 * s, 100000 * s)),
        "fx": ((0, 100 * s, 0, 0, 0), (0, 100 * s, 115 * s, 0, 0)),
        "charge": (net(-26000), net(0)),
        "gain": (net(22000), net(0)),
        "maintenance": (net(-18000), (0, 0, -43 * s, -18000 * s, 0)),
        "increment": (net(12000), net(-12000)),
        "execution": (net(0.8 * fixed), net(-0.8 * fixed)),
        "productivity": (
            cost(-labor / (1 + s)),
            (0, 0, -labor * s / (1 + s), -32000 * s, 0),
        ),
        "retention": (vol(1), (s, -55 * s, 0, 0, 0)),
        "orders": (vol(0.9), vol(0.08)),
        "supplier": (vol(0.9), cost(part)),
        "cycle": (vol(1), (s, 0, 1.4 * part * s, 0, 0)),
        "rates": (net(-9000 * floating), net(9000 * floating)),
        "collections": (net(-23000), vol(0.65)),
        "returns": ((0, -30 * s, 0, 0, 0), net(0)),
        "rush": (net(-17000), (1.35 * s, 0, 0, -17000 * s, 0)),
        "aid": (net(17000), net(-fixed)),
    }
    q, price, cost_increase, other, sales = (
        net(0) if scenario == "detached" else table[k][scenario == "break"]
    )
    revenue = ref_sales + sales + units * (100 * q + (1 + q) * price)
    profit = (
        ref_profit
        + other
        + units * (q * unit_profit + (1 + q) * (price - cost_increase))
    )
    margin = 100 * profit / revenue
    act = direction(margin - old)
    inc = direction(margin - ref_margin)
    forecast = "" if i < 2 else direction(100 * s * (-1 if k in NEG else 1))
    same(
        r,
        control_sales=ref_sales,
        control_profit=ref_profit,
        control_margin=ref_margin,
        prior_margin=old,
        sales=revenue,
        pretax=profit,
        margin=margin,
        delta=margin - ref_margin,
        actual=act,
        increment=inc,
        call=forecast,
    )
    if scenario == "detached":
        assert r["margin"] == r["control_margin"] and inc == "flat"
    assert units * (1 + q) > 0 and revenue > 0 and price + 100 > 0
    return (forecast, act, inc)


def run():
    verify(C / "generator.sha256")
    rng = Random(140612)
    paths = read("simulation.csv")
    expected = {
        (kind, k, i): [
            rng.uniform(-0.06, 0.06),
            rng.uniform(-0.04, 0.04),
            rng.uniform(-0.025, 0.025),
            (-1) ** i * rng.uniform(0.025, 0.14),
        ]
        for kind in PLANT
        for k in CHANNELS
        for i in range(32)
    }
    assert len({tuple(v) for v in expected.values()}) == len(expected) == 2208
    groups = defaultdict(list)
    signatures = set()
    for r in paths:
        kind, k, i, t = r["industry"], r["channel"], int(r["draw"]), r["scenario"]
        assert (kind, k, i, t) not in signatures and t in ["carry", "break", "detached"]
        signatures.add((kind, k, i, t))
        v = path(r, expected[kind, k, i])
        for z in (kind, "all"):
            groups[z, k, t].append(v)
    assert len(signatures) == 6624
    for r in read("mechanisms.csv"):
        v = groups.pop((r["industry"], r["channel"], r["scenario"]))
        issued = [row for row in v if row[0]]
        a, b, c = map(list, zip(*issued))

        def hits(y):
            return sum(p == q for p, q in zip(a, y))

        def severe(y):
            return sum({p, q} == {"up", "down"} for p, q in zip(a, y))

        same(
            r,
            paths=len(v),
            issued=len(issued),
            hits=hits(b),
            opposite=severe(b),
            stable=b.count("flat"),
            increment_hits=hits(c),
            increment_reversals=severe(c),
            unchanged=c.count("flat"),
        )
    assert not groups
    print(
        "Simulation independent profit bridge verified 23 channels, 3 industries, 32 distinct draws each = 2,208 matched triplets and 6,624 rows."
    )
    for s in ["carry", "break", "detached"]:
        group = [r for r in paths if r["scenario"] == s and r["call"]]
        print(
            s,
            len(group),
            "issued out of 2,208. Matched absolute and incremental hits",
            *[sum(r["call"] == r[v] for r in group) for v in ("actual", "increment")],
        )


if __name__ == "__main__":
    run()
