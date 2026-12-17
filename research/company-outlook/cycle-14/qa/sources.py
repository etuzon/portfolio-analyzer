"""Recover filing dates, exact USD facts, coverage and outcome controls directly from the archived public inputs."""

from baseline import *
from fractions import Fraction as F
from decimal import Decimal as D
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache

SALES = [
    "Revenues",
    "SalesRevenueNet",
    "RevenueFromContractWithCustomerExcludingAssessedTax",
]
INCLUSIVE = "RevenueFromContractWithCustomerIncludingAssessedTax"
TAGS = {
    "sales": SALES + [INCLUSIVE],
    "ytd": SALES + [INCLUSIVE],
    "net": ["NetIncomeLoss"],
    "operating": ["OperatingIncomeLoss"],
    "cash": ["NetCashProvidedByUsedInOperatingActivities"],
    "assets": ["AssetsCurrent"],
    "liabs": ["LiabilitiesCurrent"],
    "interest": ["InterestExpenseNonoperating"],
}
DAYS = {"FY": ("01-01", "12-31"), "Q1": ("01-01", "03-31"), "Q3": ("07-01", "09-30")}


def load_one(job):
    c, inputs, docs, targets, extra = job
    docs_by_url = {}
    for rec in docs:
        blob = gzip.decompress((R / rec["path"]).read_bytes())
        assert digest(blob) == rec["sha256"]
        record = json.loads(blob, parse_float=D)
        if "cik" in record:
            assert int(record["cik"]) == int(c)
        docs_by_url[rec["url"]] = record
    root = "https://data.sec.gov/"
    facts = docs_by_url.pop(root + "api/xbrl/companyfacts/CIK" + c + ".json")["facts"][
        "us-gaap"
    ]
    series = docs_by_url.pop(root + "submissions/CIK" + c + ".json")["filings"]
    missing = [
        s
        for s in series["files"]
        if root + "submissions/" + s["name"] not in docs_by_url
    ]
    originals = defaultdict(list)
    for history in [series["recent"], *docs_by_url.values()]:
        for form, dt, acc, n, t, filed in zip(
            *(
                history[k]
                for k in (
                    "form",
                    "reportDate",
                    "accessionNumber",
                    "primaryDocument",
                    "acceptanceDateTime",
                    "filingDate",
                )
            ),
            strict=True,
        ):
            if form in ("10-Q", "10-K"):
                originals[form, dt].append((filed, t, acc, n))
    selected = {}
    availability = Counter()
    for r in inputs:
        p = r["period"]
        y = int(r["year"])
        dt = f"{y}-{DAYS[p][1]}"
        form = "10-K" if p == "FY" else "10-Q"
        cut = str(y + (p == "FY")) + ("-12-12" if p == "Q3" else "-06-30")
        same(r, end=dt, form=form, cut=cut)
        candidates = sorted(it for it in originals[form, dt] if dt < it[0] <= cut)
        if any(g["filingFrom"] <= cut and g["filingTo"] > dt for g in missing):
            same(r, problem="history")
        elif not candidates:
            same(r, problem="missing_filing")
        else:
            d, t, acc, n = candidates[0]
            url = f"https://www.sec.gov/Archives/edgar/data/{int(c)}/{acc.replace('-', '')}/{n}"
            assert t.endswith("Z")
            same(
                r,
                url=url,
                filed=d,
                accepted=t,
                acc=acc,
                problem="" if dt < t[:10] <= cut else "period",
            )
            if not r["problem"]:
                assert acc not in selected
                selected[acc] = r
        availability[r["problem"] or "eligible"] += 1
    contexts = defaultdict(lambda: defaultdict(set))
    coverage = Counter()
    fiscal = {
        key
        for y in targets
        for key in [("Q3", y), ("Q3", y - 1), ("FY", y - 1), ("FY", y - 2)]
    }
    timed = {
        a: r for a, r in selected.items() if (r["period"], int(r["year"])) in fiscal
    }
    names = set().union(*TAGS.values(), extra)
    for tag, obj in facts.items():
        usd = obj.get("units", {}).get("USD", [])
        seen = set()
        for x in usd:
            t = x.get("accn")
            if t in timed and x["end"] == timed[t]["end"]:
                seen.add((t, x["fp"]))
            if tag not in names or t not in selected:
                continue
            src = selected[t]
            if (x.get("form"), x.get("filed"), x.get("fp")) != (
                src["form"],
                src["filed"],
                src["period"],
            ):
                continue
            assert type(x["val"]) in (int, D) and D(x["val"]).is_finite()
            contexts[t, x.get("start", ""), x["end"]][tag].add(x["val"])
        coverage.update((tag, p) for a, p in seen)

    def take(r, start, end, tags):
        if r["problem"]:
            return "", set()
        fr = contexts[r["acc"], start, end]
        nums = set().union(*(fr.get(tag, set()) for tag in tags))
        v = next(iter(nums)) if len(nums) == 1 else ("conflict" if nums else "")
        return v, set(fr).intersection(tags)

    for r in inputs:
        p = r["period"]
        m, n = DAYS[p]
        for j, pre in enumerate(["", "prev_"]):
            year = str(int(r["year"]) - j)
            for key, tags in TAGS.items():
                start = (
                    ""
                    if key in ("assets", "liabs")
                    else year
                    + "-"
                    + ("01-01" if key in ("ytd", "cash", "interest") else m)
                )
                v, names_used = take(r, start, year + "-" + n, tags)
                same(r, **{pre + key: v})
                if key in ("sales", "ytd"):
                    same(
                        r,
                        **{
                            pre + key + "_tags": " ".join(
                                sorted(names_used - {INCLUSIVE})
                            )
                        },
                    )
    vals = {}
    for (acc, start, end), data in contexts.items():
        row = selected[acc]
        if acc in timed and data.keys() & extra:
            vals[acc, start, end] = {k: v for k, v in data.items() if k in extra}
    return coverage, availability, vals


def raw(extra=set()):
    hist = P / "cycle-13"
    packets = defaultdict(list)
    amounts = defaultdict(list)
    years = defaultdict(set)
    for r in read(hist / "receipts.csv"):
        if r["sample"] == "exposed":
            packets[r["cik"]].append(r)
    for r in read(hist / "amounts.csv"):
        if r["sample"] == "exposed":
            amounts[r["cik"]].append(r)
    for r in read(hist / "population.csv"):
        if r["sample"] == "exposed":
            years[r["cik"]].add(int(r["year"]))
    roster = {c: ys for c, ys in years.items()}
    assert set(roster) == set(packets) == set(amounts) and len(roster) == 660
    assert sum(map(len, years.values())) == 1559
    original = {
        (r["cik"], int(r["year"]))
        for r in read(P / "cycle-11/inputs.csv")
        if r["year"] not in ("2019", "2026")
    }
    assert original == {(c, y) for c in years for y in years[c]}
    coverage = Counter()
    filings = Counter()
    values = {}
    with ProcessPoolExecutor(4) as pool:
        for cov, av, v in pool.map(
            load_one,
            [(c, amounts[c], packets[c], years[c], extra) for c in sorted(roster)],
            chunksize=6,
        ):
            filings.update(av)
            coverage.update(cov)
            values.update(v)
    print(
        "Dated historical records",
        dict(filings),
        "covered by",
        sum(map(len, packets.values())),
        "local receipts.",
    )
    screen = read("taxonomy.csv")
    assert set(r["tag"] for r in screen) == set(t for t, fp in coverage)
    for r in screen:
        same(r, q3=coverage[r["tag"], "Q3"], annual=coverage[r["tag"], "FY"])
    print(
        "Verified",
        len(screen),
        "USD tag presence counts at Q3 and FY, before comparability filters.",
    )
    return values


def operating(c, fp, y, index):
    r = index[c, fp, y]
    prior = index.get((c, fp, y - 1))
    try:
        sales, old, op, op0 = [
            F(r[t]) for t in ["sales", "prev_sales", "operating", "prev_operating"]
        ]
    except (ValueError, ZeroDivisionError):
        return None
    if min(sales, old) <= 0 or r["problem"]:
        return None
    tags = set(r["sales_tags"].split()) & set(r["prev_sales_tags"].split())
    if not tags:
        return None
    if prior and not prior["problem"]:
        for k, d in [("sales", old), ("operating", op0)]:
            if prior[k] and (prior[k] == "conflict" or F(prior[k]) != d):
                return None
        if prior["sales"] and not tags.intersection(prior["sales_tags"].split()):
            return None
    return 100 * (op / sales - op0 / old)


def class_of(z):
    if z is None:
        return ""
    lim = F("0.5000000001")
    return "up" if z > lim else "down" if z < -lim else "flat"


def verify_history():
    exposure = read(P / "cycle-13/history.csv")
    idx = {
        (r["cik"], r["period"], int(r["year"])): r
        for r in read(P / "cycle-13/amounts.csv")
        if r["sample"] == "exposed"
    }
    totals = defaultdict(Counter)
    for r in exposure:
        if r["indicator"] != "operating":
            continue
        y, c, h = int(r["year"]), r["cik"], r["horizon"]
        p = "Q1" if h == "q1" else "FY"
        calls = {}
        for name, period, dt in [
            ("season", p, y - (p == "FY")),
            ("call", "Q3", y),
            ("actual", p, y + 1),
        ]:
            x = operating(c, period, dt, idx)
            calls[name] = class_of(x)
            same(
                r,
                **{
                    name: calls[name],
                    ("change" if name == "call" else name + "_change"): x,
                },
            )
        t = totals[h]
        t["attempts"] += 1
        if all(calls.values()):
            t["matched"] += 1
            a = calls["actual"]
            t["hit"] += calls["call"] == a
            t["prior"] += calls["season"] == a
            t["reversal"] += (
                dict(flat="flat", up="down", down="up")[calls["season"]] == a
            )
            t["severe"] += {calls["call"], a} == {"up", "down"}
    for h, d in totals.items():
        print("Operating", h, dict(d))
    prior = read(P / "cycle-7/final-grades.csv")
    later = read(P / "cycle-8/final-grades.csv")
    assert len(prior) == len(later) == 850
    carry = {(r["year"], r["cik"]): r for r in later}
    for r in prior:
        q = carry[r["year"], r["cik"]]
        assert all(r[k] == q[k] for k in ("peers", "v6", "neutral", "persistence"))
    for dataset, field in [(prior, "annual"), (later, "actual")]:
        matched = [r for r in dataset if r[field]]
        hits = {
            k: sum(carry[r["year"], r["cik"]][k] == r[field] for r in matched)
            for k in ("v6", "third", "nine", "persistence", "neutral")
        }
        print("Original relative task", field, len(matched), hits)
        assert (len(matched), hits["v6"], hits["third"], hits["neutral"]) == (
            (723, 333, 517, 351) if field == "annual" else (744, 304, 458, 329)
        )


if __name__ == "__main__":
    verify_history()
    raw()
