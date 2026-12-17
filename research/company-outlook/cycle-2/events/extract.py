"""Optional source audit. Rebuild compact extracts from the cycle 1 SEC snapshot and EDGAR archives."""
import argparse
import csv
import gzip
import hashlib
import json
import re
import time
from datetime import date, datetime, timezone
from pathlib import Path

import httpx

HERE = Path(__file__).resolve().parent
OLD = HERE.parents[3] / ".runtime/company-outlook-review-20261212"
PANEL = """INTC AMD NVDA TXN ADI MCHP ON NXPI AVGO QCOM
ADBE CRM INTU ORCL NOW MSFT ADSK SNPS CDNS WDAY WMT COST TGT DG DLTR BJ
MCD YUM DRI CMG SBUX WEN DPZ TXRH RRGB XOM CVX VLO PSX MPC
JPM BAC WFC USB PNC KEY FITB RF NEWT LLY PFE MRK BMY JNJ ABBV AMGN GILD BIIB""".split()
GUIDED = {"AMD", "NVDA"}
TAGS = ("Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax")


def write(path, rows):
    with path.open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def extract(out):
    # Never refresh frozen evidence in place.
    out.mkdir(parents=True, exist_ok=False)
    with (OLD / "sources.tsv").open() as source:
        lookup = {(s, t): info for s, t, *info in csv.reader(source, delimiter="\t")}
    origins, filings, facts = [], [], []

    def read_local(symbol, kind):
        url, stamp, digest = lookup[symbol, kind]
        raw = gzip.decompress((OLD / f"{symbol}.{kind}.gz").read_bytes())
        assert hashlib.sha256(raw).hexdigest() == digest
        origins.append(dict(symbol=symbol, url=url, retrieved_utc=stamp, sha256=digest))
        return json.loads(raw)

    for symbol in PANEL:
        info = read_local(symbol, "sub")
        cik = info["cik"]
        sections = [info["filings"]["recent"]]
        for archive in info["filings"]["files"]:
            if archive["filingTo"] < "2020-01-01" or archive["filingFrom"] > "2021-12-31":
                continue
            name = archive["name"]
            assert re.fullmatch(rf"CIK{cik}-submissions-\d+\.json", name)
            url = f"https://data.sec.gov/submissions/{name}"
            time.sleep(1)
            response = httpx.get(url, headers={"User-Agent": "AccountsManager-Research/1.0"}, timeout=45)
            if response.status_code != 200:
                print(symbol, name, response.status_code)
                break
            section = response.json()
            dates = section["filingDate"]
            # Archive boundaries can span weekends. Require matching counts and nearby dates.
            if len(dates) != archive["filingCount"] or any(
                abs((date.fromisoformat(boundary) - date.fromisoformat(meta)).days) > 7
                for boundary, meta in ((min(dates), archive["filingFrom"]), (max(dates), archive["filingTo"]))
            ):
                print(symbol, name, len(dates), min(dates), max(dates), archive)
                break
            origins.append(dict(symbol=symbol, url=url, retrieved_utc=datetime.now(timezone.utc).isoformat(),
                                sha256=hashlib.sha256(response.content).hexdigest()))
            sections.append(section)
        earliest = min(min(s["filingDate"]) for s in sections)
        for section in sections:
            for i, filed in enumerate(section["filingDate"]):
                if not "2020-01-01" <= filed <= "2021-12-31" or section["form"][i] != "8-K":
                    continue
                filings.append(dict(symbol=symbol, cik=cik, filed=filed, accession=section["accessionNumber"][i],
                                    items=section["items"][i], event=section["reportDate"][i],
                                    accepted_utc=section["acceptanceDateTime"][i], document=section["primaryDocument"][i]))
        # Indicate incomplete history without representing absent years as zero-event years.
        origins[-len(sections)]["available_from"] = earliest
        if symbol not in GUIDED:
            continue
        financials = read_local(symbol, "facts")
        assert int(financials["cik"]) == int(cik)
        for tag in TAGS:
            for row in financials["facts"]["us-gaap"].get(tag, {}).get("units", {}).get("USD", []):
                if row["form"] not in ("10-Q", "10-K") or row["filed"] >= "2022-01-01" or row["end"] < "2019-03-01":
                    continue
                days = (date.fromisoformat(row["end"]) - date.fromisoformat(row["start"])).days + 1
                if 75 <= days <= 105 or 335 <= days <= 395 or 250 <= days <= 300:
                    facts.append(dict(symbol=symbol, cik=cik, tag=tag, **{k: row[k] for k in
                                      ("start", "end", "filed", "form", "accn", "val")}))
    write(out / "sources.csv", origins)
    write(out / "filings.csv", sorted(filings, key=lambda row: (row["symbol"], row["filed"], row["accession"])))
    write(out / "revenues.csv", facts)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("new_directory", type=Path)
    extract(parser.parse_args().new_directory)
