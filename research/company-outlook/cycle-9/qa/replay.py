"""Peer connectivity, arithmetic scenarios, and known labels reconstructed independently."""

import gzip
import json
from collections import Counter, defaultdict
from itertools import permutations, product

import numpy as np
from oracle import (
    HERE,
    LABELS,
    METHODS,
    SALES,
    STUDY,
    WINDOWS,
    classify,
    members,
    records,
    same,
    spread,
)


def components(cases):
    # Graph search from every unvisited issuer, including companies used only as peers.
    edges = defaultdict(set)
    for case in cases:
        i, *peers = members(case)
        edges[i].update(peers)
        for p in peers:
            edges[p].add(i)
    labels = {}
    for start in sorted(edges):
        if start in labels:
            continue
        todo = [start]
        while todo:
            i = todo.pop()
            if i not in labels:
                labels[i] = start
                todo.extend(edges[i])
    return [labels[r["cik"]] for r in cases]


def weights(labels):
    # Registered whole-cluster resamples represented as per-case integer weights.
    names, idx = np.unique(labels, return_inverse=True)
    n = len(names)
    draw = np.random.default_rng(1102).choice(n, size=(5000, n))
    sizes = np.zeros_like(draw, dtype=np.int16)
    np.add.at(sizes, (np.arange(5000)[:, None], draw), 1)
    return sizes[:, idx]


def scenarios(cases, panel, horizon, a, b, expected, counts):
    linked = components(cases)
    differing = [i for i, r in enumerate(cases) if r[a] != r[b]]
    d = len(differing)
    if d <= 10:
        patterns = np.array(list(product((-1, 0, 1), repeat=d)), dtype=np.int16)
    else:
        patterns = np.ones((d * 2 + 1, d), dtype=np.int16)
        for i in range(2 * d):
            patterns[i, i % d] = -(i // d)
    pass_mask = np.ones(len(patterns), dtype=bool)
    for name, labels in {"issuer": [r["cik"] for r in cases], "linked": linked}.items():
        w = weights(labels)
        den = w.sum(axis=1)
        changes = w[:, differing].T.copy()
        same(expected[f"all_wins_{name}_lower_pp"], np.percentile(100 * changes.sum(axis=0) / den, 2.5))
        for start in range(0, len(patterns), 256):
            totals = patterns[start : start + 256] @ changes
            # For 5,000 draws the 2.5th percentile falls at index 124.975.
            # Only exactly 125 nonpositive draws can require interpolation to decide.
            below = (totals <= 0).sum(axis=1)
            ok = below < 125
            for i in np.flatnonzero(below == 125):
                values = np.sort(totals[i] / den)
                ok[i] = values[124] + 0.975 * (values[125] - values[124]) > 0
            pass_mask[start : start + len(ok)] &= ok
    winners = (patterns == 1).sum(axis=1)
    losses = (patterns == -1).sum(axis=1)
    for key, v in {
        "exhaustive": d <= 10,
        "patterns": len(patterns),
        "calls": len(cases),
        "disagreements": d,
        "linked": len(set(linked)),
        "linked_disagreements": len({linked[i] for i in differing}),
        "max_gain_pp": 100 * d / len(cases),
        "interval_passes": pass_mask.sum(),
        "min_wins_among_tested": min(winners[pass_mask]),
        "max_losses_among_tested": max(losses[pass_mask]),
        "single_tie_passes": sum(pass_mask & (winners == d - 1) & (losses == 0)),
        "single_loss_passes": sum(pass_mask & (winners == d - 1) & (losses == 1)),
    }.items():
        same(expected[key], v)
    observed = Counter(zip(winners, losses))
    passed = Counter(zip(winners[pass_mask], losses[pass_mask]))
    assert len(observed) == len(counts)
    for r in counts:
        key = (int(r["wins"]), int(r["losses"]))
        assert int(r["both_wrong"]) == d - sum(key)
        same(observed[key], r["patterns"])
        same(passed[key], r["interval_passes"])
    # Within each disagreement the other outcome is uniquely defined if both miss.
    severity = np.zeros(len(patterns), dtype=int)
    for j, i in enumerate(differing):
        x, y = (LABELS.index(cases[i][m]) - 1 for m in (a, b))
        true = np.select([patterns[:, j] > 0, patterns[:, j] < 0], [x, y], default=-x - y)
        severity += (true * x == -1).astype(int) - (true * y == -1)
    print(
        panel,
        horizon,
        a,
        b,
        d,
        "different",
        len(patterns),
        "patterns",
        pass_mask.sum(),
        "interval",
        sum(pass_mask & (severity <= 0)),
        "also reversal limit",
    )


def design():
    def group(r):
        return (r["horizon"], r["panel"], r["cik"])

    groups = records(HERE / "calls.csv")
    called = {group(r): r for r in groups}
    assert len(called) == len(groups) == 180
    rows = records(HERE / "disagreements.csv")
    matrix = {(r["horizon"], r["panel"], r["method"], r["reference"]): r for r in rows}
    assert len(matrix) == len(rows) == 336
    limits = records(HERE / "interval-design.csv")
    counts = records(HERE / "hypothetical-patterns.csv")
    assert len(limits) == 6
    for h, p in product(WINDOWS, ("original", "screened")):
        cases = records(STUDY[8] / f"{h}-{p}.csv")
        linked = components(cases)
        for r, cluster in zip(cases, linked):
            stored = called[h, p, r["cik"]]
            assert stored["cluster"] == cluster and all(
                stored[m] == r[m] for m in ("name", "peers", *METHODS)
            )
        for a, b in permutations(METHODS, 2):
            compare = matrix[h, p, a, b]
            changes = [i for i, r in enumerate(cases) if r[a] != r[b]]
            assert len(changes) == int(compare["disagreements"])
            assert len(cases) == int(compare["calls"])
            same(100 * len(changes) / len(cases), compare["max_abs_gain_pp"])
            assert sum({r[a], r[b]} == {"positive", "negative"} for r in cases) == int(
                compare["opposite_calls"]
            )
            assert len(set(linked)) == int(compare["clusters"])
            assert len({linked[i] for i in changes}) == int(compare["affected_clusters"])
        for a, b in {"q1": [("both", "v6"), ("both", "third")], "q2": [("third", "nine")], "annual": []}[h]:

            def match(r, key=(p, h, a, b)):
                return (r["panel"], r["horizon"], r["candidate"], r["reference"]) == key

            (item,) = filter(match, limits)
            scenarios(cases, p, h, a, b, item, list(filter(match, counts)))


def outcome(doc, h):
    start, end = {"q1": ("01-01", "03-31"), "q2": ("04-01", "06-30"), "fy": ("01-01", "12-31")}[h]
    year = doc["fiscal_year"]
    sales = []
    common = set(SALES)
    for y in (year, year - 1):
        period = [(a, val) for a, s, e, val in doc["facts"] if (s, e) == (f"{y}-{start}", f"{y}-{end}")]
        if y == year:
            (net,) = {val for a, val in period if a == "NetIncomeLoss"}
        common &= {a for a, _ in period}
        (value,) = {
            val for a, val in period if a in (*SALES, "RevenueFromContractWithCustomerIncludingAssessedTax")
        }
        assert value > 0
        sales.append(value)
    assert common
    return 100 * (sales[0] / sales[1] - 1), 100 * net / sales[0]


def history():
    raw = {}
    for h, p in {
        "q1": STUDY[8] / "final-first.jsonl.gz",
        "q2": STUDY[7] / "final-next.jsonl.gz",
        "fy": STUDY[7] / "final-annual.jsonl.gz",
    }.items():
        with gzip.open(p) as source:
            for r in map(json.loads, source):
                raw[h, str(r["year"]), r["cik"]] = r
    predictions = {
        (r["year"], r["cik"]): r for r in records(STUDY[8] / "predictions.csv") if int(r["year"]) >= 2020
    }
    previous = {(r["year"], r["cik"]): r for r in records(STUDY[7] / "final-grades.csv")}
    calls = records(STUDY[8] / "final-grades.csv")
    assert len(calls) == len(previous) == len(predictions) == 850
    for r in calls:
        key = r["year"], r["cik"]
        prior = previous.pop(key)
        assert all(r[m] == predictions[key][m] for m in ("peers", "accession", *METHODS))
        assert prior["peers"] == r["peers"]
        for h, row, k in (("q1", r, "actual"), ("q2", prior, "next"), ("fy", prior, "annual")):
            r[h] = row[k]
            if not r[h]:
                continue
            docs = [raw[h, r["year"], c] for c in members(r)]
            g, m = map(spread, zip(*(outcome(d, h) for d in docs)))
            assert classify(g, m) == r[h]
            same(g, row[k + "_growth"])
            same(m, row[k + "_margin"])
    return calls


def metrics(rows, h):
    valid = [r for r in rows if r[h]]
    actual = np.array([LABELS.index(r[h]) - 1 for r in valid])
    models = np.array([[LABELS.index(r[m]) - 1 for m in METHODS] for r in valid])
    correct = (models == actual[:, None]).astype(int)
    scores = {}
    for j, m in enumerate(METHODS):
        pred = models[:, j]
        mat = np.bincount((actual + 1) * 3 + pred + 1, minlength=9).reshape(3, 3)
        n = mat.sum()
        tp = np.diag(mat)
        observed = mat.sum(axis=1)
        fp = mat.sum(axis=0) - tp
        fn = observed - tp
        opp = mat[0, 2] + mat[2, 0]
        scores[m] = {
            "n": n,
            "hits": tp.sum(),
            "accuracy": tp.sum() / n,
            "reversals": opp,
            "reversal_rate": opp / n,
            "balanced_accuracy": np.mean(tp / observed),
            "macro_f1": np.mean(2 * tp / (2 * tp + fp + fn)),
            "v6_hits": correct[:, 0].sum(),
            "v6_accuracy": correct[:, 0].mean(),
            "changed": sum(pred != models[:, 0]),
            "gain": (correct[:, j] - correct[:, 0]).mean(),
            "corrected": sum(correct[:, j] > correct[:, 0]),
            "spoiled": sum(correct[:, j] < correct[:, 0]),
        }
        for i, k in enumerate(LABELS):
            scores[m].update({k + "_actual": observed[i], k + "_fp": fp[i], k + "_fn": fn[i]})
            scores[m].update({k + "_as_" + l: mat[i, x] for x, l in enumerate(LABELS)})
    return valid, correct, scores


def compare(rows, h, valid, correct, contrasts):
    readings = {}
    for field in ("cik", "sic", "year", "linked"):
        labels = components(valid) if field == "linked" else [r[field] for r in valid]
        weight = weights(labels)
        readings[field] = (
            len(set(labels)),
            weight.dot(correct),
            weight.sum(axis=1),
            max(Counter(labels).values()),
        )
    for entry in contrasts:
        a, b = entry["model"], entry["reference"]
        i, j = METHODS.index(a), METHODS.index(b)
        delta = correct[:, i] - correct[:, j]
        missing = sum(x[a] != x[b] for x in rows if not x[h])
        stats = {
            "n": len(valid),
            "hits": correct[:, i].sum(),
            "reference_hits": correct[:, j].sum(),
            "changed": sum(r[a] != r[b] for r in valid),
            "corrected": sum(delta == 1),
            "spoiled": sum(delta == -1),
            "gain": delta.mean(),
            "missing_disagreements": missing,
            "worst_gain": (delta.sum() - missing) / len(rows),
            "best_gain": (delta.sum() + missing) / len(rows),
        }
        for name, (n, hits, sizes, largest) in readings.items():
            gain = (hits[:, i] - hits[:, j]) / sizes
            if name == "linked":
                stats.update(linked=n, largest=largest)
            else:
                stats[name + "_clusters"] = n
                stats[name + "_accuracy_low"], stats[name + "_accuracy_high"] = np.percentile(
                    hits[:, i] / sizes, (2.5, 97.5)
                )
                name += "_gain"
            stats[name + "_low"], stats[name + "_high"] = np.percentile(gain, (2.5, 97.5))
        for field, val in stats.items():
            same(val, entry[field])


def historical_tables(cases):
    history = records(HERE / "historical.csv")
    contrasts = records(HERE / "historical-paired.csv")
    assert len(history) == 48 and len(contrasts) == 126
    for h, sample in product(("q1", "q2", "fy"), ("all", "matched")):
        group = [r for r in cases if sample == "all" or r["q1"] and r["q2"] and r["fy"]]
        valid, correct, scores = metrics(group, h)
        entries = [r for r in history if r["horizon"] == h and r["sample"] == sample]
        assert {e["model"] for e in entries} == set(METHODS)
        for e in entries:
            same(e["calls"], len(group))
            for k, val in scores[e["model"]].items():
                same(e[k], val)
        pairs = [r for r in contrasts if r["horizon"] == h and r["sample"] == sample]
        assert len(pairs) == 21
        compare(group, h, valid, correct, pairs)
        print(h, sample, len(valid), dict(zip(METHODS, correct.sum(axis=0).tolist())))
    dated = {r["year"]: r for r in records(STUDY[7] / "conditions.csv")}
    by_macro = records(HERE / "historical-conditions.csv")
    assert len(by_macro) == 96
    for entry in by_macro:
        key, level = {
            "unemployment": ("may_unemployment_sa_pct", 5),
            "policy_upper": ("fed_target_upper_pct", 4),
        }[entry["measure"]]
        group = [
            r for r in cases if (float(dated[r["year"]][key]) >= level) == bool(int(entry["at_or_above"]))
        ]
        assert int(entry["frozen"]) == len(group) and int(entry["cutoff_pct"]) == level
        assert sorted({r["year"] for r in group}) == entry["years"].split()
        _, _, scores = metrics(group, entry["horizon"])
        for k, v in scores[entry["model"]].items():
            same(v, entry[k])


def repeated(cases):
    both = [r for r in cases if r["q1"] and r["q2"]]
    assert len(both) == 668 and sum(not r["fy"] for r in both) == 57

    def outcome(p, a):
        return ("match", "other_miss", "opposite")[abs(LABELS.index(a) - LABELS.index(p))]

    transitions = Counter(
        (method, outcome(r[method], r["q1"]), outcome(r[method], r["q2"])) for r in both for method in METHODS
    )
    rows = records(HERE / "historical-transitions.csv")
    assert len(rows) == 24
    for row in rows:
        assert int(row["paired"]) == len(both)
        for cat in ("match", "other_miss", "opposite"):
            same(transitions[row["model"], row["q1"], cat], row["q2_" + cat])
    print(
        "Q3 reversals then Q2",
        [transitions["third", "opposite", k] for k in ("match", "other_miss", "opposite")],
    )
    bad = {
        (r["year"], r["cik"]): r
        for r in cases
        if r["q1"] and any(outcome(r[m], r["q1"]) == "opposite" for m in METHODS)
    }
    print("Q1 cases with a severe reversal under any method", len(bad))
    for row in records(HERE / "historical-reversals.csv"):
        r = bad.pop((row["year"], row["cik"]))
        for k in ("name", "peers", "q1", "q2", "asset_event", *METHODS):
            assert row[k] == r[k]
        assert row["q1_filings"] == r["q1_accessions"] and row["q3_filings"] == r["interim_accessions"]
        same(row["q1_growth_pp"], r["actual_growth"])
        same(row["q1_margin_pp"], r["actual_margin"])
        assert row["subsequent_event_flag"] == r["flag"]
    assert not bad


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions required")
    design()
    cases = history()
    repeated(cases)
    historical_tables(cases)
