"""Symmetric comparisons, subgroup checks, power and independent-cluster diagnostics."""

from collections import Counter, defaultdict
from statistics import NormalDist
from math import ceil, sqrt
import numpy as np
from sources10 import store, HERE, rows
from model10 import BASE, CAND
from statistics7 import linked

LABELS = ("positive", "neutral", "negative")
DIMS = ("issuer", "linked", "sic", "year")


def summary(pool, m):
    x = Counter((r["actual"], r[m]) for r in pool)
    assert all(a in LABELS and p in LABELS for a, p in x)
    n = len(pool)
    if not n:
        return dict(n=0)
    hits = sum(x[a, a] for a in LABELS)
    out = dict(
        n=n,
        hits=hits,
        accuracy=hits / n,
        reversals=x["positive", "negative"] + x["negative", "positive"],
    )
    out["reversal_rate"] = out["reversals"] / n
    recall, f1 = [], []
    for a in LABELS:
        actual = sum(x[a, p] for p in LABELS)
        predicted = sum(x[p, a] for p in LABELS)
        correct = x[a, a]
        out[a + "_fp"] = predicted - correct
        out[a + "_fn"] = actual - correct
        for p in LABELS:
            out[a + "_as_" + p] = x[a, p]
        if actual:
            recall.append(correct / actual)
        if actual + predicted:
            f1.append(2 * correct / (actual + predicted))
    return dict(
        **out,
        balanced_accuracy=sum(recall) / 3 if len(recall) == 3 else None,
        macro_f1=sum(f1) / 3 if len(f1) == 3 else None,
    )


def boot(pool, models):
    """Draw indices in the same sorted-cluster order as cycle 8. Reuse draws across methods."""
    if not pool:
        return {}
    groups = linked(pool)
    out = {m: {} for m in models}
    for dim in DIMS:
        cells = defaultdict(lambda: [0] * (1 + len(models)))
        for r, l in zip(pool, groups, strict=True):
            k = l["cik"] if dim == "linked" else r["cik" if dim == "issuer" else dim]
            row = cells[k]
            row[0] += 1
            for i, m in enumerate(models, 1):
                row[i] += r[m] == r["actual"]
        count = len(cells)
        for m in models:
            out[m][dim + "_clusters"] = count
            out[m][dim + "_largest"] = max(v[0] for v in cells.values())
        if count < 2:
            continue
        raw = np.array([cells[k] for k in sorted(cells)], dtype=np.int64)
        g = np.random.default_rng(1102)
        sums = []
        for i in range(0, 5000, 200):
            index = g.integers(0, count, (200, count))
            sums.append(raw[index].sum(axis=1))
        draws = np.vstack(sums)
        for i, m in enumerate(models, 1):
            vals = draws[:, i] if i == 1 else draws[:, 1] - draws[:, i]
            lo, hi = np.quantile(vals / draws[:, 0], [0.025, 0.975])
            out[m][dim + "_low"] = float(lo)
            out[m][dim + "_high"] = float(hi)
    return out


def comparison(sample, pool, m, scope="all", refs=BASE):
    issued = [r for r in pool if r[m]]
    valid = [r for r in issued if r["actual"]]
    subset = [r for r in pool if r["actual"]]
    info = dict(
        sample=sample,
        scope=scope,
        model=m,
        total=len(pool),
        observed=len(subset),
        issued=len(issued),
        call_coverage=len(issued) / len(pool),
        paired_coverage=len(valid) / len(pool),
    )
    info.update(summary(valid, m))
    references = [k for k in refs if k != m]
    ordinary = [k for k in references if valid and all(r[k] for r in valid)]
    b = boot(valid, [m, *ordinary])
    if valid:
        info.update(b[m])
    pairs = []
    for ref in references:
        both = [r for r in issued if r[ref]]
        paired = [r for r in both if r["actual"]]
        if not paired:
            continue
        s = summary(paired, m)
        base = summary(paired, ref)
        wins = sum(r[m] == r["actual"] != r[ref] for r in paired)
        loss = sum(r[ref] == r["actual"] != r[m] for r in paired)
        unknown = sum(not r["actual"] and r[m] != r[ref] for r in both)
        ci = b[ref] if ref in ordinary else boot(paired, [m, ref])[ref]
        pairs.append(
            dict(
                sample=sample,
                scope=scope,
                model=m,
                reference=ref,
                **s,
                **{"reference_" + k: v for k, v in base.items()},
                changed=sum(r[m] != r[ref] for r in paired),
                corrected=wins,
                spoiled=loss,
                gain=(wins - loss) / len(paired),
                missing_disagreements=unknown,
                worst_gain=(wins - loss - unknown) / len(both),
                best_gain=(wins - loss + unknown) / len(both),
                **ci,
            )
        )
    return info, pairs


def power():
    z = NormalDist()
    for d in (0.03, 0.05):
        for p in (0.05, 0.10, 0.20, 0.30, 0.40):
            n = ceil(
                ((z.inv_cdf(0.975) * sqrt(p) + z.inv_cdf(0.8) * sqrt(p - d * d)) / d)
                ** 2
            )
            yield dict(discordance=p, gain=d, n=n)


def sets():
    all_rows = defaultdict(list)
    for phase in ("early", "final", "known"):
        for r in store.entries(phase + "-grades.csv"):
            all_rows[r["sample"]].append(r)
    return all_rows


def groups(sample, pool):
    conditions = {r["year"]: r for r in rows(HERE.parent / "cycle-7/conditions.csv")}
    bins = defaultdict(list)
    for r in pool:
        cond = conditions[r["year"]]
        extra = dict(
            labor="slack" if float(cond["may_unemployment_sa_pct"]) >= 5 else "tighter",
            rates="high" if float(cond["fed_target_upper_pct"]) >= 4 else "low",
            demand="contracting" if float(r["input_industry"]) < 0 else "nonnegative",
            sale_change="faster"
            if r["input_g2"] and float(r["input_g3"]) > float(r["input_g2"])
            else "slower_or_flat"
            if r["input_g2"]
            else "missing",
        )
        for key in ("sic", "year", "roster2026", "clear", "strict", *extra):
            bins[key, extra.get(key, r.get(key))].append(r)
    for (k, v), pool in sorted(bins.items()):
        usable = [r for r in pool if r["actual"] and r["accel"]]
        for m in ("third", "accel"):
            yield dict(
                sample=sample,
                dimension=k,
                value=v,
                model=m,
                issued=len(pool),
                graded=sum(bool(r["actual"]) for r in pool),
                **summary(usable, m),
            )


def decisions(metrics, pairs, cells):
    a = {
        x["model"]: x for x in metrics if x["scope"] == "all" and x["sample"] == "final"
    }
    p = {
        (x["scope"], x["reference"]): x
        for x in pairs
        if x["sample"] == "final" and x["model"] == "accel"
    }
    main = p["all", "third"]
    clear = p.get(("clear", "third"), {})
    limits = dict(
        clear_count=clear.get("n", 0) >= 30,
        equal_coverage=a["accel"]["issued"] == a["third"]["issued"],
        three_points=100 * (main["corrected"] - main["spoiled"]) >= 3 * main["n"],
        reversals=main["reversals"] <= main["reference_reversals"],
    )
    for m in BASE:
        if a[m]["issued"]:
            limits["beat_" + m] = p.get(("all", m), {}).get("gain", 0) > 0
    for dim in DIMS:
        limits[dim] = main.get(dim + "_low", 0) > 0
        if dim in ("issuer", "linked"):
            limits["clear_" + dim] = clear.get(dim + "_low", 0) > 0
    for name in ("balanced_accuracy", "macro_f1"):
        limits[name] = (
            main[name] is not None
            and main["reference_" + name] is not None
            and main[name] >= main["reference_" + name] - 0.01
        )
    for dim in ("year", "sic"):
        sub = {
            (r["model"], r["value"]): r
            for r in cells
            if r["sample"] == "final" and r["dimension"] == dim and r["n"] >= 30
        }
        limits[dim + "_loss"] = bool(sub) and all(
            100 * (r["hits"] - sub["third", v]["hits"]) >= -5 * r["n"]
            for (m, v), r in sub.items()
            if m == "accel"
        )
    return dict(**limits, all_pass=all(limits.values()))


def main():
    store.recorded("final", "final-results.sha256")
    metrics, pairs, cells, skips = [], [], [], []
    for sample, pool in sets().items():
        for m in CAND + BASE:
            s, p = comparison(sample, pool, m, refs=BASE if m in CAND else ())
            metrics.append(s)
            pairs.extend(p)
            if m in CAND:
                skipped = [r for r in pool if not r[m] and r["actual"]]
                skips.append(dict(sample=sample, method=m, **summary(skipped, "third")))
        for key in ("clear", "strict"):
            chosen = [r for r in pool if int(r[key])]
            if chosen:
                for m in ("accel", "third"):
                    s, p = comparison(
                        sample, chosen, m, key, BASE if m == "accel" else ()
                    )
                    metrics.append(s)
                    pairs.extend(p)
        cells.extend(groups(sample, pool))
        print(sample, len(pool), len(metrics), len(pairs), flush=True)
    limits = decisions(metrics, pairs, cells)
    print(limits)
    for name, table in [
        ("metrics", metrics),
        ("contrasts", pairs),
        ("subgroups", cells),
        ("abstentions", skips),
        ("limits", [limits]),
        ("power", power()),
    ]:
        store.write(name + ".csv", table)


if __name__ == "__main__":
    main()
