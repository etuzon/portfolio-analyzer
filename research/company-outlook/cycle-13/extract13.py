"""Cut an exposed SEC archive into dated first-filing amount records. No labels or grading."""

import gzip
import json
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import UTC, datetime
from decimal import Decimal as Q

from files13 import PREV, RT, read, save, sha, verify

REV = ("Revenues", "SalesRevenueNet", "RevenueFromContractWithCustomerExcludingAssessedTax")
TAX = "RevenueFromContractWithCustomerIncludingAssessedTax"
TAGS = {
    "operating": "OperatingIncomeLoss",
    "net": "NetIncomeLoss",
    "cash": "NetCashProvidedByUsedInOperatingActivities",
    "interest": "InterestExpenseNonoperating",
    "assets": "AssetsCurrent",
    "liabs": "LiabilitiesCurrent",
}
WANTED = set(REV) | {TAX} | set(TAGS.values())
WINDOWS = {
    "Q1": ("01-01", "03-31", "06-30"),
    "Q3": ("07-01", "09-30", "12-12"),
    "FY": ("01-01", "12-31", "06-30"),
}
FIELDS = (
    "form",
    "filingDate",
    "reportDate",
    "accessionNumber",
    "acceptanceDateTime",
    "primaryDocument",
)


def raw(p, h):
    b = gzip.decompress((RT / p).read_bytes())
    if sha(b) != h:
        raise ValueError(p)
    return json.loads(b, parse_float=Q)


def intake():
    jobs = {}
    meta = []
    roster = []
    history = defaultdict(list)
    for r in read("../cycle-7/submissions.csv"):
        history[r["cik"]].append(
            ("f011-cycle7/sec/" + r["archive"] + ".gz", r["sha256"], r["url"], r["retrieved_utc"])
        )
    refs = {
        (r["cik_or_quarter"], r["sha256_raw_json_or_sub_txt"]): r
        for r in read("../cycle-7/sources.csv")
    }
    # Copy input columns only from the dated pre-existing ledgers.
    past = {
        (r["year"], r["cik"]): (r["peers"], r["third"])
        for r in read("../cycle-8/early-grades.csv") + read("../cycle-8/final-grades.csv")
    }
    for r in read("../cycle-11/inputs.csv"):
        y = int(r["year"])
        c = r["cik"]
        if y in (2019, 2026):
            continue
        src = refs[c, r["digest"]]
        assert src["archive"] == r["source"]
        facts = (r["source"] + "/" + c + ".gz", r["digest"], src["url"], src["retrieved_utc"])
        label = ("exposed", c)
        if label not in jobs:
            jobs[label] = [facts, history[c], []]
        assert jobs[label][0] == facts
        jobs[label][-1].append(y)
        peers, third = past[str(y), c]
        roster.append(
            dict(
                sample="exposed",
                year=y,
                cik=c,
                name=r["name"],
                sic=r["sic"],
                peers=peers,
                third=third,
                q3=r["q"],
                cohort="history",
            )
        )
    new = {
        (r["cik"], r["kind"]): (r["path"], r["sha256"], r["url"], r["utc"])
        for r in read(PREV / "forward/sources.csv")
        if r["status"] == "ok"
    }
    forecasts = {
        r["cik"]: r for r in read(PREV / "forward/forecasts.csv") if r["horizon"] == "Q3_2027"
    }
    for r in read(PREV / "forward/members.csv"):
        if r["role"] != "target" or r["form"] != "10-K":
            continue
        c = r["cik"]
        jobs["pending", c] = [new[c, "facts"], [new[c, "sub"]], [2026]]
        roster.append(
            dict(
                sample="pending",
                year=2026,
                cik=c,
                name=r["name"],
                sic=r["sic"],
                peers=forecasts[c]["peers"],
                third=forecasts[c]["third"],
                q3=r["q3"],
                cohort=r["cohort"],
            )
        )
    for (sample, c), (facts, hist, y) in sorted(jobs.items()):
        for path, h, url, t in [facts, *hist]:
            meta.append(dict(sample=sample, cik=c, path=path, sha256=h, url=url, retrieved=t))
    assert len(roster) == 1680 - 121 + 181 and len({(r["year"], r["cik"]) for r in roster}) == len(
        roster
    )
    save("receipts.csv", meta)
    save("population.csv", sorted(roster, key=lambda r: (r["year"], r["cik"])))
    return [(s, c, *v) for (s, c), v in sorted(jobs.items())]


def digest_history(cik, sources):
    rows = defaultdict(list)
    hist = [raw(p, h) for p, h, *_ in sources]
    missing = []
    for doc in hist:
        if "filings" in doc:
            assert str(doc["cik"]).zfill(10) == cik
            for old in doc["filings"]["files"]:
                if not any(a[0].endswith("/" + old["name"] + ".gz") for a in sources):
                    missing.append((old["filingFrom"], old["filingTo"]))
        filings = doc.get("filings", {}).get("recent", doc)
        for form, filed, end, acc, accepted, name in zip(
            *(filings[t] for t in FIELDS), strict=True
        ):
            if form in ("10-K", "10-Q"):
                rows[form, end].append((filed, accepted, acc, name))
    return rows, missing


def location(c, hist, missing, fp, y):
    start, end, deadline = WINDOWS[fp]
    dt = f"{y}-{end}"
    cut = f"{y + int(fp == 'FY')}-{deadline}"
    form = "10-K" if fp == "FY" else "10-Q"
    base = dict(
        period=fp,
        year=y,
        end=dt,
        cut=cut,
        form=form,
        filed="",
        accepted="",
        acc="",
        url="",
        problem="",
    )
    if any(a <= cut and b > dt for a, b in missing):
        return dict(base, problem="history")
    found = [x for x in hist.get((form, dt), ()) if dt < x[0] <= cut]
    if not found:
        return dict(base, problem="missing_filing")
    filed, t, acc, name = min(found)
    url = f"https://www.sec.gov/Archives/edgar/data/{int(c)}/{acc.replace('-', '')}/{name}"
    base.update(filed=filed, accepted=t, acc=acc, url=url)
    try:
        stamp = datetime.fromisoformat(t)
        if stamp.tzinfo is None or not dt < stamp.astimezone(UTC).date().isoformat() <= cut:
            raise ValueError
    except (ValueError, TypeError):
        base["problem"] = "period"
    return base


def index(doc, accepted):
    values = defaultdict(lambda: defaultdict(set))
    for tag, detail in doc["facts"].get("us-gaap", {}).items():
        if tag not in WANTED:
            continue
        for unit, items in detail["units"].items():
            if unit.upper() != "USD":
                continue
            for x in items:
                if x.get("accn") not in accepted:
                    continue
                v = x.get("val")
                if type(v) not in (int, Q) or not Q(v).is_finite():
                    v = None
                k = (x["accn"], x["form"], x["filed"], x.get("fp"), x.get("start", ""), x["end"])
                values[k][tag].add(v)
    return values


def amounts(fields, base):
    y, fp = base["year"], base["period"]
    out = {}

    def get(t, year):
        start, end, _ = WINDOWS[fp]
        a = (
            ""
            if t in ("assets", "liabs")
            else f"{year}-" + ("01-01" if t in ("cash", "interest", "ytd") else start)
        )
        return fields.get((base["acc"], base["form"], base["filed"], fp, a, f"{year}-{end}"), {})

    def one(values):
        if len(values) != 1 or None in values:
            return "conflict" if values else ""
        return str(next(iter(values)))

    for prefix, year in [("", y), ("prev_", y - 1)]:
        for key in ("sales", "ytd"):
            r = get(key, year)
            tags = [t for t in REV if r.get(t)]
            out[prefix + key + "_tags"] = " ".join(sorted(tags))
            out[prefix + key] = one(set().union(*(r.get(t, set()) for t in (*REV, TAX))))
        for key, tag in TAGS.items():
            out[prefix + key] = one(get(key, year).get(tag, set()))
    return out


def gather(job):
    sample, c, facts, histories, years = job
    hist, missing = digest_history(c, histories)
    doc = raw(*facts[:2])
    assert str(doc["cik"]).zfill(10) == c
    needed = set()
    for y in years:
        for fp, last in [("Q3", y), ("Q1", y), ("FY", y - 1)]:
            needed.update([(fp, last), (fp, last - 1)])
        if sample == "exposed":
            needed.add(("Q1", y + 1))
            if y < 2025:
                needed.update([("FY", y + 1), ("FY", y)])
    bases = [location(c, hist, missing, p, y) for p, y in sorted(needed)]
    fields = index(doc, {b["acc"] for b in bases if not b["problem"]})
    return [
        dict(sample=sample, cik=c, **b, **amounts(fields, dict(b, acc="") if b["problem"] else b))
        for b in bases
    ]


def run():
    verify("protocol")
    jobs = intake()
    with ProcessPoolExecutor(6) as ex:
        rows = [r for block in ex.map(gather, jobs, chunksize=5) for r in block]
    assert all(r["sample"] != "pending" or int(r["year"]) <= 2026 for r in rows)
    save("amounts.csv", rows)
    print(len(rows), Counter((r["sample"], r["period"], r["problem"]) for r in rows))


if __name__ == "__main__":
    run()
