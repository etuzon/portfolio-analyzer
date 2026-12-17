"""Additional basis checks only. Inputs and all eligibility decisions remain frozen."""

import csv
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from assess import attribution, debt, direction, free, make_number
from verify import CASH, GROUP, MAT, NI, OCF, PARENT, PPE, SALES, div, number

from ledger import D, members, require, rows, save

# Manually reviewed disclosure alternatives keyed to this exact signed source population.
OWNER = {
    (1815566, "annual"): (-57203388, -17455, -57185933),
    (1841209, "annual"): (-50173603, 2540154, -52713757),
    (1527702, "q3"): (-1336468, 222451, -1558919),
    (1527702, "nine"): (-5128025, 412345, -5540370),
}
FACE_NCI = {
    (1526125, "annual"): 9719000,
    (1490281, "q3"): 269000,
    (1490281, "nine"): 800000,
}
REDEMPTION = {(1666134, "q3"): 344000, (1666134, "nine"): 13123000}
EQUIPMENT = "PurchaseOfPropertyPlantAndEquipmentClassifiedAsInvestingActivities"
CFO = "CashFlowsFromUsedInOperatingActivities"


def output(filename, entries):
    save(filename, [{k: make_number(v) for k, v in r.items()} for r in entries])


def data():
    facts = defaultdict(dict)
    for a in rows(D / "ledger.csv"):
        if not a["issue"]:
            tags = facts[a["cik"], a["period"]]
            require(a["tag"] not in tags, "collision")
            tags[a["tag"]] = number(a["amount"])
    return facts


def amounts(k, member, period, facts):
    cur, prior = facts[k, period], facts[k, "prior_" + period]
    ifrs = member["taxonomy"] == "ifrs-full"
    sales, base, parent, group = (
        number(member[period + "_" + f])
        for f in ("sales", "prior_sales", "net_income", "profit_loss")
    )
    require(sales > 0 and base > 0, "sales")
    tags = member[period + "_tags"].split()
    require(
        tags and all(cur[t] == sales and prior[t] == base for t in tags),
        "revenue mismatch",
    )
    columns = ("Revenue",) if ifrs else SALES
    require(
        all(len({z[t] for t in columns if t in z}) == 1 for z in [cur, prior]),
        "ambiguity",
    )
    require(
        parent == cur["ProfitLossAttributableToOwnersOfParent" if ifrs else PARENT]
        and cur.get(GROUP) == group,
        "earnings",
    )
    nci = (
        cur.get("ProfitLossAttributableToNoncontrollingInterests")
        if ifrs
        else attribution(int(k), member["annual"], cur)[0]
    )
    raw_residual = group - parent - nci if None not in (nci, group) else None
    key = int(k), period
    add = REDEMPTION.get(key)
    face_nci = FACE_NCI.get(key, nci)
    adjusted_group, adjusted_owner = group, parent
    if key in OWNER:
        adjusted_group, part, adjusted_owner = OWNER[key]
        require(
            adjusted_group == parent
            and nci == part
            and group in (adjusted_group, adjusted_owner),
            "changed allocation",
        )
    residual = (
        adjusted_group - adjusted_owner - face_nci + (add or 0)
        if None not in (face_nci, adjusted_group)
        else None
    )
    require(residual in (0, None), "unexpected residual")
    growth = div(sales - base, base, 100)
    margin = div(parent, sales, 100)
    op = cur.get("ProfitLossFromOperatingActivities" if ifrs else "OperatingIncomeLoss")
    gp = cur.get("GrossProfit")
    costs = (
        [cur[t] for t in ("CostOfSales",) if t in cur]
        if ifrs
        else [
            cur[t] for t in ("CostOfRevenue", "CostOfGoodsAndServicesSold") if t in cur
        ]
    )
    residual_gp = sales - costs[0] - gp if gp is not None and len(costs) == 1 else None
    return {
        "cik": k,
        "target": member["target"],
        "period": period,
        "currency": member["currency"],
        "sales": sales,
        "prior_sales": base,
        "growth": growth,
        "parent": parent,
        "consolidated": group,
        "minority": nci,
        "raw_residual": raw_residual,
        "face_minority": face_nci,
        "redemption_addback": add,
        "alternate_owner": adjusted_owner,
        "alternate_group": adjusted_group,
        "owner_changed": int(parent != adjusted_owner),
        "residual": residual,
        "common": cur.get(
            "ProfitLossAttributableToOrdinaryEquityHoldersOfParentEntity"
            if ifrs
            else NI
        ),
        "preferred_effect": cur.get("PreferredStockDividendsIncomeStatementImpact"),
        "margin": margin,
        "alternate_margin": div(adjusted_owner, sales, 100),
        "group_margin": div(group, sales, 100),
        "gross_margin": div(gp, sales, 100),
        "gross_residual": residual_gp,
        "operating": op,
        "operating_margin": div(op, sales, 100),
        "extreme": int(max(abs(margin), abs(growth)) > 100),
    }


def screen(k, m, src, marks, facts, notes):
    ifrs = m["taxonomy"] == "ifrs-full"
    annual = m["cohort"] == "foreign"
    main = "annual" if annual else "q3"
    period = "annual" if annual else "nine"
    a, y = marks[k, main], marks[k, period]
    b, f = facts[k, "balance"], facts[k, period]
    cfo = f.get(CFO if ifrs else OCF)
    scope = "total" if cfo is not None else "missing"
    if (
        cfo is None
        and ifrs
        and all(
            CFO + s in f for s in ("ContinuingOperations", "DiscontinuedOperations")
        )
    ):
        cfo = f[CFO + "ContinuingOperations"] + f[CFO + "DiscontinuedOperations"]
        scope = "sum"
    capex = f.get(EQUIPMENT if ifrs else PPE)
    fcf = free(cfo, capex)
    software = f.get("PaymentsToDevelopSoftware")
    mining = f.get("PurchaseOfMiningAssets")
    productive = f.get("PaymentsToAcquireProductiveAssets")
    group = y["alternate_group"]
    cash_gap = div(cfo - group, y["sales"], 100) if None not in (cfo, group) else None
    opposite = None not in (cfo, group) and cfo * group < 0
    ca = b.get("CurrentAssets" if ifrs else "AssetsCurrent")
    cl = b.get("CurrentLiabilities" if ifrs else "LiabilitiesCurrent")
    ratio = div(ca, cl) if ca is not None and ca >= 0 else None
    interest = f.get("InterestExpenseNonoperating") if not ifrs else None
    coverage = div(y["operating"], interest)
    cash = b.get("CashAndCashEquivalents" if ifrs else CASH)
    due = b.get(MAT)
    shortfall = None not in (cash, due) and (due > cash or min(cash, due) < 0)
    total, short, long = (
        b.get(t)
        for t in ("LongTermDebt", "LongTermDebtCurrent", "LongTermDebtNoncurrent")
    )
    value, status = debt(total, short, long)
    right = b.get(
        "EquityAndLiabilities" if ifrs else "LiabilitiesAndStockholdersEquity"
    )
    balance = b["Assets"] - right if "Assets" in b and right is not None else None
    note = notes.get(k, {})
    alt = None
    if status == "conflict":
        alt = total + number(note["adjust_debt"])
        corrected_current = {1005516: 148000, 1166663: 292693000}.get(int(k), short)
        require(alt == corrected_current + long, (k, "debt bridge"))
    screens = [
        flag
        for flag, hit in [
            ("scope", a["owner_changed"] or y["owner_changed"]),
            (
                "expense",
                any(
                    v
                    and ("Impairment" in t or "Restructuring" in t)
                    and "Excluding" not in t
                    for t, v in f.items()
                ),
            ),
            ("balance", balance not in (None, 0)),
            ("gross", a["gross_residual"] not in (None, 0)),
            ("outlier", a["extreme"]),
            ("cash_opposed", opposite),
            (
                "cash_mix",
                any(t not in (None, 0) for t in (software, mining, productive)) or ifrs,
            ),
            ("debt", status in ("invalid", "conflict")),
            ("funding", shortfall),
            ("interest", coverage is not None and coverage < 1),
            ("liquidity", ratio is not None and ratio < 1),
        ]
        if hit
    ]
    return dict(
        **a,
        name=m["name"],
        role=m["role"],
        url=m["source"],
        accession=src["accession"],
        taxonomy=m["taxonomy"],
        flow_period=period,
        ocf=cfo,
        flow_method=scope,
        capex=capex,
        fcf=fcf,
        software=software,
        mining=mining,
        productive=productive,
        cash_gap_pct=cash_gap,
        operating_flow_period=y["operating"],
        interest=interest,
        interest_cover=coverage,
        finance_cost=f.get("FinanceCosts"),
        cash=cash,
        current_assets=ca,
        current_liabilities=cl,
        current_ratio=ratio,
        debt_tag=total,
        current=short,
        noncurrent=long,
        debt=value,
        debt_status=status,
        debt_alternative=alt,
        borrowings=b.get("Borrowings"),
        due=due,
        balance_residual=balance,
        screens=" ".join(screens),
        text_alerts=src["alerts"],
        manual=note.get("case", ""),
    )


def compare(marked):
    out = []
    groups = defaultdict(list)
    for v in marked.values():
        groups[v["target"], v["period"]].append(v)
    for (target, period), items in sorted(groups.items()):
        require(len(items) == 3 and len({a["currency"] for a in items}) == 1, "triple")
        a = next(i for i in items if i["cik"] == target)
        peers = [i for i in items if i != a]

        def gap(field, a=a, peers=peers):
            return a[field] - median(p[field] for p in peers)

        g, m, n = (gap(fld) for fld in ("growth", "margin", "alternate_margin"))
        out.append(
            {
                "target": target,
                "period": period,
                "peers": " ".join(p["cik"] for p in peers),
                "growth_gap": g,
                "margin_gap": m,
                "adjusted_gap": n,
                "call": direction(g, m),
                "other": direction(g, n),
                "impacted": " ".join(i["cik"] for i in items if i["owner_changed"]),
            }
        )
    return out


def run():
    metadata = members()
    src = {r["cik"]: r for r in rows(D / "sources.csv")}
    facts = data()
    with (D / "notes.psv").open(newline="") as f:
        labels = [
            dict(
                **{**a, "cik": a["cik"].zfill(10)},
                url=metadata[a["cik"].zfill(10)]["source"],
            )
            for a in csv.DictReader(f, delimiter="|")
        ]
    save("notes.csv", labels)
    notes = {r["cik"]: r for r in labels}
    marked = {
        (k, period): amounts(k, m, period, facts)
        for k, m in sorted(metadata.items())
        for period in (["annual"] if m["cohort"] == "foreign" else ["q3", "nine"])
    }
    companies = [
        screen(k, m, src[k], marked, facts, notes) for k, m in sorted(metadata.items())
    ]
    groups = compare(marked)
    for name, out in [
        ("companies", companies),
        ("claims", list(marked.values())),
        ("groups", groups),
    ]:
        output(name + ".csv", out)
    for p in ("q3", "annual"):
        v = [c for c in companies if c["period"] == p]
        print(
            p,
            len(v),
            {
                fld: sum(c[fld] is not None for c in v)
                for fld in (
                    "consolidated",
                    "residual",
                    "common",
                    "gross_margin",
                    "gross_residual",
                    "operating_margin",
                    "ocf",
                    "fcf",
                    "cash_gap_pct",
                    "interest_cover",
                    "current_ratio",
                    "debt",
                    "due",
                    "balance_residual",
                )
            },
        )
        print(Counter(f for c in v for f in c["screens"].split()))
        print(Counter(c["debt_status"] for c in v))
    print([a for a in groups if a["impacted"]])


if __name__ == "__main__":
    run()
