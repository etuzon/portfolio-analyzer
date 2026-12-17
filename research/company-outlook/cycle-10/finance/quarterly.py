"""Decimal checks of the proposed quarterly classifications. No model imports."""

from decimal import Decimal as D
from runpy import run_path
from statistics import median

from checks import BASE, STUDY, records
from statements import SALES

FIN = run_path(str(BASE / "cycle-2/finance_check.py"))
WEIGHTS = {
    "sales": (12, 20),
    "earnings": (10, 30),
    "margin": (10, 20),
    "cash": (5, 15),
    "leverage": (2, 30),
    "liquidity": (1, D(".8")),
    "change": (5, 5),
}
EPS = D("1e-10")
SPAN = {
    "first": ("01-01", "03-31"),
    "second": ("04-01", "06-30"),
    "third": ("07-01", "09-30"),
    "six": ("01-01", "06-30"),
    "nine": ("01-01", "09-30"),
    "annual": ("01-01", "12-31"),
}
CASH = "NetCashProvidedByUsedInOperatingActivities"
INTEREST = "InterestExpenseNonoperating"
DEALS = ("PaymentsToAcquireBusinessesNetOfCashAcquired", "ProceedsFromDivestitureOfBusinesses")
DISPOSAL = "IncomeLossFromDiscontinuedOperationsNetOfTax"


def label(g, m):
    if g is None or m is None:
        return ""
    if g > D(1) + EPS and m > D(".5") + EPS:
        return "positive"
    if g < -D(1) - EPS and m < -D(".5") - EPS:
        return "negative"
    return "neutral"


def office(values):
    # The median of the first differences need not equal the difference of the medians.
    return values[0] - median(values[1:]) if None not in values else None


def ratio(x, y, factor=1):
    return factor * x / y if x is not None and y is not None and y > 0 else None


def amount(doc, period, y):
    a, b = SPAN[period]

    def facts(start, end, tags):
        values = set()
        for t, s, e, v in doc["facts"]:
            if (s, e) == (start, end) and t in tags:
                if type(v) not in (int, float) or not D(str(v)).is_finite():
                    return None
                values.add(D(str(v)))
        if len(values) == 1:
            return values.pop()
        return None

    def value(tag):
        return facts(f"{y}-{a}", f"{y}-{b}", (tag,))

    def instant(tag):
        return facts(None, f"{y}-{b}", (tag,))

    common = set(SALES[:-1])
    amount = []
    for year in (y, y - 1):
        start, end = f"{year}-{a}", f"{year}-{b}"
        common.intersection_update(t for t, s, e, v in doc["facts"] if (s, e) == (start, end))
        reported = facts(start, end, SALES)
        if not common or reported is None or reported <= 0:
            return None
        amount.append(reported)
    current, before = amount
    profit, operating = value("NetIncomeLoss"), value("OperatingIncomeLoss")
    if profit is None and period != "six":
        return None
    res = {
        "current": current,
        "prior": before,
        "tags": common,
        "sales": 100 * (current - before) / before,
        "margin": ratio(profit, current, 100),
        "op": ratio(operating, current, 100),
    }
    if period == "nine":
        assets = instant("AssetsCurrent")
        cash = value(CASH)
        res.update(
            debt=ratio(operating, value(INTEREST)),
            cash=None if cash is None else 100 * (cash - profit) / current,
            stability=ratio(assets, instant("LiabilitiesCurrent"))
            if assets is not None and assets >= 0
            else None,
            event=value(DISPOSAL) not in (None, 0)
            or any(x is not None and abs(x) > current / 20 for x in map(value, DEALS)),
        )
    return res


def direction(periods):
    if not all(periods):
        return "", None, None
    g, m = (office([p[k] for p in periods]) for k in ("sales", "margin"))
    return label(g, m), g, m


def checks(g, m, g2, m2, o, o2, nine, cash, debt, stability, industry, scope):
    latest = label(g, m)

    def veto(spread):
        if spread is None:
            return ""
        if (latest == "positive" and spread < -EPS) or (latest == "negative" and spread > EPS):
            return "neutral"
        return latest

    return {
        "third": latest,
        "nine": nine,
        "accel": label(None if g2 is None else (3 * g - g2) / 2, m),
        "net": label(g, None if m2 is None else (3 * m - m2) / 2),
        "operating": label(g, None if o is None or o2 is None else m + (o - o2) / 2),
        "cash": veto(cash),
        "debt": veto(debt),
        "stability": veto(stability),
        "industry": veto(industry),
        "scope": latest if scope else "",
        "abstain": latest if latest == nine else "",
    }


def evaluate(second, third, y):
    two = [amount(d, "second", y) for d in second]
    three = [amount(d, "third", y) for d in third]
    nine = [amount(d, "nine", y) for d in third]
    six = [amount(d, "six", y) for d in second]
    assert all(three) and all(nine)
    _q, g, m = direction(three)
    second_ok = all(two) and all(t["tags"] & u["tags"] & v["tags"] for t, u, v in zip(two, three, nine))
    _, g2, m2 = direction(two) if second_ok else ("", None, None)
    o = office([a["op"] for a in three])
    o2 = office([a["op"] for a in two]) if second_ok else None
    no_change = (
        second_ok
        and all(six)
        and all(
            not c["event"]
            and a["tags"] & b["tags"] & c["tags"] & d["tags"]
            and all(abs(a[key] + b[key] - c[key]) <= c[key] / 1000 for key in ("current", "prior"))
            for a, b, c, d in zip(six, three, nine, two)
        )
    )
    fields = {k: office([a[k] for a in nine]) for k in ("cash", "debt", "stability")}
    sense = median(a["sales"] for a in three[1:])
    methods = checks(g, m, g2, m2, o, o2, direction(nine)[0], **fields, industry=sense, scope=no_change)
    _, gn, mn = direction(nine)
    return methods, dict(g3=g, m3=m, g2=g2, m2=m2, o3=o, o2=o2, industry=sense, gn=gn, mn=mn, **fields)


def annual(doc):
    # Resolve two identical income duplicates with adjacent start dates as in cycle 8.
    if doc["accession"] in ("0001239819-19-000029", "0001610950-17-000005"):
        first = doc["end"][:4] + "-01-01"
        late = doc["end"][:4] + "-01-02"
        duplicate = [
            (s, v)
            for t, s, e, v in doc["facts"]
            if e == doc["end"] and t == "NetIncomeLoss" and s in (first, late)
        ]
        assert len(duplicate) == 2 and len({v for _, v in duplicate}) == 1
        doc = dict(doc, facts=[r for r in doc["facts"] if r[:2] != ["NetIncomeLoss", late]])
    return FIN["metrics"](doc)[0]


def v6(group, g, m):
    annual_spreads = FIN["spreads"](group)

    def cap(gap, w, s):
        return round(min(D(w), max(D(0), D(w) * (1 + gap / s) / 2)), 1)

    total = sum(cap(annual_spreads[key], *w) for key, w in WEIGHTS.items())
    growth, margin = cap(g, 12, 20), cap(m, 10, 20)
    expected = {"persistence": label(annual_spreads["sales"], annual_spreads["margin"])}
    for key, delta, maxpts in [
        ("v6", 0, 45),
        ("growth", growth, 57),
        ("margin", margin, 55),
        ("both", growth + margin, 67),
    ]:
        score = round((total + delta) * 100 / maxpts, 1)
        expected[key] = "positive" if score >= 65 else "negative" if score < 35 else "neutral"
        expected[key + "_score"] = score
    return expected


def simulated():
    rows = records(STUDY / "simulations.csv")
    assert len(rows) == 2187
    for row in rows:

        def d(k, row=row):
            return D(row[k])

        actual = checks(
            d("s3") / 10000 - 100,
            100 * d("net3") / d("s3") - 5,
            d("s2") / 10000 - 100,
            100 * d("net2") / d("s2") - 5,
            100 * d("op3") / d("s3") - 10,
            100 * d("op2") / d("s2") - 10,
            label(d("sales9") / 30000 - 100, 100 * d("net9") / d("sales9") - 5),
            100 * (d("cfo9") - d("net9")) / d("sales9") - 1,
            d("op9") / d("interest") - 5,
            d("assets") / d("liabilities") - D("1.5"),
            0,
            abs(d("deal")) <= d("sales9") / 20,
        )
        assert all(row[k] == v for k, v in actual.items())
    print("Rechecked", len(rows), "controlled calculations")


if __name__ == "__main__":
    simulated()
