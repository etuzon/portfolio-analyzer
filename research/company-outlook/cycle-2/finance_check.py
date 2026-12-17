"""Independent financial cross-check of published research fixtures. Read-only, no app imports."""

import csv
import gzip
import hashlib
import json
import math
from collections import Counter, defaultdict
from datetime import date, timedelta
from decimal import Decimal as D
from pathlib import Path
from statistics import mean, median

import numpy as np

ROOT = Path(__file__).resolve().parent
DAY = date.fromisoformat
LIM = D("1e-10")


def load(name):
    return list(csv.DictReader((ROOT / name).read_text().splitlines()))


def records(name):
    with gzip.open(ROOT / name, "rt") as f:
        return {(r["year"], r["cik"]): r for r in map(json.loads, f)}


def seal(name):
    for line in (ROOT / name).read_text().splitlines():
        d, p = line.split("  ")
        assert hashlib.sha256((ROOT / p).read_bytes()).hexdigest() == d


def from_usd(item, prior=False):
    """Resolve the USD values in one accession, requiring agreement on amount and period end."""
    r = defaultdict(list)
    end = DAY(item["end"])
    for tag, start, finish, val in item["facts"]:
        if type(val) not in (int, float) or not math.isfinite(val):
            continue
        if not (335 <= (end - DAY(finish)).days <= 395 if prior else finish == item["end"]):
            continue
        if start and not 335 <= (DAY(finish) - DAY(start)).days + 1 <= 395:
            continue
        r[tag].append((start, finish, D(str(val))))

    def get(*tags, instant=False):
        for tag in tags:
            choices = [q for q in r[tag] if (not q[0]) == instant]
            if choices:
                assert len(set(choices)) == 1 or (prior and len({(t[1], t[2]) for t in choices}) == 1), (
                    item["cik"],
                    item["year"],
                    item["accession"],
                    tag,
                    choices,
                )
                return choices[0]
        return None, None, None

    rev = get(
        "Revenues",
        "RevenueFromContractWithCustomerExcludingAssessedTax",
        "SalesRevenueNet",
        "GrossInvestmentIncomeOperating",
        "InvestmentIncomeNet",
    )
    prof = get("NetIncomeLoss", "ProfitLoss", "NetIncomeLossAvailableToCommonStockholdersBasic")
    if rev[-1] is None:
        net = get("InterestIncomeExpenseNet")
        oth = get("NoninterestIncome", "NonoperatingIncomeExpense")
        assert net[-1] is not None and net[:2] == oth[:2]
        rev = (*net[:2], net[-1] + oth[-1])
    assert rev[-1] > 0
    return get, rev, prof


def metrics(item, baseline=True):
    # Changes and margins are percent. Their differences use percentage points.
    get, rev, prof = from_usd(item)
    _, prev, last = from_usd(item, True)
    assert rev[:2] == prof[:2]
    sales = rev[-1]
    ni = prof[-1]
    v = {"sales": 100 * (sales - prev[-1]) / prev[-1], "margin": 100 * ni / sales}
    if not baseline:
        return v, prev[-1]
    assert last[:2] == prev[:2] and last[-1] > 0
    v["earnings"] = 100 * (ni - last[-1]) / last[-1]
    v["change"] = v["margin"] - 100 * last[-1] / prev[-1]
    ocf = get("NetCashProvidedByUsedInOperatingActivities")
    cap = get("PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets")
    assert ocf[:2] == cap[:2] == rev[:2]
    v["cash"] = 100 * (ocf[-1] - abs(cap[-1])) / sales
    debt = get("LongTermDebt", instant=True)[-1]
    noncurrent = get("LongTermDebtNoncurrent", instant=True)[-1]
    current = get("LongTermDebtCurrent", instant=True)[-1]
    components = None if None in (noncurrent, current) else noncurrent + current
    full = components is not None and debt is not None
    if debt is None:
        debt = components
    assert debt >= 0
    difference = 100 * (debt - components) / sales if full else None
    v["leverage"] = -100 * debt / sales
    assets = get("AssetsCurrent", instant=True)[-1]
    liabilities = get("LiabilitiesCurrent", instant=True)[-1]
    assert assets >= 0 and liabilities > 0
    v["liquidity"] = assets / liabilities
    profit = get("OperatingIncomeLoss")
    interest = get("InterestExpenseNonoperating", "InterestExpenseDebt")
    v["service"] = (
        profit[-1] / interest[-1] if interest[:2] == profit[:2] == rev[:2] and interest[-1] > 0 else None
    )
    return v, sales, difference


def spreads(group):
    out = {}
    for k in group[0]:
        a, *others = [g[k] for g in group]
        out[k] = a - median(others) if None not in [a, *others] else None
    return out


def sign(d, cut):
    if d is None:
        return ""
    if d > cut + LIM:
        return "positive"
    if d < -cut - LIM:
        return "negative"
    return "neutral"


def joint_direction(g):
    a = sign(g["sales"], D(1))
    return a if a == sign(g["margin"], D(".5")) else "neutral"


def score(g):
    w = {
        "sales": (12, 20),
        "earnings": (10, 30),
        "margin": (10, 20),
        "cash": (5, 15),
        "leverage": (2, 30),
        "liquidity": (1, D(".8")),
        "change": (5, 5),
    }
    pts = sum(
        round(max(D(0), min(D(weight), D(weight) / 2 * (1 + g[k] / spread))), 1)
        for k, (weight, spread) in w.items()
    )
    raw = round(pts * 100 / 45, 1)
    return raw, "positive" if raw >= 65 else "negative" if raw < 35 else "neutral"


def review(group):
    counts = Counter()
    outcomes = group != "forward"
    seal("protocol.sha256")
    seal(group + ".sha256")
    predictions = load(group + "-predictions.csv")
    baselines = records(group + "-baseline.jsonl.gz")
    excluded = set((ROOT / "excluded-ciks.txt").read_text().splitlines())
    assert not ({x[1] for x in baselines} & excluded)

    def key(r):
        return (int(r["year"]), r["cik"])

    attempts = load(group + "-attempts.csv")
    assert len(baselines) == len(attempts) and set(map(key, attempts)) == baselines.keys()
    assert {key(r) for r in attempts if r["reason"] == "forecast"} == set(map(key, predictions))
    counts["attempts"] = len(attempts)
    counts["unfiltered"] = sum(int(r["unfiltered_scored"] or 0) for r in attempts)
    labor = {int(x["year"]): float(x["may_unemployment_sa_pct"]) for x in load("labor.csv")}
    labor[2026] = 4.3
    alternative = {}

    if outcomes:
        actual = records(group + "-actual.jsonl.gz")
        labels = {key(r): r for r in load(group + "-grades.csv")}
        assert len(labels) == len(predictions)
    eligible = {}
    for call in predictions:
        pair = key(call)
        item = baselines[pair]
        y, c = pair
        issue = DAY("-".join(call["as_of"].split("/")[::-1]))
        deadline = issue + timedelta(days=450)
        assert call["deadline"] == deadline.strftime("%d/%m/%Y")
        assert issue == (date(2026, 12, 12) if y == 2026 else date(y, 6, 30))
        assert DAY(item["filed"]) <= issue and item["end"] == f"{y - 1}-12-31"
        v, sales, difference = metrics(item)
        if difference is not None:
            counts["three debt tags"] += 1
            counts["debt mismatches"] += int(bool(difference))
        # Input sensitivity only. Keep all decisions and outcomes on the original total.
        alternative[pair] = dict(v, leverage=v["leverage"] + (difference if difference is not None else D(0)))
        eligible[y, c] = (v, sales, item["sic"])
        assert item["accession"] == call["accession"] and call["sic"] == item["sic"]
        for tag, start, end, val in item["facts"]:
            assert DAY(end) <= issue
    assert len(eligible) == len(predictions)
    rows = []
    for call in predictions:
        y, c = key(call)
        issue = DAY("-".join(call["as_of"].split("/")[::-1]))
        v, sales, sic = eligible[y, c]
        pool = {j for (year, j) in eligible if year == y and j != c and eligible[y, j][2] == sic}
        peer_keys = sorted(pool, key=lambda j: (abs((eligible[y, j][1] / sales).ln()), j))[:3]
        assert peer_keys == call["peers"].split() and len(peer_keys) >= 2
        assert sorted(pool)[:3] == call["other_group"].split()
        d = spreads([v] + [eligible[y, j][0] for j in peer_keys])
        sc, base = score(d)
        assert sc == D(call["score"])
        group_members = [(y, c)] + [(y, j) for j in peer_keys]
        sensitivity = score(spreads([alternative[j] for j in group_members]))
        counts["score sensitive"] += sensitivity[0] != sc
        counts["direction sensitive"] += sensitivity[1] != base
        counts["margin disagreements"] += call["margin"] != base
        assert call["sector"] == (call["cash"] if 10 <= int(sic[:2]) <= 39 else base)
        assert call["cycle"] == (call["cash"] if labor[y] >= 5 else base)
        assert (
            base == call["v6"] and joint_direction(d) == call["persistence"] and call["neutral"] == "neutral"
        )
        assert score(spreads([v] + [eligible[y, j][0] for j in sorted(pool)[:3]]))[1] == call["other_peers"]
        for k, delta in d.items():
            alt = sign(delta, {"sales": D(1), "margin": D(".5")}.get(k, D(0)))
            expected = base if base == alt else "neutral" if alt else ""
            assert call[k] == expected, (call["cik"], k, delta, expected, call[k])
        counts["predictions"] += 1
        if not outcomes:
            continue
        observed = labels[y, c]
        if observed["status"] != "graded":
            assert not observed["actual"]
            counts["ungraded"] += 1
            counts["ungraded disagreements"] += call["margin"] != base
            continue
        obs = []
        recast = set()
        for j in [c] + peer_keys:
            o = actual[y, j]
            item = baselines[y, j]
            assert issue < DAY(o["filed"]) <= issue + timedelta(days=450)
            assert 335 <= (DAY(o["end"]) - DAY(item["end"])).days <= 395
            now, old = metrics(o, False)
            assert from_usd(o, True)[1][1] == item["end"]
            if old != eligible[y, j][1]:
                recast.add(j)
            obs.append(now)
        label = joint_direction(spreads(obs))
        assert label == observed["actual"] and set(observed["comparison_recast"].split()) == recast
        rows.append({**call, "actual": label})
    if not outcomes:
        receipt = json.loads((ROOT / "forward-record.json").read_text())
        assert receipt["pending"] == len(predictions) and receipt["validation_credit"] == 0
        return counts
    targets = {key(t): t for t in load(group + "-interest.csv")}
    covered = {k for k, (v, _, _) in eligible.items() if v["service"] is not None}
    assert covered == targets.keys()
    for k, entry in targets.items():
        cover = eligible[k][0]["service"]
        assert abs(float(cover) - float(entry["cover"])) < 1e-10
        stress = "neutral" if cover < 1 and entry["v6"] == "positive" else entry["v6"]
        assert entry["stress"] == stress
        if labels[k]["status"] == "graded":
            counts["target cover graded"] += 1
            counts["target cover changes"] += stress != entry["v6"]
            counts["target cover hits"] += stress == labels[k]["actual"]
            counts["target cover benchmark"] += entry["v6"] == labels[k]["actual"]
    states = ["positive", "neutral", "negative"]
    stats = {r["model"]: r for r in load(group + "-metrics.csv")}
    for k, s in stats.items():
        have = [r for r in rows if r[k]]
        data = Counter((r[k], r["actual"]) for r in have)
        assert len(have) == int(s["n"]) and sum(data[t, t] for t in states) == int(s["hits"])
        b = []
        f = []
        for t in states:
            tp = data[t, t]
            fp = sum(data[t, a] for a in states if a != t)
            fn = sum(data[a, t] for a in states if a != t)
            for p in states:
                assert data[p, t] == int(s[t + "_as_" + p])
            assert fp == int(s[t + "_fp"]) and fn == int(s[t + "_fn"])
            b.append(tp / (tp + fn))
            f.append(2 * tp / (fp + fn + 2 * tp))
        assert (
            abs(mean(b) - float(s["balanced_accuracy"])) < 1e-12
            and abs(mean(f) - float(s["macro_f1"])) < 1e-12
        )
        assert data["positive", "negative"] + data["negative", "positive"] == int(s["reversals"])
        if k in ("v6", "margin", "persistence", "neutral", "cash", "service"):
            counts[k + " hits"] = int(s["hits"])
    for dim in ("year", "cik", "sic"):
        bins = defaultdict(list)
        for r in rows:
            bins[r[dim]].append(int(r["margin"] == r["actual"]) - int(r["v6"] == r["actual"]))
        acc = np.array([sum(bins[k]) for k in sorted(bins)])
        size = np.array([len(bins[k]) for k in sorted(bins)])
        n = len(size)
        samples = np.random.default_rng(1102).choice(n, size=(5000, n))
        lo, hi = np.percentile(acc[samples].sum(axis=1) / size[samples].sum(axis=1), [2.5, 97.5])
        assert (
            abs(lo - float(stats["margin"][dim + "_gain_low"])) < 1e-12
            and abs(hi - float(stats["margin"][dim + "_gain_high"])) < 1e-12
        )
        if dim in ("sic", "year"):
            counts[dim + " cells eligible"] = sum(len(v) >= 30 for v in bins.values())
            assert all(sum(v) * 20 >= -len(v) for v in bins.values() if len(v) >= 30)
    counts["graded"] = len(rows)
    margin, base = stats["margin"], stats["v6"]
    gain = int(margin["hits"]) - int(base["hits"])
    assert int(margin["n"]) == int(base["n"]) == len(rows)
    assert int(margin["reversals"]) <= int(base["reversals"])
    for metric in ("balanced_accuracy", "macro_f1"):
        assert float(margin[metric]) + 0.01 >= float(base[metric])
    flags = load(group + "-limits.csv")[0]
    assert (gain * 100 >= 3 * len(rows)) == (flags["gain"] == "True")
    assert (float(margin["cik_gain_low"]) > 0) == (flags["issuer_lower"] == "True")
    for baseline in ("neutral", "persistence"):
        assert (int(margin["hits"]) > int(stats[baseline]["hits"])) == (flags["beat_" + baseline] == "True")
    assert all(
        flags[k] == "True"
        for k in ("same_coverage", "balanced_accuracy", "macro_f1", "reversals", "years_and_industries")
    )
    assert any(v == "False" for k, v in flags.items() if k != "all_pass") and flags["all_pass"] == "False"
    return counts


if __name__ == "__main__":
    seal("interest.sha256")
    for group in ("early", "final", "forward"):
        print(group, dict(review(group)))
