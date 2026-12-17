"""Reconcile all pending Cycle 10 members. No settlement or production imports."""

import csv
import re
from collections import Counter
from decimal import Decimal as D
from statistics import median

from extracts import BASE, HERE, SALES, P, rows, save, tables


def ratio(x, y, scale=1):
    return scale * x / y if x is not None and y is not None and y > 0 else None


def sign(g, m):
    if None in (g, m):
        return None
    if g > D("1.0000000001") and m > D(".5000000001"):
        return "positive"
    if g < D("-1.0000000001") and m < D("-.5000000001"):
        return "negative"
    return "neutral"


def gap(rows, field):
    a = [r[field] for r in rows]
    return a[0] - median(a[1:]) if None not in a else None


def nci_bridge(k, d):
    standard = "NetIncomeLossAttributableToNoncontrollingInterest"
    p, g = d["NetIncomeLoss"], d.get("ProfitLoss")
    if g is None:
        return None, "no_total", None, None
    if p == g:
        return d.get(standard), "same", None, None
    if k == "0001282224":
        assert g - p == 1
        return None, "statement_mismatch", None, 1
    if k == "0002024218":
        preferred = d["IncomeLossAttributableToNoncontrollingInterest"]
        assert (
            preferred == 1884000
            and d[standard] == 5745000
            and g - p == preferred + d[standard]
        )
        return d[standard], standard + " plus preferred", preferred, 0
    if k == "0000896622":
        tags = [
            "NetIncomeLossAttributableToNonredeemableNoncontrollingInterest",
            "NetIncomeLossAttributableToRedeemableNoncontrollingInterest",
        ]
    else:
        tags = [
            next(
                tag
                for tag in (
                    standard,
                    "NetIncomeLossAttributableToNonredeemableNoncontrollingInterest",
                    "NetIncomeLossAttributableToRedeemableNoncontrollingInterest",
                    "IncomeLossAttributableToNoncontrollingInterest",
                    "IncomeLossFromContinuingOperationsAttributableToNoncontrollingEntity",
                    "tko:NetIncomeLossAttributableToNoncontrollingInterestExcludingAmountPriorToTransaction",
                )
                if tag in d
            )
        ]
    amount = sum(d[t] for t in tags)
    assert amount == g - p, (k, tags, amount, g - p)
    return amount, " ".join(tags), None, 0


def amount(d):
    matched = {d[tag] for tag in SALES if tag in d}
    assert len(matched) == 1 and matched.copy().pop() > 0
    return matched.pop()


def normalize(x):
    return {k: (format(v, "f") if isinstance(v, D) else v) for k, v in x.items()}


def audit():
    comp = {(r["cik"], r["part"]): r for r in rows(P / "recruit/comparatives.csv")}
    with (HERE / "notes.psv").open() as f:
        notes = {r["cik"].zfill(10): r for r in csv.DictReader(f, delimiter="|")}
    panel = {
        s: i
        for s, i in [
            ("core", "forward"),
            ("international", "forwardMix"),
            ("extension", "forwardExt"),
        ]
    }
    filings = {
        r["cik"]: r
        for s in panel
        for r in rows(P / "recruit" / ("" if s == "core" else s) / "filings.csv")
    }
    src = {r["accession"]: r for r in rows(HERE / "current-sources.csv")}
    t = tables("current")
    # Compare every retained value from the narrower Cycle 10 fact extraction.
    for r in rows(P / "finance/open-amounts.csv"):
        a = t[r["accession"], r["start"], r["end"]]
        b = t[r["accession"], "2025" + r["start"][4:], "2025" + r["end"][4:]]
        assert D(r["sales_usd"]) == amount(a) and D(r["prior_usd"]) == amount(b)
        for tag in BASE - set(SALES):
            if tag in r:
                assert a.get(tag) == (D(r[tag]) if r[tag] else None), (r["cik"], tag)
        assert r["prior_net"] == str(b.get("NetIncomeLoss", ""))
    members, groups = [], []
    for cohort, name in panel.items():
        for f in rows(P / (name + ".csv")):
            target = f["cik"]
            g = []
            for k in [target, *f["peers"].split()]:
                info = filings[k]
                assert info["target"] == target
                q2, q3 = info["q2"], info["q3"]
                a = t[q3, "2026-07-01", "2026-09-30"]
                b = t[q3, "2025-07-01", "2025-09-30"]
                c = t[q3, "2026-01-01", "2026-09-30"]
                d = t[q3, "", "2026-09-30"]
                sales, prior_sales = amount(a), amount(b)
                income, profit = a["NetIncomeLoss"], a.get("ProfitLoss")
                nci, nci_basis, preferred, residual = nci_bridge(k, a)
                old = comp[k, "third"]
                assert prior_sales == D(old["comparative_sales"])
                earlier = D(old["original_sales"]) if old["original_sales"] else None
                earlier_growth = (
                    ratio(sales - earlier, earlier, 100) if earlier else None
                )
                margin = ratio(income, sales, 100)
                group_margin = ratio(profit, sales, 100)
                partial_margin = group_margin if group_margin is not None else margin
                growth = ratio(sales - prior_sales, prior_sales, 100)
                continuing = a.get("IncomeLossFromContinuingOperations")
                continuing_margin = ratio(continuing, sales, 100)
                cash9 = c.get("NetCashProvidedByUsedInOperatingActivities")
                cash_gap = (
                    ratio(cash9 - c["ProfitLoss"], amount(c), 100)
                    if cash9 is not None and "ProfitLoss" in c
                    else None
                )
                interest = c.get("InterestExpenseNonoperating")
                cover = ratio(c.get("OperatingIncomeLoss"), interest)
                ca, cl = d.get("AssetsCurrent"), d.get("LiabilitiesCurrent")
                current = ratio(ca, cl) if ca is not None and ca >= 0 else None
                dc, dn, dt = (
                    d.get("LongTermDebtCurrent"),
                    d.get("LongTermDebtNoncurrent"),
                    d.get("LongTermDebt"),
                )
                joined = dc + dn if dc is not None and dn is not None else None
                debt = dt if dt is not None else joined
                inconsistent = dt is not None and joined is not None and dt != joined
                if inconsistent or (debt is not None and debt < 0):
                    debt = None
                due = d.get(
                    "LongTermDebtMaturitiesRepaymentsOfPrincipalInNextTwelveMonths"
                )
                liquid = d.get("CashAndCashEquivalentsAtCarryingValue")
                low_cash = due is not None and liquid is not None and due > liquid

                def bridge(year, q2=q2, q3=q3):
                    h = amount(t[q2, year + "-01-01", year + "-06-30"])
                    j = amount(t[q3, year + "-07-01", year + "-09-30"])
                    n = amount(t[q3, year + "-01-01", year + "-09-30"])
                    return h + j - n, abs(h + j - n) > n / 1000

                delta25, break25 = bridge("2025")
                delta26, break26 = bridge("2026")
                flags = []
                comparatives = [old, comp[k, "second"]]
                if any(
                    z["income_check"] != "equal" or z["sales_check"] != "equal"
                    for z in comparatives
                ):
                    assert k in notes
                    flags.append("comparative")
                if any(
                    "unresolved" in (z["income_check"], z["sales_check"])
                    for z in comparatives
                ):
                    flags.append("missing_prior")
                if profit is None:
                    flags.append("missing_group")
                elif profit != income:
                    flags.append("attribution")
                if break25 or break26:
                    flags.append("sale_break")
                deal = c.get("PaymentsToAcquireBusinessesNetOfCashAcquired")
                gross = c.get("PaymentsToAcquireBusinessesGross")
                divest = c.get("ProceedsFromDivestitureOfBusinesses")
                if any(v is not None and v != 0 for v in [deal, gross]) or int(
                    src[q3]["acquired"]
                ):
                    flags.append("acquisition")
                if (
                    (divest is not None and divest != 0)
                    or int(src[q3]["disposal"])
                    or int(src[q3]["spin"])
                ):
                    flags.append("disposal")
                if any(
                    any(
                        row.get(tag) not in [None, 0]
                        for tag in (
                            "IncomeLossFromDiscontinuedOperationsNetOfTax",
                            "IncomeLossFromDiscontinuedOperationsNetOfTaxAttributableToReportingEntity",
                        )
                    )
                    for row in (a, c, b)
                ):
                    flags.append("discontinued")
                charges = sorted(
                    tag
                    for tag, v in c.items()
                    if v
                    and re.search(
                        "RestructuringCharges|Impairment(Loss|Charges)|GoodwillAndIntangibleAssetImpairment|ImpairmentOf(LongLived|Intangible)",
                        tag,
                    )
                )
                if charges:
                    flags.append("charges")
                if int(src[q3]["fx"]):
                    flags.append("fx")
                if (
                    low_cash
                    or inconsistent
                    or (current is not None and current < 1)
                    or (cover is not None and cover < 1)
                ):
                    flags.append("credit")
                if min(prior_sales, sales) < 1000000:
                    flags.append("small")
                if abs(margin) > 100 or abs(growth) > 100:
                    flags.append("scale")
                if int(src[q3]["control"]) or int(src[q3]["deal"]):
                    flags.append("control")
                memo = notes.get(k, {})
                g.append(
                    {
                        "target": target,
                        "cik": k,
                        "name": info["name"],
                        "role": info["role"],
                        "sales": sales,
                        "prior_sales": prior_sales,
                        "earlier_sales": earlier,
                        "income": income,
                        "profit_loss": profit,
                        "nci": nci,
                        "margin": margin,
                        "group_margin": group_margin,
                        "growth": growth,
                        "earlier_growth": earlier_growth,
                        "cash9": cash9,
                        "current_ratio": current,
                        "debt": debt,
                        "interest9": interest,
                        "q2_url": info["q2_url"],
                        "q3_url": info["q3_url"],
                        "prior_url": old["original_link"],
                        "flags": " ".join(flags),
                        "note_en": memo.get("note_en"),
                        "note_he": memo.get("note_he"),
                        "partial_margin": partial_margin,
                        "nci_basis": nci_basis,
                        "preferred": preferred,
                        "unexplained": residual,
                        "continuing": continuing,
                        "continuing_margin": continuing_margin,
                        "partial_continuing_margin": margin
                        if continuing is None
                        else continuing_margin,
                        "annual_sales": D(info["revenue"]),
                        "annual_url": info["annual_url"],
                        "q2": q2,
                        "q3": q3,
                        "sales9": amount(c),
                        "income9": c["NetIncomeLoss"],
                        "group9": c.get("ProfitLoss"),
                        "cash_gap9": cash_gap,
                        "operating9": c.get("OperatingIncomeLoss"),
                        "cover9": cover,
                        "current_assets": ca,
                        "current_liabilities": cl,
                        "debt_total_tag": dt,
                        "debt_current": dc,
                        "debt_noncurrent": dn,
                        "debt_sum": joined,
                        "debt_conflict": int(inconsistent),
                        "next_maturity_tag": due,
                        "cash": liquid,
                        "maturity_tag_above_cash": int(low_cash),
                        "capex9": c.get("PaymentsToAcquirePropertyPlantAndEquipment"),
                        "ppe": d.get("PropertyPlantAndEquipmentNet"),
                        "assets": d.get("Assets"),
                        "acquisitions_net9": deal,
                        "acquisitions_gross9": gross,
                        "disposals9": divest,
                        "charges9": " ".join(charges),
                        "sales_delta25": delta25,
                        "sales_delta26": delta26,
                        "accounting_text": src[q3]["restatement"],
                        "product_bridge_text": src[q3]["organic"],
                        "spin_text": src[q3]["spin"],
                    }
                )
            members.extend(g)
            growth = gap(g, "growth")
            margin = gap(g, "margin")
            assert abs(D(f["input_g3"]) - growth) < D("1e-8") and abs(
                D(f["input_m3"]) - margin
            ) < D("1e-8")
            assert sign(growth, margin) == f["third"] and f["status"] == "pending"
            partial = gap(g, "partial_margin")
            earlier = gap(g, "earlier_growth")
            cont = gap(g, "partial_continuing_margin")
            annual = [r["annual_sales"] for r in g]
            flags = set(" ".join(r["flags"] for r in g).split())
            if max(annual) / min(annual) > 10:
                flags.add("scale")
            if f["third"] != f["nine"]:
                flags.add("conflict")
            groups.append(
                {
                    "target": target,
                    "panel": cohort,
                    "name": f["name"],
                    "sic": f["sic"],
                    "peers": f["peers"],
                    "third": f["third"],
                    "partial_third": sign(growth, partial),
                    "strict_third": sign(growth, gap(g, "group_margin")),
                    "earlier_third": sign(earlier, margin),
                    "original_margin_gap": margin,
                    "partial_margin_gap": partial,
                    "original_growth_gap": growth,
                    "earlier_growth_gap": earlier,
                    "flags": " ".join(sorted(flags)),
                    "partial_continuing_third": sign(growth, cont),
                    "partial_continuing_margin_gap": cont,
                    "sales_ratio": max(annual) / min(annual),
                    "nine": f["nine"],
                    "v6": f["v6"],
                    "accel": f["accel"],
                    "original_risks": f["risks"],
                }
            )
    assert len(members) == 231 == len({a["cik"] for a in members}) and len(groups) == 77
    counts = Counter(k for r in groups for k in r["flags"].split())
    assert counts["comparative"] == 22 and counts["attribution"] == 46
    for x in [
        "partial_third",
        "strict_third",
        "earlier_third",
        "partial_continuing_third",
    ]:
        print(
            x,
            sum(bool(r[x]) for r in groups),
            [r["name"] for r in groups if r[x] and r[x] != r["third"]],
        )
    print(counts)
    print(Counter(k for r in members for k in r["flags"].split()))
    save("groups.csv", map(normalize, groups))
    save("members.csv", map(normalize, members))


if __name__ == "__main__":
    audit()
