"""Descriptive paired comparisons, calibration, support and dependence. No application data."""

import collections
import gzip
import itertools
import json
import math
import statistics
from statistics import NormalDist

import numpy as np

from known11 import METHODS, NUMERIC, TOPICS, dump, read

Z = NormalDist()
CLASSES = ("negative", "neutral", "positive")
OTHER = ["persistence", "normalized", "strict", "peer", "combined", "agree", "neutral"]


def rate(x, y):
    return x / y if y else None


def power(p, d=0.03):
    return (
        math.ceil(
            (Z.inv_cdf(0.975) * math.sqrt(p) + Z.inv_cdf(0.8) * math.sqrt(p - d * d))
            ** 2
            / d**2
        )
        if p != None and p >= d
        else None
    )


def severe(r, key):
    return {r[key], r["actual"]} == {"positive", "negative"}


def counts(sample, k):
    n = len(sample)
    cells = collections.Counter((r["actual"], r[k]) for r in sample)
    assert all(a in CLASSES and b in CLASSES for a, b in cells)
    hits = sum(cells[t, t] for t in CLASSES)
    rev = sum(severe(r, k) for r in sample)
    result = dict(n=n, hits=hits, accuracy=rate(hits, n), severe=rev)
    rr = []
    ff = []
    for t, s in zip(CLASSES, ["n", "m", "p"]):
        tp = cells[t, t]
        fn = sum(cells[t, a] for a in CLASSES if a != t)
        fp = sum(cells[a, t] for a in CLASSES if a != t)
        result.update({s + "fp": fp, s + "fn": fn})
        rr.append(rate(tp, tp + fn))
        ff.append(rate(2 * tp, 2 * tp + fp + fn))
    result["balanced"] = statistics.mean(rr) if None not in rr else None
    result["f1"] = statistics.mean(ff) if None not in ff else None
    result.update({t + "_" + s: cells[t, s] for t in CLASSES for s in CLASSES})
    return result


def interval(keys, deltas):
    grouped = collections.defaultdict(list)
    for k, v in zip(keys, deltas, strict=True):
        grouped[k].append(v)
    n = len(grouped)
    if n < 2:
        return n, None, None
    if not any(deltas):
        return n, 0.0, 0.0
    rng = np.random.default_rng(1102)
    num = np.array([sum(q) for _, q in sorted(grouped.items())])
    den = np.array([len(q) for _, q in sorted(grouped.items())])
    indices = rng.integers(0, n, size=(5000, n), dtype=np.int32)
    sim = num[indices].sum(axis=1) / den[indices].sum(axis=1)
    lo, hi = np.percentile(sim, [2.5, 97.5])
    return n, float(lo), float(hi)


def components(sets):
    p = {}

    def root(a):
        if a not in p:
            p[a] = a
        while p[a] != a:
            p[a] = p[p[a]]
            a = p[a]
        return a

    for row in sets:
        a = row[0]
        for b in row[1:]:
            i, j = root(a), root(b)
            p[max(i, j)] = min(i, j)
    return [root(a[0]) for a in sets]


def union(r, k):
    return [r["cik"], *r["peers"].split(), *r["choices"].get(k, [])]


def measure(dataset, rows, k, base, subgroups):
    issued = [r for r in rows if r.get(k)]
    sample = [r for r in issued if r["actual"] and r[base]]
    skip = [r for r in rows if r["actual"] and r[base] and not r.get(k)]
    unmatched = [r for r in issued if not r["actual"] and r[k] != r[base]]
    result = counts(sample, k)
    ref = counts(sample, base)
    deltas = [int(r[k] == r["actual"]) - int(r[base] == r["actual"]) for r in sample]
    n = len(sample)
    p = rate(sum(abs(x) for x in deltas), n)
    sets = [union(r, k) for r in sample]
    comps = components(sets)
    c = collections.Counter(comps)
    stats = dict(
        dataset=dataset,
        id=k,
        base=base,
        attempts=len(rows),
        issued=len(issued),
        graded=n + len(skip),
        **result,
        ref_hits=ref["hits"],
        ref_severe=ref["severe"],
        ref_balanced=ref["balanced"],
        ref_f1=ref["f1"],
        wins=deltas.count(1),
        losses=deltas.count(-1),
        changed=sum(r[k] != r[base] for r in sample),
        unresolved_changed=len(unmatched),
        missed=sum(r[base] == r["actual"] for r in skip),
        lost_signals=sum(r[base] == r["actual"] != "neutral" for r in skip),
        skipped_positive=sum(r["actual"] == "positive" for r in skip),
        skipped_negative=sum(r["actual"] == "negative" for r in skip),
        avoided=sum(severe(r, base) for r in skip),
        delta=rate(sum(deltas), n),
        discord=p,
        power=power(p),
        power5=power(p, 0.05),
        worst=rate(sum(deltas) - len(unmatched), len(issued)),
        best=rate(sum(deltas) + len(unmatched), len(issued)),
        largest=max(c.values(), default=0),
        kish=rate(n * n, sum(a * a for a in c.values())),
        distinct_members=len(set(itertools.chain.from_iterable(sets))),
        distinct_sets=len(set(tuple(sorted(set(z))) for z in sets)),
        changed_peers=sum(
            set(r["choices"].get(k, [])) != set(r["peers"].split())
            and k in r["choices"]
            for r in sample
        ),
    )
    for key in ["cik", "sic", "year", "linked"]:
        labels = [r[key] for r in sample] if key != "linked" else comps
        m, lo, hi = interval(labels, deltas)
        stats.update({key + "_n": m, key + "_lo": lo, key + "_hi": hi})
        if key == "linked":
            stats.update(lo=lo, hi=hi)
        if key in ("year", "sic"):
            groups = collections.defaultdict(list)
            for label, i in zip(labels, range(n)):
                groups[label].append(i)
            for t, v in sorted(groups.items()):
                subgroups.append(
                    dict(
                        dataset=dataset,
                        id=k,
                        level=key,
                        label=t,
                        n=len(v),
                        gain=sum(deltas[i] for i in v),
                        delta=sum(deltas[i] for i in v) / len(v),
                        wins=sum(deltas[i] == 1 for i in v),
                        losses=sum(deltas[i] == -1 for i in v),
                        hits=sum(sample[i][k] == sample[i]["actual"] for i in v),
                        severe=sum(severe(sample[i], k) for i in v),
                    )
                )
    return stats


def groups(rows, levels, key):
    for i in levels:
        yield i, [r for r in rows if int(r[key]) == i and r["actual"]]


def confidence(dataset, rows, ref, train=None):
    prior = [r for r in train if r["actual"]] if train else []

    def hit(r):
        return int(r[ref] == r["actual"])

    def freq(s):
        return rate(sum(map(hit, s)), len(s))

    q = freq(prior)
    for key in ["tier", "quality"]:
        if key not in rows[0]:
            continue
        for level, data in groups(rows, range(3 if key == "tier" else 5), key):
            training = [r for r in prior if int(r[key]) == level]
            p = freq(training)
            obs = freq(data)
            losses = [(hit(r) - p) ** 2 for r in data] if p != None else []
            constant = [(hit(r) - q) ** 2 for r in data] if q != None else []
            yield dict(
                dataset=dataset,
                measure=key,
                tier=level,
                train_n=len(training),
                predicted=p,
                constant=q,
                n=len(data),
                hits=sum(map(hit, data)),
                accuracy=obs,
                severe=sum(severe(r, ref) for r in data),
                brier=rate(sum(losses), len(losses)),
                brier_constant=rate(sum(constant), len(constant)),
                abs_gap=abs(p - obs) if obs != None and p != None else None,
                positive=sum(r["actual"] == "positive" for r in data),
                negative=sum(r["actual"] == "negative" for r in data),
            )


def load():
    choice = {(r["year"], r["cik"]): r for r in read("selection.csv")}
    q = read("replay.csv")
    for r in q:
        c = choice[r["year"], r["cik"]]
        r["choices"] = {t: c[t].split() for t in TOPICS + NUMERIC}
        r["choices"]["combined"] = r["choices"]["peer"]
    for typ, ref in [("annual", "v6"), ("q1", "third")]:
        rows = [r for r in q if r["mode"] == typ]
        train = [r for r in rows if int(r["year"]) < 2019]
        yield (
            typ,
            ref,
            [r for r in rows if int(r["year"]) >= 2020],
            train,
            [
                k
                for k in METHODS
                if k != ("continuing" if typ == "annual" else "debtBasis")
            ],
        )
    for year in (2018, 2021, 2024, 2011, 2019, 2026):
        qtr = year in (2011, 2019, 2026)
        path = "quarter" if qtr else "blind"
        a = (
            json.load(gzip.open(f"{path}/outcome-{year}.json.gz"))["rows"]
            if qtr
            else read(f"{path}/grades-{year}.csv")
        )
        if not a:
            continue
        for r in a:
            r["year"] = str(r["y"])
            r["choices"] = {k: r["proposed"].split() for k in ["peer", "combined"]}
            if qtr:
                r["thirdQ2"] = r["persistence"]
        yield (
            ("q" if qtr else "f") + str(year),
            "thirdQ2" if qtr else "persistence",
            a,
            None,
            (["thirdQ2"] + OTHER[1:]) if qtr else OTHER,
        )


def main():
    stats = []
    bands = []
    slices = []
    cuts = []
    for ds, base, rows, train, columns in load():
        for k in columns:
            stats.append(measure(ds, rows, k, base, slices))
        bands.extend(confidence(ds, rows, base, train))
        if train:
            for key in ["tier", "quality"]:
                for dimension in ("year", "actual"):
                    for t in sorted({r[dimension] for r in rows if r["actual"]}):
                        for level, v in groups(
                            [r for r in rows if r[dimension] == t],
                            range(3 if key == "tier" else 5),
                            key,
                        ):
                            cuts.append(
                                dict(
                                    dataset=ds,
                                    key=key,
                                    tier=level,
                                    dimension=dimension,
                                    value=t,
                                    **counts(v, base),
                                )
                            )
    dump("metrics.csv", stats)
    dump("bands.csv", bands)
    dump("subgroups.csv", slices)
    dump("calibration-checks.csv", cuts)
    print(len(stats), len(slices), len(bands))
    assert power(136 / 1293) == 915


if __name__ == "__main__":
    main()
