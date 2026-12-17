"""Recalculate the decision, confusion matrices and paired uncertainty from individual calls."""

from collections import Counter, defaultdict
from math import ceil, sqrt
from statistics import mean

import numpy as np
from archives import rows
from financial import equal

CLASSES = ("positive", "neutral", "negative")


def quality(table, method, cases, prefix=""):
    def ck(field, v):
        equal(table, prefix + field, v)

    ck("n", len(cases))
    if not cases:
        ck("hits", None)
        return
    tp = Counter(r["actual"] for r in cases if r[method] == r["actual"])
    size = len(cases)
    ck("hits", tp.total())
    ck("accuracy", tp.total() / size)
    rev = sum({r[method], r["actual"]} == {"positive", "negative"} for r in cases)
    ck("reversals", rev)
    ck("reversal_rate", rev / size)
    recalls, fs = [], []
    for v in CLASSES:
        fp = sum(r[method] == v != r["actual"] for r in cases)
        fn = sum(r["actual"] == v != r[method] for r in cases)
        ck(v + "_fp", fp)
        ck(v + "_fn", fn)
        counts = Counter(r[method] for r in cases if r["actual"] == v)
        for u in CLASSES:
            ck(v + "_as_" + u, counts[u])
        if tp[v] + fn:
            recalls.append(tp[v] / (tp[v] + fn))
        if 2 * tp[v] + fp + fn:
            fs.append(2 * tp[v] / (2 * tp[v] + fp + fn))
    ck("balanced_accuracy", mean(recalls) if len(recalls) == 3 else None)
    ck("macro_f1", mean(fs) if len(fs) == 3 else None)


def paired_interval(table, cases, m, b):
    parent = {}

    def find(k):
        while k != parent.setdefault(k, k):
            parent[k] = parent[parent[k]]
            k = parent[k]
        return k

    for r in cases:
        for k in r["peers"].split():
            target = find(r["cik"])
            peer = find(k)
            parent[max(target, peer)] = min(target, peer)
    for field in ["issuer", "linked", "sic", "year"]:
        cells = defaultdict(list)
        for r in cases:
            k = find(r["cik"]) if field == "linked" else r["cik" if field == "issuer" else field]
            cells[k].append(int(r[m] == r["actual"]) - int(r[b] == r["actual"]))
        n = len(cells)
        equal(table, field + "_clusters", n)
        equal(table, field + "_largest", max(map(len, cells.values())))
        if n < 2:
            equal(table, field + "_low", None)
            equal(table, field + "_high", None)
            continue
        counts = np.array([len(cells[k]) for k in sorted(cells)])
        changes = np.array([sum(cells[k]) for k in sorted(cells)])
        rng = np.random.default_rng(1102)
        index = rng.choice(n, (5000, n), replace=True)
        rates = changes[index].sum(axis=1) / counts[index].sum(axis=1)
        lo, hi = np.percentile(rates, [2.5, 97.5])
        equal(table, field + "_low", float(lo))
        equal(table, field + "_high", float(hi))


def check():
    pools = defaultdict(list)
    for name in ["early", "final", "known"]:
        for r in rows(name + "-grades.csv"):
            pools[r["sample"]].append(r)

    def extract(x):
        return [r for r in pools[x["sample"]] if x["scope"] == "all" or r[x["scope"]] == "1"]

    metrics = rows("metrics.csv")
    for x in metrics:
        pool = extract(x)
        m = x["model"]
        candidates = [r for r in pool if r[m]]
        passed = [r for r in candidates if r["actual"]]
        for k, v in [
            ("total", len(pool)),
            ("issued", len(candidates)),
            ("observed", sum(bool(r["actual"]) for r in pool)),
            ("call_coverage", len(candidates) / len(pool)),
            ("paired_coverage", len(passed) / len(pool)),
        ]:
            equal(x, k, v)
        quality(x, m, passed)
    for x in rows("abstentions.csv"):
        quality(x, "third", [r for r in pools[x["sample"]] if r["actual"] and not r[x["method"]]])
    pairs = rows("contrasts.csv")
    for x in pairs:
        m, b = x["model"], x["reference"]
        issued = [r for r in extract(x) if r[m] and r[b]]
        graded = [r for r in issued if r["actual"]]
        quality(x, m, graded)
        quality(x, b, graded, "reference_")
        delta = Counter((r[m] == r["actual"]) - (r[b] == r["actual"]) for r in graded)
        miss = sum(r[m] != r[b] and not r["actual"] for r in issued)
        gap = delta[1] - delta[-1]
        for field, want in [
            ("changed", sum(r[m] != r[b] for r in graded)),
            ("corrected", delta[1]),
            ("spoiled", delta[-1]),
            ("gain", gap / len(graded)),
            ("missing_disagreements", miss),
            ("worst_gain", (gap - miss) / len(issued)),
            ("best_gain", (gap + miss) / len(issued)),
        ]:
            equal(x, field, want)
        paired_interval(x, graded, m, b)
    print(
        "Method rows",
        len(metrics),
        "paired rows",
        len(pairs),
        "paired percentiles",
        len(pairs) * 4,
    )
    cond = {r["year"]: r for r in rows("../cycle-7/conditions.csv")}
    bins = defaultdict(list)
    for panel, records in pools.items():
        for r in records:
            p = cond[r["year"]]
            for name in ["sic", "year", "roster2026", "clear", "strict"]:
                bins[panel, name, r[name]].append(r)
            for key, v in [
                ("labor", "slack" if float(p["may_unemployment_sa_pct"]) >= 5 else "tighter"),
                ("rates", "high" if float(p["fed_target_upper_pct"]) >= 4 else "low"),
                ("demand", "contracting" if float(r["input_industry"]) < 0 else "nonnegative"),
                (
                    "sale_change",
                    "missing"
                    if not r["input_g2"]
                    else ("faster" if float(r["input_g3"]) > float(r["input_g2"]) else "slower_or_flat"),
                ),
            ]:
                bins[panel, key, v].append(r)
    cells = rows("subgroups.csv")
    assert len(cells) == 2 * len(bins)
    for x in cells:
        pool = bins[x["sample"], x["dimension"], x["value"]]
        valid = [r for r in pool if r["actual"] and r["accel"]]
        equal(x, "issued", len(pool))
        equal(x, "graded", sum(bool(r["actual"]) for r in pool))
        quality(x, x["model"], valid)
    for x in rows("power.csv"):
        p, d = float(x["discordance"]), float(x["gain"])
        equal(x, "n", ceil(((1.959963984540054 * sqrt(p) + 0.8416212335729143 * sqrt(p - d * d)) / d) ** 2))
    gate = rows("limits.csv")[0]
    samples = {
        x["scope"]: x
        for x in pairs
        if (x["sample"], x["model"], x["reference"]) == ("final", "accel", "third")
    }
    main = samples["all"]
    equal(gate, "clear_count", int(samples["clear"]["n"]) >= 30)
    equal(gate, "equal_coverage", all(bool(r["accel"]) == bool(r["third"]) for r in pools["final"]))
    equal(gate, "three_points", float(main["gain"]) >= 0.03)
    equal(gate, "reversals", int(main["reversals"]) <= int(main["reference_reversals"]))
    for k in ["third", "nine", "persistence", "neutral"]:
        hits = {m: sum(r["actual"] == r[m] for r in pools["final"] if r["actual"]) for m in ["accel", k]}
        equal(gate, "beat_" + k, hits["accel"] > hits[k])
    for dim in ["issuer", "linked", "sic", "year"]:
        equal(gate, dim, float(main[dim + "_low"]) > 0)
        if dim in ["issuer", "linked"]:
            equal(gate, "clear_" + dim, float(samples["clear"][dim + "_low"]) > 0)
        else:
            ratios = []
            for (panel, name, group), batch in bins.items():
                if panel != "final" or name != dim:
                    continue
                judged = [r for r in batch if r["actual"] and r["accel"]]
                if len(judged) >= 30:
                    ratios.append(
                        mean((r["accel"] == r["actual"]) - (r["third"] == r["actual"]) for r in judged)
                    )
            equal(gate, dim + "_loss", bool(ratios) and min(ratios) >= -0.05)
    for k in ["balanced_accuracy", "macro_f1"]:
        equal(gate, k, float(main[k]) - float(main["reference_" + k]) >= -0.01)
    equal(gate, "all_pass", all(v == "True" for k, v in gate.items() if k != "all_pass"))
    print(
        "Subgroup rows", len(cells), "decision failed", ",".join(k for k, v in gate.items() if v == "False")
    )


if __name__ == "__main__":
    check()
