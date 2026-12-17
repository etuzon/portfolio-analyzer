"""Independent original filing scanner. Local, signed SEC responses only."""

import csv
import io
import json
import re
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from decimal import Decimal as D
from functools import cache

from obtain import HERE, INBOX, P, actual, rows, source, verify

SALES = (
    "Revenues",
    "RevenueFromContractWithCustomerExcludingAssessedTax",
    "SalesRevenueNet",
    "RevenueFromContractWithCustomerIncludingAssessedTax",
)
BASE = {
    "NetIncomeLoss",
    "ProfitLoss",
    "NetIncomeLossAttributableToNoncontrollingInterest",
    "OperatingIncomeLoss",
    "IncomeLossFromContinuingOperations",
    "IncomeLossFromContinuingOperationsIncludingPortionAttributableToNoncontrollingInterest",
    "IncomeLossFromDiscontinuedOperationsNetOfTax",
    "NetCashProvidedByUsedInOperatingActivities",
    "PaymentsToAcquirePropertyPlantAndEquipment",
    "PaymentsToAcquireProductiveAssets",
    "InterestExpense",
    "InterestExpenseNonoperating",
    "PaymentsToAcquireBusinessesNetOfCashAcquired",
    "PaymentsToAcquireBusinessesGross",
    "ProceedsFromDivestitureOfBusinesses",
    "BusinessCombinationProFormaRevenueOfCombinedEntities",
    "RevenuesFromExternalCustomers",
    *SALES,
}
INSTANT = {
    "AssetsCurrent",
    "LiabilitiesCurrent",
    "LongTermDebtCurrent",
    "LongTermDebt",
    "LongTermDebtNoncurrent",
    "LongTermDebtAndCapitalLeaseObligations",
    "LongTermDebtAndCapitalLeaseObligationsCurrent",
    "LongTermDebtAndCapitalLeaseObligationsNoncurrent",
    "CashAndCashEquivalentsAtCarryingValue",
    "Assets",
    "PropertyPlantAndEquipmentNet",
    "ShortTermBorrowings",
    "LongTermDebtMaturitiesRepaymentsOfPrincipalInNextTwelveMonths",
    "DebtCurrent",
    "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents",
}
WIDE = re.compile(
    r"(?:NoncontrollingInterest|NonControllingInterest|ContinuingOperations|DiscontinuedOperations|Restructuring|Impairment|Revenues|RevenueFrom|AcquiredInProcess|Divestiture|BusinessCombination|InterestExpense|ForeignCurrencyTransaction|Merger)",
    re.IGNORECASE,
)
TEXT = {
    "acquired": r"\bacquired (?:all|substantially|the (?:assets|remaining|business|equity)|[0-9]{2,3}\s?%)|completed (?:its |the |our )?(?:acquisition|merger)|closed (?:the |its |our )?(?:acquisition|merger)",
    "disposal": r"\bdivestiture\b|completed (?:its |the |our )?sale|classified as held for sale|disposed of (?:substantially|its|our|the)",
    "spin": r"\bspin[ ]?-?[ ]?off\b|\bspun off\b",
    "deal": r"merger agreement|agreement and plan of merger|pending acquisition|pending merger|proposed merger|definitive agreement to (?:sell|acquire)",
    "control": r"controlled company|ultimate parent|controlling (?:stock|share)holder|majority[- ]owned by|is controlled by|common control",
    "restatement": r"(?:restat|revis)(?:ement|ion|ions) of (?:the |our )?(?:previously|prior)|correction of (?:an? |the )?(?:immaterial |material )?(?:prior |accounting )?error|material weakness|change in accounting principle",
    "organic": r"organic (?:growth|revenue|sales)|organic (?:net |sales )?(?:sales )?growth|constant[- ]currency",
    "fx": r"impact of (?:changes in )?(?:currency|foreign exchange|foreign currency)|(?:foreign currency|foreign exchange|currency) (?:translation|impact|headwinds|tailwinds|fluctuations|effect)",
    "revenue": r"(?:revenue recognition|recognition of revenue|principal (?:versus|or|vs\.?) agent|gross (?:versus|or|vs\.?) net)",
    "financing": r"going concern|refinanc(?:e|ing)|debt maturities|scheduled maturities|maturity of (?:our |the )?(?:credit|debt|loan)",
}


def save(file, records):
    records = list(records)
    if not records:
        raise ValueError(file)
    b = io.StringIO(newline="")
    w = csv.DictWriter(b, fieldnames=records[0].keys(), lineterminator="\n")
    w.writeheader()
    w.writerows(records)
    f = HERE / file
    data = b.getvalue().encode()
    if f.exists():
        assert f.read_bytes() == data, file
    else:
        f.write_bytes(data)
    print(len(records), file)


@cache
def recent(k):
    raw, _, _ = verify(
        INBOX / f"CIK{k}.json.gz", f"https://data.sec.gov/submissions/CIK{k}.json"
    )
    x = json.loads(raw)
    assert int(x["cik"]) == int(k)
    return x["filings"]["recent"]


def jobs(vintage):
    at = {
        (row["cik"], row["accession"]): row
        for row in rows(P / "finance/open-sources.csv")
    }
    if vintage == "current":
        for (k, acc), r in at.items():
            path = source(acc)
            if not path.exists():
                path = (
                    INBOX / "html" / (k + "-q" + str(int(r["end"][5:7]) // 3) + ".gz")
                )
            yield path, dict(r)
    elif vintage == "annual":
        originals = {
            r["cik"]: r
            for r in rows(P / "recruit/originals.csv")
            if r["period"] == "annual"
        }
        for s in ("", "international"):
            for f in rows(P / "recruit" / s / "filings.csv"):
                k = f["cik"]
                r = originals[k]
                b = recent(k)
                i = b["accessionNumber"].index(f["annual"])
                yield (
                    INBOX / "html" / (k + "-annual.gz"),
                    {
                        "panel": r["panel"],
                        "cik": k,
                        "name": f["name"],
                        "target": f["target"],
                        "accession": f["annual"],
                        "filed": f["annual_filed"],
                        "accepted": b["acceptanceDateTime"][i],
                        "end": f["annual_indexed"],
                        "indexed": f["annual_indexed"],
                        "url": f["annual_url"],
                        "retrieved_utc": r["retrieved_utc"],
                        "sha256": r["sha256"],
                    },
                )
    else:
        for r in actual():
            k, acc = r["cik"], r["original"]
            yield (
                source(acc),
                {
                    "panel": r["panel"],
                    "cik": k,
                    "name": at[k, r["comparison"]]["name"],
                    "target": r["target"],
                    "accession": acc,
                    "filed": r["filed"],
                    "accepted": r["accepted"],
                    "end": r["period_end"],
                    "indexed": r["period_end"],
                    "url": r["original_link"],
                },
            )


def scan(job):
    path, r = job
    k, acc = r["cik"], r["accession"]
    raw, stamp, h = verify(path, r["url"])
    if r.get("sha256"):
        assert h == r["sha256"] and r["retrieved_utc"] == stamp
    r.update(retrieved_utc=stamp, sha256=h)
    b = recent(k)
    i = b["accessionNumber"].index(acc)
    form = "10-K" if r["end"] == "2025-12-31" else "10-Q"
    assert b["form"][i] == form and b["reportDate"][i] == r["end"] == r["indexed"]
    assert (
        b["acceptanceDateTime"][i] == r["accepted"]
        and b["filingDate"][i] == r["filed"] <= "2026-12-13"
    )
    assert (
        r["url"]
        == f"https://www.sec.gov/Archives/edgar/data/{int(k)}/{acc.replace('-', '')}/{b['primaryDocument'][i]}"
    )
    assert r["accepted"] == min(
        stamp
        for j, stamp in enumerate(b["acceptanceDateTime"])
        if b["reportDate"][j] == r["end"] and b["form"][j] == form
    )
    doc = ET.fromstring(
        re.sub(
            rb"<(script|noscript)\b.*?</\1>", b"", raw, flags=re.IGNORECASE | re.DOTALL
        )
    )
    currency = {
        e.get("id")
        for e in doc.findall(".//{*}unit")
        if len(e) == 1 and e.findtext("{*}measure") == "iso4217:USD"
    }
    contexts = {}
    year, end = r["end"].split("-", 1)
    qstart = {"06-30": "04-01", "09-30": "07-01", "12-31": "01-01"}[end]
    for ctx in doc.findall(".//{*}context"):
        if (
            ctx.find(".//{*}scenario") is not None
            or ctx.find(".//{*}segment") is not None
        ):
            continue
        if int(ctx.findtext(".//{*}identifier")) != int(k):
            continue
        instant = ctx.findtext(".//{*}instant")
        if instant:
            if instant == r["end"]:
                contexts[ctx.get("id")] = ("", instant)
        else:
            start = ctx.findtext(".//{*}startDate")
            stop = ctx.findtext(".//{*}endDate")
            if stop in {
                y + "-" + end for y in (year, str(int(year) - 1))
            } and start in (
                stop[:5] + "01-01",
                stop[:5] + qstart,
            ):
                contexts[ctx.get("id")] = (start, stop)
    assert contexts and currency
    facts = []
    for f in doc.findall(".//{*}nonFraction"):
        ref = f.get("contextRef")
        if ref not in contexts or f.get("unitRef") not in currency:
            continue
        if f.get("{http://www.w3.org/2001/XMLSchema-instance}nil") in ("1", "true"):
            continue
        start, stop = contexts[ref]
        tag = f.get("name").removeprefix("us-gaap:")
        if not start and tag not in INSTANT:
            continue
        if start and tag == "PaymentsToAcquireProductiveAssets" and form != "10-K":
            continue
        if start and tag not in BASE and not (stop[:4] == year and WIDE.search(tag)):
            continue
        if (
            start
            and year == "2025"
            and tag not in (BASE | {"NetIncomeLossAvailableToCommonStockholdersBasic"})
        ):
            continue
        val = "".join(f.itertext()).replace(",", "").strip()
        fmt = (f.get("format") or "").split(":")[-1].lower()
        if fmt in ("zerodash", "fixed-zero"):
            val = "0"
        elif fmt not in ("", "num-dot-decimal", "numdotdecimal"):
            print("Unsupported", k, tag, fmt, val)
            continue
        usd = D((f.get("sign") or "") + val).scaleb(int(f.get("scale", 0)))
        assert usd.is_finite()
        facts.append(
            {
                "cik": k,
                "accession": acc,
                "start": start,
                "end": stop,
                "tag": tag,
                "usd": format(usd, "f"),
                "decimals": f.get("decimals"),
            }
        )
    assert facts, acc
    if year == "2026":
        body = " ".join(" ".join(doc.find("{*}body").itertext()).split())
        for key, expr in TEXT.items():
            r[key] = len(re.findall(expr, body, re.IGNORECASE))
    return r, facts


def collect(vintage):
    sources, facts = [], []
    with ProcessPoolExecutor(4) as pool:
        for src, table in pool.map(scan, jobs(vintage), chunksize=2):
            sources.append(src)
            facts.extend(table)
    save(vintage + "-sources.csv", sources)
    save(vintage + "-facts.csv", facts)


def tables(vintage):
    grouped = defaultdict(list)
    for f in rows(HERE / (vintage + "-facts.csv")):
        grouped[(f["accession"], f["start"], f["end"]), f["tag"]].append(
            (int(f["decimals"]) if f["decimals"] != "INF" else 20, D(f["usd"]))
        )
    out = defaultdict(dict)
    for (key, tag), dup in grouped.items():
        _dec, v = max(dup)
        if all(abs(v - old) * 2 <= D(10) ** (-dp) for dp, old in dup):
            out[key][tag] = v
        else:
            print("conflict", key, tag, dup)
    return out


if __name__ == "__main__":
    assert sys.argv[1] in ("current", "prior", "annual")
    collect(sys.argv[1])
