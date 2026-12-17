"""Independent checks of outcomes, matched skills and dependence, without the study model."""

from collections import Counter, defaultdict
from datetime import datetime
from math import sqrt
from statistics import NormalDist, mean

import numpy as np
from checks import BASE, HERE, STUDY, close, digest, raw, records
from quarterly import amount, direction
from verify_calls import members

CLASSES = ("positive", "neutral", "negative")


def chronology():
    last = datetime.fromisoformat((HERE / "plan.utc").read_text().strip())
    assert digest(HERE / "plan.md") == (HERE / "plan.sha256").read_text().split()[0]
    for part in ("method", "forecasts", "early", "final"):
        stamp, checksum, name = (STUDY / (part + ".utc")).read_text().split()
        assert last < datetime.fromisoformat(stamp)
        last = datetime.fromisoformat(stamp)
        assert digest(STUDY / name) == checksum
        for row in (STUDY / name).read_text().splitlines():
            h, p = row.split("  ", 1)
            assert digest(STUDY / p) == h


def observations():
    chronology()

    def key(r):
        return (r["sample"], r["year"], r["cik"])

    prior = {key(r): r for f in ("predictions", "known-predictions") for r in records(STUDY / (f + ".csv"))}
    groups = defaultdict(list)
    for phase in ("early", "final", "known"):
        files = (
            [BASE / f"cycle-8/{p}-first.jsonl.gz" for p in ("early", "final")]
            if phase == "known"
            else [STUDY / (phase + "-outcomes.jsonl.gz")]
        )
        source = {(x["cik"], x["fiscal_year"], x.get("quarter", 1)): x for f in files for x in raw(f)}
        for r in records(STUDY / (phase + "-grades.csv")):
            initial = prior.pop(key(r))
            assert all(r[k] == v for k, v in initial.items())
            y, q = int(r["year"]) + 1, int(r["quarter"])
            _start, end, limit = ("01-01", "03-31", "06-30") if q == 1 else ("07-01", "09-30", "12-31")
            reports = [source[k, y, q] for k in members(r)]
            values = []
            for doc, acc in zip(reports, r["outcome_accessions"].split(), strict=True):
                assert doc.get("accession", "-") == acc
                if acc == "-":
                    values.append(None)
                    continue
                assert f"{y}-{end}" < doc["filed"] <= f"{y}-{limit}"
                if phase == "known":
                    correct = doc["report_date"] == f"{y}-{end}"
                else:
                    correct = doc["period"] == str(y) + end.replace("-", "") and doc["fp"] == f"Q{q}"
                values.append(amount(doc, "first" if q == 1 else "third", y) if correct else None)
            actual, g, m = direction(values)
            assert actual == r["actual"], (key(r), actual, r["actual"])
            if actual:
                close(g, r["actual_g"])
                close(m, r["actual_m"])
            groups[r["sample"]].append(r)
    assert not prior
    return groups


def stats(rows, model, result, prefix=""):
    n = len(rows)

    def test(key, x):
        observed = result[prefix + key]
        if x is None:
            assert not observed
        else:
            close(observed, x, "1e-12")

    test("n", n)
    if not n:
        return
    matrix = Counter((r["actual"], r[model]) for r in rows)
    tp = sum(matrix[c, c] for c in CLASSES)
    swaps = matrix["negative", "positive"] + matrix["positive", "negative"]
    test("hits", tp)
    test("accuracy", tp / n)
    test("reversals", swaps)
    test("reversal_rate", swaps / n)
    recalls, fs = [], []
    for c in CLASSES:
        a = sum(r["actual"] == c for r in rows)
        p = sum(r[model] == c for r in rows)
        hits = matrix[c, c]
        test(c + "_fp", p - hits)
        test(c + "_fn", a - hits)
        for k in CLASSES:
            test(c + "_as_" + k, matrix[c, k])
        if a:
            recalls.append(hits / a)
        if p + a:
            fs.append(2 * hits / (p + a))
    test("balanced_accuracy", mean(recalls) if len(recalls) == 3 else None)
    test("macro_f1", mean(fs) if len(fs) == 3 else None)


def links(rows):
    roots = {}

    def resolve(k):
        if k not in roots:
            roots[k] = k
        while roots[k] != k:
            roots[k] = roots[roots[k]]
            k = roots[k]
        return k

    for r in rows:
        group = [resolve(k) for k in members(r)]
        for k in group:
            roots[k] = min(group)
    return [resolve(r["cik"]) for r in rows]


def intervals(rows, metric):
    changes = np.array(
        [int(r[metric["model"]] == r["actual"]) - int(r[metric["reference"]] == r["actual"]) for r in rows]
    )
    grouped = links(rows)
    for dim in ("issuer", "linked", "sic", "year"):
        keys = grouped if dim == "linked" else [r["cik" if dim == "issuer" else dim] for r in rows]
        _, index, count = np.unique(keys, return_inverse=True, return_counts=True)
        size = len(count)
        scores = np.bincount(index, weights=changes)
        assert size == int(metric[dim + "_clusters"]) and int(max(count)) == int(metric[dim + "_largest"])
        if size < 2:
            assert not metric[dim + "_low"] and not metric[dim + "_high"]
            continue
        random = np.random.default_rng(1102)
        sample = random.integers(0, size, (5000, size))
        rates = scores[sample].sum(axis=1) / count[sample].sum(axis=1)
        lo, hi = np.percentile(rates, [2.5, 97.5])
        close(lo, metric[dim + "_low"], "1e-12")
        close(hi, metric[dim + "_high"], "1e-12")


def verify():
    groups = observations()

    def cases(row):
        return [r for r in groups[row["sample"]] if row["scope"] == "all" or r[row["scope"]] == "1"]

    metrics = records(STUDY / "metrics.csv")
    for row in metrics:
        pool = cases(row)
        model = row["model"]
        signed = [r for r in pool if r[model]]
        used = [r for r in signed if r["actual"]]
        assert len(pool) == int(row["total"]) and len(signed) == int(row["issued"])
        close(len(signed) / len(pool), row["call_coverage"])
        close(len(used) / len(pool), row["paired_coverage"])
        stats(used, model, row)
    contrasts = records(STUDY / "contrasts.csv")
    count = 0
    for row in contrasts:
        model, ref = row["model"], row["reference"]
        pool = [r for r in cases(row) if r[model] and r[ref]]
        common = [r for r in pool if r["actual"]]
        stats(common, model, row)
        stats(common, ref, row, "reference_")
        wins = sum(r["actual"] == r[model] and r[ref] != r[model] for r in common)
        losses = sum(r["actual"] == r[ref] and r[ref] != r[model] for r in common)
        holes = sum(not r["actual"] and r[ref] != r[model] for r in pool)
        assert (wins, losses, holes) == tuple(
            int(row[k]) for k in ("corrected", "spoiled", "missing_disagreements")
        )
        close((wins - losses) / len(common), row["gain"])
        close((wins - losses - holes) / len(pool), row["worst_gain"])
        close((wins - losses + holes) / len(pool), row["best_gain"])
        if row["model"] == "accel" or row["reference"] == "third":
            intervals(common, row)
            count += 1
    for row in records(STUDY / "power.csv"):
        d, p, n = float(row["gain"]), float(row["discordance"]), int(row["n"])
        bound = NormalDist().inv_cdf(0.975)

        def power(k, d=d, p=p, bound=bound):
            return NormalDist().cdf((d * sqrt(k) - bound * sqrt(p)) / sqrt(p - d * d))

        assert power(n) >= 0.8 > power(n - 1)
    print(
        len(metrics),
        "metric rows and",
        len(contrasts),
        "paired calculations.",
        count,
        "paired cluster checks. All power scenarios verified.",
    )


if __name__ == "__main__":
    verify()
