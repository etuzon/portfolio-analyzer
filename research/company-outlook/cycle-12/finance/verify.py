"""Read-only, research-only financial evidence processor for archived USD 10-Qs."""

import gzip
import json
import re
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from decimal import Decimal as Q
from hashlib import sha256
from xml.etree import ElementTree as X

from supplement import OBS, B, F, R, require, rows, write

SALES = (
    "Revenues",
    "RevenueFromContractWithCustomerExcludingAssessedTax",
    "SalesRevenueNet",
    "RevenueFromContractWithCustomerIncludingAssessedTax",
)
NCI = "NetIncomeLossAttributableToNoncontrollingInterest"
PARENT = "NetIncomeLoss"
GROUP = "ProfitLoss"
OCF = "NetCashProvidedByUsedInOperatingActivities"
PPE = "PaymentsToAcquirePropertyPlantAndEquipment"
MAT = "LongTermDebtMaturitiesRepaymentsOfPrincipalInNextTwelveMonths"
CASH = "CashAndCashEquivalentsAtCarryingValue"
DISC = "IncomeLossFromDiscontinuedOperationsNetOfTax"
NI = "NetIncomeLossAvailableToCommonStockholdersBasic"
ALLOCS = [
    "NetIncomeLossAttributableToNonredeemableNoncontrollingInterest",
    "NetIncomeLossAttributableToRedeemableNoncontrollingInterest",
    "IncomeLossAttributableToNoncontrollingInterest",
    "IncomeLossFromContinuingOperationsAttributableToNoncontrollingEntity",
    "tko:NetIncomeLossAttributableToNoncontrollingInterestExcludingAmountPriorToTransaction",
]
FIELDS = {
    *SALES,
    PARENT,
    GROUP,
    NI,
    NCI,
    *ALLOCS,
    OCF,
    PPE,
    "PaymentsToAcquireProductiveAssets",
    "PaymentsToDevelopSoftware",
    "PaymentsToAcquireIntangibleAssets",
    "PaymentsToAcquireBusinessesNetOfCashAcquired",
    "PaymentsToAcquireBusinessesGross",
    "ProceedsFromDivestitureOfBusinesses",
    "InterestExpenseNonoperating",
    "InterestExpense",
    "OperatingIncomeLoss",
    "IncomeLossFromContinuingOperations",
    DISC,
    "IncomeLossFromDiscontinuedOperationsNetOfTaxAttributableToReportingEntity",
    "IncomeLossFromDiscontinuedOperationsNetOfTaxIncludingPortionAttributableToNoncontrollingInterest",
    "IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest",
    "IncomeTaxExpenseBenefit",
    "GrossProfit",
    "CostOfRevenue",
    "CostOfGoodsAndServicesSold",
}
BALANCE = {
    "Assets",
    "AssetsCurrent",
    "LiabilitiesCurrent",
    "LongTermDebt",
    "LongTermDebtCurrent",
    "LongTermDebtNoncurrent",
    "ShortTermBorrowings",
    MAT,
    CASH,
    "LiabilitiesAndStockholdersEquity",
}
SCOPE = re.compile(
    "Impairment|Restructuring|DiscontinuedOperations|AcquiredInProcess", re.IGNORECASE
)
PROBES = {
    "deal": r"entered into (?:an? (?:definitive )?|the )?(?:agreement and plan of merger|merger agreement|definitive agreement to (?:sell|acquire))|pending (?:acquisition|merger)",
    "spin": r"\bspin[- ]?off\b|spun off",
    "fx": r"foreign currency (?:translation|exchange)|foreign exchange (?:impact|rates)|constant currency",
    "organic": r"organic (?:sales|revenue|growth)|constant.currency",
    "agent": r"principal (?:or|versus|vs\.?) agent|(?:as an? |as )agent\b|gross (?:versus|or) net",
    "concern": r"substantial doubt",
    "change": r"correction of (?:an? )?(?:(?:im)?material )?error|change in accounting principle|revision[s]? to previously issued",
    "control": r"\bcontrolled company\b|\bcontrolling (?:stock|share)holder|majority[- ]owned by|ultimate parent",
}
ENDS = {"06-30": "04-01", "09-30": "07-01"}
IX = "{http://www.xbrl.org/2013/inlineXBRL}"
XBRL = "{http://www.xbrl.org/2003/instance}"
DASHES = {"-", "—", "–", "−", "‐", "―", "‒"}


def number(value):
    if value in ("", None):
        return None
    require(type(value) in (str, Q, int), "numeric type")
    v = Q(value)
    require(v.is_finite(), "finite")
    return v


def div(x, y, scale=1):
    x, y = map(number, (x, y))
    if x is not None and y is not None and y > 0:
        return x * scale / y


def compare(val, expected, key):
    a, b = number(val), number(expected)
    require(a == b, (key, a, b))


def decode(f):
    v = "".join(f.itertext()).strip()
    fmt = f.get("format", "").split(":")[-1].lower()
    if fmt == "fixed-zero" and v.casefold() in ("no", "none", "nil"):
        return None
    if fmt in ("zerodash", "fixed-zero", "numdash"):
        if v not in DASHES:
            return None
        v = "0"
    elif fmt not in ("", "num-dot-decimal", "numdotdecimal"):
        return None
    require(
        re.fullmatch(r"(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)(?:\.[0-9]+)?", v),
        ("bad amount", v),
    )
    sign = f.get("sign", "")
    require(sign in ("-", ""), "bad sign")
    precision = f.attrib["decimals"]
    places = None if precision == "INF" else int(precision)
    parsed = number(sign + v.replace(",", ""))
    scale = int(f.get("scale", "0"))
    require(
        len(parsed.as_tuple().digits) <= 28
        and abs(scale) <= 28
        and (places is None or abs(places) <= 28),
        "unsupported precision",
    )
    return parsed.scaleb(scale), places


def collapse(facts):
    """Exact at finest precision. Coarser displays may differ by half their last unit."""
    if not facts:
        return None
    p = lambda d: 99 if d is None else d
    best = max(p(d) for _, d in facts)
    values = {v for v, d in facts if p(d) == best}
    require(len(values) == 1, "duplicate conflict")
    top = values.pop()
    require(
        all(
            v == top or (d is not None and abs(top - v) * 2 <= Q(10) ** (-d))
            for v, d in facts
        ),
        "rounding conflict",
    )
    return top


def parse(raw, cik, end):
    """Supported input is the original undimensioned inline financial statement."""
    require(end[5:] in ENDS, "period")
    doc = X.fromstring(
        re.sub(
            rb"<(script|noscript)\b.*?</\1>", b"", raw, flags=re.IGNORECASE | re.DOTALL
        )
    )
    usd = set()
    identifiers = set()
    for unit in doc.iter(XBRL + "unit"):
        key = unit.attrib["id"]
        require(key not in identifiers, "duplicate ID")
        identifiers.add(key)
        if len(unit) == 1 and unit.findtext(XBRL + "measure") == "iso4217:USD":
            usd.add(key)
    contexts = {}
    valid_ends = {end, str(int(end[:4]) - 1) + end[4:]}
    for context in doc.iter(XBRL + "context"):
        ref = context.attrib["id"]
        require(ref not in identifiers, "duplicate ID")
        identifiers.add(ref)
        if any(
            context.find(".//" + XBRL + x) is not None for x in ("segment", "scenario")
        ):
            continue
        if int(context.findtext(".//" + XBRL + "identifier")) != int(cik):
            continue
        period = context.find(XBRL + "period")
        instant = period.findtext(XBRL + "instant")
        if instant:
            if instant == end:
                contexts[ref] = ("", instant)
            continue
        a, b = (period.findtext(XBRL + i) for i in ("startDate", "endDate"))
        if b in valid_ends and a in (b[:5] + "01-01", b[:5] + ENDS[end[5:]]):
            contexts[ref] = (a, b)
    require(usd and contexts, "unit or context")
    evidence = defaultdict(list)
    unsupported = set()
    for fact in doc.iter(IX + "nonFraction"):
        key = fact.get("contextRef")
        if key not in contexts or fact.get("unitRef") not in usd:
            continue
        if fact.get("{http://www.w3.org/2001/XMLSchema-instance}nil") in ("1", "true"):
            continue
        a, b = contexts[key]
        tag = fact.attrib["name"].removeprefix("us-gaap:")
        if tag not in (FIELDS if a else BALANCE) and not (a and SCOPE.search(tag)):
            continue
        v = decode(fact)
        if v is None:
            unsupported.add((a, b, tag))
            continue
        evidence[a, b, tag].append(v)
    out = defaultdict(dict)
    conflicts = set()
    for (a, b, t), vs in evidence.items():
        try:
            if (a, b, t) in unsupported:
                continue
            out[a, b][t] = collapse(vs)
        except ValueError:
            conflicts.add((a, b, t))
    require(len(out) > 0, "no supported facts")
    return dict(out), unsupported, conflicts, sum(map(len, evidence.values())), doc


def source(row):
    k = row["cik"]
    acc = row["accession"]
    alt = row.get("source") == "statements"
    if alt:
        file = R / "f011-cycle11-forward/statements" / f"{k}.gz"
        history = R / "f011-cycle11-forward/submissions" / f"{k}.gz"
        end = "2026-09-30"
    else:
        end = row["end"]
        tail = "q3" if end.endswith("09-30") else "q2"
        file = R / "f011-cycle10-recruit/html" / f"{k}-{tail}.gz"
        for base in ("f011-cycle10-finance", "f011-cycle11-finance"):
            p = R / base / (acc + ".gz")
            if p.exists():
                file = p
                break
        history = None
    if history is None or not history.exists():
        history = R / "f011-cycle10-recruit" / f"CIK{k}.json.gz"
    raw = gzip.decompress(file.read_bytes())
    require(sha256(raw).hexdigest() == row["sha256"], "statement digest")
    index = gzip.decompress(history.read_bytes())
    receipt = history.with_suffix(
        ".txt" if history.parent.name == "submissions" else ".receipt"
    )
    _, url, h = receipt.read_text().split()
    require(
        url == f"https://data.sec.gov/submissions/CIK{k}.json"
        and sha256(index).hexdigest() == h,
        "history digest",
    )
    data = json.loads(index)
    require(int(data["cik"]) == int(k), "issuer")
    recent = data["filings"]["recent"]
    filings = [
        (recent["acceptanceDateTime"][i], i)
        for i, f in enumerate(recent["form"])
        if f == "10-Q" and recent["reportDate"][i] == end
    ]
    accepted, i = min(filings)
    filed = recent["filingDate"][i]
    require(
        end < filed <= OBS
        and end < accepted[:10] <= OBS
        and recent["accessionNumber"][i] == acc,
        "filing",
    )
    require(
        row["url"]
        == f"https://www.sec.gov/Archives/edgar/data/{int(k)}/{acc.replace('-', '')}/{recent['primaryDocument'][i]}",
        "url",
    )
    obj = {
        "cik": k,
        "accession": acc,
        "end": end,
        "filed": filed,
        "accepted": accepted,
        "retrieved_utc": row["retrieved_utc"],
        "url": row["url"],
        "sha256": row["sha256"],
    }
    return raw, obj


def check(row):
    raw, src = source(row)
    k, end = src["cik"], src["end"]
    facts, skip, conflicts, n, doc = parse(raw, k, end)
    src.update(facts=n, unsupported=len(skip), conflicts=len(conflicts))
    if end == "2026-09-30":
        body = " ".join(" ".join(doc.find("{*}body").itertext()).split())
        for name, pat in PROBES.items():
            src[name] = len(re.findall(pat, body, re.IGNORECASE))
    else:
        src.update({x: None for x in PROBES})
    issues = [
        {
            "accession": src["accession"],
            "cik": k,
            "start": a,
            "end": b,
            "tag": t,
            "issue": s,
        }
        for s, ls in [("unsupported", skip), ("conflict", conflicts)]
        for a, b, t in sorted(ls)
    ]
    return facts, src, issues


def run():
    jobs = (
        rows(F / "current-sources.csv")
        + rows(F / "prior-sources.csv")
        + rows(B / "originals.csv")
    )
    with ProcessPoolExecutor(4) as pool:
        result = list(pool.map(check, jobs, chunksize=3))
    sources = [s for _, s, _ in result]
    require(len({s["accession"] for s in sources}) == len(jobs) == 1132, "population")
    defects = [r for _, _, issues in result for r in issues]
    print(Counter((d["issue"], d["tag"]) for d in defects))
    write("statements.csv", sources)
    if defects:
        write("exceptions.csv", defects)
    facts = [
        {
            "accession": s["accession"],
            "start": a,
            "end": b,
            "tag": t,
            "usd": format(v, "f"),
        }
        for f, s, _ in result
        for (a, b), vs in sorted(f.items())
        for t, v in sorted(vs.items())
    ]
    write("evidence.csv", facts)


if __name__ == "__main__":
    run()
