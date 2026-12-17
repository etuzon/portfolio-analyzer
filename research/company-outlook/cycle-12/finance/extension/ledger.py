"""Read archived front-page financial statements for the two new cohorts. No outcome access."""

import csv
import gzip
import json
import re
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from io import StringIO
from pathlib import Path
from xml.etree import ElementTree as ET

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D.parent))
from supplement import R, rows
from verify import IX, PROBES, XBRL, collapse, decode, require

BASE = D.parent.parent
F = BASE / "forward"
PATTERN = re.compile(
    "Profit|Loss|Income|Assets|Liabilities|Equity|Revenue|Sales|Interest|Debt|Borrow|Payment|Purchas|Cash|Financ|Impairment|Restructuring|Discontinued|Noncontrolling|Operating|Preferred|CapitalExpenditure|Acquisition|CostOf",
    re.IGNORECASE,
)
REGISTERED = ("new", "foreign")


def digest(data):
    return sha256(data).hexdigest()


def snapshot(r):
    require(
        r["status"] == "ok" and r["utc"][:10] in ("2026-12-12", "2026-12-13"), "archive"
    )
    raw = gzip.decompress((R / r["path"]).read_bytes())
    require(digest(raw) == r["sha256"], "source digest")
    return raw


def save(name, data):
    buf = StringIO(newline="")
    fmt = csv.DictWriter(buf, fieldnames=list(data[0]), lineterminator="\n")
    fmt.writeheader()
    fmt.writerows(data)
    raw = buf.getvalue().encode()
    path = D / name
    if path.exists():
        require(path.read_bytes() == raw, "changed " + name)
    else:
        with path.open("xb") as out:
            out.write(raw)
    print(name, len(data), digest(raw))


def members():
    m = {a["cik"]: a for a in rows(F / "members.csv") if a["cohort"] in REGISTERED}
    missing = {a["cik"] for a in rows(BASE / "coverage.csv")} - {
        a["cik"]
        for p in (BASE / "legacy.csv", D.parent / "companies.csv")
        for a in rows(p)
    }
    require(len(m) == 192 and set(m) == missing, "cohort")
    return m


def parse_doc(raw):
    return ET.fromstring(
        re.sub(
            rb"<(script|noscript)\b.*?</\1>", b"", raw, flags=re.IGNORECASE | re.DOTALL
        )
    )


def periods(foreign):
    if foreign:
        return {
            ("", "2025-12-31"): "balance",
            ("2025-01-01", "2025-12-31"): "annual",
            ("2024-01-01", "2024-12-31"): "prior_annual",
        }
    return {
        ("", "2026-09-30"): "balance",
        ("2026-07-01", "2026-09-30"): "q3",
        ("2025-07-01", "2025-09-30"): "prior_q3",
        ("2026-01-01", "2026-09-30"): "nine",
        ("2025-01-01", "2025-09-30"): "prior_nine",
    }


def extract(doc, res, cik, currency, tax, foreign):
    money = set()
    keys = set()
    scope = {}
    for u in res.iter(XBRL + "unit"):
        ident = u.attrib["id"]
        require(ident not in keys, "duplicate unit")
        keys.add(ident)
        if len(u) == 1 and u.findtext(XBRL + "measure") == "iso4217:" + currency:
            money.add(ident)
    spans = periods(foreign)
    for c in res.iter(XBRL + "context"):
        ident = c.attrib["id"]
        require(ident not in keys, "duplicate context")
        keys.add(ident)
        if any(
            c.find(".//" + XBRL + part) is not None for part in ("segment", "scenario")
        ):
            continue
        if (c.findtext(".//" + XBRL + "identifier") or "").zfill(10) != cik:
            continue
        p = c.find(XBRL + "period")
        key = (
            p.findtext(XBRL + "startDate") or "",
            p.findtext(XBRL + "endDate") or p.findtext(XBRL + "instant"),
        )
        if key in spans:
            scope[ident] = spans[key]
    require(scope and money, (cik, "missing unit or context"))
    values = defaultdict(list)
    problems = {}
    for f in doc.iter(IX + "nonFraction"):
        ref = f.get("contextRef")
        if (
            ref not in scope
            or f.get("unitRef") not in money
            or f.get("{http://www.w3.org/2001/XMLSchema-instance}nil") in ("1", "true")
        ):
            continue
        name = f.attrib["name"]
        if not name.startswith(tax + ":") or not PATTERN.search(name):
            continue
        k = scope[ref], name.split(":")[1]
        try:
            value = decode(f)
        except (ValueError, KeyError):
            value = None
        if value is None:
            problems[k] = "unsupported"
        else:
            values[k].append(value)
    for key in sorted(set(values) | set(problems)):
        amount = None
        if key not in problems:
            try:
                amount = collapse(values[key])
            except ValueError:
                problems[key] = "conflict"
        yield {
            "cik": cik,
            "period": key[0],
            "currency": currency,
            "taxonomy": tax,
            "tag": key[1],
            "amount": format(amount, "f") if amount is not None else "",
            "issue": problems.get(key, ""),
            "decoded": len(values[key]),
        }


def one(args):
    m, document, sub, cover = args
    k = m["cik"]
    foreign = m["cohort"] == "foreign"
    prefix = "annual" if foreign else "q3"
    form = m["form"] if foreign else "10-Q"
    end = "2025-12-31" if foreign else "2026-09-30"
    acc = m[prefix]
    require(
        sub["url"] == f"https://data.sec.gov/submissions/CIK{k}.json", "submission URL"
    )
    meta = json.loads(snapshot(sub))
    require(int(meta["cik"]) == int(k), "CIK")
    recent = meta["filings"]["recent"]
    filed, accepted, actual, i = min(
        (
            recent["filingDate"][i],
            recent["acceptanceDateTime"][i],
            recent["accessionNumber"][i],
            i,
        )
        for i, t in enumerate(recent["form"])
        if t == form and recent["reportDate"][i] == end
    )
    require(
        actual == acc
        and end < filed <= "2026-12-13"
        and accepted[:10] <= "2026-12-13"
        and filed == m[prefix + "_filed"],
        (k, "filing"),
    )
    base = f"https://www.sec.gov/Archives/edgar/data/{int(k)}/{acc.replace('-', '')}/"
    main = base + recent["primaryDocument"][i]
    require(
        main == m[prefix + "_url"]
        and m["source"] == document["url"]
        and m["source"].rsplit("/", 1)[0] + "/" == base,
        "accession",
    )
    doc = parse_doc(snapshot(document))
    res = doc
    if cover:
        require(form == "40-F" and cover["url"] == main, "cover identity")
        raw = snapshot(cover)
        require(
            ('href="' + m["source"].split("/")[-1] + '"').encode() in raw,
            "linked exhibit",
        )
        if doc.find(".//" + XBRL + "context") is None:
            res = parse_doc(raw)
    else:
        require(main == m["source"], "main filing")
    facts = list(extract(doc, res, k, m["currency"], m["taxonomy"], foreign))
    text = " ".join(" ".join(doc.find("{*}body").itertext()).split())
    flags = " ".join(
        key for key, regex in PROBES.items() if re.search(regex, text, re.IGNORECASE)
    )
    entry = {
        "cik": k,
        "accession": acc,
        "form": form,
        "filed": filed,
        "accepted": accepted,
        "end": end,
        "url": m["source"],
        "sha256": document["sha256"],
        "utc": document["utc"],
        "cover": main if cover else "",
        "cover_sha256": cover["sha256"] if cover else "",
        "shared_contexts": int(res is not doc),
        "alerts": flags,
    }
    return entry, facts


def run():
    for line in (D / "scope.sha256").read_text().splitlines():
        h, p = line.split()
        require(digest((D / p).read_bytes()) == h, p)
    docs = {a["cik"]: a for a in rows(F / "documents.csv")}
    subs = {a["cik"]: a for a in rows(F / "sources.csv") if a["kind"] == "sub"}
    covers = {a["cik"]: a for a in rows(F / "covers.csv")}
    inventory = [
        (m, docs[k], subs[k], covers.get(k)) for k, m in sorted(members().items())
    ]
    with ProcessPoolExecutor(4) as pool:
        data = list(pool.map(one, inventory))
    save("sources.csv", [r for r, _ in data])
    facts = [x for _, ls in data for x in ls]
    save("ledger.csv", facts)
    print(Counter(x["issue"] for x in facts))


if __name__ == "__main__":
    run()
