"""Rebuild from the recorded original SEC archives without refreshing future information."""

from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import date
import gzip
from hashlib import sha256
import json

from population import HERE, ROOT, store, load
from periods import TAGS, INTERVALS
from evidence import pack, TAGS as FY_TAGS

KEYS = ("accessionNumber", "filingDate", "form", "items", "reportDate", "primaryDocument")
FORMS = {"15-12B", "15-12G", "15-15D"}
FLAGS = {"5.01", "1.03", "2.01"}


def manifests(codes):
    receipts = []
    for k in sorted(codes):
        name = f"CIK{k}.json"
        data, info = load(name)
        receipts.append(dict(cik=k, **info))
        for part in data["filings"]["files"]:
            if part["filingTo"] >= codes[k] and part["filingFrom"] <= "2026-12-12":
                partname = part["name"]
                assert partname.startswith("CIK" + k + "-submissions-")
                _, info = load(partname)
                receipts.append(dict(cik=k, **info))
    store.write("submissions.csv", receipts)


def submissions(names):
    history = {}
    for name in names:
        raw, _ = load(name)
        block = raw["filings"]["recent"] if "filings" in raw else raw
        for values in zip(*(block[field] for field in KEYS), strict=True):
            acc, stamp, form, items, period, doc = values
            if form.removesuffix("/A") in FORMS | {"25", "25-NSE", "8-K", "10-Q", "10-K"}:
                assert acc not in history or values == history[acc]
                history[acc] = values
    return sorted(history.values(), key=lambda a: (a[1], a[0]))


def flags(records, y):
    matches = []
    for acc, filed, form, items, observed, doc in records:
        if not f"{y}-01-01" <= filed <= f"{y}-12-12":
            continue
        base = form.removesuffix("/A")
        events = sorted(FLAGS & {s.strip() for s in items.split(",")}) if base == "8-K" else []
        if base in FORMS | {"25", "25-NSE"}:
            events.append(base)
        if events:
            matches.append(
                dict(
                    accession=acc,
                    filed=filed,
                    form=form,
                    items=items,
                    flags=" ".join(events),
                    report_date=observed,
                    document=doc,
                )
            )
    return matches


def first(records, y, mode):
    fy = y + int(mode == "next")
    begin, end, wanted = {
        "next": ("06-30", "09-30", "10-Q"),
        "seasonal": ("06-30", "09-30", "10-Q"),
        "interim": ("09-30", "12-12", "10-Q"),
        "annual": ("12-31", "06-30", "10-K"),
    }[mode]
    limit = fy + int(mode == "annual")
    for acc, filed, form, _, period, doc in records:
        if form == wanted and f"{fy}-{begin}" < filed <= f"{limit}-{end}":
            return dict(accession=acc, filed=filed, report_date=period, document=doc)
    return {}


def fact_rows(job):
    k, years, names, archive, mode = job
    index = submissions(names)
    raw = gzip.decompress((ROOT / ".runtime" / archive["archive"] / (k + ".gz")).read_bytes())
    assert sha256(raw).hexdigest() == archive["sha256_raw_json_or_sub_txt"]
    data = json.loads(raw)
    assert str(data["cik"]).zfill(10) == k
    periods = {
        "interim": ["nine", "third"],
        "annual": ["annual", "nine"],
        "next": ["second"],
        "seasonal": ["second"],
    }[mode]
    fp = {"interim": "Q3", "annual": "FY", "next": "Q2", "seasonal": "Q2"}[mode]
    form = "10-K" if mode == "annual" else "10-Q"
    records = []
    requested = {}
    for year in years:
        y = year + int(mode == "next")
        r = dict(year=year, fiscal_year=y, cik=k, **first(index, year, mode), facts=[])
        if mode == "interim":
            r["events"] = flags(index, year)
        if "accession" in r:
            spans = {
                (f"{z}-{INTERVALS[p][0]}", f"{z}-{INTERVALS[p][1]}") for p in periods for z in (y, y - 1)
            }
            if mode == "annual":
                spans |= {(f"{z}-10-01", f"{z}-12-31") for z in (y, y - 1)}
            requested[r["accession"], r["filed"]] = r, spans
        records.append(r)
    concepts = dict.fromkeys([*TAGS, "NetIncomeLoss", *(FY_TAGS if mode == "annual" else [])])
    for t in concepts:
        units = data.get("facts", {}).get("us-gaap", {}).get(t, {}).get("units", {})
        for v in units.get("USD") or units.get("usd") or ():
            key = v.get("accn"), v.get("filed")
            if key not in requested or v.get("form") != form or v.get("fp") != fp:
                continue
            r, spans = requested[key]
            pair = v.get("start"), v["end"]
            if pair in spans:
                r["facts"].append([t, *pair, v["val"]])
    return records


def capture(mode, wanted, name):
    names = defaultdict(list)
    for entry in store.entries("submissions.csv"):
        names[entry["cik"]].append(entry["archive"])
    archives = {r["cik_or_quarter"]: r for r in store.entries("sources.csv")}
    years = defaultdict(list)
    for y, k in sorted(wanted):
        years[k].append(y)
    jobs = [(k, yy, names[k], archives[k], mode) for k, yy in sorted(years.items())]
    with ProcessPoolExecutor(5) as pool:
        data = [r for group in pool.map(fact_rows, jobs, chunksize=8) for r in group]
    pack(HERE / name, sorted(data, key=lambda r: (r["year"], r["cik"])))


def facts(mode, wanted, name, source):
    if source:
        capture(mode, wanted, name)
    result = {}
    for r in store.read(HERE / name):
        y, k = r["year"], r["cik"]
        assert r["fiscal_year"] == y + int(mode == "next")
        assert (y, k) not in result
        if r.get("accession"):
            d = date.fromisoformat(r["filed"])
            if mode == "interim":
                assert date(y, 9, 30) < d <= date(y, 12, 12)
            elif mode == "annual":
                assert date(y, 12, 31) < d <= date(y + 1, 6, 30)
            else:
                z = r["fiscal_year"]
                assert date(z, 6, 30) < d <= date(z, 9, 30)
        result[y, k] = r
    assert set(result) == wanted
    return result
