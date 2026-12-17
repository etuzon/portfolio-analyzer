"""Check shipped report data against the independently verified local ledgers."""

import re
from baseline import *


def software():
    root = R / "f011-cycle14-test"
    used = []
    runs = set()
    passed = skipped = 0
    for r in read("regression.csv"):
        name = r["batch"]
        suite = C / "suites" / (name + ".txt")
        paths = suite.read_text().splitlines()
        used += paths
        same(r, files=len(paths), inventory_sha256=digest(suite.read_bytes()))
        candidates = {
            p
            for p in root.glob("20*/" + name + ".log")
            if digest(p.read_bytes()) == r["log_sha256"]
        }
        assert candidates, name
        runs.update(p.parent for p in candidates)
        for file in candidates:
            text = file.read_text()
            last = text.splitlines()[-1]
            match = re.match(
                r"^(\d+) passed(?:, (\d+) skipped)?(?:, \d+ warnings?)? in ", last
            )
            assert match, last
            same(r, passed=int(match[1]), skipped=int(match[2] or 0))
            if r["skipped"] != "0":
                assert "Opt-in bounded local AI acceptance" in text
            assert text.count("SKIPPED [1]") == int(r["skipped"])
        passed += int(r["passed"])
        skipped += int(r["skipped"])
    assert any(
        (d / "regression.csv").exists()
        and (d / "regression.csv").read_bytes() == (C / "regression.csv").read_bytes()
        for d in runs
    )
    assert len(used) == len(set(used))
    assert set(used) == {str(p.relative_to(B)) for p in (B / "tests").rglob("test*.py")}
    print(
        "Matched QA inventory to",
        len(used),
        "software test files and owner’s seven log summaries.",
        passed,
        "passed,",
        skipped,
        "opt-in skipped.",
    )


def payload():
    raw = (C / "report/index.html").read_text()
    data, end = json.JSONDecoder().raw_decode(raw.split("const data=", 1)[1])

    def unpack(k):
        keys, *rows = data.pop(k)
        assert len(keys) == len(set(keys)) and all(len(keys) == len(r) for r in rows)
        return [dict(zip(keys, row, strict=True)) for row in rows]

    total = 0
    for k in [
        "benchmarks",
        "metrics",
        "q3",
        "regressions",
        "loss",
        "mechanisms",
        "quality_stats",
        "eps",
        "epscases",
        "organic",
    ]:
        file = {
            "eps": "earnings/results",
            "epscases": "earnings/evaluated",
            "organic": "finance/cases",
        }.get(k, k)
        actual = unpack(k)
        assert actual == read(file + ".csv"), k
        total += len(actual)
    sector = unpack("sectors")
    assert sector == [
        r for r in read("groups.csv") if r["group"] != "sic" or int(r["graded"]) >= 10
    ]
    years = unpack("years")
    assert years == [
        r
        for r in read("q3_groups.csv")
        if r["sample"] == "all" and r["group"] == "year" and r["control"] == "nine"
    ]
    windows = unpack("windows")
    panels = read(P / "cycle-12/forward/panels.csv")
    assert len(windows) == len(panels)
    for a, b in zip(windows, panels):
        assert all(a[k] == b[k] for k in ("open", "deadline", "calls"))
    sources = data.pop("sources")
    expected = {}
    for file, keys in [
        ("finance/sources", ["source"]),
        ("finance/checks", ["source"]),
        ("earnings/annual", ["id", "year"]),
        ("links/reports", ["key"]),
    ]:
        for r in read(file + ".csv"):
            if r["url"]:
                k = "".join(r[i] for i in keys)
                assert k not in expected
                expected[k] = r["url"]
    assert sources == expected
    print(
        "Verified",
        total,
        "embedded rows,",
        len(sector),
        "industry and other groups,",
        len(years),
        "horizon-year comparisons,",
        len(windows),
        "windows and",
        len(sources),
        "receipt URLs.",
    )
    key = lambda r: (r["year"], r["cik"])
    names = {
        key(r): r["name"]
        for r in read(P / "cycle-13/population.csv")
        if r["sample"] == "exposed"
    }
    urls = {
        (int(r["year"]), r["period"], r["cik"]): r
        for r in read(P / "cycle-13/amounts.csv")
        if r["sample"] == "exposed"
    }
    factors = {key(r): r for r in read("factors.csv")}
    obs = {
        (r["horizon"], *key(r)): r
        for kind, h in [("own", "q1"), ("peer", "future")]
        for r in read(kind + ".csv")
        if r["horizon"] == h
    }
    common = Counter()
    blank = Counter()
    correct = Counter()
    for r in unpack("cases"):
        h, y, c = r["h"], r["y"], r["cik"]
        row = obs.pop((h, y, c))
        q = h == "q1"
        method = "finished" if q else "smooth"
        control = "q3" if q else "persistence"
        source_period = "Q3" if q else "FY"
        year = int(y) - (not q)
        date = y + "-12-12"
        sales = factors[y, c][method]
        matched = all(
            row[k] for k in ["actual", method, control] + (["season"] if q else [])
        )
        assert (r["call"], r["actual"], r["ref"]) == (
            row[method],
            row["actual"],
            row[control],
        )
        assert (
            r["common"] == int(matched)
            and r["sic"] == row["sic"]
            and r["name"] == names[y, c]
        )
        assert r["x"] == (round(float(sales), 4) if sales else None)
        for k, t, w in [
            ("source", source_period, year),
            ("prior", source_period, year - 1),
            ("outcome", "Q1" if q else "FY", int(y) + 1),
        ]:
            receipt = urls[w, t, c]
            assert r[k] == receipt["url"]
            if r[k]:
                assert r[k].startswith("https://www.sec.gov/Archives/edgar/data/")
                assert (receipt["filed"] > date) == (k == "outcome")
                assert (receipt["accepted"][:10] > date) == (k == "outcome")
            else:
                blank[h, k] += 1
        if matched:
            common[h] += 1
            for target in ["ref", "call"]:
                correct[h, target] += r["actual"] == r[target]
    assert not obs and common == dict(future=225, q1=201)
    assert correct == {
        ("q1", "call"): 99,
        ("q1", "ref"): 106,
        ("future", "call"): 99,
        ("future", "ref"): 92,
    }
    assert not data, list(data)
    print(
        "Verified all 1,631 case rows including references, actuals, factor values, dated filing links, hit counts and matched support.",
        dict(blank),
        "links unavailable.",
    )


if __name__ == "__main__":
    software()
    payload()
