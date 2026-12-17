"""Independent financial oracle. Only CSV, original extracts and registered formulas are inputs."""

from collections import Counter, defaultdict
from fractions import Fraction as F
from math import isclose
from statistics import median

from archives import NEW, REVENUE, SALES, members, read, rows


def equal(row, key, want):
    got = row[key]
    if want is None:
        assert got == "", (row.get("cik"), key, got, want)
    elif isinstance(want, (int, float, F)) and not isinstance(want, bool):
        assert got != "" and isclose(float(got), float(want), abs_tol=1e-9, rel_tol=1e-10), (
            row.get("cik"),
            key,
            got,
            want,
        )
    else:
        assert got == str(want), (row.get("cik"), key, got, want)


def label(g, m):
    if g is None or m is None:
        return ""
    tiny = F(1, 10**10)
    for sign, call in ((1, "positive"), (-1, "negative")):
        if sign * g > 1 + tiny and sign * m > F(1, 2) + tiny:
            return call
    return "neutral"


def delta(values):
    if None in values:
        return None
    return values[0] - median(values[1:])


def decide(z, flag):
    g, m = z["g3"], z["m3"]
    third = label(g, m)
    nine = label(z["gn"], z["mn"])

    def adjust(q, b, a):
        return None if a is None or b is None else q + (b - a) / 2

    result = {
        "third": third,
        "nine": nine,
        "neutral": "neutral",
        "accel": label(adjust(g, g, z["g2"]), m),
        "net": label(g, adjust(m, m, z["m2"])),
        "operating": label(g, adjust(m, z["o3"], z["o2"])),
        "scope": "" if flag else third,
        "abstain": third if third == nine else "",
    }
    for k in ["debt", "cash", "industry", "stability"]:
        sign = {"positive": 1, "neutral": 0, "negative": -1}[third]
        result[k] = "" if z[k] is None else ("neutral" if sign * z[k] < -F(1, 10**10) else third)
    return result


def simulations():
    cases = rows("simulations.csv")
    scenarios = set()
    for v, r in zip(cases, rows("simulation-results.csv"), strict=True):
        assert v["id"] == r["id"]
        keys = list(v)[1:15]
        scenarios.add(tuple(v[k] for k in keys))
        a = {k: F(v[k]) for k in keys}
        z = {
            "industry": 0,
            "gn": (a["sales9"] - 3000000) / 30000,
            "mn": 100 * a["net9"] / a["sales9"] - 5,
            "cash": 100 * (a["cfo9"] - a["net9"]) / a["sales9"] - 1,
            "debt": a["op9"] / a["interest"] - 5,
            "stability": a["assets"] / a["liabilities"] - F(3, 2),
        }
        for q in "23":
            z["g" + q] = (a["s" + q] - 1000000) / 10000
            z["o" + q] = 100 * a["op" + q] / a["s" + q] - 10
            z["m" + q] = 100 * a["net" + q] / a["s" + q] - 5
        for k, value in z.items():
            equal(r, "gap_" + k, value)
        for k, value in decide(z, abs(a["deal"]) * 20 > a["sales9"]).items():
            equal(r, k, value)
            if k in v:
                equal(v, k, value)
    assert len(scenarios) == len(cases) >= 1000
    print(len(cases), "unique controls, all signals")


def amount(x, tag, start, end):
    vals = {F(str(v)) for t, s, e, v in x["facts"] if s == start and e == end and t == tag}
    if len(vals) == 1:
        return vals.pop()


def price(x, start, end):
    tags = {t for t, s, e, _ in x["facts"] if s == start and e == end and t in SALES}
    vals = {F(str(v)) for t, s, e, v in x["facts"] if s == start and e == end and t in REVENUE}
    return (next(iter(vals)), tags) if len(vals) == 1 and min(vals) > 0 and tags else (None, set())


def period(x, y, q):
    start, end = {
        "1": ("01-01", "03-31"),
        "2": ("04-01", "06-30"),
        "3": ("07-01", "09-30"),
        "n": ("01-01", "09-30"),
        "a": ("01-01", "12-31"),
    }[q]
    s, e = f"{y}-{start}", f"{y}-{end}"
    sales, t = price(x, s, e)
    prior, v = price(x, f"{y - 1}-{start}", f"{y - 1}-{end}")
    profit = amount(x, "NetIncomeLoss", s, e)
    if not t & v or profit is None:
        return {}
    op = amount(x, "OperatingIncomeLoss", s, e)
    return {
        "sales": sales,
        "prior": prior,
        "profit": profit,
        "tags": t & v,
        "g": 100 * (sales - prior) / prior,
        "m": 100 * profit / sales,
        "o": 100 * op / sales if op is not None else None,
    }


def company(y, h, t):
    a, b, n = period(h, y, "2"), period(t, y, "3"), period(t, y, "n")
    if not b or not n or not (b["tags"] & n["tags"]):
        return {}
    tags = b["tags"] & n["tags"] & a.get("tags", set())
    if not tags:
        a = {}

    def value(tag, instant=False):
        return amount(t, tag, None if instant else f"{y}-01-01", f"{y}-09-30")

    cfo = value("NetCashProvidedByUsedInOperatingActivities")
    assets, liabs = value("AssetsCurrent", True), value("LiabilitiesCurrent", True)
    cover, income = value("InterestExpenseNonoperating"), value("OperatingIncomeLoss")
    flags = set()
    for tag in ["PaymentsToAcquireBusinessesNetOfCashAcquired", "ProceedsFromDivestitureOfBusinesses"]:
        money = value(tag)
        if money is not None and abs(money) * 20 > n["sales"]:
            flags.add("deal")
    if value("IncomeLossFromDiscontinuedOperationsNetOfTax"):
        flags.add("discontinued")
    for yr, key in [(y, "sales"), (y - 1, "prior")]:
        half, tags2 = price(h, f"{yr}-01-01", f"{yr}-06-30")
        tags = tags & tags2
        if not tags:
            flags.add("missing_half")
        elif abs(half + b[key] - n[key]) * 1000 > n[key]:
            flags.add("sales_bridge")
    return {
        "g2": a.get("g"),
        "m2": a.get("m"),
        "o2": a.get("o"),
        "g3": b["g"],
        "m3": b["m"],
        "o3": b["o"],
        "gn": n["g"],
        "mn": n["m"],
        "flags": flags,
        "cash": 100 * (cfo - n["profit"]) / n["sales"] if cfo is not None else None,
        "debt": income / cover if income is not None and cover and cover > 0 else None,
        "stability": assets / liabs if assets is not None and assets >= 0 and liabs and liabs > 0 else None,
    }


def grouping(values, kind):
    ordered = sorted(values)
    if kind == "forwardExt":
        if len(ordered) >= 3:
            low, mid, high = ordered[-3:]
            yield (mid[1], low[1], high[1])
        return
    while len(ordered) >= 3:
        chunks = [ordered[i : i + 3] for i in range(len(ordered) - 2)]
        if kind == "forwardMix":
            chunks = [x for x in chunks if any(item[2] != "US" for item in x)]
        if not chunks:
            return
        low, mid, high = min(chunks, key=lambda x: (x[2][0] / x[0][0], tuple(item[1] for item in x)))
        yield (mid[1], low[1], high[1])
        for item in [low, mid, high]:
            ordered.remove(item)


def scoring(group, r):
    matrix = []
    for a in group:

        def val(tag, year=2025, instant=False, a=a):
            return amount(a, tag, None if instant else f"{year}-01-01", f"{year}-12-31")

        fy = period(a, 2025, "a")
        s, p, earn = fy["sales"], fy["prior"], fy["profit"]
        prev = val("NetIncomeLoss", 2024)
        if prev is None:
            prev = val("ProfitLoss", 2024)
        assert prev > 0
        capex = val("PaymentsToAcquirePropertyPlantAndEquipment")
        if capex is None:
            capex = val("PaymentsToAcquireProductiveAssets")
        fcf = val("NetCashProvidedByUsedInOperatingActivities") - abs(capex)
        debt = val("LongTermDebt", instant=True)
        if debt is None:
            debt = val("LongTermDebtCurrent", instant=True) + val("LongTermDebtNoncurrent", instant=True)
        matrix.append(
            [
                fy["g"],
                100 * (earn - prev) / prev,
                fy["m"],
                100 * fcf / s,
                -100 * debt / s,
                val("AssetsCurrent", instant=True) / val("LiabilitiesCurrent", instant=True),
                fy["m"] - 100 * prev / p,
            ]
        )
    parts = []
    for col, w, scale in zip(zip(*matrix), [12, 10, 10, 5, 2, 1, 5], [20, 30, 20, 15, 30, F(4, 5), 5]):
        parts.append(round(max(0, min(w, float(w * (1 + delta(col) / scale) / 2))), 1))
    assert parts == list(map(float, r["annual_parts"].split())), (r["cik"], parts, r["annual_parts"])


def additions(r):
    points = list(map(float, r["annual_parts"].split()))
    assert len(points) == 7 and all(0 <= x <= w for x, w in zip(points, [12, 10, 10, 5, 2, 1, 5]))
    g = round(min(12, max(0, 6 + float(r["input_g3"]) / 20 * 6)), 1)
    m = round(min(10, max(0, 5 + float(r["input_m3"]) / 20 * 5)), 1)
    for key, extra, scale in [("v6", 0, 45), ("growth", g, 57), ("margin", m, 55), ("both", m + g, 67)]:
        score = round(round(sum(points) + extra, 1) / scale * 100, 1)
        equal(r, key + "_score", score)
        equal(r, key, "positive" if score >= 65 else "negative" if score < 35 else "neutral")


def test():
    simulations()
    prior = {(int(r["year"]), r["cik"]): r for r in rows("../cycle-8/predictions.csv")}
    known = {
        (int(r["year"]), r["cik"]): r for s in ["early", "final"] for r in rows(f"../cycle-8/{s}-grades.csv")
    }
    interim = {
        (int(r["year"]), r["cik"])
        for s in ["early", "final"]
        for r in rows(f"../cycle-6/interim/{s}-grades.csv")
        if r["actual"]
    }
    assert len(interim) == 290 and len(known) == len(prior) == 1680
    data = {
        (r["fiscal_year"], r["cik"], r["quarter"]): r
        for name in ["inputs"] + [s + "-inputs" for s in NEW]
        for r in read(name + ".jsonl.gz")
    }
    q = {(y, k): company(y, data[y, k, 2], r) for (y, k, j), r in data.items() if j == 3}
    eligible = {
        (int(r["year"]), r["cik"]): r
        for r in rows("../cycle-7/attempts.csv")
        if r["annual_reason"] == "incomplete"
    }
    assert set(eligible) == {(int(r["year"]), r["cik"]) for r in rows("attempts.csv")}
    base = {}
    for phase in ["../cycle-6/early-baseline", "../cycle-7/baseline-2020", "../cycle-6/final-baseline"]:
        for r in read(phase + ".jsonl.gz"):
            if r["year"] != 2020 and r["year"] % 100 != 6:
                continue
            key = (2020 if r["year"] == 2020 else r["year"] // 100, r["cik"])
            if key in eligible:
                assert r["filed"] <= f"{key[0]}-06-30" and r["accession"] == eligible[key]["accession"]
                base[key] = r
    assert base.keys() == eligible.keys()
    buckets = defaultdict(list)
    fy = {}
    for (y, k), r in base.items():
        fy[y, k] = a = period(r, y - 1, "a")
        if a and q[y, k] and q[y, k]["g2"] is not None:
            buckets[y, r["sic"]].append((a["sales"], k))
    target = {}
    for (y, sic), batch in buckets.items():
        count = Counter(v for v, _ in batch)
        for k, l, h in grouping([x for x in batch if count[x[0]] == 1], "history"):
            target[y, k] = l + " " + h
    fresh = rows("predictions.csv")
    assert target == {(int(r["year"]), r["cik"]): r["peers"] for r in fresh if r["quarter"] == "1"}
    assert {(y, c) for y, c in prior if y <= 2024 and (y + 1, c) not in interim} == {
        (int(r["year"]), r["cik"]) for r in fresh if r["quarter"] == "3"
    }
    print(
        "Historical eligible alternatives",
        len(eligible),
        "Q1 chosen",
        len(target),
        "Q3 diagnostics",
        len(fresh) - len(target),
    )
    for sample, folder in NEW.items():
        markets = defaultdict(list)
        for r in rows(folder + "/attempts.csv"):
            if r["reason"] in ("unpaired", "peer", "target"):
                markets[r["sic"]].append((F(r["revenue"]), r["cik"], r["country"]))
        picked = {k: l + " " + h for batch in markets.values() for k, l, h in grouping(batch, sample)}
        assert picked == {r["cik"]: r["peers"] for r in rows(sample + ".csv")}
        for a in read(folder + "/baseline.jsonl.gz"):
            key = 2026, a["cik"]
            base[key] = a
            fy[key] = period(a, 2025, "a")
    actual = {
        (r["fiscal_year"], r["cik"], r["quarter"]): r
        for phase in ["early", "final"]
        for r in read(phase + "-outcomes.jsonl.gz")
    }
    signed = {(v["sample"], v["year"], v["cik"]): v for v in fresh + rows("known-predictions.csv")}
    graded = Counter()
    tested = Counter()
    roster = {r["cik"] for r in rows("../cycle-6/roster-2026.csv")}
    for source in ["early-grades", "final-grades", "known-grades", *NEW]:
        for r in rows(source + ".csv"):
            sample = r["sample"]
            y = int(r["year"])
            ids = members(r)
            tested[sample] += 1
            key = y, r["cik"]
            if sample not in NEW:
                prediction = signed.pop((sample, r["year"], r["cik"]))
                assert all(r[k] == v for k, v in prediction.items())
                assert int(r["roster2026"]) == int(r["cik"] in roster)
            assert r["as_of"] == ("13/12/2026" if sample in NEW else "12/12/" + r["year"])
            for j, name in [(2, "second"), (3, "interim")]:
                assert r[name + "_accessions"].split() == [data[y, k, j].get("accession", "-") for k in ids]
            reports = [q[y, k] for k in ids]
            z = {f: delta([a[f] for a in reports]) for f in reports[0] if f != "flags"}
            z["industry"] = median(a["g3"] for a in reports[1:])
            flags = set().union(*(a["flags"] for a in reports))
            assert flags == set(r["risks"].split())
            for field, value in z.items():
                equal(r, "input_" + field, value)
            for field, value in decide(z, flags).items():
                equal(r, field, value)
            if sample in ("known", "q3early", "q3final"):
                for f in [
                    "peers",
                    "annual_accessions",
                    "persistence",
                    "third",
                    "nine",
                    "annual_parts",
                    "v6",
                    "growth",
                    "margin",
                    "both",
                ]:
                    equal(r, f, prior[key][f])
            else:
                assert r["annual_accessions"].split() == [base[y, k]["accession"] for k in ids]
                equal(r, "persistence", label(*[delta([fy[y, k][f] for k in ids]) for f in ["g", "m"]]))
            if sample in ("forward", "forwardMix"):
                scoring([base[y, k] for k in ids], r)
            if sample in ("forward", "forwardMix", "q3early", "q3final", "known"):
                additions(r)
            else:
                assert not any(r[k] for k in ["v6", "growth", "margin", "both"])
            if sample in NEW:
                continue
            if sample == "known":
                for f in ["actual", "missing"]:
                    equal(r, f, known[key][f])
                equal(r, "outcome_accessions", known[key]["q1_accessions"])
            else:
                j = int(r["quarter"])
                reports = [actual[y + 1, k, j] for k in ids]
                assert [a.get("accession", "-") for a in reports] == r["outcome_accessions"].split()
                amounts = [period(a, y + 1, str(j)) for a in reports]
                g, m = [delta([v.get(f) for v in amounts]) for f in ["g", "m"]]
                equal(r, "actual", label(g, m))
                equal(r, "actual_g", g)
                equal(r, "actual_m", m)
                assert bool(r["missing"]) != bool(r["actual"])
            if r["actual"]:
                graded[sample] += 1
    assert not signed
    print("Financial checks by sample", dict(tested), "eligible grades", dict(graded))


if __name__ == "__main__":
    test()
