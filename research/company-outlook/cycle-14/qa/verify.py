"""Recompute every historical feature, individual fit and pre-grade call. Prior source basis stays frozen."""

from primary import *
import numpy as np
import re

instants = dict(
    raw="InventoryRawMaterials",
    wip="InventoryWorkInProcess",
    finished="InventoryFinishedGoods",
    inventory="InventoryNet",
    gross_stock="InventoryGross",
    total="Assets",
    ppe="PropertyPlantAndEquipmentNet",
    money="CashAndCashEquivalentsAtCarryingValue",
    customer="ContractWithCustomerLiabilityCurrent",
    ar="AccountsReceivableNetCurrent",
    ap="AccountsPayableCurrent",
)
stages = ["raw", "wip", "finished"]
instants.update({k + "_net": instants[k] + "NetOfReserves" for k in stages})
extra = dict(
    gross="GrossProfit",
    overhead="SellingGeneralAndAdministrativeExpense",
    compensation="ShareBasedCompensation",
    restructuring="RestructuringCharges",
    purchases="PaymentsToAcquirePropertyPlantAndEquipment",
)
alltags = instants | extra
translate = {v: k for k, v in DI.items()}
issuers = {
    (int(r["year"]), r["cik"]): r
    for r in read(P / "cycle-11/inputs.csv")
    if r["year"] not in ("2019", "2026")
}


def check_rates():
    levels = {}
    for r in read(P / "cycle-7/condition-receipts.csv"):
        if r["agency"] != "fomc":
            continue
        data = (R / r["archive"]).read_bytes()
        assert digest(data) == r["sha256"]
        text = " ".join(
            re.sub(r"<[^>]+>", " ", data.decode("utf8", "ignore")).split()
        ).replace("‑", "-")
        for i in (
            "1/4",
            "1/2",
            "1-1/4",
            "2",
            "2-1/2",
            "1-3/4",
            "5-1/4",
            "5-1/2",
            "4-1/2",
        ):
            if re.search(
                r"(?:target range for the federal funds rate (?:at|to) |current )[0-9/\-]+ to "
                + i
                + " percent",
                text,
            ):
                levels[int(r["period"][:4])] = sum(F(t) for t in i.split("-"))
    assert len(levels) == 14
    return levels


def check_sources():
    values = raw(set(alltags.values()))
    extraidx = {}
    for r in read("facts.csv"):
        c, p, y = r["cik"], r["period"], int(r["year"])
        key = (c, p, y)
        same(r, **IDX[key])
        assert p in ("Q3", "FY") and key not in extraidx
        for k, t in alltags.items():
            start = (
                ""
                if k in instants
                else f"{y}-"
                + ("07-01" if p == "Q3" and k != "compensation" else "01-01")
            )
            val = (
                set()
                if r["problem"]
                else values.get((r["acc"], start, r["end"]), {}).get(t, set())
            )
            same(
                r,
                **{
                    k: ""
                    if not val
                    else "conflict"
                    if len(val) > 1
                    else next(iter(val))
                },
            )
        extraidx[key] = r
    assert len(extraidx) == 4886
    print(
        "Rebuilt",
        len(extraidx) * len(alltags),
        "additional USD fields in original context.",
    )
    return extraidx, values


def pos_num(r, k, strict=False):
    if r["problem"]:
        raise No()
    v = F(r[k])
    if k not in ("net", "cash", "gross", "operating") and v < 0 or strict and v <= 0:
        raise No()
    return v


def validate(cond):
    if not cond:
        raise No()


def normalized(r, s, item, den="sales", both=False):
    if den == "sales":
        sales_basis(r, s)
    else:
        validate(
            set(r["ytd_tags"].split())
            & set(r["prev_ytd_tags"].split())
            & set(s["ytd_tags"].split())
        )
        validate(F(r["prev_ytd"]) == F(s["ytd"]))
    if both:
        validate(F(r["prev_" + item]) == F(s[item]))
    return 100 * (
        pos_num(r, item) / pos_num(r, den, True)
        - pos_num(s, item) / pos_num(s, den, True)
    )


def complete(d, c, y, q, p, a, b, book, rates):
    res = {}

    def value(k, f):
        try:
            res[k] = f()
        except ValueError:
            res[k] = None

    def share(net):
        col = "inventory" if net else "gross_stock"
        fields = [j + ("_net" if net else "") for j in stages]
        if not net:
            validate(not any(t[k + "_net"] for t in [p, q] for k in stages))

        def part(t):
            total = pos_num(t, col, True)
            validate(sum(pos_num(t, k) for k in fields) == total)
            return 100 * pos_num(t, fields[2]) / total

        return part(p) - part(q)

    def working_capital(t):
        gross = pos_num(t, "assets")
        cash = pos_num(t, "money")
        validate(gross >= cash)
        return gross - cash + pos_num(t, "ppe") - pos_num(t, "liabs")

    def returns():
        sales_basis(a, b)
        validate(F(a["prev_operating"]) == F(b["operating"]))
        i0, i1 = map(working_capital, [b, a])
        validate(i0 > 0 and i1 > F(105, 100) * i0)
        return 79 * (F(a["operating"]) - F(b["operating"])) / (i1 - i0) - 10

    def burden():
        annual = issuers[y, c]
        sales_basis(a, b)
        validate(
            annual["a"] == a["acc"]
            and F(annual["sales"]) == F(a["sales"])
            and F(annual["debt"]) >= 0
        )
        return (2 - rates[y]) * F(annual["debt"]) / F(a["sales"])

    def ordering():
        z = []
        for company in d["peers"].split():
            r, s = book[company, "Q3", y], book[company, "Q3", y - 1]
            sales_basis(r, s)
            z.append(100 * (F(r["sales"]) / F(s["sales"]) - 1))
        return median(z)

    def restructuring():
        validate(min(F(t["restructuring"]) for t in [a, b]) > 0)
        return -normalized(a, b, "restructuring")

    def rotation():
        sales_basis(q, p)
        return 100 * (
            F(q["sales"]) / pos_num(q, "total", True)
            - F(p["sales"]) / pos_num(p, "total", True)
        )

    for name, id in [
        ("finished", "fg"),
        ("raw", "raw"),
        ("wip", "wip"),
        ("inventory", "total"),
    ]:
        res[name] = d[id + "_value"]
    res["finished_net"] = (
        res["finished"] if d["fg_tag"].endswith("NetOfReserves") else None
    )
    value("mix", lambda: share(True))
    value("mix_gross", lambda: share(False))
    assert res["mix"] is None or res["mix_gross"] is None
    res["mix_all"] = res["mix"] if res["mix"] is not None else res["mix_gross"]
    value("smooth", lambda: median_margin(c, y)[0])
    value("latest", lambda: median_margin(c, y)[1])
    value(
        "reversion",
        lambda: (
            median_margin(c, y, "operating")[0] - median_margin(c, y, "operating")[1]
        ),
    )
    value("prior", lambda: normalized(a, b, "operating", both=True))
    value("repeat", restructuring)
    value(
        "accrual",
        lambda: (
            normalized(a, b, "cash", both=True) - normalized(a, b, "net", both=True)
        ),
    )
    for frac in (50, 100):
        value(
            "cash" + str(frac),
            lambda: (
                normalized(a, b, "cash", both=True)
                - F(frac, 100) * normalized(a, b, "purchases")
            ),
        )
    value("capital", returns)
    value("turnover", rotation)
    value("rates", burden)
    value("demand", ordering)
    for k in ("ar", "ap", "customer", "gross", "overhead", "compensation"):
        value(
            k,
            lambda: (
                (1 if k in ("gross", "customer") else -1)
                * normalized(q, p, k, "ytd" if k == "compensation" else "sales")
            ),
        )
    return res


def key(r):
    return (int(r["year"]), r["cik"])


def enrich(d, book):
    rates = check_rates()
    model = {}
    for r in read("roster.csv"):
        y, c = key(r)
        same(r, policy_upper=rates[y])
        q, p, a, b = [
            book[c, p, year]
            for p, year in [("Q3", y), ("Q3", y - 1), ("FY", y - 1), ("FY", y - 2)]
        ]
        model[y, c] = complete(d[y, c], c, y, q, p, a, b, book, rates)
    withheld = {
        (int(r["year"]), r["cik"], r["method"])
        for r in read("withheld.csv")
        if r["reason"]
    }
    miss = set()
    counts = Counter()
    for name in ["factors.csv", "mixes.csv"]:
        rows = read(name)
        assert len(rows) == len(model) == len({key(r) for r in rows})
        for r in rows:
            for k, v in model[key(r)].items():
                if k in r:
                    same(r, **{k: v})
                    if v is None and name == "factors.csv":
                        miss.add((*key(r), k))
                    if v is not None and int(r["year"]) >= 2020:
                        counts[k] += 1
    assert miss == withheld
    print(
        "Verified",
        sum(map(len, model.values())),
        "inputs including",
        len(withheld),
        "original withholdings. Late net, gross and pooled mix",
        counts["mix"],
        counts["mix_gross"],
        counts["mix_all"],
    )
    return model


def clip(x):
    return float(min(20, max(-20, x)))


def regression(model):
    train = defaultdict(list)
    freq = defaultdict(Counter)
    rows = read("training.csv")
    assert len(rows) == len({(key(r), r["horizon"]) for r in rows}) == 1418
    for r in rows:
        y, c = key(r)
        h = r["horizon"]
        assert y <= 2018
        delta = operating(c, h.upper(), y + 1, IDX)
        same(r, actual=class_of(delta), delta=delta)
        if delta is None:
            continue
        freq[h][class_of(delta)] += 1
        for name, v in model[y, c].items():
            if v is not None:
                train[h, name].append((clip(v), clip(delta)))
    fit = {}
    modes = {}
    for h in ["q1", "fy"]:
        modes[h] = freq[h].most_common(1)[0][0]
    for r in read("models.csv") + read("mix_models.csv"):
        k = (r["horizon"], r["method"])
        pts = train[k]
        n = len(pts)
        const, alpha, beta = None, None, None
        if n:
            x, y = np.transpose(pts)
            const = y.mean()
            if n >= 30 and np.ptp(x) > 0:
                alpha, beta = np.linalg.lstsq(
                    np.stack([np.ones(n), x], axis=1), y, rcond=None
                )[0]
        same(r, n=n, constant=const, intercept=alpha, slope=beta)
        fit[k] = alpha, beta
    print(
        "Verified",
        len(fit),
        "early univariate regressions by least squares and",
        len(rows),
        "outcome opportunities from 2012–18. Early modal classes",
        modes,
    )
    return fit, modes


def predictions(d, model, fit, modes):
    lengths = []
    for family, limit in [("peer", 2481), ("own", 1631)]:
        rows = read(family + "_calls.csv")
        addon = read(family + "_mix.csv")
        assert len(rows) == len(addon) == limit
        unique = {(r["horizon"], *key(r)) for r in rows}
        assert len(unique) == limit
        lengths.append(limit)
        for r, z in zip(rows, addon):
            h = r["horizon"]
            y, c = key(r)
            assert (
                key(z) == (y, c)
                and h == z["horizon"]
                and 2020 <= y <= (2024 if h in ("fy", "future") else 2025)
            )
            x = d[y, c]
            same(r, sic=x["sic"], peers=x["peers"])
            row = r | z
            if family == "peer":
                same(
                    row,
                    third=translate[x["q3"]],
                    v6=translate[x["v6"]],
                    persistence=translate[x["persistence"]],
                    neutral="flat",
                    nine=translate[x["nine"]],
                    smooth=translate[x["robust"]],
                    latest=translate[x["latest"]],
                )
                for k in [
                    "finished",
                    "raw",
                    "wip",
                    "inventory",
                    "finished_net",
                    "mix",
                    "mix_gross",
                    "mix_all",
                ]:
                    a = class_of(model[y, c][k])
                    pred = translate[veto(x["q3"], a)] if a else ""
                    same(row, **{k: pred, k + "_pass": pred or translate[x["q3"]]})
            else:
                same(
                    row,
                    q3=x["Q3_oper"],
                    season=x[h.upper() + "_season"],
                    reverse=x[h.upper() + "_reverse"],
                    flat="flat",
                    mode=modes[h],
                )
                for (group, k), (alpha, beta) in fit.items():
                    if group != h:
                        continue
                    f = model[y, c][k]
                    pred = None if f is None or beta is None else alpha + beta * clip(f)
                    same(row, **{k: class_of(f), "est_" + k: pred})
    print(
        "Verified every pre-grade direction and fitted estimate in",
        lengths,
        "peer and company rows.",
    )


def verify_all():
    for m in ["protocol", "calls", "mixes"]:
        verify(C / (m + ".sha256"))
    verify_history()
    b, extra_values = check_sources()
    d = expected(extra_values)
    report(d)
    levels = enrich(d, b)
    fit, modes = regression(levels)
    predictions(d, levels, fit, modes)
    return d


if __name__ == "__main__":
    verify_all()
