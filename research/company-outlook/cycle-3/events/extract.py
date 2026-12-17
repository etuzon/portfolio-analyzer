"""Fetch compact EDGAR evidence. No access to application or portfolio data."""
import argparse
import csv
import hashlib
import html
import json
import re
import time
from datetime import date, datetime, timezone
from pathlib import Path
import httpx

ROOT = Path(__file__).resolve().parent
CIKS = {"ACN":1467373, "ABNB":1559720, "JBL":898293, "LULU":1397187, "CRM":1108524}
CUT = "2026-03-31"
TAGS = ("RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues", "SalesRevenueNet")
DAY = date.fromisoformat


def save(path, rows):
    with path.open("w", newline="") as fp:
        out = csv.DictWriter(fp, fieldnames=list(rows[0]), lineterminator="\n")
        out.writeheader()
        out.writerows(rows)


def read(path):
    with path.open() as fp:
        return list(csv.DictReader(fp))


def raw(cache, name, url):
    assert re.fullmatch(r"https://(?:data|www)\.sec\.gov/[\w./-]+",url)
    cache.mkdir(exist_ok=True,parents=True)
    file = cache / name
    info = file.with_name(name + ".receipt")
    if not file.exists():
        for attempt in range(3):
            time.sleep(0.65+attempt*2)
            response = httpx.get(url, timeout=35, headers={"User-Agent":"AccountsManager-Research/1.0"})
            if response.status_code == 200:
                break
            print(response.status_code, url,flush=True)
        response.raise_for_status()
        blob = response.content
        file.write_bytes(blob)
        info.write_text(json.dumps(dict(url=url, utc=datetime.now(timezone.utc).isoformat(), sha256=hashlib.sha256(blob).hexdigest())))
    receipt = json.loads(info.read_text())
    blob = file.read_bytes()
    assert receipt["url"] == url and receipt["sha256"] == hashlib.sha256(blob).hexdigest()
    return blob, receipt


def load(cache, out):
    sources, filings, facts = [], [], []
    for symbol, cik in CIKS.items():
        sub, rec = raw(cache, symbol+".sub",f"https://data.sec.gov/submissions/CIK{cik:010d}.json")
        sub = json.loads(sub)
        assert int(sub["cik"]) == cik and symbol in sub["tickers"]
        sources.append(dict(symbol=symbol,**rec))
        sections = [sub["filings"]["recent"]]
        for arc in sub["filings"]["files"]:
            if arc["filingTo"] < "2022-01-01" or arc["filingFrom"] > CUT:
                continue
            name = arc["name"]
            assert re.fullmatch(rf"CIK{cik:010d}-submissions-\d+\.json",name)
            data, receipt = raw(cache,name,f"https://data.sec.gov/submissions/{name}")
            sections.append(json.loads(data))
            assert len(sections[-1]["filingDate"])==arc["filingCount"]
            sources.append(dict(symbol=symbol,**receipt))
        assert min(min(s["filingDate"]) for s in sections)<"2022-01-01"
        for s in sections:
            for i, day in enumerate(s["filingDate"]):
                form = s["form"][i]
                items = s["items"][i]
                if not "2022-01-01" <= day <= CUT or form !="8-K":
                    continue
                if "2.02" not in items.split(",") and not (symbol=="LULU" and "7.01" in items.split(",")
                                                              and day[5:7]=="01" and day>="2023-01-01"):
                    continue
                accn = s["accessionNumber"][i]
                root = f"https://www.sec.gov/Archives/edgar/data/{cik}/{accn.replace('-','')}/"
                filings.append(dict(symbol=symbol, cik=cik, filed=day, accession=accn, items=items,
                                    event=s["reportDate"][i], accepted=s["acceptanceDateTime"][i],
                                    cover=root+s["primaryDocument"][i]))
        company, rec = raw(cache,symbol+".facts",f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json")
        company = json.loads(company)
        assert int(company["cik"])==cik
        sources.append(dict(symbol=symbol,**rec))
        for tag in TAGS:
            rows = company["facts"]["us-gaap"].get(tag,{}).get("units",{}).get("USD",[])
            for r in rows:
                if r["form"] not in ("10-Q","10-K") or not "2021-01-01" <= r["filed"] <= (CUT if symbol!="JBL" else "2026-04-08") or r["end"]<"2020-10-01":
                    continue
                days=(DAY(r["end"])-DAY(r["start"])).days+1
                if 75<=days<=105 or 250<=days<=300 or 335<=days<=395:
                    facts.append(dict(symbol=symbol,cik=cik,tag=tag, **{k:r[k] for k in ("start","end","filed","form","accn","val")}))
        print(symbol,len([x for x in filings if x["symbol"]==symbol]),"items",flush=True)
    assert len(filings)==len({(r["cik"],r["accession"]) for r in filings})
    filings.sort(key=lambda r:(r["symbol"],r["filed"]))
    save(out/"filings.csv",[r for r in filings if "2.02" in r["items"]])
    save(out/"updates.csv",[r for r in filings if "2.02" not in r["items"]])
    save(out/"sources.csv",sources)
    save(out/"facts.csv",facts)


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("cache",type=Path)
    ap.add_argument("out",type=Path)
    args=ap.parse_args()
    args.out.mkdir(exist_ok=True,parents=True)
    load(args.cache,args.out)
