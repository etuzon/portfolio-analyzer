"""Rebuild the financial comparison independently from the archived USD statements."""

import csv
import gzip
import json
from collections import defaultdict
from datetime import date, datetime, timedelta
from decimal import Decimal as D
from hashlib import sha256
from io import StringIO
from pathlib import Path
from runpy import run_path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DAY = date.fromisoformat
# Only decimal math and fact readers, with no application or study imports.
MATH = run_path(str(ROOT.parent / "cycle-2" / "finance_check.py"))
SALES = ("Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "SalesRevenueNet")
TAX = "RevenueFromContractWithCustomerIncludingAssessedTax"
CASH = "NetCashProvidedByUsedInOperatingActivities"
CAPEX = ("PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets")
TOL = D("1e-10")
MODELS = ("v6", "cash_persistence", "neutral", "persistence")
PHASES = ("early", "final")


def read(path):
    with path.open() as stream:
        return list(csv.DictReader(stream))


def save(name, rows):
    buffer = StringIO()
    writer = csv.DictWriter(buffer, rows[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    data = buffer.getvalue().encode()
    target = HERE / name
    if target.exists():
        assert data == target.read_bytes(), name
    else:
        target.write_bytes(data)


def day(value):
    return DAY(value).strftime("%d/%m/%Y")


def verify():
    def manifest(base, name):
        for line in (base / name).read_text().splitlines():
            checksum, file = line.split("  ", 1)
            assert sha256((base / file).read_bytes()).hexdigest() == checksum, file

    forecast = datetime.fromisoformat((ROOT / "forecasts.utc").read_text().split()[0])
    for step in ("diagnostic", "dependence"):
        manifest(HERE, step + ".sha256")
        assert datetime.fromisoformat((HERE / (step + ".utc")).read_text().strip()) < forecast
    previous = None
    for stamp in ("method", "forecasts", "early", "final"):
        time, digest, file = (ROOT / (stamp + ".utc")).read_text().strip().split("  ")
        assert sha256((ROOT / file).read_bytes()).hexdigest() == digest
        manifest(ROOT, file)
        now = datetime.fromisoformat(time)
        assert previous is None or previous < now
        previous = now


def key(row):
    return int(row["year"]), row["cik"]


def statements(path):
    with gzip.open(path, "rt") as stream:
        for line in stream:
            yield json.loads(line)


def inspect_overlap(paths):
    """Flag two distinct CIKs with equal nonzero sales, operating cash and period end."""
    groups = defaultdict(dict)
    for path in paths:
        for r in statements(path):
            if "end" not in r:
                continue
            items = [
                (tag, start, value)
                for tag, start, end, value in r["facts"]
                if value and end == r["end"] and start and 335 <= (DAY(end) - DAY(start)).days + 1 <= 395
            ]
            for tag, start, sales in items:
                if tag not in (*SALES, TAX):
                    continue
                for t, a, cash in items:
                    if t == CASH and a == start:
                        groups[r["end"], sales, cash][r["cik"]] = r["accession"]
    return [(k, group) for k, group in sorted(groups.items()) if len(group) > 1]


def revenue_check(record):
    """Verify both sides of growth without importing the filing selection code."""
    current, previous = [MATH["from_usd"](record, prior)[1] for prior in (False, True)]
    tags = set(SALES)
    for start, end, amount in (current, previous):
        sales = [
            (t, value)
            for t, a, b, value in record["facts"]
            if t in (*SALES, TAX) and (a, b) == (start, end)
        ]
        assert {D(str(v)) for _, v in sales} == {amount} and amount > 0
        tags.intersection_update(t for t, _ in sales)
        assert DAY(start) < DAY(end) <= DAY(record["filed"])
    assert tags and 335 <= (DAY(current[1]) - DAY(previous[1])).days <= 395
    return previous


def baseline(record):
    if record["accession"] == "0001610950-17-000005":
        # Two identical net amounts end on the same date. Require the exact sales span.
        facts = record["facts"]
        for start in ("2016-01-01", "2016-01-02"):
            assert ["NetIncomeLoss", start, "2016-12-31", 112630000] in facts
        assert ["SalesRevenueNet", "2016-01-01", "2016-12-31", 1610596000] in facts
        record = {**record, "facts": [r for r in facts if r[:2] != ["NetIncomeLoss", "2016-01-02"]]}
    revenue_check(record)
    metrics, sales, debt_difference = MATH["metrics"](record)
    get, rev, income = MATH["from_usd"](record)
    debt = get("LongTermDebt", instant=True)[-1]
    negative_component = False
    if debt is None or debt_difference is not None:
        pair = [get(tag, instant=True)[-1] for tag in ("LongTermDebtCurrent", "LongTermDebtNoncurrent")]
        assert None not in pair
        assert (debt is None) or debt_difference == 100 * (debt - sum(pair)) / sales
        negative_component = min(pair) < 0
        if negative_component:
            print("Signed debt component", record["accession"], debt, pair)
            # Preserve the original v6 value but never use such a pair as an alternative.
            debt_difference = None
    cash = get(CASH)[-1]
    capex = abs(get(*CAPEX)[-1])
    alternate = get(CAPEX[1])
    both = get(CAPEX[0])[:2] == alternate[:2] == rev[:2]
    remainder = abs(alternate[-1]) if both else capex
    assert 100 * (cash - capex) / sales == metrics["cash"]
    metrics["operating_cash"] = 100 * cash / sales
    metrics["capex"] = 100 * capex / sales
    return {
        "m": metrics,
        "by_pair": dict(metrics, leverage=metrics["leverage"] + (debt_difference or D(0))),
        "by_asset": dict(metrics, cash=100 * (cash - remainder) / sales),
        "sales": sales,
        "net": income[-1],
        "cash": cash,
        "capex": capex,
        "debt": -metrics["leverage"] * sales / 100,
        "debt_full": int(debt_difference is not None),
        "debt_diff": int(bool(debt_difference)),
        "signed_component": int(negative_component),
        "capex_full": int(both),
        "capex_diff": int(capex != remainder),
    }


def opposes(prior, gap):
    return (prior == "positive" and gap < -TOL) or (prior == "negative" and gap > TOL)


def forecast(group, version="m"):
    gaps = MATH["spreads"]([g[version] for g in group])
    score, v6 = MATH["score"](gaps)
    prior = MATH["joint_direction"](gaps)
    cash_persistence = "neutral" if opposes(prior, gaps["cash"]) else prior
    return {
        "score": score,
        "v6": v6,
        "persistence": prior,
        "cash_persistence": cash_persistence,
        "neutral": "neutral",
    }, gaps


def grade(cases, before, after, origin):
    vectors = []
    for pair in cases:
        original = before[pair]
        # The outcome has a fixed comparable year. An additional income observation
        # at an adjacent end is irrelevant to this two-period sales comparison.
        source = after[pair]
        periods = {source["end"], original["end"]}
        next_year = {**source, "facts": [item for item in source["facts"] if item[2] in periods]}
        assert pair == key(original) == key(next_year)
        assert DAY(original["filed"]) <= origin < DAY(next_year["filed"]) <= origin + timedelta(days=450)
        assert 335 <= (DAY(next_year["end"]) - DAY(original["end"])).days <= 395
        assert abs((DAY(next_year["end"]) - DAY(after[cases[0]]["end"])).days) <= 120
        assert revenue_check(next_year)[1] == original["end"]
        vectors.append(MATH["metrics"](next_year, False)[0])
    return MATH["joint_direction"](MATH["spreads"](vectors))


def result(call, group, observed):
    expected, delta = forecast(group)
    assert D(call["score"]) == expected["score"], (call["accession"], call["score"], expected["score"])
    for m in MODELS:
        assert expected[m] == call[m], (call["accession"], m, expected[m], call[m])
    previous = expected["persistence"]
    conflict = previous != expected["cash_persistence"]
    cash_only = opposes(previous, delta["operating_cash"])
    if conflict:
        reason = "before_capex_too" if cash_only else "after_capex_only"
    else:
        reason = "before_capex_only" if cash_only else "neither"
    contrary = {previous, expected["v6"]} == {"negative", "positive"}
    assert call["v6_veto"] == ("neutral" if contrary else previous)
    row = {k: call[k] for k in ("year", "cik", "name", "fiscal", "accession", "peers", "sic")}
    row.update(
        **expected,
        actual=observed,
        conflict=reason,
        v6_opposes=int(contrary),
        v6_veto="neutral" if contrary else previous,
        growth_gap_pp=round(delta["sales"], 6),
        margin_gap_pp=round(delta["margin"], 6),
        operating_cash_gap_pp=round(delta["operating_cash"], 6),
        capex_gap_pp=round(delta["capex"], 6),
        fcf_gap_pp=round(delta["cash"], 6),
    )
    for kind, version in [("debt", "by_pair"), ("capex", "by_asset")]:
        other, _ = forecast(group, version)
        for suffix in ("full", "diff"):
            field = kind + "_" + suffix
            row[field] = group[0][field]
            row["group_" + field] = int(any(member[field] for member in group))
        for metric in ("score", "v6", "cash_persistence"):
            row[kind + "_" + metric] = other[metric]
    return row


def summary(phase, rows, subset):
    graded = [r for r in rows if r["actual"]]

    def severe(row, model):
        return {row["actual"], row[model]} == {"negative", "positive"}

    entry = {
        "phase": phase,
        "subset": subset,
        "calls": len(rows),
        "graded": len(graded),
        "missing": len(rows) - len(graded),
        "issuers": len({r["cik"] for r in graded}),
    }
    for m in (*MODELS, "v6_veto"):
        entry[m] = sum(r[m] == r["actual"] for r in graded)
        entry[m + "_reversals"] = sum(severe(r, m) for r in graded)
    entry.update(
        gained=sum(r["actual"] == r["cash_persistence"] != r["persistence"] for r in graded),
        lost=sum(r["actual"] == r["persistence"] != r["cash_persistence"] for r in graded),
        neither=sum(
            r["actual"] not in {r["cash_persistence"], r["persistence"]}
            and r["cash_persistence"] != r["persistence"]
            for r in graded
        ),
    )
    return entry


def connected(phase, graded):
    """Group any two calls sharing a CIK directly or through other calls."""
    parent = {}

    def root(k):
        parent.setdefault(k, k)
        if parent[k] != k:
            parent[k] = root(parent[k])
        return parent[k]

    for r in graded:
        for peer in r["peers"].split():
            target, other = root(r["cik"]), root(peer)
            parent[max(target, other)] = min(target, other)
    groups = defaultdict(list)
    for r in graded:
        r["component"] = root(r["cik"])
        assert all(root(peer) == r["component"] for peer in r["peers"].split())
        groups[r["component"]].append(r)
    keys = sorted(groups)
    count = len(keys)
    size = np.array([len(groups[k]) for k in keys])
    draws = np.random.default_rng(1102).choice(count, size=(5000, count))
    for comparator in ("v6", "persistence"):
        gain = np.array(
            [
                sum(
                    int(r["actual"] == r["cash_persistence"]) - int(r["actual"] == r[comparator])
                    for r in groups[k]
                )
                for k in keys
            ]
        )
        x = {
            "phase": phase,
            "comparator": comparator,
            "graded": len(graded),
            "all_ciks": len(parent),
            "groups": count,
            "largest": max(size),
            "largest_group": keys[size.argmax()],
            "gain_pp": round(100 * gain.sum() / size.sum(), 6),
        }
        if count > 1:
            distribution = 100 * gain[draws].sum(axis=1) / size[draws].sum(axis=1)
            low, high = np.percentile(distribution, [2.5, 97.5])
            leave = 100 * (gain.sum() - gain) / (size.sum() - size)
            x.update(
                low_pp=round(low, 6),
                high_pp=round(high, 6),
                omit_low_pp=round(min(leave), 6),
                omit_high_pp=round(max(leave), 6),
            )
        yield x


def sensitivity(phase, rows):
    for field in ("capex", "debt"):
        x = {"phase": phase, "input": field, "calls": len(rows)}
        for suffix in ("full", "diff"):
            x["target_" + suffix] = sum(r[field + "_" + suffix] for r in rows)
            x["group_" + suffix] = sum(r["group_" + field + "_" + suffix] for r in rows)
        for metric in ("score", "v6", "cash_persistence"):
            x["changed_" + metric] = sum(r[metric] != r[field + "_" + metric] for r in rows)
        yield x


def run(phase):
    calls = read(ROOT / f"{phase}-predictions.csv")
    actual = {key(r): r for r in read(ROOT / f"{phase}-grades.csv")}
    assert set(actual) == {key(r) for r in calls}
    keys = {(int(r["year"]), k) for r in calls for k in (r["cik"], *r["peers"].split())}
    potential = {(int(r["year"]), k) for r in calls for k in r["pool"].split()} | keys
    before = {key(r): r for r in statements(ROOT / f"{phase}-baseline.jsonl.gz") if key(r) in potential}
    after = {key(r): r for r in statements(ROOT / f"{phase}-actual.jsonl.gz")}
    assert potential == set(before) and keys == set(after)
    parsed = {pair: baseline(record) for pair, record in before.items()}
    rows = []
    for call in calls:
        year, cik = key(call)
        origin = date(year, 6, 30)
        statement = before[year, cik]
        target = DAY(statement["end"])
        assert statement["accession"] == call["accession"]
        assert call["as_of"] == day(origin.isoformat()) and call["fiscal"] == day(statement["end"])
        cases = [(year, k) for k in (cik, *call["peers"].split())]
        assert 3 <= len(cases) == len(set(cases)) <= 4
        alternatives = [(year, k) for k in call["pool"].split()]
        assert len(set(alternatives)) == len(alternatives) and (year, cik) not in alternatives

        # The absolute log ratio has the same order as max(sales) / min(sales).
        def distance(pair, t=parsed[year, cik]["sales"]):
            s = parsed[pair]["sales"]
            return max(s, t) / min(s, t), pair[1]

        assert cases[1:] == sorted(alternatives, key=distance)[:3]
        for pair in [(year, cik), *alternatives]:
            r = before[pair]
            assert r["sic"] == statement["sic"] == call["sic"]
            assert abs((DAY(r["end"]) - target).days) <= 120 and DAY(r["filed"]) <= origin
        observed = actual[year, cik]["actual"]
        if observed:
            assert observed == grade(cases, before, after, origin)
        else:
            assert actual[year, cik]["status"] != "graded"
        rows.append(dict(phase=phase, **result(call, [parsed[p] for p in cases], observed), component=""))
    return rows


def study():
    prior = ROOT.parent
    older = [p for i in (2, 3, 4) for p in sorted((prior / f"cycle-{i}").glob("*-baseline.jsonl.gz"))]
    matches = inspect_overlap(older)
    assert all(set(g) == {"0001618755", "0001618756"} for _, g in matches)
    print(len(matches), "prior exact matches")
    current = [ROOT / f"{p}-baseline.jsonl.gz" for p in PHASES]
    for x in inspect_overlap(current):
        print("current overlap", x)
    details, analysis, exposure, scenarios = [], [], [], []
    for phase in PHASES:
        rows = run(phase)
        details.extend(rows)
        graded = [r for r in rows if r["actual"]]
        exposure.extend(connected(phase, graded))
        scenarios.extend(sensitivity(phase, rows))
        conflicts = [r for r in rows if r["persistence"] != r["cash_persistence"]]
        groups = {"all": rows, "conflict": conflicts, "opposite_v6": [r for r in rows if r["v6_opposes"]]}
        for reason in ("before_capex_too", "after_capex_only", "before_capex_only", "neither"):
            groups[reason] = [r for r in rows if r["conflict"] == reason]
        for sign in ("positive", "negative"):
            groups[sign] = [r for r in conflicts if r["persistence"] == sign]
        for name, group in groups.items():
            stat = summary(phase, group, name)
            analysis.append(stat)
            if name == "all":
                report = {r["model"]: r for r in read(ROOT / f"{phase}-metrics.csv")}
                for m in MODELS:
                    check = report[m]
                    assert len(graded) == int(check["n"])
                    assert stat[m] == int(check["hits"])
                    assert stat[m + "_reversals"] == int(check["reversals"])
                print(phase, len(graded), "grades", {m: stat[m] for m in MODELS})
    save("diagnosis.csv", analysis)
    save("shared-groups.csv", exposure)
    save("sensitivity.csv", scenarios)
    save("calls.csv", details)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled.")
    verify()
    study()
