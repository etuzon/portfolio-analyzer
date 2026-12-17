"""Counterfactual unit economics. All dollar amounts are invented, seed fixed before execution."""

from random import Random
from collections import defaultdict
from files14 import verify, save
from factors import sign, D

# Price = 100 per unit, base volume = 1,000. Dollar costs. Demand elasticity and floating debt share differ.
PLANTS = {
    "component": (46, 19, 23000, 1.5, 0.65),
    "brand": (34, 14, 33000, 0.6, 0.20),
    "commodity": (63, 10, 18500, 3.2, 0.85),
}
# Three observed stages; gross and economic quantities in other scenarios are specified in simulation.md.
# Positive signal pulse vs an adverse signal pulse. Failure inverts or interrupts transmission.
HINT = {
    "raw": 1,
    "wip": 1,
    "finished": -1,
    "price": 1,
    "volume": 1,
    "organic": 1,
    "deal": 1,
    "fx": 1,
    "charge": -1,
    "gain": 1,
    "maintenance": -1,
    "increment": 1,
    "execution": 1,
    "productivity": 1,
    "retention": 1,
    "orders": 1,
    "supplier": 1,
    "cycle": 1,
    "rates": -1,
    "collections": -1,
    "returns": -1,
    "rush": -1,
    "aid": 1,
}


def run_one(kind, channel, scenario, pulse, growth, inflation, wage):
    material, labor, fixed, elastic, debt = PLANTS[kind]
    quantity = 1000 * (1 + growth)
    price = 100.0
    parts = material * (1 + inflation)
    hours = labor * (1 + wage)
    carry = 0.0
    other = 0.0
    interest = 1800.0
    extra_sales = 0.0
    adverse = scenario == "break"
    if scenario != "detached":
        s = pulse
        if channel == "raw":
            if adverse:
                parts *= 1 + 0.8 * s
            else:
                quantity *= 1 + s
        elif channel == "wip":
            if adverse:
                hours *= 1 + 2 * s
            else:
                quantity *= 1 + 1.25 * s
        elif channel == "finished":
            if adverse:
                quantity *= 1 + 1.2 * s
            else:
                price *= 1 - 0.45 * s
                carry += 5000 * s
        elif channel == "price":
            price *= 1 + s
            quantity *= (1 + s) ** (-elastic)
            if adverse:
                parts += 130 * s
        elif channel == "volume":
            quantity *= 1 + s
            if adverse:
                price *= 1 - 0.7 * s
        elif channel == "organic":
            quantity *= 1 + s
            if adverse:
                quantity *= 1 - 2 * s
        elif channel == "deal":
            extra_sales = 100000 * s
            other += extra_sales * (0.34 if not adverse else 0.03)
            if adverse:
                interest += 5500 * s
        elif channel == "fx":
            price *= 1 + s
            if adverse:
                parts += 115 * s
        elif channel == "charge":
            carry += 26000 * s if not adverse else 0
        elif channel == "gain":
            other += 22000 * s if not adverse else 0
        elif channel == "maintenance":
            carry += 18000 * s
            if adverse:
                parts -= 43 * s
        elif channel == "increment":
            # $12,000 invested at a historical 10% + pulse return. Conversion to future output may fail.
            if not adverse:
                other += 12000 * s
            else:
                carry += 12000 * s
        elif channel == "execution":
            fixed *= 1 + (0.8 if adverse else -0.8) * s
        elif channel == "productivity":
            hours /= 1 + s
            if adverse:
                carry += 32000 * s
        elif channel == "retention":
            quantity *= 1 + s
            if adverse:
                price *= 1 - 0.55 * s
        elif channel == "orders":
            quantity *= 1 + (0.08 if adverse else 0.9) * s
        elif channel == "supplier":
            if adverse:
                parts *= 1 + s
            else:
                quantity *= 1 + 0.9 * s
        elif channel == "cycle":
            quantity *= 1 + s
            if adverse:
                parts *= 1 + 1.4 * s
        elif channel == "rates":
            # 1 pp of effective rate per 10% pulse. Hedge or net floating cash can invert it.
            interest += 90000 * debt * 0.1 * s * (-1 if adverse else 1)
        elif channel == "collections":
            if adverse:
                quantity *= 1 + 0.65 * s
            else:
                carry += 23000 * s
        elif channel == "returns":
            if not adverse:
                price *= 1 - 0.3 * s
        elif channel == "rush":
            carry += 17000 * s
            if adverse:
                quantity *= 1 + 1.35 * s
        elif channel == "aid":
            if not adverse:
                other += 17000 * s
            else:
                fixed *= 1 + s
        else:
            raise KeyError(channel)
    sales = quantity * price + extra_sales
    profit = quantity * (price - parts - hours) - fixed - carry + other - interest
    assert min(quantity, price, parts, hours, sales) > 0
    return sales, profit, 100 * profit / sales


def simulate():
    verify("generator")
    rng = Random(140612)
    records = []
    totals = defaultdict(list)
    for kind in PLANTS:
        for channel, signal in HINT.items():
            for i in range(32):
                g, inf, w = (rng.uniform(-a, a) for a in [0.06, 0.04, 0.025])
                # Change relative to a central activity level, not a negative expense balance.
                s = rng.uniform(0.025, 0.14) * (-1 if i % 2 else 1)
                base = run_one(kind, channel, "carry", 0, g, inf, w)
                last = run_one(kind, channel, "carry", 0, 0, 0, 0)[2]
                for scenario in ["carry", "break", "detached"]:
                    sales, profit, margin = run_one(
                        kind, channel, scenario, s, g, inf, w
                    )
                    expected = sign(D(str(100 * s * signal)))
                    # deliberately omit every sixteenth *pair* under both signal signs
                    prediction = "" if i in (0, 1) else expected
                    actual = sign(D(str(margin - last)))
                    effect = sign(D(str(margin - base[2])))
                    if scenario == "detached":
                        assert margin == base[2] and effect == "flat"
                    row = dict(
                        industry=kind,
                        channel=channel,
                        draw=i,
                        scenario=scenario,
                        pulse=s,
                        quantity_shock=g,
                        input_shock=inf,
                        wage_shock=w,
                        prior_margin=last,
                        control_sales=base[0],
                        control_profit=base[1],
                        control_margin=base[2],
                        sales=sales,
                        pretax=profit,
                        margin=margin,
                        call=prediction,
                        actual=actual,
                        increment=effect,
                        delta=margin - base[2],
                    )
                    records.append(row)
                    for code in [kind, "all"]:
                        totals[code, channel, scenario].append(row)
    results = []
    for (kind, k, scenario), rows in sorted(totals.items()):
        paired = [r for r in rows if r["call"]]

        def reverse(r, t):
            return {r["call"], r[t]} == {"up", "down"}

        results.append(
            dict(
                industry=kind,
                channel=k,
                scenario=scenario,
                paths=len(rows),
                issued=len(paired),
                hits=sum(r["call"] == r["actual"] for r in paired),
                opposite=sum(reverse(r, "actual") for r in paired),
                stable=sum(r["actual"] == "flat" for r in paired),
                increment_hits=sum(r["call"] == r["increment"] for r in paired),
                increment_reversals=sum(reverse(r, "increment") for r in paired),
                unchanged=sum(r["increment"] == "flat" for r in paired),
            )
        )
    save("simulation.csv", records)
    save("mechanisms.csv", results)
    print(len(records), len(records) // 3, "matched triplets")


if __name__ == "__main__":
    simulate()
