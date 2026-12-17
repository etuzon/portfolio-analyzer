"""Resolve the first earnings exhibit from the 8-K cover and retain provenance."""
import html
import re
import argparse
from pathlib import Path
from extract import CIKS, read, raw, save


def words(doc):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", doc.decode())).split())


def collect(cache, rows, out):
    records = []
    for row in rows:
        symbol = row["symbol"]
        stem = symbol + row["filed"]
        try:
            doc, cover = raw(cache, stem+".8k",row["cover"])
            files = list(dict.fromkeys(re.findall(r'''href=["'](?:[^"']*/)?([\w.-]+\.(?:html?|pdf))["']''',doc.decode(),re.I)))
            files = [f for f in files if f!=row["cover"].split("/")[-1]]
            print(stem,files,flush=True)
            if not files:
                continue
            file = next((f for f in files if "ex991" in f),files[0])
            url = row["cover"].rsplit('/',1)[0]+"/"+file
            exhibit,receipt = raw(cache,stem+".ex",url)
            records.append(dict(symbol=symbol, filed=row["filed"],accession=row["accession"],
                                cover_utc=cover["utc"], cover_hash=cover["sha256"],**receipt))
        except Exception as exc:
            print(stem,str(exc),flush=True)
    save(out/"exhibits.csv",records)


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("cache",type=Path)
    ap.add_argument("out",type=Path)
    args=ap.parse_args()
    collect(args.cache,read(args.out/"filings.csv")+read(args.out/"updates.csv"),args.out)
