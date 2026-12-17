"""Read the open-quarter guidance and intervening public forms from a separate archive."""
from datetime import datetime
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from time import sleep

import httpx

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from sources import CACHE, CIKS, TAGS, day, read, save, read_archive, raw, words
from disclosures import sales, heading
from inline import facts

CUTOFF = "2026-12-12"
DATA = CACHE / "forward"
INPUT = HERE / "inputs"


def get(file, url):
    if (HERE / "forecasts.sha256").exists() and not (DATA / file).is_file():
        raise FileNotFoundError(file)
    for i in range(4):
        try:
            return read_archive(DATA, file, url)
        except httpx.TransportError:
            if i == 3:
                raise
            sleep(2 ** i)


def collect(out):
    refs, reports, checked, documents = [], [], [], []
    for symbol, cik in CIKS.items():
        blob, receipt = get(symbol + ".sub", f"https://data.sec.gov/submissions/CIK{cik:010d}.json")
        refs.append(dict(symbol=symbol, **receipt))
        sub = json.loads(blob)
        assert int(sub["cik"]) == cik and sub["exchanges"][sub["tickers"].index(symbol)] == "Nasdaq"
        recent = sub["filings"]["recent"]
        assert min(recent["filingDate"]) < "2026-10-01"
        for i, filed in enumerate(recent["filingDate"]):
            form = recent["form"][i]
            if not "2026-10-01" <= filed <= CUTOFF or not form.startswith(("8-K", "10-Q", "10-K")):
                continue
            accession = recent["accessionNumber"][i]
            basename = recent["primaryDocument"][i]
            folder = f"https://www.sec.gov/Archives/edgar/data/{cik}/{accession.replace('-', '')}/"
            doc, receipt = get(accession, folder + basename)
            row = dict(symbol=symbol, cik=f"{cik:010d}", filed=filed, form=form, accession=accession,
                       event=recent["reportDate"][i], items=recent["items"][i],
                       accepted_utc=recent["acceptanceDateTime"][i], **receipt)
            reports.append(row)
            print(symbol, filed, form, accession, flush=True)
            if form == "10-Q":
                assert row["event"] == "2026-09-30"
                for (tag, start, end), values in facts(doc, cik).items():
                    if end != "2026-09-30" or start not in ("2026-01-01", "2026-07-01"):
                        continue
                    assert len({v[0] for v in values}) == 1
                    usd, scale, context = min(values)
                    checked.append(dict(symbol=symbol, accession=accession, tag=tag, start=start,
                                        end=end, usd=usd, scale=scale, context=context))
                continue
            assert form == "8-K"
            links = re.findall(r'''href=["'](?:[^"']*/)?([\w.-]+\.html?)["']''', doc.decode(), re.I)
            for link in dict.fromkeys(links):
                if link == basename:
                    continue
                _, rec = get(accession + "-" + link, folder + link)
                documents.append(dict(symbol=symbol, accession=accession, filed=filed, file=link, **rec))
    # Use the original half-year figure to verify the nine-month base.
    # Separately rounded quarters need not add up at the disclosed precision.
    for q in read(HERE.parent / "inputs/periodic.csv"):
        if q["event"] != "2026-06-30":
            continue
        doc, _ = raw(CACHE, q["accession"], q["cover"])
        key = TAGS[0], "2026-01-01", q["event"]
        ((usd, scale, context),) = facts(doc, q["cik"])[key]
        checked.append(dict(symbol=q["symbol"], accession=q["accession"], tag=key[0],
                            start=key[1], end=key[2], usd=usd, scale=scale, context=context))
    for name, rows in (("submissions", refs), ("filings", reports), ("inline", checked), ("exhibits", documents)):
        save(out / f"{name}.csv", sorted(rows, key=lambda r: (r["symbol"], r.get("filed", ""))))


def extract(out):
    releases = []
    for symbol, cik in CIKS.items():
        reports = [r for r in read(out / "filings.csv") if r["symbol"] == symbol]
        (q,) = (r for r in reports if r["form"] == "10-Q")
        source = max((r for r in reports if "2.02" in r["items"].split(",")), key=lambda r: r["filed"])
        d = day(source["filed"])
        assert source["filed"] <= q["filed"] and source["event"] <= source["filed"]
        assert "2.02" in words((DATA / source["accession"]).read_bytes())
        (ex,) = (r for r in read(out / "exhibits.csv")
                 if r["accession"] == source["accession"] and "991" in r["file"])
        text = words((DATA / (ex["accession"] + "-" + ex["file"])).read_bytes())
        assert re.search(rf"(?:{d:%B}|{d:%b}\.?) 0?{d.day}, {d.year}", text[:2800], re.I)
        (end, current), (prior_end, prior) = sales(symbol, text)
        target, low, high = heading(symbol, text)
        assert (end, prior_end, target) == ("2026-09-30", "2025-09-30", "2026Q4")
        amounts = [r for r in read(out / "inline.csv") if r["accession"] == q["accession"]]
        assert len(amounts) == 2 and {r["tag"] for r in amounts} == {TAGS[0]}
        (quarter,) = (r for r in amounts if r["start"] == "2026-07-01")
        assert int(quarter["usd"]) == current
        releases.append(dict(symbol=symbol, cik=f"{cik:010d}", released=source["filed"],
                             accession=source["accession"], quarter_end=end, prior_end=prior_end,
                             sales_usd=current, prior_usd=prior, target=target, low_usd=low, high_usd=high,
                             report=q["accession"], url=ex["url"]))
    save(out / "releases.csv", releases)


def verify():
    with TemporaryDirectory() as temp:
        out = Path(temp)
        collect(out)
        extract(out)
        for path in out.glob("*.csv"):
            assert path.read_bytes() == (INPUT / path.name).read_bytes(), path.name
    print("Guidance and intervening SEC filings verified.")


if __name__ == "__main__":
    if sys.argv[1:] == ["--collect"] and not (HERE / "forecasts.sha256").exists():
        collect(INPUT)
        extract(INPUT)
    else:
        verify()
