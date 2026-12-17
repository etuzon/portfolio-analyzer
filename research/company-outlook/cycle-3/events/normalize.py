"""Extract the scheduled quarterly USD revenue and the initial next-quarter guide."""
import argparse
import re
from pathlib import Path
from decimal import Decimal
from exhibits import words
from extract import CIKS, DAY, raw, read, save


def guidance(symbol, text):
    # First matching range attached to a next-quarter outlook, never the FY outlook.
    patterns = {
        "ABNB": r"(?:revenue (?:of )?between|revenue growth, delivering between|expect (?:to (?:deliver|generate) )?revenue of)",
        "ACN": r"(?:expects revenues for the \w+ quarter of fiscal \d+ to be in the range of|Quarter Fiscal \d+ Outlook Revenues)",
        "CRM": r"Q[1-4] FY\d+ Guidance.{0,48}?Revenue(?: \(1\))?",
        "JBL": r"Quarter of Fiscal Year \d+ Outlook: • Net revenue",
        "LULU": r"net revenue (?:will )?to be in the range of",
    }
    pat = patterns[symbol] + r" \$([\d.]+)(?: billion|B)? (?:and|to|–|-) \$([\d.]+)(?: billion|B)"
    match = re.search(pat, text, re.I)
    assert match, "guidance pattern"
    low,high = (Decimal(v)*1000 for v in match.groups())
    assert 0 < low <= high
    return int(low),int(high)


def results(symbol, text):
    patterns = {
        "ABNB": r"Revenue \$ *([\d,]+) \$ *([\d,]+)(?: \$ *[\d,]+ \$ *[\d,]+)? Costs and expenses",
        "ACN": r"Revenues \$ *([\d,]+) 100(?:\.0)? % \$ *([\d,]+)",
        "CRM": r"Total revenues ([\d,]+) ([\d,]+)",
        "JBL": r"Net revenue \$ *([\d,]+) \$ *([\d,]+)",
        "LULU": r"Net revenue \$ *([\d,]+) \$ *([\d,]+)",
    }
    match = re.search(patterns[symbol],text,re.I)
    assert match, "statement pattern"
    unit_text = text[match.start()-700:match.start()].lower()
    units=re.findall(r"(?:in |\()(millions|thousands)", unit_text)
    assert units,"units"
    amounts = [int(x.replace(",","")) for x in match.groups()]
    if symbol=="ABNB":
        amounts.reverse()  # Previous first in shareholder letters.
    assert all(x>0 for x in amounts)
    return units[-1], *amounts


def verify(cache, out):
    inputs = read(out/"filings.csv")
    sources = {r["accession"]:r for r in read(out/"exhibits.csv")}
    rows, failed = [], []
    for r in inputs:
        symbol, stamp, accession = r["symbol"], r["filed"], r["accession"]
        release = sources[accession]
        stem = symbol+stamp
        cover, rec = raw(cache,stem+".8k",r["cover"])
        assert rec["sha256"] == release["cover_hash"]
        doc, rec = raw(cache,stem+".ex",release["url"])
        assert rec["sha256"] == release["sha256"]
        assert release["url"].rsplit("/",1)[-1] in cover.decode()
        text = words(doc)
        day=DAY(stamp)
        # Airbnb's shareholder letter is dated on the cover.
        dateline = rf"(?:{day:%B}|{day:%b}\.?|Sept\.?) {day.day}, {day.year}"
        try:
            assert re.search(dateline,words(cover) if symbol=="ABNB" else text[:2700],re.I), "date"
            low, high = guidance(symbol,text) if day.year <= 2025 else ("","")
            unit, current, prior = results(symbol,text)
            rows.append(dict(symbol=symbol,cik=CIKS[symbol],released=stamp,accession=accession,
                             usd_unit=unit,sales=current,comparable_prior=prior,next_low_m=low,next_high_m=high))
        except AssertionError as err:
            failed.append((stem,str(err)))
    print(len(rows),"releases",failed)
    assert len(rows)==len(inputs)==85 and len(sources)==89
    save(out/"releases.csv",rows)


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("cache",type=Path)
    ap.add_argument("out",type=Path)
    args=ap.parse_args()
    verify(args.cache,args.out)
