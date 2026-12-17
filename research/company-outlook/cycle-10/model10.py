"""One-factor quarterly research calls. Ratios never impute a missing figure."""

from math import isfinite
from statistics import median
from sources10 import amounts, compare, EXTRA, INTERVALS, rows, HERE, store
from app.outlook_scoring import exceeds_tolerance
from predictions import SALES
from rule import confirm

BASE = ("third", "v6", "nine", "growth", "margin", "both", "persistence", "neutral")
CAND = (
    "accel",
    "net",
    "operating",
    "cash",
    "debt",
    "stability",
    "industry",
    "scope",
    "abstain",
)


def finite(x):
    return type(x) in (int, float) and isfinite(x)


def direction(g, m):
    if not finite(g) or not finite(m):
        return None
    if exceeds_tolerance(g, 1) and exceeds_tolerance(m, 0.5):
        return "positive"
    if exceeds_tolerance(-g, 1) and exceeds_tolerance(-m, 0.5):
        return "negative"
    return "neutral"


def gap(values):
    return values[0] - median(values[1:]) if all(map(finite, values)) else None


def amount(row, t, start="01-01"):
    y = row["fiscal_year"]
    end = "06-30" if row["quarter"] == 2 else "09-30"
    v = [
        x
        for tag, s, e, x in row["facts"]
        if tag == t and s == (f"{y}-{start}" if start else None) and e == f"{y}-{end}"
    ]
    return v[0] if v and all(map(finite, v)) and len(set(v)) == 1 else None


def period(row, p):
    return row.get("error") or amounts(row, p)


def member(q2, q3):
    z = period(q2, "second")
    t = period(q3, "third")
    n = period(q3, "nine")
    if (
        isinstance(t, str)
        or isinstance(n, str)
        or not set(t["tags"].split()) & set(n["tags"].split())
    ):
        return None
    tags = set(t["tags"].split()) & set(n["tags"].split())
    if not isinstance(z, str) and not tags.intersection(z["tags"].split()):
        z = "different_sales_basis"
    op2 = amount(q2, EXTRA[0], "04-01")
    op3 = amount(q3, EXTRA[0], "07-01")
    oi, interest, assets, liabs, cfo, deal, sale, disc = [
        amount(q3, x, None if i in (2, 3) else "01-01") for i, x in enumerate(EXTRA)
    ]
    risk = []
    if any(v is not None and abs(v) > 0.05 * n["current"] for v in (deal, sale)):
        risk.append("deal")
    if disc is not None and disc != 0:
        risk.append("discontinued")
    # No evidence for this tag is not evidence of a zero transaction.
    if isinstance(z, str):
        risk.append("missing_half")
    else:
        half_tags = tags.intersection(z["tags"].split())
        for y, key in (
            (q2["fiscal_year"], "current"),
            (q2["fiscal_year"] - 1, "prior"),
        ):
            half = [
                (tag, x)
                for tag, s, e, x in q2["facts"]
                if s == f"{y}-01-01"
                and e == f"{y}-06-30"
                and tag
                in (*SALES, "RevenueFromContractWithCustomerIncludingAssessedTax")
            ]
            half_tags.intersection_update(tag for tag, x in half)
            if (
                not half_tags
                or not all(finite(x) and x > 0 for tag, x in half)
                or len({x for tag, x in half}) != 1
            ):
                risk.append("missing_half")
            elif abs(half[0][1] + t[key] - n[key]) > 0.001 * n[key]:
                risk.append("sales_bridge")
    return dict(
        second=z,
        third=t,
        nine=n,
        o2=100 * op2 / z["current"] if not isinstance(z, str) and finite(op2) else None,
        o3=100 * op3 / t["current"] if finite(op3) else None,
        cash=100 * (cfo - n["profit"]) / n["current"] if finite(cfo) else None,
        debt=oi / interest
        if finite(oi) and finite(interest) and interest > 0
        else None,
        stability=assets / liabs
        if finite(assets) and assets >= 0 and finite(liabs) and liabs > 0
        else None,
        flags=" ".join(sorted(set(risk))),
    )


def signals(group):
    assert all(group) and len(group) in [3, 4]
    third, g, m = compare([a["third"] for a in group])
    nine, gn, mn = compare([a["nine"] for a in group])
    assert third == direction(g, m)
    _, g2, m2 = compare([a["second"] for a in group]) or (None, None, None)
    z = {
        k: gap([a[k] for a in group]) for k in ("o2", "o3", "cash", "debt", "stability")
    }
    z["industry"] = median(
        100 * (a["third"]["current"] / a["third"]["prior"] - 1) for a in group[1:]
    )
    z.update(g3=g, m3=m, g2=g2, m2=m2, gn=gn, mn=mn)
    flags = " ".join(sorted({f for a in group for f in a["flags"].split()}))
    calls = dict(
        third=third,
        nine=nine,
        neutral="neutral",
        accel=direction(g + 0.5 * (g - g2), m) if finite(g2) else None,
        net=direction(g, m + 0.5 * (m - m2)) if finite(m2) else None,
        operating=direction(g, m + 0.5 * (z["o3"] - z["o2"]))
        if finite(z["o2"]) and finite(z["o3"])
        else None,
        **{k: confirm(third, z[k]) for k in ("cash", "debt", "stability", "industry")},
        scope=None if flags else third,
        abstain=third if third == nine else None,
    )
    return z, calls, flags


def synthetic(v):
    records = []
    for q, start, end, s, n, o in [
        (2, "04-01", "06-30", "s2", "net2", "op2"),
        (3, "07-01", "09-30", "s3", "net3", "op3"),
    ]:
        r = dict(quarter=q, fiscal_year=2025, accession="synthetic", facts=[])

        def add(t, x, begin=start, y=2025):
            if x is not None:
                r["facts"].append(
                    [t, f"{y}-{begin}" if begin else None, f"{y}-{end}", x]
                )

        add("Revenues", v[s])
        add("Revenues", 1000000, start, 2024)
        add("NetIncomeLoss", v[n])
        add("OperatingIncomeLoss", v[o])
        add("Revenues", v["sales9"] - (v["s3"] if q == 2 else 0), "01-01")
        add("Revenues", 2000000 if q == 2 else 3000000, "01-01", 2024)
        if q == 3:
            add("NetIncomeLoss", v["net9"], "01-01")
            for i, k in enumerate(
                ("op9", "interest", "assets", "liabilities", "cfo9", "deal")
            ):
                add(EXTRA[i], v[k], None if i in (2, 3) else "01-01")
        records.append(r)
    return member(*records)


def run():
    peer = dict(
        s2=1000000,
        s3=1000000,
        net2=50000,
        net3=50000,
        op2=100000,
        op3=100000,
        sales9=3000000,
        net9=150000,
        op9=300000,
        cfo9=180000,
        interest=60000,
        assets=150000,
        liabilities=100000,
        deal=0,
    )
    peers = [synthetic(peer), synthetic(peer)]
    out = []
    for row in rows(HERE / "simulations.csv"):
        v = {k: int(row[k]) for k in peer}
        z, calls, flags = signals([synthetic(v), *peers])
        assert all((x or "") == row[k] for k, x in calls.items() if k != "neutral"), (
            row,
            calls,
        )
        out.append(
            dict(
                id=row["id"],
                **calls,
                **{"gap_" + k: x for k, x in z.items()},
                flags=flags,
            )
        )
    assert len(out) == 2187
    for field, key, bad in [
        ("cfo9", "cash", None),
        ("interest", "debt", 0),
        ("op2", "operating", None),
        ("assets", "stability", -1),
    ]:
        assert signals([synthetic(dict(peer, **{field: bad})), *peers])[1][key] is None
    for g, m in [(1, 0.8), (1.1, 0.5), (1 + 5e-11, 2), (-1, -0.6), (-4, -0.5 - 5e-11)]:
        assert direction(g, m) == "neutral"
    assert direction(1 + 2e-10, 1) == "positive" and direction(-2, -0.6) == "negative"
    assert all(
        direction(x, 2) is None for x in [True, None, float("inf"), float("nan")]
    )
    store.write("simulation-results.csv", out)
    print("Fixed synthetic cases", len(out))


if __name__ == "__main__":
    run()
