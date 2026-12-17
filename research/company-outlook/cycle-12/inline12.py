"""Narrow, independent match from original filed inline USD facts to the known US replay."""

import collections
import gzip
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from decimal import Decimal, InvalidOperation
from xml.etree import ElementTree as ET

from checkpoint12 import OLD, D, read, sha, write
from originals12 import CACHE, R

REV = (
    "Revenues",
    "RevenueFromContractWithCustomerExcludingAssessedTax",
    "SalesRevenueNet",
    "RevenueFromContractWithCustomerIncludingAssessedTax",
)
NET = "NetIncomeLoss"
NCI = "NetIncomeLossAttributableToNoncontrollingInterest"
CFO = "NetCashProvidedByUsedInOperatingActivities"
PPE = "PaymentsToAcquirePropertyPlantAndEquipment"
PROD = "PaymentsToAcquireProductiveAssets"
RPO = "RevenueRemainingPerformanceObligation"
WANTED = {
    *REV,
    NET,
    NCI,
    "ProfitLoss",
    "NetIncomeLossAvailableToCommonStockholdersBasic",
    CFO,
    PPE,
    PROD,
    RPO,
    "AssetsCurrent",
    "LiabilitiesCurrent",
    "LongTermDebt",
    "LongTermDebtCurrent",
    "LongTermDebtNoncurrent",
    "GrossProfit",
    "OperatingIncomeLoss",
    "PaymentsToAcquireBusinessesNetOfCashAcquired",
    "ProceedsFromDivestitureOfBusinesses",
    "IncomeLossFromDiscontinuedOperationsNetOfTax",
    "InterestExpenseNonoperating",
    "AssetImpairmentCharges",
    "RestructuringCharges",
    "CashAndCashEquivalentsAtCarryingValue",
    "LongTermDebtMaturitiesRepaymentsOfPrincipalInNextTwelveMonths",
}


def value(f):
    if f.get("{http://www.w3.org/2001/XMLSchema-instance}nil") in ("true", "1"):
        return
    fmt = f.get("format", "").split(":")[-1].lower()
    s = "".join(f.itertext()).strip().replace(",", "")
    if fmt in ("fixed-zero", "zerodash"):
        s = "0"
    elif fmt not in ("num-dot-decimal", "numdotdecimal", ""):
        return
    if f.get("sign", "") not in ("", "-") or not re.fullmatch(r"(?:\d+(?:\.\d*)?|\.\d+)", s):
        return
    try:
        scale = int(f.get("scale", "0"))
        if abs(scale) > 12:
            return
        n = Decimal(f.get("sign", "") + s).scaleb(scale)
        if n.is_finite() and n == int(n):
            return int(n)
    except (ValueError, InvalidOperation):
        return


def parse(raw, k, spans):
    x = ET.fromstring(re.sub(rb"<(script|noscript)\b.*?</\1>", b"", raw, flags=re.S | re.I))
    units = {
        u.get("id")
        for u in x.findall(".//{*}unit")
        if len(u) == 1 and u.findtext("{*}measure") == "iso4217:USD"
    }
    ctx = {}
    for c in x.findall(".//{*}context"):
        if any(c.find(".//{*}" + t) is not None for t in ["segment", "scenario"]):
            continue
        span = (
            c.findtext(".//{*}startDate", ""),
            c.findtext(".//{*}endDate") or c.findtext(".//{*}instant"),
        )
        if span not in spans or c.findtext(".//{*}identifier", "").zfill(10) != k:
            continue
        if c.get("id") in ctx:
            raise ValueError("duplicate_context")
        ctx[c.get("id")] = spans[span]
    facts = collections.defaultdict(set)
    for f in x.findall(".//{*}nonFraction"):
        tag = f.get("name", "")
        if not tag.startswith("us-gaap:") or tag[8:] not in WANTED:
            continue
        key = ctx.get(f.get("contextRef"))
        if key is None or f.get("unitRef") not in units:
            continue
        v = value(f)
        if v is not None:
            facts[key, tag[8:]].add(v)
    return facts


def one(job):
    r, mode, src = job
    annual = mode == "annual"
    year = int(r["year"]) - int(annual)
    ending = "12-31" if annual else "09-30"
    span = {
        (
            r[["start", "priorStart"][i]] if annual else f"{year - i}-07-01",
            f"{year - i}-{ending}",
        ): i
        for i in [0, 1]
    }
    span["", f"{year}-{ending}"] = 2
    if not annual:
        span[f"{year}-01-01", f"{year}-09-30"] = 3
    out = dict(
        mode=mode,
        year=r["year"],
        cik=r["cik"],
        name=r["name"],
        sic=r["sic"],
        accession=src["acc"],
        url=src["url"],
        sha256=src["sha256"],
    )
    assert src["cik"] == r["cik"] and src["year"] == r["year"]
    issues = []
    if src["status"] == "ok":
        raw = gzip.decompress(
            ((R / "f011-cycle11/annual" if annual else CACHE) / (src["acc"] + ".gz")).read_bytes()
        )
        assert sha(raw) == src["sha256"]
        try:
            facts = parse(raw, r["cik"], span)
        except (ET.ParseError, ValueError) as e:
            issues.append(type(e).__name__)
            facts = {}
    else:
        issues.append(src["status"])
        facts = {}

    def get(i, *tags):
        v = set().union(*(facts.get((i, t), set()) for t in tags))
        if len(v) == 1:
            return v.pop()

    def owner(i):
        return get(i, NET)

    sales, prior = get(0, *REV), get(1, *REV)
    ni, old = owner(0), owner(1)
    group, oldgroup = get(0, "ProfitLoss"), get(1, "ProfitLoss")
    nci = get(0, NCI)
    capex = get(0, PPE)
    if capex is None and (0, PPE) not in facts:
        capex = get(0, PROD)
    debt = get(2, "LongTermDebt")
    d1, d2 = get(2, "LongTermDebtCurrent"), get(2, "LongTermDebtNoncurrent")
    if None not in (d1, d2):
        if debt is not None and d1 + d2 != debt:
            issues.append("debt_conflict")
        if debt is None and (2, "LongTermDebt") not in facts:
            debt = d1 + d2
    vals = dict(sales=sales, prior=prior, ni=ni)
    if annual:
        vals.update(
            old=old,
            cfo=get(0, CFO),
            capex=capex,
            debt=debt,
            assets=get(2, "AssetsCurrent"),
            liabs=get(2, "LiabilitiesCurrent"),
        )
    for label, n in vals.items():
        z = r[label if annual else {"sales": "qs", "prior": "qp", "ni": "qn"}[label]]
        if n is None:
            issues.append("absent_or_conflicting_" + label)
        elif not z or n != Decimal(z):
            issues.append("mismatch_" + label)
    nonmatch = []
    for label, n in [("group" if annual else "qg", group)] + (
        [("oldgroup", oldgroup)] if annual else []
    ):
        if (Decimal(r[label]) if r[label] else None) != n:
            nonmatch.append(label)
    if None not in (ni, nci, group) and group - ni != nci:
        nonmatch.append("allocation")
    if annual and None not in (old, oldgroup, get(1, NCI)) and oldgroup - old != get(1, NCI):
        nonmatch.append("prior_allocation")
    out.update(
        **vals,
        group=group,
        oldgroup=oldgroup,
        nci=nci,
        gross=get(0, "GrossProfit"),
        gross_prior=get(1, "GrossProfit"),
        rpo=get(2, RPO),
        operating=get(0, "OperatingIncomeLoss"),
        impairment=get(0, "AssetImpairmentCharges"),
        restructuring=get(0, "RestructuringCharges"),
        cash=get(2, "CashAndCashEquivalentsAtCarryingValue"),
        due=get(2, "LongTermDebtMaturitiesRepaymentsOfPrincipalInNextTwelveMonths"),
        interest=get(0, "InterestExpenseNonoperating"),
        issues=" ".join(issues),
        scope=" ".join(nonmatch),
        matched=int(not issues),
        normalized_ok=int(not issues and not nonmatch),
    )
    return out


def run(mode):
    annual = mode == "annual"
    sources = {
        r["acc"]: r for r in read(OLD.parent / "documents.csv" if annual else D / "q3_sources.csv")
    }
    items = [
        (r, mode, sources[r["a" if annual else "q"]])
        for r in read(OLD.parent / "inputs.csv")
        if "2020" <= r["year"] <= "2025"
    ]
    with ProcessPoolExecutor(5) as pool:
        results = list(pool.map(one, items, chunksize=5))
    write(D / (mode + "_match.csv"), results)
    print(
        mode,
        len(results),
        sum(r["matched"] for r in results),
        collections.Counter(v for r in results for v in (r["issues"] + " " + r["scope"]).split()),
    )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("assertions required")
    for mode in sys.argv[1:] or ["annual", "quarter"]:
        run(mode)
