"""Reconstruct eligibility, earnings comparisons, exclusions and prior exposure."""

from collections import defaultdict
from datetime import date, datetime, timedelta
from fractions import Fraction as Q
import gzip
import json
from math import isfinite, log
from statistics import median

from contracts import (
    HERE,
    SIX,
    C3,
    C4,
    PHASES,
    MAIN,
    PANELS,
    DAY,
    ids,
    inputs,
    records,
    stamp,
    data,
    DIMS,
    MACRO,
    METRICS,
    variants,
    support,
    score,
    same,
    position,
)
from evidence7 import annuals, SALES, INCLUDED, Q_TAGS, SCREEN

PERIOD = {
    "nine": ("01-01", "09-30"),
    "third": ("07-01", "09-30"),
    "next": ("04-01", "06-30"),
    "annual": ("01-01", "12-31"),
}
ADDITIONAL = (
    "margin_peers",
    "cash",
    "earnings",
    "margin",
    "sales",
    "operating",
    "service",
    "leverage",
    "change",
    "liquidity",
    "interest",
    "current_debt",
    "industry",
    "cycle",
    "rates",
)
OUTCOMES = ("next", "annual", "fourth")


def series(rows):
    result = {(int(r["year"]), r["cik"]): r for r in rows}
    assert len(rows) == len(result)
    return result


def table(name):
    return records(HERE / (name + ".csv"))


def evidence(name):
    return series(inputs(HERE / (name + ".jsonl.gz")))


def ready():
    dates = [stamp(HERE, k) for k in ("controls", "method", "forecasts", "early", "final")]
    assert dates == sorted(set(dates)) and dates[2].date() == date(2026, 12, 12)
    assert datetime.fromisoformat((HERE / "finance/diagnostic.utc").read_text().strip()) < dates[1]
    older = {int(r["year"]): r for folder in (C3, C4) for r in records(folder / "conditions.csv")}
    current = {int(r["year"]): r for r in table("conditions")}
    assert sorted(current) == list(range(2012, 2026))
    for y, r in current.items():
        assert r == older[y]
        assert date(y, 6, 1) <= DAY(r["released_et_0830"]) <= date(y, 6, 30)
        assert date(y, 6, 1) <= DAY(r["decision"]) <= date(y, 6, 30)
    MACRO.update(current)


def period(row, mode):
    if not row.get("accession"):
        return "no_original"
    a, b = PERIOD[mode]
    common = set(SALES)
    numbers = []
    for dy in (0, 1):
        y = int(row["fiscal_year"]) - dy
        obs = [(t, v) for t, begin, end, v in row["facts"] if (begin, end) == (f"{y}-{a}", f"{y}-{b}")]
        relevant = INCLUDED if dy else Q_TAGS
        assert all(type(v) in (float, int) and isfinite(v) for t, v in obs if t in relevant)
        revenue = {Q(str(v)) for t, v in obs if t in INCLUDED}
        if len(revenue) != 1 or min(revenue) <= 0:
            return "missing_or_conflicting_sales"
        common &= {t for t, v in obs}
        numbers.append(revenue.pop())
        if not dy:
            results = {Q(str(v)) for t, v in obs if t == "NetIncomeLoss"}
            if len(results) != 1:
                return "missing_or_conflicting_income"
            profit = results.pop()
    if not common:
        return "sales_basis"
    return *numbers, profit, common


def fourth(row, full, interim, base):
    if isinstance(full, str):
        return full
    if base["rev"] != full[1]:
        return "annual_recast"
    common = full[3] & interim[3]
    if not common:
        return "different_sales_concept"
    residual = [x - y for x, y in zip(full[:3], interim[:3])]
    year = row["fiscal_year"]
    for term, reported in [("interim", interim), ("direct", residual)]:
        if term == "direct" and min(residual[:2]) <= 0:
            return "nonpositive_residual"
        dates = ("01-01", "09-30") if term == "interim" else ("10-01", "12-31")
        for tag, s, e, v in row["facts"]:
            if tag not in Q_TAGS or not s or (s[5:], e[5:]) != dates:
                continue
            previous = s[:4] == str(year - 1)
            if tag == "NetIncomeLoss" and previous:
                continue
            field = 2 if tag == "NetIncomeLoss" else int(previous)
            if reported[field] != Q(str(v)):
                if term == "interim":
                    return "interim_recast"
                return "direct_income_difference" if field == 2 else "direct_sales_difference"
    return *residual, common


def direction(group):
    rates = [(100 * (s / p - 1), 100 * profit / s) for s, p, profit, tags in group]
    x, y = [v[0] - median(v[1:]) for v in zip(*rates)]
    return position(x, y), float(x), float(y)


def signals(record, terms, field):
    broken = next((i for i, item in enumerate(terms) if isinstance(item, str)), None)
    if broken is not None:
        assert not record[field] and not record[field + "_growth"] and not record[field + "_margin"]
        assert record[field + "_missing"] == ids(record)[broken]
        return ("target_" if broken == 0 else "peer_") + terms[broken]
    actual, g, m = direction(terms)
    assert record[field] == actual
    same(record[field + "_growth"], g)
    same(record[field + "_margin"], m)
    assert not record.get(field + "_missing")
    return "graded"


def initial():
    raw = evidence("inputs")
    meta = series(table("baseline"))
    assert raw.keys() == meta.keys()
    events = []
    terms = {}
    for (year, k), row in raw.items():
        t = meta[year, k]
        assert t["quarter"] == row.get("accession", "") and t["q3_filed"] == row.get("filed", "")
        flags = set()
        for ev in row["events"]:
            assert f"{year}-01-01" <= ev["filed"] <= f"{year}-12-12"
            events.append(dict(year=str(year), cik=k, **ev))
            flags.update(ev["flags"].split())
        assert t["flags"].split() == sorted(flags)
        issues = ["control_review"] if SCREEN.intersection(flags) else []
        pair = terms[year, k] = {field: period(row, field) for field in ("nine", "third")}
        issues.extend(field + "_" + a for field, a in pair.items() if isinstance(a, str))
        if all(isinstance(v, tuple) for v in pair.values()) and pair["nine"][3].isdisjoint(
            pair["third"][3]
        ):
            issues.append("sales_basis")
        assert t["interim"].split() == issues
    assert events == table("events")
    return raw, meta, terms


def calls():
    ready()
    raw, meta, terms = initial()
    annual = dict(annuals())
    checks = series(table("attempts"))
    assert annual.keys() == checks.keys()
    values, groups, sellers = {}, defaultdict(list), defaultdict(list)
    for key, r in annual.items():
        year, k = key
        assert r["filed"] <= f"{year}-06-30"
        t = checks[key]
        assert (r["sic"], r["accession"], r["name"]) == (t["sic"], t["accession"], t["name"])
        v = values[key] = data(r)
        groups[year, r["sic"]].append(key)
        if (v.get("rev") or 0) > 0:
            sellers[year, r["sic"], v["end"], v["rev"]].append(key)
    duplicates = {
        key: sorted(k for y, k in group) for group in sellers.values() if len(group) > 1 for key in group
    }
    ledger = series(table("predictions"))
    wanted = set()
    for (year, sic), cohort in groups.items():
        candidates, eligible = [], []
        for i, key in enumerate(sorted(cohort)):
            v = values[key]
            t = checks[key]
            assert t["batch"] == f"{year}-{sic}-{i // 10 + 1}"
            assert t["matching"].split() == duplicates.get(key, [])
            assert [m for m, j in zip(METRICS, DIMS) if v[j] is None] == t["gaps"].split(), key
            reason, tags = support(annual[key])
            assert tags == t["tags"].split(), (key, tags, t)
            if key in duplicates:
                reason = "matching_sales"
            if not reason and (v["end"] != date(year - 1, 12, 31) or v["older"] != f"{year - 2}-12-31"):
                reason = "off_calendar"
            if not reason and t["gaps"]:
                reason = "incomplete"
            if reason:
                assert t["reason"] == t["annual_reason"] == reason, (key, t, reason)
            else:
                candidates.append(key)
        if len(candidates) < 3:
            assert all(
                checks[k]["annual_reason"] == checks[k]["reason"] == "under_three" for k in candidates
            )
            continue
        wanted.update(candidates)
        eligible = [k for k in candidates if not meta[k]["interim"]]
        for key in candidates:
            v, t = values[key], checks[key]
            assert not t["annual_reason"] and meta[key].items() <= t.items()

            def rank(k):
                return abs(log(values[k]["rev"] / v["rev"])), k[1]

            def nearest(pool):
                return sorted((k for k in pool if k != key), key=rank)

            first = nearest(candidates)[:3]
            assert [k for y, k in first] == t["annual_peers"].split()
            if key not in eligible or len(eligible) < 3:
                assert (
                    key not in ledger
                    and t["reason"] == (t["interim"].split() or ["insufficient_peers"])[0]
                )
                continue
            assert t["reason"] == "forecast"
            r = ledger[key]
            assert DAY(r["as_of"]) == date(year, 12, 12)
            assert DAY(r["fiscal"]) == v["end"] and r["accession"] == t["accession"]
            assert DAY(r["filed"]).isoformat() == annual[key]["filed"]
            assert DAY(r["deadline"]) == date(year, 12, 12) + timedelta(days=450)
            assert r["batch"] == t["batch"] and r["annual_peers"] == t["annual_peers"]
            pool = nearest(eligible)
            peers = pool[:3]
            alt = sorted(pool, key=lambda k: (abs(values[k]["margin"] - v["margin"]), rank(k)))[:3]
            assert r["peers"].split() == [k for y, k in peers]
            assert r["other_group"].split() == [k for y, k in alt]
            assert int(r["regrouped"]) == (peers != first)
            assert int(r["changed_set"]) == (set(alt) != set(peers))
            base = [v] + [values[k] for k in peers]
            alternative = [v] + [values[k] for k in alt]
            assert score(alternative) == (float(r["other_score"]), r["margin_peers"])
            variants(dict(r, closer_dates=r["margin_peers"]), base, alternative)
            same(r["unemployment"], MACRO[year]["may_unemployment_sa_pct"])
            same(r["policy_upper"], MACRO[year]["fed_target_upper_pct"])
    assert {key for key, v in checks.items() if v["reason"] == "forecast"} == ledger.keys()
    print(
        len(checks),
        "attempts",
        len(duplicates),
        "matched-sales exclusions",
        len(ledger),
        "calls",
        flush=True,
    )
    pending = {}
    for panel, (folder, prefix, _, size) in PANELS.items():
        current = table("shadow-" + panel)
        previous = records(folder / (prefix + "-predictions.csv"))
        assert len(current) == size
        for c, d in zip(current, previous, strict=True):
            assert all(c[k] == d[k] for k in c.keys() & d.keys())
            assert not {"actual", "grade", "outcome"}.intersection(c)
            key = 2026, c["cik"]
            assert key not in pending
            pending[key] = c
            wanted.add(key)
        print(panel, sum(bool(r["nine"]) for r in current), "pairs", size, "pending")
    assert raw.keys() == wanted
    for (year, k), r in (ledger | pending).items():
        group = [(year, t) for t in ids(r)]
        assert r["interim_accessions"].split() == [raw[j].get("accession", "-") for j in group]
        missing = [k for y, k in group if meta[y, k]["interim"]]
        assert missing == r["unavailable"].split()
        assert int(r["asset_event"]) == any("2.01" in meta[j]["flags"].split() for j in group)
        for field in ("nine", "third"):
            if missing:
                assert not any(r[field + suffix] for suffix in ("", "_margin", "_growth"))
            else:
                signals(r, [terms[j][field] for j in group], field)
    return ledger, pending, values, terms, raw


def exposures():
    # Membership is distinct from prior discovery of explicit sales or profit.
    old, annuals_, earlier, quarters, explicit = set(), set(), set(), set(), set()
    for cycle in range(2, 7):
        folder = HERE.parent / f"cycle-{cycle}"
        for name in folder.glob("*-grades.csv"):
            old.update((r["cik"], DAY(r["outcome"])) for r in records(name) if r["actual"])
        for glob, bucket in [
            ("*-baseline.jsonl.gz", earlier),
            ("*-actual.jsonl.gz", annuals_),
            ("interim/*.jsonl.gz", quarters),
        ]:
            for path in folder.glob(glob):
                with gzip.open(path) as stream:
                    for row in map(json.loads, stream):
                        if row.get("accession"):
                            bucket.add(row["accession"])
                        for tag, s, e, val in row.get("facts", []):
                            if tag in Q_TAGS and s and s.endswith("-04-01") and e == s[:4] + "-06-30":
                                explicit.add((int(s[:4]), row["cik"]))
    assert len(old) == 1013 + 959 + 618 + 591 + 110 + 204
    return old, annuals_, earlier, quarters, explicit


def grade():
    calls_, pending, annual, terms, raw = calls()
    previous, observed, seen, interims, explicit = exposures()
    existing = observed | seen | interims | {r["accession"] for r in raw.values() if r.get("accession")}
    # A conservative test reserves all members of both open ledgers, even if
    # the new comparison is unavailable, and both dated annual sales bases.
    spans = {(y - i, k) for y, k in (calls_ | pending) for i in range(3)}
    today = {r["cik"] for r in records(SIX / "roster-2026.csv")}
    seasonal = evidence("seasonal")
    seasonal_table = series(table("seasonal"))
    assert calls_.keys() == seasonal.keys() == seasonal_table.keys()
    used = set()
    for phase in PHASES:
        results = series(table(phase + "-grades"))
        follow, same_year = [evidence(phase + "-" + part) for part in ("next", "annual")]
        assert results.keys() == {k for k in calls_ if (k[0] < 2020) == (phase == "early")}
        assert results.keys() == follow.keys() == same_year.keys()
        assert existing.isdisjoint(r.get("accession") for r in follow.values())
        facts = {}
        for key, row in same_year.items():
            fy = period(row, "annual")
            if not isinstance(fy, str):
                y, k = key
                check = data(dict(row, end=f"{y}-12-31", roster_end=f"{y}-12-31"))
                assert check["older"] == f"{y - 1}-12-31"
                assert (check["rev"], check["prior"]) == fy[:2]
                same(check["margin"], float(100 * fy[2] / fy[0]))
            facts[key] = {
                "annual": fy,
                "next": period(follow[key], "next"),
                "fourth": fourth(row, fy, terms[key]["nine"], annual[key]),
                "seasonal": period(seasonal[key], "next"),
            }
        for key, r in results.items():
            y, k = key
            assert calls_[key].items() <= r.items()
            group = [(y, t) for t in ids(r)]
            assert set(group) <= results.keys()
            season = dict(seasonal_table[key], peers=r["peers"])
            for field in (*OUTCOMES, "seasonal"):
                result = season if field == "seasonal" else r
                reason = signals(result, [facts[j][field] for j in group], field)
                assert result[field + "_status"] == reason, (
                    key,
                    field,
                    result[field + "_status"],
                    reason,
                )
            for field, registry, n in [
                ("annual_filings", same_year, r),
                ("next_filings", follow, r),
                ("accessions", seasonal, season),
            ]:
                assert n[field].split() == [registry[j].get("accession", "-") for j in group]
            recasts = [
                i for _, i in group if r["annual"] and annual[y, i]["rev"] != facts[y, i]["annual"][1]
            ]
            assert r["recast"].split() == recasts and int(r["comparison_recast_flag"]) == bool(recasts)
            reports = r["annual_filings"].split()
            exp = (
                "known_target"
                if (k, date(y, 12, 31)) in previous
                else "seen_filing"
                if reports[0] in observed
                else "seen_peers"
                if observed.intersection(reports)
                else "new_group"
            )
            assert r["exposure"] == exp
            next_keys = {(y + 1, t) for _, t in group}
            assert int(r["clear"]) == explicit.isdisjoint(next_keys)
            assert int(r["unembedded"]) == spans.isdisjoint(next_keys)
            assert int(r["prior_basis"]) == bool(seen.intersection(reports))
            assert int(r["q3_known"]) == bool(interims.intersection(r["interim_accessions"].split()))
            assert int(r["roster_2026"]) == (k in today)
            assert r["labor"] == ("slack" if float(r["unemployment"]) >= 5 else "tighter")
            assert r["financing"] == ("high" if float(r["policy_upper"]) >= 4 else "lower")
            assert (k, date(y + 1, 6, 30)) not in used
            used.add((k, date(y + 1, 6, 30)))
        print(phase, len(results), "calls")
        for field in OUTCOMES:
            sample = [r for r in results.values() if r[field]]
            print(field, len(sample), "grades", {p: sum(r[p] == r[field] for r in sample) for p in MAIN})
    assert len(used) == len(calls_)


if __name__ == "__main__":
    grade()
