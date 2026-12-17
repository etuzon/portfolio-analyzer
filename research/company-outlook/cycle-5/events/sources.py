"""Collect the original SEC submissions, company facts and dated earnings exhibits."""

import json
import re
import sys
from datetime import date
from pathlib import Path
from time import sleep

ROOT = Path(__file__).resolve().parent
sys.path.append(str(ROOT.parents[1] / "cycle-3/events"))
import exhibits as legacy
from extract import TAGS, raw as read_archive, read, save


def raw(cache, name, url):
    if not (cache / name).exists():
        sleep(0.15)
    return read_archive(cache, name, url)


CIKS = {"MU": 723125, "AMAT": 6951, "LRCX": 707549}
END = "2026-03-31"
CHECK = "2026-04-30"
day = date.fromisoformat
words = legacy.words


def collect(cache, out):
    receipts, filings, facts, index, updates = [], [], [], [], []
    for symbol, cik in CIKS.items():
        src = f"https://data.sec.gov/submissions/CIK{cik:010d}.json"
        blob, meta = raw(cache, symbol + ".sub", src)
        receipts.append(dict(symbol=symbol, **meta))
        sub = json.loads(blob)
        assert int(sub["cik"]) == cik and symbol in sub["tickers"]
        assert sub["exchanges"][sub["tickers"].index(symbol)] == "Nasdaq"
        entries = [sub["filings"]["recent"]]
        for other in sub["filings"]["files"]:
            if other["filingTo"] < "2020-06-01" or other["filingFrom"] > CHECK:
                continue
            name = other["name"]
            assert re.fullmatch(rf"CIK{cik:010d}-submissions-\d+\.json", name)
            blob, meta = raw(cache, name, f"https://data.sec.gov/submissions/{name}")
            receipts.append(dict(symbol=symbol, **meta))
            entries.append(json.loads(blob))
            assert len(entries[-1]["filingDate"]) == other["filingCount"]
        assert min(min(s["filingDate"]) for s in entries) < "2020-06-01"
        for section in entries:
            for i, filed in enumerate(section["filingDate"]):
                form, items = section["form"][i], section["items"][i]
                if not "2020-06-01" <= filed <= CHECK or form not in ("8-K", "10-K", "10-Q", "8-K/A"):
                    continue
                accession = section["accessionNumber"][i]
                doc = section["primaryDocument"][i]
                base = f"https://www.sec.gov/Archives/edgar/data/{cik}/{accession.replace('-', '')}/"
                row = {
                    "symbol": symbol,
                    "cik": f"{cik:010d}",
                    "form": form,
                    "filed": filed,
                    "accession": accession,
                    "items": items,
                    "event": section["reportDate"][i],
                    "accepted_utc": section["acceptanceDateTime"][i],
                    "cover": base + doc,
                }
                if form in ("10-K", "10-Q"):
                    index.append(row)
                if "2022-01-01" <= filed <= END and form in ("8-K", "8-K/A"):
                    # The 16 May 2024 AMAT cover says Item 2.02 despite the submission index.
                    if "2.02" in items.split(",") or "2.01" in items.split(","):
                        filings.append(row)
                    elif "7.01" in items.split(","):
                        updates.append(row)
        blob, meta = raw(
            cache, symbol + ".facts", f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json"
        )
        receipts.append(dict(symbol=symbol, **meta))
        data = json.loads(blob)
        assert int(data["cik"]) == cik
        for tag in TAGS:
            for r in data["facts"]["us-gaap"].get(tag, {}).get("units", {}).get("USD", []):
                if r["form"] not in ("10-Q", "10-K") or not "2020-06-01" <= r["filed"] <= CHECK:
                    continue
                gap = (day(r["filed"]) - day(r["end"])).days
                span = (day(r["end"]) - day(r["start"])).days + 1
                if 0 <= gap <= 90 and (75 <= span <= 105 or 250 <= span <= 300 or 335 <= span <= 395):
                    facts.append(
                        dict(
                            symbol=symbol,
                            cik=f"{cik:010d}",
                            tag=tag,
                            **{k: r[k] for k in ("start", "end", "filed", "form", "accn", "val")},
                        )
                    )
    assert len({r["accession"] for r in filings}) == len(filings)
    for name, rows in (
        ("sources", receipts), ("filings", filings), ("periodic", index), ("facts", facts), ("updates", updates)
    ):
        save(out / f"{name}.csv", sorted(rows, key=lambda r: (r["symbol"], r.get("filed", ""))))


def exhibits(cache, out):
    sources = []
    for r in read(out / "filings.csv"):
        stem = r["symbol"] + r["filed"]
        doc, cover = raw(cache, stem + ".8k", r["cover"])
        assert re.search(r"Item\s*2\.02", words(doc), re.I), stem
        files = list(
            dict.fromkeys(
                re.findall(r"""href=["'](?:[^"']*/)?([\w.-]+\.html?)["']""", doc.decode(), re.IGNORECASE)
            )
        )
        files = [f for f in files if f != r["cover"].split("/")[-1]]
        print(stem, files, flush=True)
        file = next((f for f in files if "991" in f), files[0])
        url = r["cover"].rsplit("/", 1)[0] + "/" + file
        _exhibit, source = raw(cache, stem + ".ex", url)
        sources.append(
            dict(
                symbol=r["symbol"],
                filed=r["filed"],
                accession=r["accession"],
                confirmed_item="2.02",
                cover_utc=cover["utc"],
                cover_sha256=cover["sha256"],
                **source,
            )
        )
    save(out / "exhibits.csv", sources)


if __name__ == "__main__":
    cache = Path(sys.argv[1])
    if sys.argv[2:] == ["collect"]:
        if (ROOT / "predictions.sha256").exists():
            raise RuntimeError("The inputs are sealed. Use normalize.py to audit in a temporary folder.")
        collect(cache, ROOT / "inputs")
        exhibits(cache, ROOT / "inputs")
