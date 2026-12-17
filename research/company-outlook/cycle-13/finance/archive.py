"""Reproduce the statement ledger from the archived SEC filings, entirely offline."""

import csv
import gzip
import json
import re
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from decimal import Decimal as D
from hashlib import sha256
from io import StringIO
from pathlib import Path
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
C12 = HERE.parents[1] / "cycle-12"
ARCHIVE = HERE.parents[3] / ".runtime"
EXTRA = C12 / "finance/extension"
FORWARD = C12 / "forward"
IX = "{http://www.xbrl.org/2013/inlineXBRL}"
X = "{http://www.xbrl.org/2003/instance}"
END = "2026-09-30"
START = "2026-01-01"
MAT = "LongTermDebtMaturitiesRepaymentsOfPrincipalInNextTwelveMonths"
INTEREST = "InterestExpenseNonoperating"
O, I, F = ["NetCashProvidedByUsedIn" + t + "Activities" for t in ("Operating", "Investing", "Financing")]
C = "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents"
WITH = C + "PeriodIncreaseDecreaseIncludingExchangeRateEffect"
WITHOUT = C + "PeriodIncreaseDecreaseExcludingExchangeRateEffect"
FX = "EffectOfExchangeRateOn" + C
FX_MORE = FX + "IncludingDisposalGroupAndDiscontinuedOperations"
CONT = O + "ContinuingOperations"
DISC = "CashProvidedByUsedInOperatingActivitiesDiscontinuedOperations"
TAGS = {MAT, INTEREST, O, I, F, WITH, WITHOUT, FX, FX_MORE, CONT, DISC}


def check(cond, detail):
    if not cond:
        raise ValueError(detail)


def records(p):
    with p.open(newline="") as f:
        return list(csv.DictReader(f))


def save(name, rows):
    buf = StringIO(newline="")
    writer = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    raw = buf.getvalue().encode()
    dst = HERE / name
    if dst.exists():
        check(dst.read_bytes() == raw, "review output changed " + name)
    else:
        with dst.open("xb") as out:
            out.write(raw)
    print(name, len(rows), sha256(raw).hexdigest())


def load(path, digest):
    raw = gzip.decompress(path.read_bytes())
    check(sha256(raw).hexdigest() == digest, ("digest", path))
    return raw


def population():
    companies = records(C12 / "finance/companies.csv") + [
        r for r in records(EXTRA / "companies.csv") if r["period"] == "q3"
    ]
    files = {r["accession"]: r for f in [C12 / "finance/statements.csv", EXTRA / "sources.csv"] for r in records(f)}
    docs = {r["cik"]: r for r in records(FORWARD / "documents.csv") if r["cohort"] == "new"}
    subs = {r["cik"]: r for r in records(FORWARD / "sources.csv") if r["kind"] == "sub"}
    check(len({r["cik"] for r in companies}) == len(companies) == 572, "cohort")
    for r in sorted(companies, key=lambda a: a["cik"]):
        k, a = r["cik"], r["accession"]
        s = files[a]
        check(s["cik"] == k and s["url"] == r["url"] and s["end"] == END, k)
        if r.get("origin") == "10":
            base = ARCHIVE / "f011-cycle10-recruit"
            body = base / "html" / f"{k}-q3.gz"
            for folder in ("f011-cycle10-finance", "f011-cycle11-finance"):
                other = ARCHIVE / folder / (a + ".gz")
                if other.exists():
                    body = other
                    break
            idx = base / ("CIK" + k + ".json.gz")
            _, url, h = idx.with_suffix(".receipt").read_text().split()
        elif r.get("origin") == "11":
            base = ARCHIVE / "f011-cycle11-forward"
            body = base / "statements" / (k + ".gz")
            idx = base / "submissions" / (k + ".gz")
            if idx.exists():
                _, url, h = idx.with_suffix(".txt").read_text().split()
            else:
                idx = ARCHIVE / "f011-cycle10-recruit" / ("CIK" + k + ".json.gz")
                _, url, h = idx.with_suffix(".receipt").read_text().split()
        else:
            doc, sub = docs[k], subs[k]
            check(doc["sha256"] == s["sha256"] and doc["url"] == s["url"], k)
            body = ARCHIVE / doc["path"]
            idx, url, h = ARCHIVE / sub["path"], sub["url"], sub["sha256"]
        check(url == f"https://data.sec.gov/submissions/CIK{k}.json", k)
        yield r, s, body, idx, h


def verify(job):
    r, s, body, idx, h = job
    k, a = r["cik"], r["accession"]
    history = json.loads(load(idx, h))
    check(int(history["cik"]) == int(k), k)
    hst = history["filings"]["recent"]
    filed, accepted, acc, i = min(
        (hst["filingDate"][i], hst["acceptanceDateTime"][i], hst["accessionNumber"][i], i)
        for i, f in enumerate(hst["form"]) if f == "10-Q" and hst["reportDate"][i] == END
    )
    captured = s.get("retrieved_utc") or s["utc"]
    check(END < filed <= captured[:10] <= "2026-12-13" and END < accepted[:10] <= captured[:10], k)
    check((filed, accepted, acc) == (s["filed"], s["accepted"], a), k)
    expected = f"https://www.sec.gov/Archives/edgar/data/{int(k)}/{a.replace('-', '')}/{hst['primaryDocument'][i]}"
    check(s["url"] == expected, k)
    source = dict(cik=k, name=r["name"], accession=a, filed=filed, accepted=accepted, retrieved_utc=captured,
                  url=expected, sha256=s["sha256"], submissions_sha256=h, cohort=r.get("origin", "12"),
                  cash_balance=r.get("liquid", r.get("cash")), maturity=r.get("maturity_tag", r.get("due")),
                  interest=r.get("interest9", r.get("interest")), cash=r["ocf"], operating=r.get("operating9", r.get("operating_flow_period")))
    return source, load(body, s["sha256"])


def root(raw):
    return ET.fromstring(re.sub(rb"<(script|noscript)\b.*?</\1>", b"", raw, flags=re.I | re.S))


def txt(node):
    return " ".join(" ".join(node.itertext()).split()).replace("\u200b", "")


def scope(doc, k):
    money = set()
    keys = set()
    for u in doc.iter(X + "unit"):
        ref = u.attrib["id"]
        check(ref not in keys, "duplicate unit")
        keys.add(ref)
        if len(u) == 1 and u.findtext(X + "measure") == "iso4217:USD":
            money.add(ref)
    dates = {}
    for c in doc.iter(X + "context"):
        ref = c.attrib["id"]
        check(ref not in keys, "duplicate context")
        keys.add(ref)
        if any(c.find(".//" + X + p) is not None for p in ("segment", "scenario")):
            continue
        if (c.findtext(".//" + X + "identifier") or "").zfill(10) != k:
            continue
        p = c.find(X + "period")
        if p.findtext(X + "instant") == END:
            dates[ref] = "instant"
        elif (p.findtext(X + "startDate"), p.findtext(X + "endDate")) == (START, END):
            dates[ref] = "nine"
    check(money and dates, k)
    return money, dates


def decode(f):
    v = "".join(f.itertext()).strip()
    fmt = f.get("format", "").split(":")[-1].lower()
    if fmt in ("fixed-zero", "zerodash", "numdash"):
        check(v in ("-", "—", "–", "−", "‐", "―", "‒"), "textual zero")
        v = "0"
    check(fmt in ("fixed-zero", "zerodash", "numdash", "", "num-dot-decimal", "numdotdecimal"), "format")
    check(re.fullmatch(r"(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)(?:\.[0-9]+)?", v), "numeral")
    sign = f.get("sign", "")
    scale = int(f.get("scale", "0"))
    d = f.attrib["decimals"]
    places = 99 if d == "INF" else int(d)
    val = D(sign + v.replace(",", ""))
    check(sign in ("-", "") and abs(scale) <= 28 and (d == "INF" or abs(places) <= 28)
          and len(val.as_tuple().digits) <= 28, "precision")
    return val.scaleb(scale), places


def caption(f, parents):
    p = f
    while p in parents:
        p = parents[p]
        if p.tag.endswith("}tr"):
            cells = [txt(t) for t in p if t.tag.endswith(("}td", "}th"))]
            return next((v[:150] for v in cells if v), "")
    return ""


def extract(doc, k):
    money, dates = scope(doc, k)
    parents = {b: a for a in doc.iter() for b in a}
    for f in doc.iter(IX + "nonFraction"):
        tag = f.attrib["name"]
        if not tag.startswith("us-gaap:") or tag[8:] not in TAGS:
            continue
        tag = tag[8:]
        if dates.get(f.get("contextRef")) != ("instant" if tag == MAT else "nine") or f.get("unitRef") not in money:
            continue
        if f.get("{http://www.w3.org/2001/XMLSchema-instance}nil") in ("1", "true"):
            continue
        issue, amount, precision = "", "", ""
        try:
            v, precision = decode(f)
            amount = format(v, "f")
        except (ValueError, KeyError) as exc:
            issue = str(exc)
        yield dict(cik=k, tag=tag, usd=amount, precision=precision, issue=issue,
                   caption=caption(f, parents) if tag in (MAT, INTEREST, O) else "",
                   ref=f.get("contextRef"), fact=f.get("id", ""))


def read_one(job):
    s, raw = verify(job)
    return s, list(extract(root(raw), s["cik"]))


def inspect(cik, pattern, before=90, after=170, limit=5):
    k = cik.zfill(10)
    if k in ("0001341170", "0001318885", "0001577437"):
        r = next(a for a in records(FORWARD / "documents.csv") if a["cik"] == k)
        s = next(a for a in records(EXTRA / "sources.csv") if a["cik"] == k)
        check(r["sha256"] == s["sha256"] and r["url"] == s["url"] and
              s["form"] == "20-F" and s["end"] == "2025-12-31" and s["filed"] <= "2026-12-13", k)
        raw = load(ARCHIVE / r["path"], s["sha256"])
    else:
        s, raw = verify(next(j for j in population() if j[0]["cik"] == k))
    text = txt(root(raw).find("{*}body"))
    print(k, s["url"])
    shown = 0
    for m in re.finditer(pattern, text, re.I):
        print(text[max(m.start() - int(before), 0):m.end() + int(after)])
        shown += 1
        if shown >= int(limit):
            break


if __name__ == "__main__":
    if sys.argv[1:]:
        inspect(*sys.argv[1:])
    else:
        with ProcessPoolExecutor(4) as pool:
            results = list(pool.map(read_one, population(), chunksize=4))
        save("sources.csv", [s for s, _ in results])
        save("ledger.csv", [r for _, ls in results for r in ls])
