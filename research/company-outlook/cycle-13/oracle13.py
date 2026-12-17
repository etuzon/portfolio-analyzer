"""Independent case specifications in basis points and hundredths of current ratio.
Only integer construction. Does not import the calculation under test.
"""

from random import Random

REGIMES = ("normal", "adverse", "extreme")
FAULTS = (
    "clean",
    "scope",
    "recast",
    "missing",
    "interest",
    "liquidity",
    "period",
    "basis",
    "nonfinite",
    "sales",
    "history",
    "conflicting",
)
LABELS = ("acceleration", "operating", "net", "cash", "interest", "liquidity")
RADIUS = (100, 50, 50, 100, 25, 10)
PER_CELL = 350


def scenarios():
    rng = Random(13000073)
    for regime in REGIMES:
        for fault in FAULTS:
            for j in range(PER_CELL):
                # Acceleration is specified in basis points with zero preceding growth.
                # Some values hit both edges and either adjacent integer.
                unit = rng.randrange(1, 500)
                changes = []
                for limit in RADIUS:
                    choices = [0, limit, -limit, limit - 1, 1 - limit, limit + 1, -limit - 1]
                    choices += (
                        [2 * limit] * 3
                        if regime == "normal"
                        else [-3 * limit] * 4
                        if regime == "adverse"
                        else [-8 * limit, 10 * limit]
                    )
                    changes.append(rng.choice(choices))
                if regime == "extreme":
                    changes[1] = rng.choice([-95000, 85000])
                    changes[0] = rng.choice([-9999, 80000])
                if fault == "conflicting":
                    changes = [150, -110, -150, 170, -250, -12]
                growth, operating, net, cash, interest, liquidity = changes
                b = 10000 * unit
                s = b * 10000
                now = b * (10000 + growth)
                m = now // 10000
                old = {
                    "sales": s,
                    "ytd": 3 * s,
                    "operating": b * 1000,
                    "net": b * 600,
                    "cash": b * 4500,
                    "interest": b * 900,
                    "assets": 150 * unit,
                    "liabs": 100 * unit,
                }
                new = {
                    "sales": now,
                    "ytd": 3 * now,
                    "operating": m * (1000 + operating),
                    "net": m * (600 + net),
                    "cash": 3 * m * (1500 + cash),
                    "interest": 3 * m * (300 - interest),
                    "assets": (150 + liquidity) * unit,
                    "liabs": 100 * unit,
                }
                tags = dict(sales_tags="Revenues", ytd_tags="Revenues", period="Q3", problem="")
                p = dict(
                    tags,
                    year="2019",
                    prev_sales=str(s),
                    prev_sales_tags="Revenues",
                    **{k: str(v) for k, v in old.items()},
                )
                r = dict(
                    tags,
                    year="2020",
                    **{k: str(v) for k, v in new.items()},
                    **{"prev_" + k: v for k, v in p.items()},
                )
                want = [
                    "flat" if abs(a) <= t else "down" if a < 0 else "up"
                    for a, t in zip(changes, RADIUS, strict=True)
                ]
                hold = []
                if fault == "scope":
                    r["net"] = "conflict"
                    hold = [2]
                if fault == "recast":
                    p["operating"] = str(int(p["operating"]) * 1000)
                    hold = [1]
                if fault == "missing":
                    r["cash"] = ""
                    hold = [3]
                if fault == "interest":
                    r["interest"] = "-1"
                    hold = [4]
                if fault == "liquidity":
                    r["liabs"] = "0"
                    hold = [5]
                if fault == "period":
                    p["year"] = "2018"
                if fault == "basis":
                    r["sales_tags"] = "SalesRevenueNet"
                    hold = [0, 1, 2]
                if fault == "nonfinite":
                    r["net"] = rng.choice(["Infinity", "-NaN", "-Infinity"])
                    hold = [2]
                if fault == "sales":
                    r["sales"] = "0"
                    hold = [0, 1, 2]
                if fault == "history":
                    p["problem"] = "history"
                    hold = [0, 5]
                for k in hold:
                    want[k] = ""
                flags = [want[i] for i in [0, 1, 3]]
                adverse = ("adverse" if flags.count("down") >= 2 else "other") if all(flags) else ""
                yield regime, fault, j, [r, p], want + [adverse], changes
