"""Independent dated period, arithmetic, shared companies and transfer checks."""

from collections import Counter
from sys import argv

from documents import SEC, Prose, content, link
from review import BASE, HERE, MATH, PREV, TOL, D, key, manifest, read, save, statements

ROOT = BASE / "interim"
MODELS = ("first_quarter", "seasonal", "neutral", "persistence", "v6")
SALES = set(PREV["SALES"])
TAGGED = SALES | {PREV["TAX"]}
SOURCE = read(HERE / "sources.csv")


def report(r, end, form="10-Q"):
    prefix = SEC + str(int(r["cik"])) + "/" + r["accession"].replace("-", "") + "/"
    (url,) = [x["url"] for x in SOURCE if x["url"].startswith(prefix)]
    if "--archives" in argv:
        assert link(r["cik"], r["accession"], form=form) == (r["filed"], end, url)
    return url


def verify():
    prior = ""
    for step in ("method", "forecasts", "early", "final"):
        stamp, digest, path = (ROOT / f"{step}.utc").read_text().split()
        assert manifest(ROOT, path) == digest and stamp > prior
        prior = stamp


def amounts(r, year, start, end):
    periods = [
        {
            (t, D(str(v)))
            for t, s, e, v in r["facts"]
            if (s, e) == (f"{y}-{start}", f"{y}-{end}")
        }
        for y in (year, year - 1)
    ]
    concepts = SALES.copy()
    sales = []
    for period in periods:
        concepts &= {t for t, _ in period}
        (n,) = {v for t, v in period if t in TAGGED}
        assert n > 0
        sales.append(n)
    assert concepts
    (income,) = {v for t, v in periods[0] if t == "NetIncomeLoss"}
    return concepts, (*sales, income)


def vector(sales, prior, net):
    assert min(sales, prior) > 0
    return {"sales": 100 * (sales - prior) / prior, "margin": 100 * net / sales}


def check_quarter(documents, sample, row, year, quarter, label):
    first = quarter == 1
    start, end, limit = (
        ("01-01", "03-31", "06-30") if first else ("07-01", "09-30", "12-31")
    )
    fields = "" if label == "actual" else label + "_"
    members = [row["cik"], *row["peers"].split()]
    assert 3 <= len(set(members)) == len(members) <= 4
    group = []
    for cik, access in zip(members, row[fields + "accessions"].split(), strict=True):
        r = documents[year, quarter, cik]
        assert f"{year}-{end}" < r["filed"] <= f"{year}-{limit}"
        assert access == r["accession"]
        _, (sales, prior, net) = amounts(r, year, start, end)
        item = vector(sales, prior, net)
        group.append(item)
        if key(row) == (2025, "0000029002"):
            url = report(r, f"{year}-{end}")
            if "--archives" in argv:
                # Each issuer prints standalone figures in thousands in the earnings statements.
                parser = Prose()
                parser.feed(content(url).decode())
                prose = " ".join(parser.lines())
                assert all(
                    f"{abs(x) / 1000:,.0f}" in prose for x in (sales, prior, net)
                )
            sample.append(
                {
                    "year": year,
                    "quarter": quarter,
                    "cik": cik,
                    "filed": r["filed"],
                    "accession": access,
                    "url": url,
                    "sales_usd": sales,
                    "prior_usd": prior,
                    "income_usd": net,
                    "yoy_pct": round(item["sales"], 6),
                    "margin_pct": round(item["margin"], 6),
                }
            )
    gaps = MATH["spreads"](group)
    assert MATH["joint_direction"](gaps) == row[label]
    for term, field in (("sales", "growth"), ("margin", "margin")):
        assert abs(gaps[term] - D(row[fields + field])) < TOL


def linked(phase, endpoint, rows):
    # Use the prior paired whole-group resampling helper with these two signals.
    data = [
        dict(
            r,
            cash_persistence=r["first_quarter"],
            persistence=r["seasonal"],
            actual=r[endpoint],
        )
        for r in rows
        if r[endpoint]
    ]
    for rec in PREV["connected"](phase, data):
        if rec["comparator"] == "persistence":
            rec["comparator"] = "seasonal"
        yield dict(endpoint=endpoint, **rec)


def coverage(panel, phase, expected, outcome):
    print(phase, outcome, len(panel), "graded")
    for m in MODELS:
        hits = sum(r[m] == r[outcome] for r in panel)
        wrong_way = sum({r[m], r[outcome]} == {"positive", "negative"} for r in panel)
        (record,) = [r for r in expected if r["model"] == m]
        assert (hits, wrong_way, len(panel)) == tuple(
            int(record[k]) for k in ("hits", "reversals", "n")
        )


def transfer(quarters, forecasts, exposure):
    rows = read(ROOT / "transfer.csv")
    numbers = {key(r): r for r in read(ROOT / "transfer-inputs.csv")}
    assert len(rows) == len(forecasts) == len(set(map(key, rows)))
    required = set()
    for row in rows:
        c = forecasts[key(row)]
        assert all(
            row[k] == c[k] for k in ("year", "cik", "peers", "phase", "cycle", *MODELS)
        )
        if row["remainder"]:
            required.update(
                (int(row["year"]), k) for k in [row["cik"], *row["peers"].split()]
            )
        else:
            assert row["reason"]
    assert required == set(numbers)
    # Locate the original annual observations independently by accession.
    yearly = {}
    for cycle, batch in sorted({(c["cycle"], c["origin"]) for c in forecasts.values()}):
        path = BASE.parent / ("cycle-" + cycle)
        for r in statements(path / f"{batch}-actual.jsonl.gz"):
            if key(r) in required and r.get("accession") == numbers[key(r)]["annual"]:
                yearly[key(r)] = r
    assert required == set(yearly)
    checked = Counter()
    financials = {}
    for (year, cik), row in numbers.items():
        fy, q1 = yearly[year, cik], quarters[year, 1, cik]
        assert row["quarter"] == q1["accession"]
        assert fy["end"] == f"{year}-12-31" and fy["filed"] > fy["end"]
        fy_tags, full = amounts(fy, year, "01-01", "12-31")
        q1_tags, first = amounts(q1, year, "01-01", "03-31")
        assert set(row["concepts"].split()) == fy_tags & q1_tags and row["concepts"]
        for y, metric, tags, amount in (
            (year, "sales", TAGGED, first[0]),
            (year - 1, "prior", TAGGED, first[1]),
            (year, "income", {"NetIncomeLoss"}, first[2]),
        ):
            evidence = {
                D(str(v))
                for t, s, e, v in fy["facts"]
                if t in tags and s == f"{y}-01-01" and e == f"{y}-03-31"
            }
            assert not evidence or evidence == {amount}
            checked[metric] += bool(evidence)
        residual = tuple(a - b for a, b in zip(full, first))
        for p, raw in (("fy", full), ("q1", first), ("remainder", residual)):
            assert raw == tuple(D(row[p + "_" + k]) for k in ("sales", "prior", "net"))
            financials[year, cik, p] = vector(*raw)
    print(
        "Unique issuer periods",
        len(numbers),
        "with Q1 evidence in annual extracts",
        dict(checked),
    )
    for row in [r for r in rows if r["remainder"]]:
        for label, period in (
            ("known_annual", "fy"),
            ("first_quarter", "q1"),
            ("remainder", "remainder"),
        ):
            members = [row["cik"], *row["peers"].split()]
            vals = [financials[int(row["year"]), k, period] for k in members]
            assert MATH["joint_direction"](MATH["spreads"](vals)) == row[label]
    stats = read(ROOT / "transfer-summary.csv")
    for phase in ("early", "final"):
        panel = [r for r in rows if r["phase"] == phase and r["remainder"]]
        for metric in ("known_annual", "remainder"):
            expected = [
                r for r in stats if r["measure"] == metric and r["phase"] == phase
            ]
            coverage(panel, phase, expected, metric)
            exposure.extend(linked(phase, metric, panel))


def run():
    verify()
    sample, exposure, forecasts = [], [], {}
    inputs = {
        (r["year"], r["quarter"], r["cik"]): r
        for r in statements(ROOT / "inputs.jsonl.gz")
    }
    for phase in ("early", "final"):
        actuals = {
            (r["year"], r["quarter"], r["cik"]): r
            for r in statements(ROOT / f"{phase}-actual.jsonl.gz")
        }
        assert actuals.keys().isdisjoint(inputs)
        calls = read(ROOT / f"{phase}-grades.csv")
        for c in calls:
            year = int(c["year"])
            assert c["as_of"] == f"30/06/{year}" and key(c) not in forecasts
            forecasts[key(c)] = c
            check_quarter(inputs, sample, c, year, 1, "first_quarter")
            check_quarter(inputs, sample, c, year - 1, 3, "seasonal")
            if c["actual"]:
                check_quarter(actuals, sample, c, year, 3, "actual")
            else:
                assert c["reason"]
        cohort = [c for c in calls if c["actual"]]
        coverage(cohort, phase, read(ROOT / f"{phase}-metrics.csv"), "actual")
        exposure.extend(linked(phase, "actual", cohort))
    transfer(inputs, forecasts, exposure)
    save("interim-example.csv", sample)
    save("interim-linked.csv", exposure)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions.")
    run()
