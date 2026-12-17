"""Check v6, cash coverage and grades using the independent cycle 2 Decimal formulas."""

from collections import Counter, defaultdict
import csv
from datetime import date, datetime, timedelta
from decimal import Decimal as D
from hashlib import sha256
import json
import math
from pathlib import Path
from runpy import run_path
from statistics import mean

import numpy as np

from selection import selection


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OLD = ROOT.parent / "cycle-2"
audit = run_path(str(OLD / "finance_check.py"))
DAY = date.fromisoformat
CLASSES = ("positive", "neutral", "negative")


def verify(path):
    for line in path.read_text().splitlines():
        digest, file = line.split("  ")
        assert sha256((path.parent / file).read_bytes()).hexdigest() == digest, file


def rows(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def write(name, contents):
    with (HERE / name).open("w") as file:
        out = csv.DictWriter(file, fieldnames=list(contents[0]), lineterminator="\n")
        out.writeheader()
        out.writerows(contents)


def keyed(data):
    copied = {(int(r["year"]), r["cik"]): r for r in data}
    assert len(copied) == len(data)
    return copied


def fmt(day):
    return day.strftime("%d/%m/%Y")


def claims(data, model):
    use = [r for r in data if r[model]]
    pairs = Counter((r[model], r["actual"]) for r in use)
    hit = sum(pairs[k, k] for k in CLASSES)
    result = dict(n=len(use), hits=hit, accuracy=hit / len(use))
    recalls, f1 = [], []
    for k in CLASSES:
        tp = pairs[k, k]
        actual = sum(pairs[p, k] for p in CLASSES)
        predicted = sum(pairs[k, a] for a in CLASSES)
        result[k + "_fp"] = predicted - tp
        result[k + "_fn"] = actual - tp
        result[k + "_actual"] = actual
        result.update({f"{k}_as_{p}": pairs[p, k] for p in CLASSES})
        if actual:
            recalls.append(tp / actual)
            f1.append(2 * tp / (predicted + actual))
    if len(recalls) == 3:
        result.update(balanced_accuracy=mean(recalls), macro_f1=mean(f1))
    result.update(reversals=pairs["positive", "negative"] + pairs["negative", "positive"],
                  v6_hits=sum(r["v6"] == r["actual"] for r in use),
                  changed=sum(r["v6"] != r[model] for r in use),
                  corrected=sum(r[model] == r["actual"] != r["v6"] for r in use),
                  spoiled=sum(r["v6"] == r["actual"] != r[model] for r in use))
    return result


def check_statistics(phase, data):
    calculated = {}
    published = {r["model"]: r for r in rows(ROOT / f"{phase}-metrics.csv")}
    for model, r in published.items():
        calculated[model] = claims(data, model)
        for name, value in calculated[model].items():
            assert abs(float(r[name]) - value) < 1e-12, (model, name, value, r[name])
    for pair in rows(ROOT / f"{phase}-paired.csv"):
        covered = [r for r in data if r[pair["subset"]]]
        c = claims(covered, pair["model"])
        for name in ("n", "hits", "accuracy", "balanced_accuracy", "macro_f1", "reversals"):
            if name in c:
                assert abs(float(pair[name]) - c[name]) < 1e-12
    candidate, base = calculated["cash"], calculated["v6"]
    n = len(data)
    gain = candidate["hits"] - base["hits"]
    flags = dict(same_coverage=candidate["n"] == base["n"] == n, gain=100 * gain >= 3 * n,
                 beat_neutral=candidate["hits"] > calculated["neutral"]["hits"],
                 beat_persistence=candidate["hits"] > calculated["persistence"]["hits"],
                 reversals=candidate["reversals"] <= base["reversals"])
    for measure in ("balanced_accuracy", "macro_f1"):
        flags[measure] = measure in candidate and candidate[measure] + .01 >= base[measure]
    for dim in ("year", "sic", "cik"):
        groups = defaultdict(list)
        for r in data:
            groups[r[dim]].append(int(r["cash"] == r["actual"]) - int(r["v6"] == r["actual"]))
        w = np.array([len(groups[k]) for k in sorted(groups)])
        diff = np.array([sum(groups[k]) for k in sorted(groups)])
        draw = np.random.default_rng(1102).choice(len(w), size=(5000, len(w)))
        bounds = np.percentile(diff[draw].sum(axis=1) / w[draw].sum(axis=1), [2.5, 97.5])
        for side, value in zip(("low", "high"), bounds):
            assert abs(float(published["cash"][f"{dim}_gain_{side}"]) - value) < 1e-12
        if dim == "cik":
            flags["issuer_lower"] = bool(bounds[0] > 0)
        else:
            large = [x for x in groups.values() if len(x) >= 30]
            flags[dim] = bool(large) and all(20 * sum(x) >= -len(x) for x in large)
        print(phase, dim, "clusters", len(w), "gain bounds", bounds, "large", (w >= 30).sum())
    flags["all_pass"] = all(flags.values())
    actual = rows(ROOT / f"{phase}-limits.csv")[0]
    assert all(actual[k] == str(v) for k, v in flags.items())
    print(phase, "decision", flags)


def check_coverage(phase, attempts, calls, data, grades):
    roster = {r["cik"] for r in rows(ROOT / "membership-2026.csv")}
    summary = [r for r in rows(ROOT / "coverage.csv") if r["phase"] == phase]
    for r in summary:
        def include(row):
            return (r["group"] == "all" or
                    (row["cik"] in roster) == (r["group"] == "present_2026"))

        tried = [a for a in attempts.values() if include(a)]
        issued = [c for c in calls.values() if include(c)]
        tested = [c for c in data if include(c)]
        v6, cash = (claims(tested, model)["hits"] for model in ("v6", "cash"))
        changed = sum(not grades[k]["actual"] and c["v6"] != c["cash"]
                      for k, c in calls.items() if include(c))
        expected = dict(
            attempts=len(tried), calls=len(issued), graded=len(tested),
            unfiltered=sum(a["unfiltered_scored"] == "1" for a in tried),
            new_grades=sum(attempts[int(c["year"]), c["cik"]]["unfiltered_scored"] == "0" for c in tested),
            issuers=len({c["cik"] for c in tested}), sics=len({c["sic"] for c in tested}),
            v6=v6, cash=cash, unresolved_disagreements=changed,
            lower_gain=(cash - v6 - changed) / len(issued), upper_gain=(cash - v6 + changed) / len(issued),
        )
        assert all(abs(float(r[k]) - v) < 1e-12 for k, v in expected.items())


def check(phase, old, seen):
    calls = keyed(rows(ROOT / f"{phase}-predictions.csv"))
    grades = keyed(rows(ROOT / f"{phase}-grades.csv"))
    attempts = keyed(rows(ROOT / f"{phase}-attempts.csv"))
    raw = audit["records"](ROOT / f"{phase}-baseline.jsonl.gz")
    results = audit["records"](ROOT / f"{phase}-actual.jsonl.gz")
    assert not old.intersection(k[1] for k in raw)
    assert raw.keys() == attempts.keys()
    assert calls.keys() == grades.keys() == {k for k, r in attempts.items() if r["reason"] == "forecast"}
    vectors = {}
    conditions = {int(r["year"]): r for r in rows(ROOT / "conditions.csv")}
    for (y, c), call in calls.items():
        keys = [(y, p) for p in [c, *call["peers"].split()]]
        assert 3 <= len(keys) == len(set(keys)) <= 4
        for key in keys + [(y, p) for p in call["other_group"].split()]:
            if key in vectors:
                continue
            r = raw[key]
            issue = date(y, 6, 30)
            end = DAY(r["end"])
            assert end <= DAY(r["filed"]) <= issue and (issue - end).days <= 550
            assert abs((end - DAY(r["roster_end"])).days) <= 16
            m, sales, _ = audit["metrics"](r)
            get, rev, _ = audit["from_usd"](r)
            current = get("LongTermDebtCurrent", instant=True)[-1]
            m["fcf_current"] = m["cash"] * sales / 100 / current if current and current > 0 else None
            op = get("OperatingIncomeLoss")
            m["operating"] = 100 * op[-1] / sales if op[:2] == rev[:2] else None
            vectors[key] = m
    data = []
    missing = Counter()
    for pair, call in calls.items():
        y, cik = pair
        issue = date(y, 6, 30)
        due = issue + timedelta(days=450)
        keys = [pair, *((y, p) for p in call["peers"].split())]
        b = raw[pair]
        assert (fmt(issue), fmt(due), b["accession"]) == (call["as_of"], call["deadline"], call["accession"])
        assert all(raw[k]["sic"] == call["sic"] for k in keys)
        assert all(abs((DAY(raw[k]["end"]) - DAY(b["end"])).days) <= 120 for k in keys)
        d = audit["spreads"]([vectors[k] for k in keys])
        sc, v6 = audit["score"](d)
        assert (sc, v6) == (D(call["score"]), call["v6"]), (pair, sc, call["score"])
        assert audit["joint_direction"](d) == call["persistence"] and call["neutral"] == "neutral"
        for metric in ("cash", "sales", "earnings", "change", "leverage", "margin", "liquidity", "service", "operating"):
            direction = audit["sign"](d[metric], {"sales": D(1), "margin": D(".5")}.get(metric, D(0)))
            expected = v6 if v6 == direction else "neutral" if direction else ""
            assert call[metric] == expected, (pair, metric, call[metric], expected)
        assert math.isclose(float(d["cash"]), float(call["cash_spread"]), abs_tol=1e-10)
        for name, ratio, value in (("current_debt", "cash_cover", "fcf_current"),
                                   ("interest", "operating_cover", "service")):
            x = vectors[pair][value]
            if x is None:
                assert not call[name] and not call[ratio]
            else:
                assert math.isclose(float(x), float(call[ratio]), abs_tol=1e-10)
                assert call[name] == ("neutral" if v6 == "positive" and x < 1 else v6)
        industry = int(call["sic"][:2])
        selected = "operating" if 10 <= industry <= 49 else "sales" if 50 <= industry <= 59 else "cash"
        assert call["industry"] == call[selected]
        for lo, hi in ((1, 9), (10, 19), (20, 39), (40, 49), (50, 59), (70, 89)):
            assert call[f"cash_{lo:02d}-{hi:02d}"] == (call["cash"] if lo <= industry <= hi else v6)
        for model, rate, threshold in (("cycle", "may_unemployment_sa_pct", 5),
                                       ("rates", "fed_target_upper_pct", 4)):
            assert call[model] == (call["cash"] if D(conditions[y][rate]) >= threshold else v6)
        alt = [vectors[pair], *(vectors[y, p] for p in call["other_group"].split())]
        assert call["closer_dates"] == audit["score"](audit["spreads"](alt))[1]
        grade = grades[pair]
        if grade["status"] != "graded":
            assert not grade["actual"]
            missing["ungraded"] += 1
            missing["disagreements"] += call["cash"] != v6
            continue
        obs, recast = [], set()
        for key in keys:
            o = results[key]
            assert issue < DAY(o["filed"]) <= due
            assert 335 <= (DAY(o["end"]) - DAY(raw[key]["end"])).days <= 395
            assert abs((DAY(o["end"]) - DAY(results[pair]["end"])).days) <= 120
            m, previous = audit["metrics"](o, False)
            assert audit["from_usd"](o, True)[1][1] == raw[key]["end"]
            if previous != audit["from_usd"](raw[key])[1][-1]:
                recast.add(key[1])
            obs.append(m)
        spreads = audit["spreads"](obs)
        label = audit["joint_direction"](spreads)
        assert set(grade["comparison_recast"].split()) == recast
        assert grade["actual"] == label and grade["outcome"] == fmt(DAY(results[pair]["end"]))
        uid = cik, grade["outcome"]
        assert uid not in seen
        seen.add(uid)
        data.append(dict(call, actual=label))
    print(phase, "attempts", len(raw), "calls", len(calls), "grades", len(data), dict(missing))
    check_statistics(phase, data)
    check_coverage(phase, attempts, calls, data, grades)
    return [dict(selection(data, industry), phase=phase) for industry in (False, True)]


def prospective(old):
    verify(ROOT / "prospective-method.sha256")
    verify(ROOT / "prospective.sha256")
    receipt = json.loads((ROOT / "prospective-record.json").read_text())
    assert receipt["seal"] == sha256((ROOT / "prospective.sha256").read_bytes()).hexdigest()
    issued = datetime.fromisoformat(receipt["recorded_utc"]).date()
    assert issued == date(2026, 12, 12)
    assert receipt["validation_credit"] == 0 and receipt["primary"] == "cash"
    assert receipt["contract"]["version"] == "peer-revenue-margin-v1"
    calls = keyed(rows(ROOT / "prospective-predictions.csv"))
    raw = audit["records"](ROOT / "prospective-baseline.jsonl.gz")
    assert not old.intersection(k[1] for k in raw)
    trials = {r["cik"]: r["reason"] for r in rows(ROOT / "prospective-attempts.csv")}
    assert trials.keys() == {c for y, c in raw}
    assert {c for c in trials if trials[c] == "forecast"} == {c for y, c in calls}
    for cik, values in (("0001467858", {185019000000, 167971000000}),
                        ("0001682745", {132969000, 979079000}), ("0000822663", set())):
        filing = raw[2026, cik]
        selected = {n for tag, a, b, n in filing["facts"] if (a, b) == ("2025-01-01", "2025-12-31")
                    and tag in ("Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "SalesRevenueNet")}
        assert selected == values
        assert trials[cik] == ("conflicting_sales" if values else "unsupported_sales")
    assert audit["from_usd"](raw[2026, "0000822663"])[1][-1] == 3877000
    pending = rows(ROOT / "prospective-initial.csv")
    assert receipt["pending"] == len(calls) == len(pending)
    assert {p["cik"] for p in pending if p["status"] == "pending" and not p["actual"]} == {c for y, c in calls}
    measures, sales = {}, {}
    for k, call in calls.items():
        r = raw[k]
        assert r["end"] == "2025-12-31" and not r["known_next_period"] and DAY(r["filed"]) <= issued
        assert call["accession"] == r["accession"] and call["sic"] == r["sic"]
        assert call["as_of"] == fmt(issued) and call["deadline"] == fmt(issued + timedelta(days=450))
        for prior in (False, True):
            _, rev, _ = audit["from_usd"](r, prior)
            values = {n for tag, a, b, n in r["facts"] if (a, b) == rev[:2] and tag in (
                "Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "SalesRevenueNet")}
            assert values == {rev[-1]} and rev[-1] > 0
        measures[k], sales[k], _ = audit["metrics"](r)
        get, rev, _ = audit["from_usd"](r)
        op = get("OperatingIncomeLoss")
        measures[k]["operating"] = 100 * op[-1] / rev[-1] if op[:2] == rev[:2] else None
    assert measures[2026, "0001727263"]["operating"] is None
    for k, call in calls.items():
        pool = [p for p in calls if p != k and calls[p]["sic"] == call["sic"]]
        peers = sorted(pool, key=lambda p: (abs((sales[p] / sales[k]).ln()), p))[:3]
        assert len(peers) >= 2 and [p[1] for p in peers] == call["peers"].split()
        d = audit["spreads"]([measures[p] for p in [k] + peers])
        sc, v6 = audit["score"](d)
        assert (sc, v6) == (D(call["score"]), call["v6"])
        assert call["neutral"] == "neutral" and call["persistence"] == audit["joint_direction"](d)
        for model in ("cash", "margin", "operating"):
            signal = audit["sign"](d[model], D(".5") if model == "margin" else D(0))
            assert call[model] == (v6 if v6 == signal else "neutral" if signal else "")
    print(len(calls), "pending from", len(raw), "attempts,", len({r["sic"] for r in calls.values()}), "SICs")
    for name in ("cash", "operating", "margin"):
        use = [r for r in calls.values() if r[name]]
        print(name, len(use), "available,", sum(r[name] != r["v6"] for r in use), "changes")


def main():
    verify(HERE / "diagnostic.sha256")
    for seal in ("protocol", "predictions", "early-results", "final-results"):
        verify(ROOT / (seal + ".sha256"))
    last = None
    for stage in ("method", "forecasts", "early", "final"):
        moment, digest, name = (ROOT / (stage + ".utc")).read_text().strip().split("  ")
        assert sha256((ROOT / name).read_bytes()).hexdigest() == digest
        assert last is None or datetime.fromisoformat(moment) > last
        last = datetime.fromisoformat(moment)
    old = set((OLD / "excluded-ciks.txt").read_text().splitlines())
    for phase in ("early", "final", "forward"):
        old.update(r["cik"] for r in rows(OLD / f"{phase}-attempts.csv"))
    old.update({"0001397187", "0001467373", "0000898293", "0001559720", "0001108524"})
    seen = set()
    write("selection.csv", [r for phase in ("early", "final") for r in check(phase, old, seen)])
    prospective(old)


if __name__ == "__main__":
    main()
