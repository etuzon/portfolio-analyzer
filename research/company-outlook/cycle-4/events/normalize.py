"""Extract the reported quarter, matching quarter last year, and the next quarter's initial sales target."""

import re
import sys
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory

from sources import ROOT, collect, day, exhibits, raw, read, save, words

QUARTERS = ("first", "second", "third", "fourth")


def guidance(symbol, t):
    if symbol == "ADBE":
        fmt = (
            r"(first|second|third|fourth) quarter (?:fiscal year |FY)(\d{4}) targets[^:]{0,64}: "
            r"Total revenue (~?)\$([\d.]+) billion(?: to \$([\d.]+) billion)? "
        )
        ((q, y, approx, lo, hi),) = re.findall(fmt, t, re.IGNORECASE)
        assert bool(approx) != bool(hi)
        return f"FY{y}Q{QUARTERS.index(q.lower()) + 1}", Decimal(lo) * 10**9, Decimal(hi or lo) * 10**9
    if symbol == "DOCU":
        fmt = (
            r"(?:Quarter ending |Three Months Ended )([a-z]+ \d+, \d{4}) "
            r"(?:\(in millions, except percentages\):|YoY Midpoint Change) "
            r"Total revenue (?:\[1\] )?\$(\d+) to \$(\d+) "
        )
        ((end, lo, hi),) = re.findall(fmt, t, re.IGNORECASE)
        assert re.search("in millions", t[t.index(end) - 120 : t.index(end) + 65], re.IGNORECASE)
        return datetime.strptime(end, "%B %d, %Y").date().isoformat(), int(lo) * 10**6, int(hi) * 10**6
    assert symbol == "ZM"
    fmt = (
        r"(first|second|third|fourth) Quarter Fiscal Year (\d{4}): Total revenue is expected to be "
        r"(between|approximately) \$([\d.]+) billion(?: and \$([\d.]+) billion)? "
    )
    ((q, y, kind, lo, hi),) = re.findall(fmt, t, re.IGNORECASE)
    assert bool(hi) == (kind == "between")
    return f"FY{y}Q{QUARTERS.index(q.lower()) + 1}", Decimal(lo) * 10**9, Decimal(hi or lo) * 10**9


def statement(symbol, t):
    fmt = r"Total revenue ([\d,]+) ([\d,]+) " if symbol != "ZM" else r"Revenue \$ ([\d,]+) \$ ([\d,]+) "
    match = re.search(fmt, t, re.IGNORECASE)
    assert match, "sales statement"
    units = re.findall(r"\b(millions|thousands)\b", t[match.start() - 640 : match.start()].lower())
    scale = 10**6 if symbol == "ADBE" else 10**3
    assert units and units[-1] == ("millions" if scale == 10**6 else "thousands"), units
    return [int(x.replace(",", "")) * scale for x in match.groups()]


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
            current, prior = statement(symbol, text)
            assert min(current, prior) > 0 and (not target or 0 < int(lo) <= int(hi))
            releases.append(
                {
                    "symbol": symbol,
                    "cik": r["cik"],
                    "released": stamp,
                    "accession": accession,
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
        for name in ("filings", "facts", "periodic", "sources", "exhibits", "releases"):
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
