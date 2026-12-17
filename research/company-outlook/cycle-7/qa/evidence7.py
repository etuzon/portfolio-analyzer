"""Verify dated SEC rosters, submission histories, issuer identities and USD fact extracts."""

from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import csv
from datetime import date, datetime, timedelta
import gzip
from hashlib import sha256
import json

from contracts import HERE, SIX, CHIP, PHASES, TEMP, inputs, records, stamp
from archives import TAGS, raw
from review6 import history

BASE = TEMP / "f011-cycle7/sec"
SALES = {"Revenues", "SalesRevenueNet", "RevenueFromContractWithCustomerExcludingAssessedTax"}
INCLUDED = SALES | {"RevenueFromContractWithCustomerIncludingAssessedTax"}
Q_TAGS = INCLUDED | {"NetIncomeLoss"}
DELIST = {"15-12B", "15-12G", "15-15D"}
SCREEN = DELIST | {"5.01"}


def annuals():
    for phase in PHASES:
        for row in inputs(SIX / f"{phase}-baseline.jsonl.gz"):
            y, month = divmod(row["year"], 100)
            if month == 6 and row["roster_end"].endswith("12-31") and row["cik"] not in CHIP:
                yield (y, row["cik"]), row
    for row in inputs(HERE / "baseline-2020.jsonl.gz"):
        assert row["year"] == 2020
        yield (2020, row["cik"]), row


def source_tables():
    excluded, *_, pending = history()
    excluded |= CHIP
    universe = defaultdict(dict)
    sources = {
        r["cik_or_quarter"]: r for n in (5, 6) for r in records(HERE.parent / f"cycle-{n}/sources.csv")
    }
    quarterlies = [r for r in records(HERE / "sources.csv") if "q" in r["cik_or_quarter"]]
    assert len(quarterlies) == 61
    for source in quarterlies:
        assert source == sources[source["cik_or_quarter"]]
        for r in csv.DictReader(
            raw(source).decode().splitlines(), delimiter="\t", quoting=csv.QUOTE_NONE
        ):
            if (r["form"], r["fp"], r["nciks"]) != ("10-K", "FY", "1"):
                continue
            sic = r["sic"]
            if len(sic) != 4 or not sic.isdigit() or sic[0] in "69" or not r["period"]:
                continue
            filed, end = [date.fromisoformat(r[k]) for k in ["filed", "period"]]
            year = filed.year + (filed.month > 6)
            cik = r["cik"].zfill(10)
            if year in (2020, 2026):
                lo, hi = date(year - 1, 9, 1), date(year, 3, 31)
            else:
                lo, hi = date(year - 1, 11, 1), date(year, 3, 1) - timedelta(days=1)
            if not lo <= end <= hi or not 2012 <= year <= 2026:
                continue
            item = (
                filed.isoformat(),
                r["adsh"],
                end.isoformat(),
                sic,
                r["countryba"],
                r["name"],
                r["afs"],
            )
            universe[year][cik] = min(universe[year].get(cik, item), item)
    roster = {r["cik"]: (r["sic"], r["accession"]) for r in records(SIX / "roster-2026.csv")}
    assert roster == {k: (v[3], v[1]) for k, v in universe.pop(2026).items()}
    eligible = {}
    for y in range(2012, 2026):
        chosen = {
            k: v
            for k, v in universe[y].items()
            if k not in excluded
            and not (y == 2025 and k in pending)
            and (y != 2020 or v[2] == "2019-12-31")
        }
        counts = Counter(v[3] for v in chosen.values())
        eligible.update(
            {(y, k): v for k, v in chosen.items() if v[2].endswith("12-31") and counts[v[3]] >= 3}
        )
    rows = dict(annuals())
    assert rows.keys() == eligible.keys(), (
        len(rows),
        len(eligible),
        list(rows.keys() ^ eligible.keys())[:4],
    )
    for key, r in rows.items():
        assert (
            tuple(r[k] for k in ("filed", "accession", "roster_end", "sic", "country", "name", "filer"))
            == eligible[key]
        )
    print(
        len(quarterlies),
        "rosters",
        len(roster),
        "June 2026 members",
        len(rows),
        "origin-issuer records",
        flush=True,
    )
    return rows, sources


def submissions(cik, docs, first):
    history = {}
    expected = {"CIK" + cik + ".json"}
    for source in docs:
        name = source["archive"]
        assert source["url"] == "https://data.sec.gov/submissions/" + name
        body = gzip.decompress((BASE / (name + ".gz")).read_bytes())
        assert sha256(body).hexdigest() == source["sha256"]
        obj = json.loads(body)
        if "filings" in obj:
            assert int(obj["cik"]) == int(cik)
            for extra in obj["filings"]["files"]:
                if extra["filingTo"] >= first and extra["filingFrom"] <= "2026-12-12":
                    expected.add(extra["name"])
            obj = obj["filings"]["recent"]
        for i, acc in enumerate(obj["accessionNumber"]):
            fields = tuple(
                obj[k][i] for k in ["filingDate", "form", "reportDate", "items", "primaryDocument"]
            )
            assert history.setdefault(acc, fields) == fields
    assert expected == {r["archive"] for r in docs}
    return history


def check(job):
    source, origins, requests, submission = job
    cik = source["cik_or_quarter"]
    assert source["url"].endswith("CIK" + cik + ".json")
    facts = json.loads(raw(source))
    assert int(facts["cik"]) == int(cik)
    observed = defaultdict(Counter)
    for tag in TAGS:
        units = facts.get("facts", {}).get("us-gaap", {}).get(tag, {}).get("units", {})
        for unit, series in units.items():
            if unit.upper() != "USD":
                continue
            for item in series:
                key = (item["accn"], item["filed"], item["form"], item.get("fp"))
                observed[key][tag, item.get("start"), item["end"], item["val"]] += 1
    for r in origins:
        assert observed[r["accession"], r["filed"], "10-K", "FY"] == Counter(
            map(tuple, r.get("facts", []))
        )
    if requests:
        start = f"{min(r['year'] for p, r in requests)}-01-01"
        history = submissions(cik, submission, start)
    nflags = 0
    for p, r in requests:
        y = r["year"]
        z = y + int(p == "next")
        assert z == r["fiscal_year"]
        form, fp, lo, hi, periods = {
            "inputs": ("10-Q", "Q3", f"{z}-09-30", f"{z}-12-12", ["01-01/09-30", "07-01/09-30"]),
            "next": ("10-Q", "Q2", f"{z}-06-30", f"{z}-09-30", ["04-01/06-30"]),
            "annual": (
                "10-K",
                "FY",
                f"{z}-12-31",
                f"{z + 1}-06-30",
                ["01-01/12-31", "01-01/09-30", "10-01/12-31"],
            ),
            "seasonal": ("10-Q", "Q2", f"{z}-06-30", f"{z}-09-30", ["04-01/06-30"]),
        }[p]
        if p == "inputs":
            flags = {}
            for acc, (day, kind, period, items, doc) in history.items():
                if not f"{y}-01-01" <= day <= f"{y}-12-12":
                    continue
                base = kind.removesuffix("/A")
                if base in DELIST | {"25", "25-NSE"}:
                    values = {base}
                elif base == "8-K":
                    values = set(map(str.strip, items.split(","))) & {"1.03", "2.01", "5.01"}
                else:
                    continue
                if values:
                    flags[acc] = (day, kind, period, items, doc, " ".join(sorted(values)))
            assert len(flags) == len(r["events"])
            for evt in r["events"]:
                assert (
                    tuple(evt[k] for k in ("filed", "form", "report_date", "items", "document", "flags"))
                    == flags[evt["accession"]]
                )
            nflags += len(flags)
        eligible = [
            (day, acc, period, doc)
            for acc, (day, kind, period, items, doc) in history.items()
            if kind == form and lo < day <= hi
        ]
        if not eligible:
            assert not r.get("accession") and not r["facts"]
            continue
        assert min(eligible) == tuple(r[k] for k in ("filed", "accession", "report_date", "document"))
        periods = {
            (f"{year}-{term[:5]}", f"{year}-{term[-5:]}") for year in (z - 1, z) for term in periods
        }
        all_values = observed[r["accession"], r["filed"], form, fp]
        wanted = {
            f: n
            for f, n in all_values.items()
            if f[1:3] in periods and (p == "annual" or f[0] in Q_TAGS)
        }
        assert Counter(map(tuple, r["facts"])) == wanted, (cik, p, y)
    return len(origins), len(requests), nflags


def run():
    method = stamp(HERE, "method")
    claims, archives = source_tables()
    origins, requests, submission = defaultdict(list), defaultdict(list), defaultdict(list)
    for (year, k), r in claims.items():
        if k in archives:
            origins[k].append(r)
        else:
            assert r["reason"] == "missing_source"
    for r in records(HERE / "submissions.csv"):
        assert datetime.fromisoformat(r["retrieved_utc"]) < method
        submission[r["cik"]].append(r)
    files = [("inputs", "inputs"), ("seasonal", "seasonal")] + [
        (q, p + "-" + q) for p in PHASES for q in ("annual", "next")
    ]
    for kind, name in files:
        for r in inputs(HERE / (name + ".jsonl.gz")):
            requests[r["cik"]].append((kind, r))
    source_ids = {
        r["cik_or_quarter"]: r for r in records(HERE / "sources.csv") if "q" not in r["cik_or_quarter"]
    }
    assert source_ids.keys() == requests.keys() == submission.keys()
    for k, v in source_ids.items():
        assert archives.setdefault(k, v) == v and datetime.fromisoformat(v["retrieved_utc"]) < method
    jobs = [
        (archives[k], origins[k], requests[k], submission[k])
        for k in sorted(origins.keys() | requests.keys())
    ]
    print(len(jobs), "Company Facts archives", len(source_ids), "with submission checks", flush=True)
    with ProcessPoolExecutor(5) as pool:
        count = list(pool.map(check, jobs, chunksize=6))
    print("Verified origins, requests, events", *map(sum, zip(*count)))


if __name__ == "__main__":
    run()
