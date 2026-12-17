"""Independent decimal audit and random-peer diagnostic. No application or study imports."""

from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from decimal import Decimal as D
from hashlib import sha256
from itertools import combinations
from math import comb, isclose, isfinite
from random import Random
from statistics import mean, median

import numpy as np

from filings import HERE, OLD, SALES, output, prior, read

ROOT = HERE.parent
THIRD = ROOT.parent / "cycle-3"
DAY = date.fromisoformat
EXTRA = "RevenueFromContractWithCustomerIncludingAssessedTax"
INCOME = ("NetIncomeLoss", "ProfitLoss", "NetIncomeLossAvailableToCommonStockholdersBasic")
WEIGHTS = {"sales": (12, 20), "earnings": (10, 30), "margin": (10, 20), "cash": (5, 15),
           "leverage": (2, 30), "liquidity": (1, D(".8")), "change": (5, 5)}
CLASSES = ("positive", "neutral", "negative")
MAIN = "margin_peers"
PHASES = ("early", "final")


def fmt(day):
    return day.strftime("%d/%m/%Y")


def key(r):
    return int(r["year"]), r["cik"]


def indexed(path):
    rows = read(path)
    result = {key(r): r for r in rows}
    assert len(rows) == len(result)
    return result


def seals():
    last = None
    for step in ("method", "forecasts", "early", "final"):
        stamp, digest, manifest = (ROOT / f"{step}.utc").read_text().strip().split("  ")
        current = datetime.fromisoformat(stamp)
        assert last is None or current > last
        last = current
        assert sha256((ROOT / manifest).read_bytes()).hexdigest() == digest
        for line in (ROOT / manifest).read_text().splitlines():
            expected, filename = line.split("  ", 1)
            assert sha256((ROOT / filename).read_bytes()).hexdigest() == expected, filename
    expected, filename = (HERE / "diagnostic.sha256").read_text().strip().split("  ")
    assert sha256((HERE / filename).read_bytes()).hexdigest() == expected
    assert datetime.fromisoformat((HERE / "diagnostic.utc").read_text().strip()) < datetime.fromisoformat(
        (ROOT / "forecasts.utc").read_text().split("  ")[0])


def exclusions():
    ban = set((OLD / "excluded-ciks.txt").read_text().split())
    ban.update({"0000796343", "0001261333", "0001585521"})
    previous = set()
    attempts = set()
    past_actual = set()
    for folder, prospect in [(OLD, "forward"), (THIRD, "prospective")]:
        ban.update(r["cik"].zfill(10) for r in read(folder / "events/inputs/filings.csv"))
        for stage in (*PHASES, prospect):
            attempts.update(r["accession"] for r in read(folder / f"{stage}-attempts.csv"))
            for r in read(folder / f"{stage}-predictions.csv"):
                keys = [r["cik"], *r["peers"].split()]
                if stage != prospect:
                    keys.extend(r["other_group"].split())
                previous.update((min(int(r["year"]), 2025), c) for c in keys)
            if stage != prospect:
                past_actual.update(r["accession"] for r in prior["records"](folder / f"{stage}-actual.jsonl.gz").values()
                                   if r.get("accession"))
    now = {r["accession"] for phase in PHASES for r in read(ROOT / f"{phase}-attempts.csv")}
    return ban, previous, attempts, attempts | now, past_actual


def parse(r):
    """Build an independent set of comparable sales and ratios from the two years in this accession."""
    if "reason" in r:
        return None
    rows = defaultdict(dict)
    spans = defaultdict(list)
    for t, a, b, v in r["facts"]:
        if type(v) not in (int, float) or not isfinite(v) or b > r["filed"]:
            continue
        if a is not None and not 335 <= (DAY(b) - DAY(a)).days + 1 <= 395:
            continue
        rows[b].setdefault(t, (a, D(str(v))))
        if t in (*SALES, EXTRA):
            spans[a, b].append((t, D(str(v))))
    finish = r["end"]
    dates = sorted((b for b, codes in rows.items() if set(codes).intersection((*SALES, *INCOME,
                   "GrossInvestmentIncomeOperating", "InvestmentIncomeNet"))), reverse=True)
    if len(dates) < 2 or finish != dates[0] or not 335 <= (DAY(finish) - DAY(dates[1])).days <= 395:
        return None
    common = set(SALES)
    values = []
    for b in dates[:2]:
        facts = rows[b]
        a = next((facts[t][0] for t in SALES if t in facts), None)
        candidates = spans[a, b]
        amounts = {amt for _, amt in candidates}
        common.intersection_update(t for t, _ in candidates)
        if not a or not common or len(amounts) != 1 or min(amounts) <= 0:
            return None
        earnings = next((facts[t] for t in INCOME if t in facts), None)
        net = earnings[1] if earnings and earnings[0] == a else None
        values.append((a, amounts.pop(), net))
    (start, sales, ni), (_, comparison, last) = values
    if ni is None:
        return None

    def amount(*tags, instant=False):
        for t in tags:
            if t in rows[finish]:
                a, v = rows[finish][t]
                return v if a == (None if instant else start) else None
        return None

    cash = amount("NetCashProvidedByUsedInOperatingActivities")
    cap = amount("PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets")
    debt = amount("LongTermDebt", instant=True)
    part = amount("LongTermDebtCurrent", instant=True)
    tail = amount("LongTermDebtNoncurrent", instant=True)
    diff = None
    if None not in (part, tail) and min(part, tail) >= 0:
        if debt is None:
            debt = part + tail
        else:
            diff = debt - part - tail
    assets = amount("AssetsCurrent", instant=True)
    due = amount("LiabilitiesCurrent", instant=True)
    op = amount("OperatingIncomeLoss")
    interest = amount("InterestExpenseNonoperating", "InterestExpenseDebt")
    metrics = dict(sales=100 * (sales - comparison) / comparison, margin=100 * ni / sales,
                   earnings=100 * (ni - last) / last if last and last > 0 else None,
                   change=100 * ni / sales - 100 * last / comparison if last is not None else None,
                   cash=100 * (cash - abs(cap)) / sales if None not in (cash, cap) else None,
                   leverage=-100 * debt / sales if debt is not None and debt >= 0 else None,
                   liquidity=assets / due if assets is not None and assets >= 0 and due and due > 0 else None,
                   operating=100 * op / sales if op is not None else None,
                   service=op / interest if op is not None and interest and interest > 0 else None)
    return dict(m=metrics, sales=sales, previous=comparison, prior=dates[1], net=ni, tags=sorted(common),
                current=part, checked_debt=diff, fcf=cash - abs(cap) if None not in (cash, cap) else None,
                complete=all(metrics[t] is not None for t in WEIGHTS))


def score(values):
    """Leverage enters with a minus sign, so for all seven metrics higher is favorable."""
    spread = prior["spreads"](values)
    pieces = {}
    for metric, (weight, scale) in WEIGHTS.items():
        z = spread[metric] / scale
        pieces[metric] = round(D(weight) * (1 + min(D(1), max(D(-1), z))) / 2, 1)
    points = round(100 * sum(pieces.values()) / 45, 1)
    direction = "positive" if points >= 65 else "negative" if points < 35 else "neutral"
    return points, direction, pieces, spread


def triples(pool, year, cik):
    """Lexicographic triples in sorted CIK order. Use each sampled triple at most once per target."""
    count = comb(len(pool), 3)
    if count <= 512:
        yield from combinations(pool, 3)
    else:
        which = set(Random(f"{year}-{cik}").sample(range(count), 512))
        for i, triple in enumerate(combinations(pool, 3)):
            if i in which:
                yield triple


def peer_diagnostic(call, pool, facts, actual, phase):
    y, cik = key(call)
    group = {k: facts[y, k] for k in [cik] + pool}
    target = group[cik]
    margin_gap = {k: abs(group[k]["m"]["margin"] - target["m"]["margin"]) for k in pool}
    log_gap = {k: abs((group[k]["sales"] / target["sales"]).ln()) for k in pool}
    size = sorted(pool, key=lambda k: (log_gap[k], k))[:3]
    close = sorted(pool, key=lambda k: (margin_gap[k], log_gap[k], k))[:3]
    assert size == call["peers"].split() and close == call["other_group"].split()
    assert len(size) >= 2 and len(pool) == len(set(pool))
    assert int(call["choice"]) == (len(pool) > 3)
    assert int(call["changed_set"]) == (set(size) != set(close))

    def evaluate(peers):
        return score([target["m"], *(group[k]["m"] for k in peers)])

    base, old, first, delta = evaluate(size)
    alt, new, second, _ = evaluate(close)
    assert (base, alt) == (D(call["score"]), D(call["other_score"])), (y, cik, base, alt)
    assert (old, new, "neutral", prior["joint_direction"](delta)) == (
        call["v6"], call[MAIN], call["neutral"], call["persistence"])
    for name, d in delta.items():
        sig = prior["sign"](d, {"sales": D(1), "margin": D(".5")}.get(name, D(0)))
        assert (old if old == sig else "neutral" if sig else "") == call[name], (y, cik, name)
    assert call["industry"] == call["operating" if 10 <= int(call["sic"][:2]) < 50 else
                                      "sales" if 50 <= int(call["sic"][:2]) < 60 else "cash"]
    for field, ratio in [("interest", target["m"]["service"]),
                         ("current_debt", target["fcf"] / target["current"]
                          if target["current"] and target["current"] > 0 else None)]:
        assert call[field] == ("" if ratio is None else "neutral" if old == "positive" and ratio < 1 else old)
    result = dict(phase=phase, year=y, cik=cik, sic=call["sic"], eligible=len(pool),
                  set_changed=int(set(size) != set(close)), direction_changed=int(old != new),
                  actual=actual, v6=old, margin_peers=new, persistence=call["persistence"],
                  size_gap_pp=round(mean(margin_gap[k] for k in size), 6),
                  alt_gap_pp=round(mean(margin_gap[k] for k in close), 6),
                  size_log_gap=round(mean(log_gap[k] for k in size), 6),
                  alt_log_gap=round(mean(log_gap[k] for k in close), 6),
                  **{f"delta_{t}": round(100 * (second[t] - first[t]) / 45, 6) for t in WEIGHTS},
                  triples="", sampled="", hits="")
    if actual and len(pool) > 3:
        candidates = [evaluate(choice)[1] for choice in triples(pool, y, cik)]
        count = comb(len(pool), 3)
        assert len(candidates) == min(512, count)
        result.update(triples=count, sampled=len(candidates), hits=candidates.count(actual))
    return result


def aggregate(rows, model):
    selected = [r for r in rows if r[model]]
    pairs = Counter((r["actual"], r[model]) for r in selected)
    hits = sum(pairs[k, k] for k in CLASSES)
    stats = dict(n=len(selected), hits=hits, accuracy=hits / len(selected),
                 reversals=pairs["positive", "negative"] + pairs["negative", "positive"])
    recalls, f1s = [], []
    for k in CLASSES:
        tp = pairs[k, k]
        a = sum(pairs[k, j] for j in CLASSES)
        p = sum(pairs[j, k] for j in CLASSES)
        if a:
            recalls.append(tp / a)
            f1s.append(2 * tp / (p + a))
        stats.update({f"{k}_as_{j}": pairs[k, j] for j in CLASSES})
        stats.update({k + "_fp": p - tp, k + "_fn": a - tp, k + "_actual": a})
    if len(recalls) == 3:
        stats.update(balanced_accuracy=mean(recalls), macro_f1=mean(f1s))
    return stats


def check_metrics(phase, data):
    report = {r["model"]: r for r in read(ROOT / f"{phase}-metrics.csv")}
    for model, published in report.items():
        actual = aggregate(data, model)
        for field, value in actual.items():
            assert isclose(float(published[field]), value, abs_tol=1e-12), (phase, model, field)
    for r in read(ROOT / f"{phase}-paired.csv"):
        subset = [x for x in data if x[r["subset"]]]
        stats = aggregate(subset, r["model"])
        assert all(isclose(float(r[k]), value, abs_tol=1e-12) for k, value in stats.items())
    base = aggregate(data, "v6")
    alt = aggregate(data, MAIN)
    flags = dict(same_coverage=alt["n"] == base["n"] == len(data),
                 gain=(alt["hits"] - base["hits"]) * 100 >= 3 * len(data),
                 beat_persistence=alt["hits"] > aggregate(data, "persistence")["hits"],
                 beat_neutral=alt["hits"] > aggregate(data, "neutral")["hits"],
                 reversals=alt["reversals"] <= base["reversals"])
    for k in ["balanced_accuracy", "macro_f1"]:
        flags[k] = alt[k] >= base[k] - .01
    fresh = [r for r in data if r["unseen_group"]]
    flags["unseen_count"] = len(fresh) >= 30
    low, _ = bounds(fresh)
    flags["unseen_issuer_lower"] = low is not None and low > 0
    for dim in ["year", "sic", "cik"]:
        groups = defaultdict(list)
        for r in data:
            groups[r[dim]].append(int(r["actual"] == r[MAIN]) - int(r["actual"] == r["v6"]))
        size = np.array([len(groups[g]) for g in sorted(groups)])
        gain = np.array([sum(groups[g]) for g in sorted(groups)])
        draws = np.random.default_rng(1102).choice(len(size), size=(5000, len(size)))
        sample = gain[draws].sum(axis=1) / size[draws].sum(axis=1)
        low, high = np.percentile(sample, [2.5, 97.5])
        for s, v in zip(("low", "high"), (low, high)):
            assert abs(float(report[MAIN][f"{dim}_gain_{s}"]) - v) < 1e-12
        if dim == "cik":
            flags["issuer_lower"] = low > 0
        else:
            eligible = [xs for xs in groups.values() if len(xs) >= 30]
            flags[dim] = bool(eligible) and all(20 * sum(xs) >= -len(xs) for xs in eligible)
    tests, = read(ROOT / f"{phase}-limits.csv")
    assert all(str(v) == tests[k] for k, v in flags.items())
    assert tests["all_pass"] == str(all(flags.values()))
    print(phase, "decision", tests)


def controls():
    def fixture(r):
        sales, income, cash, capex, debt, assets, bills = map(
            D, [r[k] for k in ("sales", "income", "ocf", "capex", "debt", "assets", "liabilities")])
        return dict(sales=(sales - 10000) / 100, earnings=(income - 1000) / 10,
                    margin=100 * income / sales, cash=100 * (cash - abs(capex)) / sales,
                    leverage=-100 * debt / sales, liquidity=assets / bills,
                    change=100 * income / sales - 10)

    peers = {r["cik"]: r for r in read(ROOT / "simulation-peers.csv")}
    vectors = {k: fixture(r) for k, r in peers.items()}
    same, _, _, _ = score([vectors["4"]] * 4)
    assert same == D(50)
    cases = read(ROOT / "simulations.csv")
    actual = read(ROOT / "simulation-results.csv")
    assert len(cases) == len(actual) == len({tuple(r.values())[:7] for r in cases}) >= 1000
    for i, (r, observed) in enumerate(zip(cases, actual, strict=True), 1):
        assert int(observed["case"]) == i and observed["passed"] == "True"
        target = fixture(r)
        for method, group, name in (("v6", "peers", "score"), (MAIN, "other_group", "other_score")):
            def rank(k):
                gap = abs(vectors[k]["margin"] - target["margin"]) if method == MAIN else 0
                distance = abs((D(peers[k]["sales"]) / D(r["sales"])).ln())
                return gap, distance, k
            chosen = sorted(peers, key=rank)[:3]
            assert chosen == r[group].split()
            sc, direction = prior["score"](prior["spreads"]([target, *(vectors[k] for k in chosen)]))
            assert sc == D(observed[name]) == D(r["expected_" + name])
            assert direction == observed[method] == r["expected_" + method]
    print(len(cases), "distinct controls, primary changed",
          sum(r[MAIN] != r["v6"] for r in actual), "directions")


def bounds(subset):
    bins = defaultdict(list)
    for r in subset:
        bins[r["cik"]].append(int(r[MAIN] == r["actual"]) - int(r["v6"] == r["actual"]))
    if len(bins) < 2:
        return None, None
    counts = np.array([len(bins[k]) for k in sorted(bins)])
    diff = np.array([sum(bins[k]) for k in sorted(bins)])
    draws = np.random.default_rng(1102).choice(len(bins), size=(5000, len(bins)))
    return np.percentile(diff[draws].sum(axis=1) / counts[draws].sum(axis=1) * 100, [2.5, 97.5])


def summarize(phase, data):
    graded = [r for r in data if r["actual"]]
    for name, cases in (
            ("all", graded),
            ("choice", [r for r in graded if r["eligible"] > 3]),
            ("set_changed", [r for r in graded if r["set_changed"]]),
            ("direction_changed", [r for r in graded if r["direction_changed"]]),
            ("no_prior_baseline", [r for r in graded if r["prior_exposure"] == 0]),
            ("no_baseline", [r for r in graded if r["all_exposure"] == 0])):
        lo, hi = bounds(cases)
        result = dict(phase=phase, subset=name, n=len(cases), issuers=len({r["cik"] for r in cases}),
                      v6=sum(r["v6"] == r["actual"] for r in cases),
                      margin_peers=sum(r[MAIN] == r["actual"] for r in cases),
                      neutral=sum(r["actual"] == "neutral" for r in cases),
                      persistence=sum(r["actual"] == r["persistence"] for r in cases),
                      corrected=sum(r["actual"] == r[MAIN] != r["v6"] for r in cases),
                      lost=sum(r["actual"] == r["v6"] != r[MAIN] for r in cases),
                      issuer_low_pp=lo, issuer_high_pp=hi)
        if name == "choice":
            result["sampled_pools"] = sum(r["sampled"] < r["triples"] for r in cases)
            result["subsets_checked"] = sum(r["sampled"] for r in cases)
            result["expected_hits"] = round(sum(r["hits"] / r["sampled"] for r in cases), 6)
        else:
            result.update(sampled_pools="", subsets_checked="", expected_hits="")
        for m in ["size_gap_pp", "alt_gap_pp", "size_log_gap", "alt_log_gap"]:
            result[m] = round(mean(r[m] for r in cases), 5) if cases else ""
        for t in WEIGHTS:
            result[f"mean_abs_{t}"] = round(mean(abs(r[f"delta_{t}"]) for r in cases), 5) if cases else ""
        print(phase, name, len(cases), "hits", result["v6"], result[MAIN], "bounds", lo, hi)
        yield result


def verify_stage(phase, exclusion, seen):
    banned, prior_pairs, old_acc, all_acc, past_actual = exclusion
    calls = indexed(ROOT / f"{phase}-predictions.csv")
    attempts = indexed(ROOT / f"{phase}-attempts.csv")
    grades = indexed(ROOT / f"{phase}-grades.csv")
    paired = indexed(ROOT / f"{phase}-comparisons.csv")
    raw = prior["records"](ROOT / f"{phase}-baseline.jsonl.gz")
    actuals = prior["records"](ROOT / f"{phase}-actual.jsonl.gz")
    assert raw.keys() == attempts.keys()
    assert not prior_pairs.intersection(raw) and not banned.intersection(c for _, c in raw)
    assert calls.keys() == grades.keys() == {k for k in attempts if attempts[k]["reason"] == "forecast"}
    assert paired.keys() == {k for k in grades if grades[k]["status"] == "graded"}
    assert actuals.keys() == {(y, m) for (y, c), r in calls.items() for m in (c, *r["peers"].split())}
    facts = {}
    pool = defaultdict(list)
    for (y, c), r in raw.items():
        assert y in (range(2012, 2020) if phase == "early" else range(2021, 2026))
        issue = date(y, 6, 30)
        assert r["accession"] == attempts[y, c]["accession"]
        assert r["sic"][0] not in "69" and r["filer"] in ("1-LAF", "2-ACC")
        assert DAY(r["filed"]) <= issue
        m = parse(r)
        if m is None:
            continue
        assert DAY(r["end"]) <= DAY(r["filed"]) and (issue - DAY(r["end"])).days <= 550
        assert abs((DAY(r["roster_end"]) - DAY(r["end"])).days) <= 16
        assert m["tags"] == attempts[y, c]["supported_tags"].split()
        if m["complete"]:
            facts[y, c] = m
            pool[y, r["sic"]].append(c)
    pools = {}
    for k in facts:
        y, c = k
        available = [p for p in pool[y, raw[k]["sic"]] if c != p and
                     abs((DAY(raw[y, p]["end"]) - DAY(raw[k]["end"])).days) <= 120]
        if len(available) >= 2:
            pools[k] = sorted(available)
    assert pools.keys() == calls.keys(), (pools.keys() - calls.keys(), calls.keys() - pools.keys())
    realized = {k: parse(r) for k, r in actuals.items()}
    conditions = {int(r["year"]): r for r in read(ROOT / "conditions.csv")}
    data, results = [], []
    for (y, c), call in calls.items():
        k = y, c
        issue = date(y, 6, 30)
        deadline = issue + timedelta(days=450)
        assert (call["as_of"], call["deadline"], call["accession"], call["sic"]) == (
            fmt(issue), fmt(deadline), raw[k]["accession"], raw[k]["sic"])
        assert call["pool"].split() == pools[k]
        assert int(call["new_coverage"]) == 1 - int(attempts[k]["unfiltered_scored"])
        assert call["screened_out_peer"] == str(int(call["peers"] != attempts[k]["legacy_peers"]))
        assert call["cycle"] == (call["cash"] if D(conditions[y]["may_unemployment_sa_pct"]) >= 5 else call["v6"])
        assert call["rates"] == (call["cash"] if D(conditions[y]["fed_target_upper_pct"]) >= 4 else call["v6"])
        grade = grades[k]
        label = grade["actual"]
        row = peer_diagnostic(call, pools[k], facts, label, phase)
        row.update(prior_exposure="", all_exposure="")
        results.append(row)
        members = [k, *((y, p) for p in call["peers"].split())]
        good = all(realized[m] is not None and 335 <= (DAY(actuals[m]["end"]) - DAY(raw[m]["end"])).days <= 395
                   and realized[m]["prior"] == raw[m]["end"] and issue < DAY(actuals[m]["filed"]) <= deadline
                   for m in members)
        if good:
            end = DAY(actuals[k]["end"])
            good = all(abs((DAY(actuals[m]["end"]) - end).days) <= 120 for m in members)
        assert good == bool(label) == (grade["status"] == "graded"), (k, label, grade["status"])
        if not good:
            continue
        assert (c, end) not in seen
        seen.add((c, end))
        assert grade["outcome"] == fmt(end)
        deltas = prior["spreads"]([realized[m]["m"] for m in members])
        assert label == prior["joint_direction"](deltas)
        assert isclose(float(deltas["sales"]), float(grade["growth_pp"]), abs_tol=1e-10)
        assert isclose(float(deltas["margin"]), float(grade["margin_pp"]), abs_tol=1e-10)
        assert [m[1] for m in members if facts[m]["sales"] != realized[m]["previous"]] == grade["comparison_recast"].split()
        assert [fmt(DAY(actuals[m]["filed"])) for m in members] == grade["cohort_filed"].split()
        acc = {actuals[m]["accession"] for m in members}
        assert not acc & past_actual, (k, acc & past_actual)
        row.update(prior_exposure=len(acc & old_acc), all_exposure=len(acc & all_acc))
        assert [actuals[m]["accession"] for m in members] == paired[k]["outcome_accessions"].split()
        assert (actuals[k]["accession"] not in old_acc) == int(paired[k]["unseen_target"])
        assert (row["prior_exposure"] == 0) == int(paired[k]["unseen_group"])
        assert (row["all_exposure"] == 0) == int(paired[k]["unused_group"])
        assert [m[1] for m in members if set(facts[m]["tags"]).isdisjoint(realized[m]["tags"])] == (
            paired[k]["changed_concepts"].split())
        data.append({**call, "actual": label, "unseen_group": row["prior_exposure"] == 0})
    print(phase, len(attempts), "attempts", len(calls), "predictions", len(data), "grades")
    print("Debt with two reporting paths", sum(facts[k]["checked_debt"] is not None for k in calls),
          "differing", sum(bool(facts[k]["checked_debt"]) for k in calls))
    check_metrics(phase, data)
    return results


def main():
    if not __debug__:
        raise RuntimeError("Run with assertions")
    seals()
    controls()
    exclusion = exclusions()
    rows, totals, seen = [], [], set()
    for phase in PHASES:
        records = verify_stage(phase, exclusion, seen)
        rows.extend(records)
        totals.extend(summarize(phase, records))
    output("peer-details.csv", rows)
    output("peer-summary.csv", totals)


if __name__ == "__main__":
    main()
