"""Independent SEC reconstruction, one issuer at a time. Use only dated local receipts."""

from audit import *
from concurrent.futures import ProcessPoolExecutor
from itertools import chain

TAGS = {
    "operating": "OperatingIncomeLoss",
    "net": "NetIncomeLoss",
    "cash": "NetCashProvidedByUsedInOperatingActivities",
    "interest": "InterestExpenseNonoperating",
    "assets": "AssetsCurrent",
    "liabs": "LiabilitiesCurrent",
}
SALES = {
    "SalesRevenueNet",
    "RevenueFromContractWithCustomerExcludingAssessedTax",
    "Revenues",
}
TAX = "RevenueFromContractWithCustomerIncludingAssessedTax"
MONTH = {"FY": "12-31", "Q1": "03-31", "Q3": "09-30"}


def extract(job):
    (sample, c), entries, rec = job
    docs = {}
    for r in rec:
        assert c in r["url"] and r["retrieved"][:10] <= "2026-12-13"
        x = json.loads(archive(r["path"], r["sha256"]), parse_float=Decimal)
        if "cik" in x:
            assert int(x["cik"]) == int(c)
        docs[r["url"]] = x
    # Company Facts and submissions have identical basenames, keying by URL is essential.
    return check((sample, c), entries, docs)


def check(key, entries, docs):
    s, c = key
    facts = docs.pop("https://data.sec.gov/api/xbrl/companyfacts/CIK" + c + ".json")[
        "facts"
    ].get("us-gaap", {})
    main = docs.pop("https://data.sec.gov/submissions/CIK" + c + ".json")["filings"]
    gaps = [
        t
        for t in main["files"]
        if "https://data.sec.gov/submissions/" + t["name"] not in docs
    ]
    original = defaultdict(list)
    for hist in [main["recent"], *docs.values()]:
        for i, f in enumerate(hist["form"]):
            if f in ("10-Q", "10-K"):
                original[(f, hist["reportDate"][i])].append(
                    tuple(
                        hist[k][i]
                        for k in (
                            "filingDate",
                            "acceptanceDateTime",
                            "accessionNumber",
                            "primaryDocument",
                        )
                    )
                )
    expect = defaultdict(lambda: defaultdict(set))
    for concept in {*TAGS.values(), *SALES, TAX}:
        for unit, vals in facts.get(concept, {}).get("units", {}).items():
            if unit.upper() != "USD":
                continue
            for item in vals:
                val = item["val"]
                assert type(val) in (int, Decimal) and Decimal(val).is_finite()
                k = tuple(
                    item.get(n) for n in ("form", "fp", "filed", "accn", "start", "end")
                )
                expect[k][concept].add(val)
    tally = Counter()
    for r in entries:
        y = int(r["year"])
        p = r["period"]
        end = f"{y}-{MONTH[p]}"
        cut = f"{y + (p == 'FY')}-" + ("12-12" if p == "Q3" else "06-30")
        form = "10-K" if p == "FY" else "10-Q"
        same(r, form=form, end=end, cut=cut)
        suitable = [row for row in original[form, end] if end < row[0] <= cut]
        if any(g["filingFrom"] <= cut and g["filingTo"] > end for g in gaps):
            same(r, problem="history")
        elif not suitable:
            same(r, problem="missing_filing")
        else:
            filed, accept, acc, name = min(suitable)
            stamp = datetime.fromisoformat(accept)
            ok = stamp.tzinfo and end < stamp.astimezone(UTC).date().isoformat() <= cut
            same(
                r,
                problem="" if ok else "period",
                filed=filed,
                accepted=accept,
                acc=acc,
                url=f"https://www.sec.gov/Archives/edgar/data/{int(c)}/{acc.replace('-', '')}/{name}",
            )
            if accept[:10] > filed:
                tally["acceptance UTC day after filing date"] += 1
            if len(suitable) > 1:
                tally["multiple originals"] += 1
        tally[r["problem"] or "usable"] += 1
        for j, pre in enumerate(["", "prev_"]):
            for name in [*TAGS, "sales", "ytd"]:
                start = f"{y - j}-01-01"
                if name in ("assets", "liabs"):
                    start = None
                elif p == "Q3" and name in ("operating", "net", "sales"):
                    start = f"{y - j}-07-01"
                values = (
                    {}
                    if r["problem"]
                    else expect[form, p, filed, acc, start, f"{y - j}-{MONTH[p]}"]
                )
                if name in TAGS:
                    found = values.get(TAGS[name], set())
                else:
                    same(
                        r,
                        **{
                            pre + name + "_tags": " ".join(
                                sorted(SALES.intersection(values))
                            )
                        },
                    )
                    found = set(
                        chain.from_iterable(
                            values.get(tag, ()) for tag in SALES | {TAX}
                        )
                    )
                if len(found) == 1:
                    assert Decimal(r[pre + name]) == next(iter(found)), (
                        key,
                        y,
                        p,
                        pre,
                        name,
                    )
                    tally["amounts"] += 1
                else:
                    assert r[pre + name] == ("conflict" if found else "")
                    tally["conflicts" if found else "blank"] += 1
    return tally


def main():
    src = defaultdict(list)
    data = defaultdict(list)
    for t in rows("receipts.csv"):
        src[t["sample"], t["cik"]].append(t)
    for t in rows("amounts.csv"):
        data[t["sample"], t["cik"]].append(t)
    needed = set()
    for r in rows("population.csv"):
        y = int(r["year"])
        dates = [("Q1", y), ("Q3", y), ("FY", y - 1)]
        if y < 2026:
            dates.append(("Q1", y + 1))
        if y < 2025:
            dates.append(("FY", y + 1))
        needed.update(
            (r["sample"], r["cik"], p, str(j - offset))
            for p, j in dates
            for offset in (0, 1)
        )
    assert needed == set(index("amounts.csv", "sample", "cik", "period", "year"))
    assert set(src) == set(data)
    jobs = [(k, data[k], src[k]) for k in src]
    with ProcessPoolExecutor(5) as ex:
        tally = sum(ex.map(extract, jobs, chunksize=3), Counter())
    print(
        "Rebuilt",
        len(needed),
        "filing opportunities from",
        sum(map(len, src.values())),
        "receipts",
        dict(tally),
    )


if __name__ == "__main__":
    main()
