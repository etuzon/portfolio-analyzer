"""Rebuild overlap via incidence matrices. Independently cross year and cluster multiplicities."""

import math
from collections import Counter, defaultdict
from fractions import Fraction

import numpy as np
from archives import NEW, members, rows
from financial import equal
from metrics import paired_interval
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components
from scipy.stats import norm


def graph(records):
    names = sorted({k for r in records for k in members(r)})
    index = {name: i for i, name in enumerate(names)}
    coordinates = [(i, index[c]) for i, r in enumerate(records) for c in members(r)]
    inc = csr_matrix(([1] * len(coordinates), tuple(zip(*coordinates))), shape=(len(records), len(names)))
    adj = inc @ inc.T
    _, groups = connected_components(adj, directed=False)
    first = {}
    for r, label in zip(records, groups):
        first[label] = min([*members(r), first.get(label, "z")])
    return inc, adj, [first[k] for k in groups]


def overlap(table, records):
    inc, adj, groups = graph(records)
    n = len(records)
    freq = inc.sum(axis=0).A1
    size = Counter(groups)
    a, b = adj.nonzero()
    times = np.array([r["year"] for r in records])
    same = sum((a < b) & (times[a] == times[b]))
    for name, x in [
        ("calls", n),
        ("members", len(freq)),
        ("targets", len({r["cik"] for r in records})),
        ("reused_ciks", int((freq > 1).sum())),
        ("max_appearances", int(freq.max())),
        ("pairs", n * (n - 1) // 2),
        ("overlapping_pairs", (adj.nnz - n) // 2),
        ("share_two_or_more", ((adj >= 2).nnz - n) // 2),
        ("within_origin_shared", int(same)),
        ("linked", len(size)),
        ("largest", max(size.values())),
        ("effective_equal_weight", n * n / sum(v * v for v in size.values())),
    ]:
        equal(table, name, x)
    for tag in ["sic", "year"]:
        counts = Counter(r[tag] for r in records)
        equal(table, "same_" + tag + "_pairs", sum(math.comb(v, 2) for v in counts.values()))
        equal(table, "industries" if tag == "sic" else "year_count", len(counts))


def check():
    groups = defaultdict(list)
    for part in ["early-grades", "final-grades", "known-grades", *NEW]:
        for r in rows(part + ".csv"):
            groups[r["sample"]].append(r)
    paired = {k: [r for r in group if r.get("actual") and r["accel"]] for k, group in groups.items()}
    for table in rows("profile.csv"):
        records = groups[table["panel"]]
        if table["eligibility"] == "graded":
            records = [r for r in records if r["actual"]]
        if table["eligibility"] == "paired":
            records = paired[table["panel"]]
        overlap(table, records)
    for table in rows("feasibility.csv"):
        m, ref = table["model"], table["reference"]
        selected = [x for x in groups[table["sample"]] if x[m] and x[ref]]
        different = [x["cik"] for x in selected if x[m] != x[ref]]
        assert table["changed_ciks"].split() == different
        equal(table, "n", len(selected))
        equal(table, "max_possible_gain", len(different) / len(selected))
        equal(table, "minimum_two_sided_p", min(1, 2 / (2 ** len(different))))
    for table in rows("leave-out.csv"):
        rec = paired[table["panel"]]
        group = table["axis"]
        ids = graph(rec)[2] if group == "linked" else [r[group] for r in rec]
        total = Counter(ids)
        hits = Counter()
        for r, k in zip(rec, ids, strict=True):
            hits[k] += (r["accel"] == r["actual"]) - (r["third"] == r["actual"])
        omitted = [(hits.total() - hits[k]) / (len(rec) - n) for k, n in total.items()]
        equal(table, "min_gain", min(omitted))
        equal(table, "max_gain", max(omitted))
    for table in rows("crossed.csv"):
        records = paired[table["panel"]]
        label = table["axis"].split()[0]
        ids = graph(records)[2] if label == "linked" else [r["sic"] for r in records]
        left, idx = np.unique(ids, return_inverse=True)
        right, time = np.unique([r["year"] for r in records], return_inverse=True)
        a, b = len(left), len(right)
        correct = np.array([(r["accel"] == r["actual"]) - (r["third"] == r["actual"]) for r in records])
        totals = np.zeros((a, b), dtype=int)
        diffs = totals.copy()
        np.add.at(totals, (idx, time), 1)
        np.add.at(diffs, (idx, time), correct)
        # Work by crossed cells, without reweighting the original observation table.
        rng = np.random.default_rng(1102)
        x = rng.multinomial(a, [1 / a] * a, size=5000)
        y = rng.multinomial(b, [1 / b] * b, size=5000)
        denom = ((x @ totals) * y).sum(axis=1)
        num = ((x @ diffs) * y).sum(axis=1)
        replicates = num[denom > 0] / denom[denom > 0]
        lo, hi = np.percentile(replicates, [2.5, 97.5])
        for k, v in [
            ("groups", a),
            ("years", b),
            ("draws", len(replicates)),
            ("n", len(records)),
            ("gain", float(correct.mean())),
            ("low", float(lo)),
            ("high", float(hi)),
        ]:
            equal(table, k, v)
        if table["panel"] == "final":
            print(table["axis"], len(replicates), lo, hi)
    valid = paired["final"]
    discord = sum((r["actual"] == r["third"]) != (r["actual"] == r["accel"]) for r in valid)
    p = discord / len(valid)
    print("Exactly one correct", discord, "of", len(valid))
    for plan in rows("sample-plan.csv"):
        d = float(plan["effect"])
        n = math.ceil(((norm.isf(0.025) * math.sqrt(p) + norm.isf(0.2) * math.sqrt(p - d * d)) / d) ** 2)
        m = int(plan["cluster_size"])
        effect = 1 + (m - 1) * Fraction(plan["icc"])
        issued = math.ceil(n * effect / Fraction(plan["retention"]) / m) * m
        for title, x in [
            ("one_hit_rate", p),
            ("independent", n),
            ("design_effect", effect),
            ("target_issued", issued),
        ]:
            equal(plan, title, x)
    print("Independent n", sorted({(r["effect"], r["independent"]) for r in rows("sample-plan.csv")}))
    finance = {(r["year"], r["cik"]): r for r in rows("finance/exposure.csv") if r["panel"] == "final"}
    other = {(r["year"], r["cik"]) for r in rows("recruitment-exposure.csv") if r["isolated"] == "1"}
    for s in rows("sensitivity.csv"):
        which = s["criterion"]

        def include(key, which=which):
            ref = finance[key]
            return {
                "no_prior_explicit": ref["prior_explicit"] == "0",
                "no_prior_exact": ref["prior_explicit"] == ref["prior_derived"] == "0",
                "no_exact_any_saved": ref["any_explicit"] == ref["any_derived"] == "0",
                "strict_saved": ref["any_explicit"] == ref["any_derived"] == ref["any_aggregate"] == "0",
                "outside_screens": key in other,
            }[which]

        kept = [r for r in valid if include((r["year"], r["cik"]))]
        overlap(s, kept)
        for m in ["third", "accel"]:
            equal(s, m + "_hits", sum(r[m] == r["actual"] for r in kept))
        paired_interval(
            dict(s, linked_clusters=s["linked"], year_clusters=s["year_count"]), kept, "accel", "third"
        )
    print(
        "Overlap rows",
        len(rows("profile.csv")),
        "feasibility rows",
        len(rows("feasibility.csv")),
        "crossed intervals",
        len(rows("crossed.csv")),
        "sensitivity rows",
        len(rows("sensitivity.csv")),
    )


if __name__ == "__main__":
    check()
