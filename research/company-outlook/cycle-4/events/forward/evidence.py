"""Normalize historical and live-date earnings releases with no target-period results."""

import re
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(1, str(Path(__file__).resolve().parents[1]))
from normalize import guidance, statement
from sources import day, raw, read, save, words

from collect import ROOT, snapshot


def normalized(symbol, stamp, text):
    d = day(stamp)
    assert re.search(rf"(?:{d:%B}|{d:%b}\.?|Sept\.?) 0?{d.day}, {d.year}", text[:2800], re.IGNORECASE)
    if symbol == "DOCU" and stamp >= "2026-06-04":
        # DocuSign's current release uses "Revenue" in both tables.
        assert "YoY Midpoint Change Revenue [1]" in text
        target, lo, hi = guidance(
            symbol, text.replace("YoY Midpoint Change Revenue [1]", "YoY Midpoint Change Total revenue [1]")
        )
        fmt = r"\(in thousands, except per share data\) 2026 2025 (?:2026 2025 )?Revenue \$ ([\d,]+) \$ ([\d,]+)"
        ((current, prior),) = re.findall(fmt, text, re.IGNORECASE)
        sales, old = (int(v.replace(",", "")) * 1000 for v in [current, prior])
    else:
        target, lo, hi = guidance(symbol, text)
        sales, old = statement(symbol, text)
    assert 0 < lo <= hi and min(sales, old) > 0
    return {"target": target, "low_usd": int(lo), "high_usd": int(hi), "sales_usd": sales, "prior_usd": old}


def extract(cache, out):
    filings = {r["accession"]: r for r in read(out / "filings.csv")}
    results = []
    for r in read(out / "exhibits.csv"):
        acc, symbol, stamp = r["accession"], r["symbol"], r["filed"]
        f = filings[acc]
        assert (f["symbol"], f["filed"]) == (symbol, stamp) and f["form"] == "8-K"
        cover, meta = raw(cache, symbol + stamp + ".8k", f["cover"])
        assert meta["sha256"] == r["cover_sha256"] and r["url"].rsplit("/", 1)[-1] in cover.decode()
        exhibit, meta = raw(cache, symbol + stamp + ".ex", r["url"])
        assert r["sha256"] == meta["sha256"]
        text = words(exhibit)
        if stamp >= "2026-11-01":
            if symbol == "ADBE":
                assert "FY2026 ended Nov. 27, 2026" in text
                assert "53-week fiscal year, with the additional week occurring in Q1." in text
                assert "approximately $520 million to Q1" in text
            else:
                assert "fiscal quarter ended October 31, 2026" in text
        results.append(
            dict(
                symbol=symbol, cik=f["cik"], released=stamp, accession=acc, **normalized(symbol, stamp, text)
            )
        )
    assert len(results) == len(filings) == 18
    save(out / "releases.csv", results)
    (zoom,) = (row for row in read(out / "periodic.csv") if row["accession"] == "0001585521-26-000173")
    doc, receipt = raw(cache, "ZM2026-11-24.10q", zoom["cover"])
    assert "refer to the fiscal year ending January 31, 2027." in words(doc)
    save(
        out / "quarter.csv",
        [dict(symbol="ZM", accession=zoom["accession"], target="FY2027Q4", end="2027-01-31", **receipt)],
    )


def audit(cache):
    with TemporaryDirectory() as folder:
        out = Path(folder)
        snapshot(cache, out)
        extract(cache, out)
        wanted = ROOT / "inputs"
        assert {f.name for f in out.glob("*.csv")} == {f.name for f in wanted.glob("*.csv")}
        for f in out.glob("*.csv"):

            def stable(rows):
                return [{k: v for k, v in r.items() if k not in ("utc", "cover_utc")} for r in rows]

            assert stable(read(f)) == stable(read(wanted / f.name)), f.name
        print("Forward SEC evidence reproduced from the dated archive.")


if __name__ == "__main__":
    cache = Path(sys.argv[1])
    if sys.argv[2:] == ["--extract"] and not (ROOT / "forecasts.sha256").exists():
        extract(cache, ROOT / "inputs")
    else:
        audit(cache)
