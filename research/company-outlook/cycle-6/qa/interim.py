"""Reconstruct the selected historical cohorts and quarterly comparisons independently."""

from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import csv
import json
from fractions import Fraction
from statistics import median
import sys

from review6 import (
    C2,
    C3,
    C4,
    C5,
    HERE,
    PHASES,
    data,
    history,
    indexed,
    inputs,
    label,
    records,
    same,
    score,
    stamp,
    support,
)
from archives import raw
from financial import SCOPE
from statistics_check import compare, intervals, scores

AREA = HERE / "interim"
YEARS = (2013, 2015, 2017, 2019, 2021, 2023, 2025)
METHODS = ("first_quarter", "seasonal", "v6", "neutral", "persistence")


def csv_rows(name):
    return records(AREA / (name + ".csv"))


def by_key(name):
    lines = inputs(AREA / (name + ".jsonl.gz"))
    result = {(r["year"], r["quarter"], r["cik"]): r for r in lines}
    assert len(result) == len(lines)
    return result


def quarterly(job):
    issuer, source, lines = job
    doc = json.loads(raw(source))
    assert str(doc["cik"]).zfill(10) == issuer
    wanted = {
        (r["accession"], r["filed"], "Q" + str(r["quarter"])): Counter()
        for r in lines
        if r["accession"]
    }
    for name, account in doc["facts"]["us-gaap"].items():
        if name not in (*SCOPE, "NetIncomeLoss"):
            continue
        for unit, values in account["units"].items():
            if unit.upper() != "USD":
                continue
            for f in values:
                key = (f["accn"], f["filed"], f.get("fp"))
                if key in wanted and f["form"] == "10-Q":
                    wanted[key][name, f.get("start"), f["end"], f["val"]] += 1
    for r in lines:
        key = (r["accession"], r["filed"], "Q" + str(r["quarter"]))
        assert Counter(map(tuple, r["facts"])) == wanted.get(key, Counter())
    return len(lines)


def archives(evidence):
    source = {r["cik_or_quarter"]: r for r in csv_rows("sources")}
    first = {}
    for k, r in source.items():
        if "q" not in k:
            continue
        for row in csv.DictReader(
            raw(r).decode().splitlines(), delimiter="\t", quoting=csv.QUOTE_NONE
        ):
            if (
                row["form"] != "10-Q"
                or row["fp"] not in ("Q1", "Q3")
                or not row["period"]
            ):
                continue
            y, q, cik = int(row["period"][:4]), int(row["fp"][1]), row["cik"].zfill(10)
            end, last = ("0331", "0630") if q == 1 else ("0930", "1231")
            if (
                row["period"] != f"{y}{end}"
                or not row["period"] < row["filed"] <= f"{y}{last}"
            ):
                continue
            candidate = row["filed"], row["adsh"]
            key = y, q, cik
            first[key] = min(first.get(key, candidate), candidate)
    grouped = defaultdict(list)
    for key, item in evidence.items():
        assert first.get(key, ("", "")) == (
            item["filed"].replace("-", ""),
            item["accession"],
        )
        grouped[key[2]].append(item)
    with ProcessPoolExecutor(3) as workers:
        total = sum(
            workers.map(
                quarterly, [(k, source[k], v) for k, v in grouped.items()], chunksize=5
            )
        )
    print("Verified", total, "10-Q requests in", len(grouped), "archives")


def group(y, q, members, evidence):
    growth, margin, reports = [], [], []
    for i, cik in enumerate(members):
        row = evidence[y, q, cik]
        prefix = "peer_" if i else "target_"
        if not row["accession"]:
            return prefix + "no_filing", cik
        reports.append(row["accession"])
        start, end = ("01-01", "03-31") if q == 1 else ("07-01", "09-30")
        amounts, tags = [], set(SCOPE[:3])
        for year in (y, y - 1):
            matches = [
                (t, v)
                for t, a, b, v in row["facts"]
                if (a, b) == (f"{year}-{start}", f"{year}-{end}")
            ]
            unique = set(v for t, v in matches if t in SCOPE)
            if len(unique) != 1 or min(unique) <= 0:
                return prefix + "ambiguous_or_missing_sales", cik
            amounts.append(Fraction(unique.pop()))
            tags.intersection_update(t for t, v in matches)
            if year == y:
                profit = set(v for t, v in matches if t == "NetIncomeLoss")
                if len(profit) != 1:
                    return prefix + "ambiguous_or_missing_profit", cik
                income = profit.pop()
        if not tags:
            return prefix + "sales_scope", cik
        growth.append(100 * (amounts[0] / amounts[1] - 1))
        margin.append(100 * income / amounts[0])
    a, b = [r[0] - median(r[1:]) for r in (growth, margin)]
    t = Fraction(1, 10**10)
    direction = (
        "positive"
        if a > 1 + t and b > Fraction(1, 2) + t
        else "negative"
        if a < -1 - t and b < -Fraction(1, 2) - t
        else "neutral"
    )
    return direction, float(a), float(b), " ".join(reports)


def check_group(r, result, field):
    direction, g, m, acc = result
    prefix = "" if field == "actual" else field + "_"
    assert r[field] == direction and r[prefix + "accessions"] == acc
    same(r[prefix + "growth"], g, "1e-8")
    same(r[prefix + "margin"], m, "1e-8")


def sample(evidence, attempts, calls):
    omit, _, _, _, _, pending = history()
    wanted = set()
    remaining = set(attempts)
    for ix, folder in enumerate((C2, C3, C4, C5), 2):
        for phase in PHASES:
            data_set = indexed(inputs(folder / f"{phase}-baseline.jsonl.gz"))
            for source in records(folder / f"{phase}-predictions.csv"):
                y, cik = int(source["year"]), source["cik"]
                if y not in YEARS:
                    continue
                key = (y, cik)
                remaining.remove(key)
                t = attempts[key]
                members = [cik, *source["peers"].split()]
                raw_rows = [data_set[y, k] for k in members]
                assert all(row["sic"] == t["sic"] for row in raw_rows)
                assert (
                    t["as_of"] == f"30/06/{y}"
                    and t["annual_accession"] == source["accession"]
                )
                assert int(t["cycle"]) == ix and t["origin"] == phase
                assert t["phase"] == ("early" if y < 2021 else "final")
                assert t["peers"] == source["peers"] and len(set(members)) == len(
                    members
                )
                if not omit.isdisjoint(members) or (
                    y == 2025 and not pending.isdisjoint(members)
                ):
                    assert t["reason"] == "reserved"
                    continue
                if any(row["end"] != f"{y - 1}-12-31" for row in raw_rows):
                    assert t["reason"] == "fiscal_end"
                    continue
                if any(support(row)[0] for row in raw_rows):
                    assert t["reason"] == "sales", key
                    continue
                profile = [data(dict(roster_end=row["end"]) | row) for row in raw_rows]
                if len(set(m["rev"] for m in profile)) < len(profile):
                    assert t["reason"] == "matching_sales"
                    continue
                assert t["v6"] == score(profile)[1] and t["persistence"] == label(
                    profile
                )
                wanted.update(
                    (yr, q, k) for k in members for yr, q in [(y, 1), (y - 1, 3)]
                )
                for field, yr, q in (("first_quarter", y, 1), ("seasonal", y - 1, 3)):
                    result = group(yr, q, members, evidence)
                    if len(result) == 2:
                        assert (
                            t["reason"] == field + "_" + result[0]
                            and t["unavailable"] == result[1]
                        )
                        break
                    if key in calls:
                        check_group(calls[key], result, field)
                else:
                    assert not t["reason"] and calls[key]["neutral"] == "neutral"
                    assert {
                        k: v for k, v in t.items() if k != "unavailable"
                    }.items() <= calls[key].items()
    assert not remaining and wanted == evidence.keys()
    assert {k for k, t in attempts.items() if not t["reason"]} == calls.keys()


def evaluate(p, calls, outcomes):
    grades = indexed(csv_rows(p + "-grades"))
    assert grades.keys() == {k for k, c in calls.items() if c["phase"] == p}
    seen = set()
    for (y, cik), r in grades.items():
        c = calls[y, cik]
        assert all(c[k] == r[k] for k in c if k != "reason")
        members = [cik, *c["peers"].split()]
        seen.update((y, 3, k) for k in members)
        result = group(y, 3, members, outcomes)
        if len(result) == 2:
            assert not r["actual"] and (r["reason"], r["unavailable"]) == result
        else:
            assert not r["reason"]
            check_group(r, result, "actual")
    assert seen == outcomes.keys()
    rows = [r for r in grades.values() if r["actual"]]
    metrics = {m: scores(rows, m) for m in METHODS}
    for row in csv_rows(p + "-metrics"):
        m = row["model"]
        paired = [dict(r, v6=r["seasonal"], choice=r[m]) for r in rows]
        compare(row, metrics[m] | intervals(paired, "choice"))
    a, b = metrics["first_quarter"], metrics["seasonal"]
    lower = intervals([dict(r, v6=r["seasonal"]) for r in rows], "first_quarter")[
        "cik_gain_low"
    ]
    tests = dict(
        gain=100 * (a["hits"] - b["hits"]) >= 3 * len(rows),
        issuer=lower > 0,
        other=all(a["hits"] > metrics[m]["hits"] for m in METHODS[2:]),
        reversals=a["reversals"] <= b["reversals"],
    )
    groups = {(r["dimension"], r["value"]): r for r in csv_rows(p + "-groups")}
    for d in ("year", "sic", "cycle"):
        checks = []
        for name in set(r[d] for r in rows):
            subset = [r for r in rows if r[d] == name]
            item = groups.pop((d, name))
            assert len(subset) == int(item["n"])
            for m in METHODS:
                assert int(item[m]) == sum(r[m] == r["actual"] for r in subset)
            if len(subset) >= 30:
                checks.append(
                    100 * (int(item["first_quarter"]) - int(item["seasonal"]))
                    >= -5 * len(subset)
                )
        if d != "cycle":
            tests[d] = bool(checks) and all(checks)
    assert not groups
    for k in ("balanced_accuracy", "macro_f1"):
        tests[k] = a[k] >= b[k] - 0.01
    tests["all_pass"] = all(tests.values())
    assert {k: str(v) for k, v in tests.items()} == csv_rows(p + "-limits")[0]
    print(
        p,
        len(calls.keys() & grades.keys()),
        len(rows),
        {m: v["hits"] for m, v in metrics.items()},
        tests,
    )


if __name__ == "__main__":
    times = [stamp(HERE, "final")] + [
        stamp(AREA, x) for x in ("method", "forecasts", "early", "final")
    ]
    assert times == sorted(set(times))
    opening = by_key("inputs")
    outcomes = {p: by_key(p + "-actual") for p in PHASES}
    calls = indexed(csv_rows("predictions"))
    sample(opening, indexed(csv_rows("attempts")), calls)
    all_data = opening.copy()
    for phase in PHASES:
        new = outcomes[phase]
        assert all_data.keys().isdisjoint(new)
        assert not {
            r["accession"] for r in all_data.values() if r["accession"]
        }.intersection(r["accession"] for r in new.values())
        all_data.update(new)
        evaluate(phase, calls, new)
    if "--sources" in sys.argv:
        archives(all_data)
