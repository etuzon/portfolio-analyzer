"""Count matches from source rows, reproduce all interval axes and refit no model."""

from audit import *
from measure import classes, direction, F
from statistics import mean
import numpy as np
from math import ceil
from scipy.special import gammaln
from scipy.stats import binom


def div(a, b):
    return a / b if b else None


def errors(rs, method, cls):
    n = len(rs)
    recalls = []
    scores = []
    cells = {}
    correct = sum(r[method] == r["actual"] for r in rs)
    for l in cls:
        base = sum(r["actual"] == l for r in rs)
        given = sum(r[method] == l for r in rs)
        tp = sum(r[method] == r["actual"] == l for r in rs)
        if base:
            recalls.append(tp / base)
        if base + given:
            scores.append(2 * tp / (base + given))
        cells[l] = dict(tp=tp, fn=base - tp, fp=given - tp, tn=n - base - given + tp)
    summary = dict(
        accuracy=div(correct, n),
        hits=correct,
        balanced=mean(recalls) if len(recalls) == len(cls) else None,
        macro_f1=mean(scores) if len(scores) == len(cls) else None,
        severe=sum({r["actual"], r[method]} == {"up", "down"} for r in rs)
        if len(cls) == 3
        else None,
    )
    return summary, cells


def cluster(rs, method, row):
    # Merge whole sets, retaining each anchor's current name for the specified seed order.
    grp = {}
    if method == "combined":
        for r in rs:
            c = r["cik"]
            root = grp.setdefault(c, c)
            for p in r["peers"].split():
                if p in grp and grp[p] != root:
                    old = grp[p]
                    for x in grp:
                        if grp[x] == old:
                            grp[x] = root
                grp[p] = root
    diff = np.array(
        [(r["call"] == r["actual"]) - (r[method] == r["actual"]) for r in rs]
    )
    gen = np.random.default_rng(1313)
    mix = []

    def compare(name, vals):
        q = np.percentile(vals, [2.5, 97.5]) if len(vals) else (None, None)
        same(row, **{name + "_low": q[0], name + "_high": q[1]})

    for label, field in [
        ("issuer", "cik"),
        ("sic", "sic"),
        ("year", "year"),
        ("linked", "cik"),
    ]:
        base = [
            grp.get(r[field], r[field]) if label == "linked" else r[field] for r in rs
        ]
        ids = {v: i for i, v in enumerate(sorted(set(base)))}
        n = len(ids)
        same(row, **{label: n})
        if n < 2:
            compare(label, [])
            continue
        draws = gen.integers(n, size=(5000, n))
        w = np.bincount(
            (draws + n * np.arange(5000)[:, None]).ravel(), minlength=n * 5000
        ).reshape((5000, n))
        weight = w[:, [ids[x] for x in base]].astype(np.int16)
        compare(label, weight @ diff / weight.sum(axis=1))
        if label in ("year", "linked"):
            mix.append(weight)
    if len(mix) == 2:
        w = mix[0] * mix[1]
        ok = w.sum(axis=1) > 0
        compare("cross", (w @ diff)[ok] / w.sum(axis=1)[ok])
    else:
        compare("cross", [])


def totals(item, sample, cells):
    h, i, m = [item[k] for k in ("horizon", "indicator", "control")]
    pair = [r for r in sample if r["call"] and r[m]]
    obs = [r for r in pair if r["actual"]]
    w = sum(r["call"] == r["actual"] != r[m] for r in obs)
    l = sum(r[m] == r["actual"] != r["call"] for r in obs)
    u = sum(r[m] != r["call"] and not r["actual"] for r in pair)
    same(
        item,
        issued=sum(bool(r["call"]) for r in sample),
        control_issued=sum(bool(r[m]) for r in sample),
        attempted=len(sample),
        paired=len(pair),
        graded=len(obs),
        wins=w,
        losses=l,
        gain=div(w - l, len(obs)),
        unknown_disagreements=u,
        worst_gain=div(w - l - u, len(pair)),
        best_gain=div(w - l + u, len(pair)),
    )
    for k, p in [("call", ""), (m, "control_")]:
        a, b = errors(obs, k, classes(i))
        same(item, **{p + f: v for f, v in a.items()})
        if cells:
            for z, val in b.items():
                same(cells[h, i, m, "control" if p else "call", z], **val)
    if "issuer" in item:
        cluster(obs, m, item)


def verify():
    group = defaultdict(list)
    opposite = {
        "up": "down",
        "down": "up",
        "flat": "flat",
        "other": "adverse",
        "adverse": "other",
        "": "",
    }
    for r in rows("history.csv"):
        r["reverse"] = opposite[r["season"]]
        group[r["horizon"], r["indicator"]].append(r)
    cells = index("confusion.csv", "horizon", "indicator", "control", "method", "label")
    for kind in ("metrics", "reversal", "strict", "subgroups"):
        results = rows(kind + ".csv")
        for t in results:
            ss = group[t["horizon"], t["indicator"]]
            if kind == "subgroups":
                ss = [r for r in ss if r[t["axis"]] == t["level"]]
            if kind == "strict":
                ss = [
                    r
                    for r in ss
                    if all(
                        r[col] == "1"
                        for col in [
                            "corroborated",
                            "season_corroborated",
                            "actual_corroborated",
                        ]
                    )
                ]
            totals(t, ss, cells if kind == "metrics" else None)
        print(kind, len(results))
    for t in rows("common.csv"):
        ss = group[t["horizon"], t["indicator"]]
        usable = [
            r
            for r in ss
            if all(r[q] for q in ("call", "season", "combined", "actual", "flat"))
            and (t["with_mode"] == "0" or r["mode"])
        ]
        same(
            t, n=len(usable), **errors(usable, t["method"], classes(t["indicator"]))[0]
        )
    train = index("training.csv", "horizon", "indicator", "level")
    levels = index("levels.csv", "horizon", "indicator", "level")
    for t in rows("calibration.csv"):
        h, i = t["horizon"], t["indicator"]
        rates = {
            l: div(int(r["hits"]), int(r["n"]))
            for (a, b, l), r in train.items()
            if (h, i) == (a, b)
        }
        dy = []
        err = 0
        for l in classes(i):
            hits = [
                float(r["actual"] == l)
                for r in group[h, i]
                if r["call"] == l and r["actual"]
            ]
            same(
                levels[h, i, l],
                n=len(hits),
                hits=sum(hits),
                early_rate=rates[l],
                observed=div(sum(hits), len(hits)),
            )
            if rates[l] is not None:
                dy.extend((x, rates[l]) for x in hits)
                err += abs(sum(hits) - len(hits) * rates[l])
        n = len(dy)
        same(
            t,
            n=n,
            brier=div(sum((x - y) ** 2 for x, y in dy), n),
            constant_brier=div(sum((x - rates["all"]) ** 2 for x, y in dy), n),
            ece=div(err, n),
            constant_gap=abs(mean(x for x, y in dy) - rates["all"]) if n else None,
        )
    print(
        "Common support, confusion, calibration rows",
        len(rows("common.csv")),
        len(cells),
        len(levels),
    )
    parts = index("parts.csv", "year", "cik", "indicator")
    for t in rows("split.csv"):
        k = t["indicator"]

        def single(row, pre):
            a = direction(F(row[pre + "_growth"]), F(1))
            b = direction(F(row[pre + "_margin"]), F(1, 2))
            joint = {"positive": "up", "negative": "down", "neutral": "flat"}[row[pre]]
            assert joint == (a if a == b else "flat")
            return dict(relative_sales=a, relative_margin=b, joint=joint)[k], joint

        early = Counter(
            single(r, "actual")[0]
            for r in rows("../cycle-8/early-grades.csv")
            if r["year"] < "2019" and r["actual"]
        )
        mode = max(classes(k), key=early.__getitem__)
        sample = []
        for r in rows("../cycle-8/final-grades.csv"):
            if not r["actual"]:
                continue
            record = parts[r["year"], r["cik"], k]
            x, b = single(r, "third")
            same(
                record,
                call=x,
                combined=b,
                actual=single(r, "actual")[0],
                mode=mode,
                peers=r["peers"],
                sic=r["sic"],
            )
            sample.append(record)
        for m, pre in [("combined", "proxy_"), ("call", "")]:
            summary, _ = errors(sample, m, classes(k))
            same(t, **{pre + x: summary[x] for x in ("hits", "balanced", "severe")})
        same(
            t,
            n=len(sample),
            mode=mode,
            mode_hits=sum(mode == r["actual"] for r in sample),
        )
        cluster(sample, "combined", t)
    print("Reconstructed original component and joint outcomes", len(parts))
    # Maximize disjoint group support using every target and every predictive peer.
    from scipy.optimize import milp, LinearConstraint, Bounds

    sets = {frozenset((r["cik"], *r["peers"].split())) for r in sample}
    ids = sorted(set().union(*sets))
    membership = np.asarray([[int(c in g) for g in sets] for c in ids])
    optimization = milp(
        -np.ones(len(sets)),
        integrality=1,
        bounds=Bounds(0, 1),
        constraints=LinearConstraint(membership, ub=1),
    )
    assert optimization.success and round(-optimization.fun) == 76
    print("Cycle 8 joint maximum disjoint groups", round(-optimization.fun))


def power():
    # Binomial log weights and independent one-sided tail, strict alpha/2; no normal-power shortcut.
    def exact(n, p, d, alpha):
        m = np.arange(n + 1)
        ok = abs(m - p * n) < 13 * np.sqrt(n * p * (1 - p)) + 10
        m = m[ok]
        mass = np.exp(
            gammaln(n + 1)
            - gammaln(m + 1)
            - gammaln(n - m + 1)
            + m * np.log(p)
            + (n - m) * np.log1p(-p)
        )
        cuts = binom.isf(alpha / 2, m, 0.5).astype(int)
        threshold = m - cuts - 1
        q = 0.5 - d / (2 * p)
        return float(
            (mass * (binom.cdf(threshold, m, q) + binom.cdf(threshold, m, 1 - q))).sum()
            / mass.sum()
        )

    ref = index("metrics.csv", "horizon", "indicator", "control")
    future = Counter(
        (r["horizon"], r["indicator"])
        for r in rows("forward.csv")
        if r["call"] and r["season"]
    )
    done = 0
    for r in rows("power.csv"):
        h, i = r["horizon"], r["indicator"]
        sample = ref[h, i, "season"]
        n = int(sample["graded"])
        k = int(sample["wins"]) + int(sample["losses"])
        num = future[h, i]
        same(r, n=n, discordant=k, paired_pending=num)
        d = int(r["pp"]) / 100
        if not n or k / n < d:
            assert not r["exact"] and not r["initial_holm"]
            continue
        if num:
            same(r, origins_if_full_yield=ceil(int(r["initial_holm"]) / num))
        for alpha, col, suffix in [
            (0.05, "exact", ""),
            (0.025, "initial_holm", "_adjusted"),
        ]:
            after = int(r[col])
            for x, t in [(after, "at"), (after - 1, "before")]:
                value = exact(x, k / n, d, alpha)
                assert (t == "at") == (value >= 0.8)
                assert abs(value - float(r[t + suffix])) < 1e-9, (
                    h,
                    i,
                    d,
                    t,
                    value,
                    r[t + suffix],
                )
            done += 1
    print("Power scenarios, both alpha levels. Checked neighboring observations", done)


if __name__ == "__main__":
    power()
    verify()
