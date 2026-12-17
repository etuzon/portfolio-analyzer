"""Reconcile original comparative columns and measure evidence by company and group."""

import csv
from collections import Counter, defaultdict
from statistics import median

from supplement import B, D, F, require, rows, write
from verify import (
    ALLOCS,
    CASH,
    GROUP,
    MAT,
    NCI,
    NI,
    OCF,
    PARENT,
    PPE,
    SALES,
    Q,
    compare,
    div,
    number,
)

CATEGORIES = (
    "source",
    "accounting",
    "period",
    "revenue",
    "earnings",
    "cash",
    "stability",
    "event",
    "peers",
)
LEVELS = ("checked", "unavailable", "review", "exceptional")
STATUS = ("limited", "insufficient", "accounting", "exceptional")
# Manual evidence available before the outcome. Exact sources in the case rows.
SUPPORT = {
    (2065708, 2): (175991000, -95983000),
    (2065708, 3): (284288000, 111111000),
    (1811935, 2): (598150000, 23781000),
    (1337634, 2): (430295000, -53829000),
}
# In USD. Each bridge is old sales plus disclosed components, and old income
# plus disclosed components. Group-earnings corroboration is recorded separately.
COMPONENTS = {
    (1555280, 2): ([14000000], [10000000, -2000000]),
    (1555280, 3): ([22000000], [-1000000, 1000000]),
    (1834488, 2): ([-728000], [-728000, -74000, 39000, 154000]),
    (1834488, 3): ([-652000], [-652000, -81000, 157000, 107000]),
    (1232524, 2): ([-12000], [-30000]),
    (1232524, 3): ([-7000], [-12000]),
    (764065, 2): ([], [-3000000]),
    (1881487, 2): ([], [-3700000, 1600000]),
    (1962481, 2): ([-24792], [-24792, 123959, -61790, -37377]),
    (1962481, 3): ([-29268], [-29268, 29268, 37380, -37380]),
    (1856485, 3): ([-184000000], [-14000000, 14000000]),
    (1627223, 2): ([], [13000000, -12000000]),
    (1627223, 3): ([], [-13000000, -1000000]),
    (1178670, 2): ([], [-21210000, 15259000]),
    (1178670, 3): ([], [-23064000, 64663000]),
    (1337298, 2): ([], [-3626000, -148000]),
    (1337298, 3): ([], [358000, -187000]),
    (1111335, 2): ([], [6000000]),
    (1111335, 3): ([], [-68000000]),
    (1816708, 2): ([], [236000]),
    (1816708, 3): ([], [53000]),
    (788965, 2): ([-64000], [-64000, 64000]),
    (788965, 3): ([-289000], [-289000, 289000]),
    (1772720, 2): ([17000], [17000, -31000, 14000]),
    (1772720, 3): ([16000], [16000, -53000, 37000]),
    (1556739, 3): ([-64128000], [30546000, -30546000]),
    (948320, 2): ([455210, -13654513], [455210]),
    (948320, 3): ([448009, -12892537], [448009, -347416, -183902]),
}


def indexed():
    facts = defaultdict(dict)
    for r in rows(D / "evidence.csv"):
        key = (r["accession"], r["start"], r["end"])
        require(r["tag"] not in facts[key], "duplicate")
        facts[key][r["tag"]] = number(r["usd"])
    return dict(facts)


def revenue(v):
    amounts = {v[k] for k in SALES if k in v}
    require(len(amounts) == 1, "missing or ambiguous sales")
    value = number(amounts.pop())
    require(value is not None and value > 0, "denominator")
    return value


def make_number(v):
    if isinstance(v, Q):
        return format(v, "f")
    return v


def export(name, data):
    write(name, ({k: make_number(v) for k, v in r.items()} for r in data))


def notes():
    with (D / "notes.psv").open(newline="") as f:
        return {r["cik"].zfill(10): r for r in csv.DictReader(f, delimiter="|")}


def comparisons(data, src, members):
    support = {s["cik"]: s["url"] for s in rows(D / "sources.csv")}
    txt = notes()
    bridges = rows(F / "bridges.csv")
    check = []
    targets = set()
    firms = set()
    for r in bridges:
        cik = r["cik"]
        k = int(cik)
        q = int(r["end"][5:7]) // 3
        for label, field in [("old", "original"), ("comparative", "current")]:
            acc = r[field]
            s = i = None
            if acc:
                require(
                    src[acc]["cik"] == cik
                    and src[acc]["url"]
                    == r["old_url" if label == "old" else "current_url"],
                    "bridge identity",
                )
                f = data[acc, r["start"], r["end"]]
                s = revenue(f)
                i = f.get(PARENT)
                if label == "old" and r["review"].startswith("face"):
                    i = f[GROUP]
                    if r["review"] == "face_parent":
                        i -= f[NCI]
            compare(s, r[label + "_sales"], (k, acc, "sales"))
            compare(i, r[label + "_income"], (k, acc, "income"))
        if r["scope"] != "quarter":
            continue
        old, sale, income, now = [
            number(r[t])
            for t in (
                "old_sales",
                "comparative_sales",
                "old_income",
                "comparative_income",
            )
        ]
        if old == sale and income == now:
            continue
        targets.add(r["target"])
        firms.add(cik)
        basis = txt[cik]["basis"]
        qsupport, qsupport_income = SUPPORT.get((k, q), (None, None))
        extra = support.get(cik, "")
        if k == 1881487:
            extra = members[cik]["prior_url"]
        if qsupport is not None:
            compare(qsupport, sale, "prospectus")
            if k == 2065708:
                require(now is None, "pre-IPO")
                compare(
                    qsupport_income,
                    data[r["current"], r["start"], r["end"]][GROUP],
                    "predecessor",
                )
            else:
                compare(qsupport_income, now, "IPO income")
            sums = ([], [])
            require(extra, "supplemental link")
        else:
            sums = COMPONENTS[k, q]
            compare(old + sum(sums[0]), sale, "reclassified sales")
            compare(income + sum(sums[1]), now, "reclassified earnings")
            if basis == "precision":
                require(
                    abs(sale - old) <= 50000 and abs(now - income) <= 50000,
                    "quarter display",
                )
        y = next(
            b
            for b in bridges
            if b["scope"] != "quarter" and b["end"] == r["end"] and b["cik"] == cik
        )
        check.append(
            {
                "group": r["target"],
                "cik": cik,
                "name": members[cik]["name"],
                "type": "comparative",
                "part": "Q" + str(q),
                "basis": basis,
                "old_sales": old,
                "comparative_sales": sale,
                "old_income": income,
                "comparative_income": now,
                "old_url": r["old_url"],
                "current_url": r["current_url"],
                "extra_url": extra,
                "support_sales": qsupport,
                "support_income": qsupport_income,
                "note_en": txt[cik]["note_en"],
                "note_he": txt[cik]["note_he"],
                "sales_bridge": " ".join(map(str, sums[0])),
                "income_bridge": " ".join(map(str, sums[1])),
                "ytd_old_sales": y["old_sales"],
                "ytd_comparative_sales": y["comparative_sales"],
                "ytd_old_income": y["old_income"],
                "ytd_comparative_income": y["comparative_income"],
            }
        )
    require(
        len(targets) == 18
        and len(firms) == 19
        and len(check) == len(COMPONENTS) + len(SUPPORT) == 32,
        "scope",
    )
    d = "0001282224"
    q3 = members[d]["q3"]
    a = data[q3, "2026-07-01", "2026-09-30"]
    q2 = members[d]["q2"]
    y = data[q3, "2026-01-01", "2026-09-30"][PARENT]
    h = data[q2, "2026-01-01", "2026-06-30"][PARENT]
    require(
        a[GROUP] == y - h == 230278 and a[PARENT] == 223961 + 6316 == 230277,
        "cross statements",
    )
    require(
        a[NI] == a[PARENT] - 1996 == 228281 and 16333 - 13618 - 2714 == 1,
        "EPS and interest",
    )
    require(
        a[PARENT]
        == a[
            "IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest"
        ]
        - a["IncomeTaxExpenseBenefit"],
        "pretax",
    )
    check.append(
        {
            "group": d,
            "cik": d,
            "name": members[d]["name"],
            "type": "attribution",
            "part": "Q3_2026",
            "basis": "attribution",
            "old_sales": None,
            "comparative_sales": None,
            "old_income": a[GROUP],
            "comparative_income": a[PARENT],
            "old_url": src[q3]["url"],
            "current_url": src[q3]["url"],
            "extra_url": src[q2]["url"],
            "support_sales": None,
            "support_income": None,
            "note_en": txt[d]["note_en"],
            "note_he": txt[d]["note_he"],
            "sales_bridge": "",
            "income_bridge": "-1",
            "ytd_old_sales": None,
            "ytd_comparative_sales": None,
            "ytd_old_income": None,
            "ytd_comparative_income": None,
        }
    )
    export("cases.csv", check)
    print("comparative groups and members", len(targets), len(firms))


def debt(total, cur, non):
    total, cur, non = map(number, (total, cur, non))
    if any(v is not None and v < 0 for v in (total, cur, non)):
        return None, "invalid"
    if total is not None:
        if any(v is not None and v > total for v in (cur, non)) or (
            cur is not None and non is not None and total != cur + non
        ):
            return None, "conflict"
        return total, "explicit"
    if cur is not None and non is not None:
        return cur + non, "split"
    return None, "missing"


def free(operating, outlay):
    operating, outlay = map(number, (operating, outlay))
    if None not in (operating, outlay) and outlay >= 0:
        return operating - outlay


def attribution(k, accession, q):
    """Use only explicit amounts. A custom allocation requires a specific filing."""
    g, p = q.get(GROUP), q.get(PARENT)
    if g is None or p is None:
        return None, None, None, "missing"
    stock = None
    if (k, accession) == (2024218, "0002024218-26-000096"):
        # Statement labels this line as the Series A preferred stock allocation.
        stock = q[ALLOCS[2]]
        require(stock == 1884000 and q[NCI] == 5745000, "preferred")
    if NCI in q:
        nci = q[NCI]
        detail = NCI
    elif ALLOCS[0] in q and ALLOCS[1] in q:
        nci = q[ALLOCS[0]] + q[ALLOCS[1]]
        detail = " ".join(ALLOCS[:2])
    else:
        # A narrower tag can corroborate a difference only on these audited documents.
        matches = [t for t in ALLOCS if t in q]
        if len(matches) != 1:
            return None, None, g - p, ("equal" if p == g else "unexplained")
        detail = matches[0]
        nci = q[detail]
    gap = g - p - nci
    if stock is not None:
        gap -= stock
    return nci, stock, gap, detail


def category(*, needs_review=False, missing=False, event=False):
    if event:
        return "exceptional"
    if needs_review:
        return "review"
    if missing:
        return "unavailable"
    return "checked"


def label(*, missing, uncertain, event):
    if event:
        return "exceptional"
    if uncertain:
        return "accounting"
    if missing:
        return "insufficient"
    return "limited"


def direction(g, m):
    g, m = map(number, (g, m))
    if None in (g, m):
        return None
    if g > Q("1.0000000001") and m > Q(".5000000001"):
        return "positive"
    if g < Q("-1.0000000001") and m < Q("-.5000000001"):
        return "negative"
    return "neutral"


def call(group, field="margin"):
    require(len(group) == 3 and len({r["cik"] for r in group}) == 3, "distinct triple")
    if any(r[field] is None or r["growth"] is None for r in group):
        return None
    return direction(
        *(group[0][k] - median(r[k] for r in group[1:]) for k in ("growth", field))
    )


def assess(m, src, data, txt, old):
    cik = m["cik"]
    k = int(cik)
    acc = m["q3"]
    s = src[acc]
    require(s["cik"] == cik and s["url"] == m["q3_url"], "identity")
    a = data[acc, "2026-07-01", "2026-09-30"]
    b = data[acc, "2025-07-01", "2025-09-30"]
    y = data[acc, "2026-01-01", "2026-09-30"]
    i = data.get((acc, "", "2026-09-30"), {})
    nci, pref, residual, how = attribution(k, acc, a)
    sales, base, p, g = revenue(a), revenue(b), a[PARENT], a.get(GROUP)
    for field, val in [
        ("sales", sales),
        ("prior_sales", base),
        ("income" if old else "net_income", p),
        ("profit_loss", g),
    ]:
        compare(m[field], val, (cik, field))
    growth = div(sales - base, base, 100)
    margin = div(p, sales, 100)
    group_margin = div(g, sales, 100)
    tiny = min(sales, base) < 10**6
    extreme = max(abs(growth), abs(margin)) > 100
    gp = None
    costs = [
        a[tag] for tag in ("CostOfRevenue", "CostOfGoodsAndServicesSold") if tag in a
    ]
    if "GrossProfit" in a and len(costs) == 1:
        gp = sales - costs[0] - a["GrossProfit"]
    d = None
    if "Assets" in i and "LiabilitiesAndStockholdersEquity" in i:
        d = i["Assets"] - i["LiabilitiesAndStockholdersEquity"]
    change = txt.get(cik, {}).get("basis", "")
    sales_bridge = prior_bridge = None
    if old:
        half = data[m["q2"], "2026-01-01", "2026-06-30"]
        sales_bridge = revenue(half) + sales - revenue(y)
        prior9 = revenue(data[acc, "2025-01-01", "2025-09-30"])
        prior_bridge = (
            revenue(data[m["q2"], "2025-01-01", "2025-06-30"]) + base - prior9
        )
    gap = bool(
        old
        and (abs(sales_bridge) > revenue(y) / 1000 or abs(prior_bridge) > prior9 / 1000)
    )
    no_earlier = change == "pre_ipo"
    layout = change in ("discontinued", "mixed", "calendar", "classification")
    flow, capex, software, productive = (
        y.get(t)
        for t in (
            OCF,
            PPE,
            "PaymentsToDevelopSoftware",
            "PaymentsToAcquireProductiveAssets",
        )
    )
    fcf = free(flow, capex)
    # Never infer these outlays are additive without checking the statement.
    extra_cash = any(
        v not in (None, 0)
        for v in (software, productive, y.get("PaymentsToAcquireIntangibleAssets"))
    )
    group9 = y.get(GROUP)
    cash_gap = None if None in (flow, group9) else div(flow - group9, revenue(y), 100)
    cash_opposed = None not in (flow, group9) and flow * group9 < 0
    interest = y.get("InterestExpenseNonoperating")
    cover = div(y.get("OperatingIncomeLoss"), interest)
    ca, cl = i.get("AssetsCurrent"), i.get("LiabilitiesCurrent")
    current = div(ca, cl) if ca is not None and ca >= 0 else None
    total, cur, non = (
        i.get(t)
        for t in ("LongTermDebt", "LongTermDebtCurrent", "LongTermDebtNoncurrent")
    )
    ltd, debt_check = debt(total, cur, non)
    due, liquid = i.get(MAT), i.get(CASH)
    funding = None not in (due, liquid) and (min(due, liquid) < 0 or due > liquid)
    pressure = (
        any(v is not None and v < 1 for v in (cover, current))
        or funding
        or int(s["concern"])
    )
    charges = sorted(
        t
        for t, v in y.items()
        if v
        and not any(word in t for word in ("Excluding", "Reserve", "PaymentsFor"))
        and any(
            pat in t for pat in ("Restructuring", "Impairment", "AcquiredInProcess")
        )
    )
    disc = any(
        v
        and t.startswith(
            (
                "IncomeLossFromDiscontinuedOperations",
                "CashProvidedByUsedInOperatingActivitiesDiscontinuedOperations",
            )
        )
        for dct in (a, b, y)
        for t, v in dct.items()
    )
    transactions = any(
        y.get(t) not in (None, 0)
        for t in (
            "PaymentsToAcquireBusinessesNetOfCashAcquired",
            "PaymentsToAcquireBusinessesGross",
            "ProceedsFromDivestitureOfBusinesses",
        )
    )
    event = k in (
        1856485,
        1556739,
        948320,
        1800,
        78128,
        1410636,
        1929561,
        1831651,
        714256,
        1830043,
        1579091,
        1104506,
        2065708,
    )
    signals = [
        k
        for k in (
            "deal",
            "spin",
            "agent",
            "control",
            "concern",
            "change",
            "fx",
            "organic",
        )
        if int(s[k])
    ]
    conflict = any(v not in (None, 0) for v in (gp, d, residual)) or debt_check in (
        "invalid",
        "conflict",
    )
    mismatch = bool(change or gap or conflict)
    flags = [
        f
        for f, value in [
            ("small", tiny),
            ("outlier", extreme),
            ("gross", gp not in (None, 0)),
            ("balance", d not in (None, 0)),
            ("discontinued", disc),
            ("charges", charges),
            ("cash_mix", extra_cash),
            ("cash_opposed", cash_opposed),
            ("funding", funding),
            ("debt", debt_check in ("invalid", "conflict")),
            ("transaction", transactions),
            ("attribution", residual not in (None, 0)),
            ("comparative", change and change != "attribution"),
            ("additivity", gap),
        ]
        if value
    ]
    checks = {
        "source": "checked",
        "accounting": category(
            needs_review=mismatch or int(s["change"]), missing=d is None
        ),
        "period": category(needs_review=layout or gap, missing=not old or no_earlier),
        "revenue": category(
            needs_review=layout
            or change == "revision"
            or gp not in (None, 0)
            or tiny
            or extreme
            or gap
            or transactions
            or int(s["agent"])
            or disc
            or event
        ),
        "earnings": category(
            needs_review=charges
            or cash_opposed
            or disc
            or residual not in (None, 0)
            or change in ("policy", "revision", "mixed")
            or extreme
            or pref is not None,
            missing=g is None or cash_gap is None,
        ),
        "cash": category(
            needs_review=extra_cash
            or disc
            or cash_opposed
            or (capex is not None and capex < 0),
            missing=fcf is None,
        ),
        "stability": category(
            needs_review=pressure or debt_check in ("invalid", "conflict"),
            missing=None in (cover, current, ltd, due, liquid),
        ),
        "event": category(
            event=event,
            needs_review=transactions
            or disc
            or any(int(s[flag]) for flag in ("deal", "spin", "control")),
        ),
        "peers": "unavailable",
    }
    # Overall status summarizes scope checks on *specific* Q3 amounts, never a probability.
    status = label(
        missing=tiny or no_earlier,
        uncertain=conflict
        or gap
        or change in ("mixed", "precision", "classification", "revision", "policy"),
        event=event,
    )
    note = txt.get(cik, m)
    return dict(
        group=m["target"],
        cik=cik,
        name=m["name"],
        role=m["role"],
        origin=10 if old else 11,
        url=s["url"],
        sales=sales,
        prior_sales=base,
        parent=p,
        consolidated=g,
        ocf=flow,
        capex=capex,
        fcf=fcf,
        status=status,
        **checks,
        note_en=note.get("note_en", ""),
        note_he=note.get("note_he", ""),
        growth=growth,
        margin=margin,
        group_margin=group_margin,
        common=a.get(NI),
        minority=nci,
        preferred=pref,
        unexplained=residual,
        allocation=how,
        prior_basis=change,
        additivity=sales_bridge,
        prior_additivity=prior_bridge,
        gross_residual=gp,
        balance_residual=d,
        software=software,
        productive=productive,
        group9=group9,
        sales9=revenue(y),
        cash_gap9=cash_gap,
        operating9=y.get("OperatingIncomeLoss"),
        interest9=interest,
        cover9=cover,
        current_assets=ca,
        current_liabilities=cl,
        current_ratio=current,
        debt_explicit=total,
        debt_current=cur,
        debt_noncurrent=non,
        debt_status=debt_check,
        debt=ltd,
        maturity_tag=due,
        liquid=liquid,
        charges=" ".join(charges),
        screens=" ".join(signals + flags),
        accession=acc,
    )


def groups(companies):
    frozen = {m["target"]: m["third"] for m in rows(F / "groups.csv")}
    frozen.update({m["cik"]: m["third"] for m in rows(B / "forecasts.csv")})
    for target, expected in frozen.items():
        members = [
            r for r in companies if r["group"] == target and r["role"] != "alternate"
        ]
        require(
            members[0]["cik"] == target and call(members) == expected, "original call"
        )
        checks = {
            key: max((r[key] for r in members), key=LEVELS.index) for key in CATEGORIES
        }
        ratio = max(r["sales"] for r in members) / min(r["sales"] for r in members)
        status = max((r["status"] for r in members), key=STATUS.index)
        yield dict(
            group=target,
            cik=target,
            name=members[0]["name"],
            peers_cik=" ".join(r["cik"] for r in members[1:]),
            origin=members[0]["origin"],
            status=status,
            **checks,
            sales_ratio=ratio,
            third=expected,
            strict_group=call(members, "group_margin"),
            flags=" ".join(
                sorted(set(" ".join(r["screens"] for r in members).split()))
            ),
        )


def reconcile_debt(companies):
    def read_manual(filename):
        with (D / filename).open(newline="") as file:
            return {x["cik"].zfill(10): x for x in csv.DictReader(file, delimiter="|")}

    notes = read_manual("debt.psv")
    extra = read_manual("addenda.psv")
    require(
        {r["cik"] for r in companies if r["debt_status"] == "conflict"} == set(notes),
        "all debt exceptions",
    )
    exceptions = []
    for r in companies:
        cik = r["cik"]
        c = notes.get(cik)
        if c:
            explicit, cur, non = (
                r[col] for col in ("debt_explicit", "debt_current", "debt_noncurrent")
            )
            total = cur + non if cur is not None else None
            alt = number(c["alternate"])
            for x, op in ((explicit, "adjust_explicit"), (total, "adjust_components")):
                if c[op]:
                    require(
                        x + sum(map(number, c[op].split())) == alt, "debt note " + cik
                    )
            exceptions.append(
                dict(
                    cik=cik,
                    name=r["name"],
                    url=r["url"],
                    explicit=explicit,
                    current=cur,
                    noncurrent=non,
                    components=total,
                    **{k: v for k, v in c.items() if k != "cik"},
                )
            )
        for lang in ("note_en", "note_he"):
            r[lang] = " ".join(
                q
                for q in (extra.get(cik, {}).get(lang, r[lang]), (c or {}).get(lang))
                if q
            )
        r.update(
            debt_reason=(c or {}).get("reason"),
            debt_alternative=(c or {}).get("alternate"),
        )
    export("debt.csv", exceptions)


def run():
    data = indexed()
    src = {s["accession"]: s for s in rows(D / "statements.csv")}
    old = rows(F / "members.csv")
    comparisons(data, src, {m["cik"]: m for m in old})
    txt = notes()
    companies = [
        assess(m, src, data, txt, original)
        for members, original in [(old, True), (rows(B / "members.csv"), False)]
        for m in members
    ]
    require(len({r["cik"] for r in companies}) == len(companies) == 443, "population")
    reconcile_debt(companies)
    triples = list(groups(companies))
    require(len(triples) == 138, "groups")
    for data in (companies, triples):
        print({k: Counter(r[k] for r in data) for k in ("status", *CATEGORIES)})
    for field in (
        "ocf",
        "fcf",
        "software",
        "productive",
        "common",
        "consolidated",
        "current_ratio",
        "cover9",
        "debt",
        "gross_residual",
        "balance_residual",
        "cash_gap9",
        "maturity_tag",
    ):
        measured = [r[field] for r in companies if r[field] is not None]
        print(
            field,
            len(measured),
            sum(v < 0 for v in measured),
            sum(v != 0 for v in measured),
        )
    print(Counter(r["debt_status"] for r in companies))
    print(
        "residuals",
        [(r["cik"], r["unexplained"]) for r in companies if r["unexplained"]],
    )
    export("companies.csv", companies)
    export("groups.csv", triples)


if __name__ == "__main__":
    run()
