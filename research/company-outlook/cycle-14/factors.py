"""Scalar experiments on as-of financial statements. No outcome inputs."""

from decimal import Decimal as D
from statistics import median
from files14 import read, save, verify, PREV

EPS = D("1e-10")


def sign(x, b=D(".5")):
    return "up" if x > b + EPS else "down" if x < -b - EPS else "flat"


def direction(g, m):
    a = sign(g, D(1))
    return a if a == sign(m) else "flat"


class Absent(ValueError):
    pass


def require(ok, reason):
    if not ok:
        raise Absent(reason)


def amount(r, k):
    require(not r.get("problem"), r.get("problem"))
    require(r[k] and r[k] != "conflict", ("conflict:" if r[k] else "missing:") + k)
    v = D(r[k])
    require(v.is_finite(), "invalid:" + k)
    if k.removeprefix("prev_") not in ("operating", "net", "gross", "cash"):
        require(v >= 0, "negative:" + k)
    return v


def pos(r, k):
    v = amount(r, k)
    require(v > 0, "nonpositive:" + k)
    return v


def aliases(a, b, den="sales", third=False):
    current, old = pos(a, den), pos(b, den)
    require(old == pos(a, "prev_" + den), "recast:" + den)
    tags = (
        set(a[den + "_tags"].split())
        & set(a["prev_" + den + "_tags"].split())
        & set(b[den + "_tags"].split())
    )
    if third:
        tags &= set(b["prev_" + den + "_tags"].split())
    require(tags, "basis:" + den)
    return current, old


def overlap(a, b, k):
    require(amount(a, "prev_" + k) == amount(b, k), "recast:" + k)


def level(a, b, k):
    x, y = aliases(a, b, third=True)
    z = pos(b, "prev_sales")
    overlap(a, b, k)
    margins = [
        100 * amount(a, k) / x,
        100 * amount(b, k) / y,
        100 * amount(b, "prev_" + k) / z,
    ]
    return margins[0], median(margins)


def stage(a, b, k):
    # Use one reporting basis only. No switch or silent fallback across dates.
    net = k + "_net"
    if a[net] or b[net]:
        u, v = amount(a, net), amount(b, net)
        for r, n in ((a, u), (b, v)):
            if r[k]:
                require(n == amount(r, k), "dual:" + k)
        return u, v, "net"
    return amount(a, k), amount(b, k), "plain"


def mix(a, b):
    parts = [stage(a, b, k) for k in ("raw", "wip", "finished")]
    require(all(z[2] == "net" for z in parts), "mix_basis")
    totals = [pos(r, "inventory") for r in (a, b)]
    require(
        all(sum(z[i] for z in parts) == t for i, t in enumerate(totals)), "mix_total"
    )
    return 100 * (parts[-1][1] / totals[1] - parts[-1][0] / totals[0])


def factor(k, q, p, a, b, cost, peers):
    if k == "mix":
        return mix(q, p)
    if k == "demand":
        v = []
        for j, h in peers:
            s, t = aliases(j, h)
            v.append(100 * (s / t - 1))
        return median(v)
    if k in (
        "cash50",
        "cash100",
        "accrual",
        "repeat",
        "prior",
        "capital",
        "reversion",
        "rates",
    ):
        x, y = aliases(a, b)
        if k == "reversion":
            last, smooth = level(a, b, "operating")
            return smooth - last
        if k == "rates":
            require(cost["a"] == a["acc"] and pos(cost, "sales") == x, "debt_source")
            return -(amount(cost, "rate") - 2) * amount(cost, "debt") / x
        if k in ("cash50", "cash100", "accrual"):
            overlap(a, b, "cash")
            delta = amount(a, "cash") / x - amount(b, "cash") / y
            if k == "accrual":
                overlap(a, b, "net")
                return 100 * (delta - amount(a, "net") / x + amount(b, "net") / y)
            return 100 * (
                delta
                - D(k[4:])
                / 100
                * (amount(a, "purchases") / x - amount(b, "purchases") / y)
            )
        if k == "repeat":
            return 100 * (pos(b, "restructuring") / y - pos(a, "restructuring") / x)
        overlap(a, b, "operating")
        if k == "prior":
            return 100 * (amount(a, "operating") / x - amount(b, "operating") / y)

        def capital(r):
            require(amount(r, "assets") >= amount(r, "money"), "cash_basis")
            return (
                amount(r, "ppe")
                + amount(r, "assets")
                - amount(r, "money")
                - amount(r, "liabs")
            )

        capital0, capital1 = capital(b), capital(a)
        require(capital0 > 0 and capital1 > D("1.05") * capital0, "increment")
        return (
            79
            * (amount(a, "operating") - amount(b, "operating"))
            / (capital1 - capital0)
            - 10
        )
    x, y = aliases(q, p, "ytd" if k == "compensation" else "sales")
    if k in ("raw", "wip", "finished", "finished_net"):
        u, v, basis = stage(q, p, k.removesuffix("_net"))
        if k == "finished_net":
            require(basis == "net", "basis")
        return (-100 if k.startswith("finish") else 100) * (u / x - v / y)
    if k == "turnover":
        return 100 * (x / pos(q, "total") - y / pos(p, "total"))
    return (100 if k in ("customer", "gross") else -100) * (
        amount(q, k) / x - amount(p, k) / y
    )


KEYS = "finished raw wip inventory finished_net mix reversion prior repeat accrual cash50 cash100 capital gross overhead turnover ar ap customer compensation demand rates".split()


def roster():
    return {
        (int(r["year"]), r["cik"]): r
        for r in read(PREV / "population.csv")
        if r["sample"] == "exposed"
    }


def run():
    verify("protocol")
    book = {(int(r["year"]), r["cik"], r["period"]): r for r in read("facts.csv")}
    join = lambda t, y, c: (book[y, c, t], book[y - 1, c, t])
    debt = {
        (int(r["year"]), r["cik"]): {k: r[k] for k in ["a", "sales", "debt"]}
        for r in read("../cycle-11/inputs.csv")
    }
    # Project allowlisted input fields immediately. Ignore labels and subsequent membership columns.
    fields = (
        "year cik peers sic policy_upper sales_spread v6 persistence third nine".split()
    )
    ids = roster()
    rows = []
    factors = []
    problems = []
    for batch in ["early", "final"]:
        for r in read(f"../cycle-7/{batch}-grades.csv"):
            y, c = int(r["year"]), r["cik"]
            if (y, c) not in ids:
                continue
            rows.append({k: r[k] for k in fields})
    assert len(rows) == len(ids) == 1559
    for r in rows:
        y, c = int(r["year"]), r["cik"]
        s = ids[y, c]
        assert r["third"] == s["third"] and r["peers"] == s["peers"]
        q, p = join("Q3", y, c)
        a, b = join("FY", y - 1, c)
        assert q["problem"] or q["acc"] == s["q3"]
        assert all(x["cut"] <= f"{y}-12-12" for x in (q, p, a, b))
        cost = dict(debt[y, c], rate=r["policy_upper"])
        peers = [join("Q3", y, j) for j in r["peers"].split()]
        vals = dict(year=y, cik=c)
        for k in ["raw", "wip", "finished"]:
            try:
                vals[k + "_basis"] = stage(q, p, k)[2]
            except Absent:
                vals[k + "_basis"] = ""
        for k in KEYS + ["smooth", "latest"]:
            try:
                if k in ("smooth", "latest"):
                    v = level(a, b, "net")[int(k == "smooth")]
                else:
                    v = factor(k, q, p, a, b, cost, peers)
                vals[k] = v
            except Absent as exc:
                vals[k] = ""
                problems.append(dict(year=y, cik=c, method=k, reason=str(exc)))
        factors.append(vals)
    save("roster.csv", rows)
    save("factors.csv", factors)
    save("withheld.csv", problems)
    print({k: sum(bool(str(r[k])) for r in factors if r["year"] >= 2020) for k in KEYS})


if __name__ == "__main__":
    run()
