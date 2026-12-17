"""Extract the reported quarter, matching quarter last year, and the next quarter's initial sales target."""

import re
import sys
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory

from sources import ROOT, collect, day, exhibits, raw, read, save, words

QUARTERS = ("first", "second", "third", "fourth")


def guidance(symbol, text):
    if symbol == "AMAT":
        table = re.findall(
            r"Q([1-4]) FY(\d{4}) \(In millions, [^)]*\) Total net revenue \$ ([\d,]+) \+/- \$ (\d+)",
            text, re.I,
        )
        if table:
            ((q, year, amount, width),) = table
            target = f"FY{year}Q{q}"
            center = int(amount.replace(",", "")) * 10**6
        else:
            ((q, year, amount, width),) = re.findall(
                r"Business Outlook In the (\w+) quarter of fiscal (\d{4}), Applied expects net "
                r"(?:sales|revenue) to be approximately \$([\d.]+) billion, plus or minus \$(\d+) million",
                text, re.I,
            )
            target = f"FY{year}Q{QUARTERS.index(q.lower()) + 1}"
            center = Decimal(amount) * 10**9
    elif symbol == "LRCX":
        ((end, amount, width),) = re.findall(
            r"For the quarter end(?:ed|ing) (\w+ \d+, \d{4}), Lam is providing the following guidance: "
            r"U.S. GAAP Reconciling Items Non-GAAP Revenue \$([\d.]+) Billion \+/- \$(\d+) Million",
            text, re.I,
        )
        target = datetime.strptime(end, "%B %d, %Y").date().isoformat()
        center = Decimal(amount) * 10**9
    else:
        assert symbol == "MU"
        ((q, year, amount, width),) = re.findall(
            r"FQ([1-4])-(\d{2}) GAAP (?:\(1\) )?Outlook Non-GAAP (?:\(2\) )?Outlook "
            r"Revenue \$([\d.]+) billion ± \$(\d+) million",
            text, re.I,
        )
        target = f"FY20{year}Q{q}"
        center = Decimal(amount) * 10**9
    radius = int(width) * 10**6
    return target, center - radius, center + radius


def statement(symbol, text):
    units, skip = ("thousands", 2) if symbol == "LRCX" else ("millions", 2 if symbol == "MU" else 1)
    sales = r"(?:Net )?(?:sales|revenue)"
    ((heading, amounts),) = re.findall(
        rf"STATEMENTS OF OPERATIONS (.{{1,330}}?) {sales} ((?:\$ [\d,]+ )+)",
        text, re.I,
    )
    assert units in heading.lower() and ("three months ended" in heading.lower() or "qtr" in heading.lower())
    dates = re.findall(r"\w+ \d+, \d{4}", heading)
    vals = [int(v.replace(",", "")) for v in re.findall(r"\$ ([\d,]+)", amounts)]
    assert len(vals) == len(dates)
    scale = 10**3 if units == "thousands" else 10**6
    return [
        (datetime.strptime(dates[i], "%B %d, %Y").date().isoformat(), vals[i] * scale)
        for i in (0, skip)
    ]


def extract(cache, out):
    sources = {r["accession"]: r for r in read(out / "exhibits.csv")}
    releases = []
    for r in read(out / "filings.csv"):
        symbol, stamp, accession = r["symbol"], r["filed"], r["accession"]
        ref = sources[accession]
        stem = symbol + stamp
        cover, meta = raw(cache, stem + ".8k", r["cover"])
        assert meta["sha256"] == ref["cover_sha256"] and ref["url"].rsplit("/", 1)[1] in cover.decode()
        exhibit, meta = raw(cache, stem + ".ex", ref["url"])
        assert meta["sha256"] == ref["sha256"]
        text = words(exhibit)
        d = day(stamp)
        dateline = rf"(?:{d:%B}|{d:%b}\.?|Sept\.?) 0?{d.day}, {d.year}"
        try:
            assert re.search(dateline, text[:2800], re.IGNORECASE), "release date"
            target, lo, hi = guidance(symbol, text) if d.year <= 2025 else ("", "", "")
            (end, current), (prior_end, prior) = statement(symbol, text)
            assert min(current, prior) > 0 and (not target or 0 < int(lo) <= int(hi))
            releases.append(
                {
                    "symbol": symbol,
                    "cik": r["cik"],
                    "released": stamp,
                    "accession": accession,
                    "quarter_end": end,
                    "prior_end": prior_end,
                    "sales_usd": current,
                    "prior_usd": prior,
                    "target": target,
                    "low_usd": int(lo) if target else "",
                    "high_usd": int(hi) if target else "",
                }
            )
        except (AssertionError, ValueError) as err:
            print(stem, "missing evidence:", err)
    assert len(releases) == len(sources) == 51
    save(out / "releases.csv", releases)


def audit(cache):
    with TemporaryDirectory() as temp:
        out = Path(temp)
        collect(cache, out)
        exhibits(cache, out)
        extract(cache, out)
        for name in ("filings", "facts", "periodic", "sources", "updates", "exhibits", "releases"):
            known = read(ROOT / f"inputs/{name}.csv")
            fresh = read(out / f"{name}.csv")

            def stable(row):
                return {k: v for k, v in row.items() if k not in ("utc", "cover_utc")}

            assert list(map(stable, fresh)) == list(map(stable, known)), name
        print("All issuer metadata, statement facts and original exhibit hashes verified")


if __name__ == "__main__":
    cache = Path(sys.argv[1])
    if sys.argv[2:] == ["--extract"]:
        if (ROOT / "predictions.sha256").exists():
            raise RuntimeError("The inputs are sealed. Omit --extract for a temporary replay.")
        extract(cache, ROOT / "inputs")
    else:
        audit(cache)
