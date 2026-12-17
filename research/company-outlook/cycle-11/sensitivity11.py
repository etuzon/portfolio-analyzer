"""Post-result sensitivity. No additional forecasting decisions."""

import collections
import math

import numpy as np

from statistics11 import components, counts, dump, groups, load, power, read, union


def summarize(values):
    a = np.asarray(values)
    a = a[np.isfinite(a)]
    if not len(a):
        return (0, None, None)
    low, high = np.quantile(a, [0.025, 0.975])
    return len(a), float(low), float(high)


def pooled(groups, values):
    names, ix = np.unique(groups, return_inverse=True)
    counts = np.zeros((len(names), len(values[0])))
    np.add.at(counts, ix, np.asarray(values))
    rand = np.random.default_rng(1102)
    idx = rand.integers(0, len(names), size=(5000, len(names)), dtype=np.int32)
    return counts[idx].sum(1)


def diagnostic(ds, ref, sample, train):
    prior = [r for r in train if r["actual"]]

    def hit(r):
        return int(r[ref] == r["actual"])

    def freq(z):
        return sum(map(hit, z)) / len(z)

    pri = freq(prior)
    res = []
    for key, lo, hi in [("tier", 0, 2), ("quality", 2, 4)]:
        probs = {j: freq(v) for j, v in groups(prior, range(5), key) if v}

        def contributions(r):
            level = int(r[key])
            result = hit(r)
            p = probs[level]
            return [
                (result - p) ** 2,
                (result - pri) ** 2,
                1,
                int(level == lo) * result,
                int(level == lo),
                int(level == hi) * result,
                int(level == hi),
            ]

        for sub in ("all", "directional", "neutral", "new_members"):
            seen = set(k for x in prior for k in [x["cik"], *x["peers"].split()])
            z = [
                r
                for r in sample
                if r["actual"]
                and (
                    sub == "all"
                    or sub == "directional"
                    and r[ref] != "neutral"
                    or sub == "neutral"
                    and r[ref] == "neutral"
                    or sub == "new_members"
                    and not seen.intersection([r["cik"], *r["peers"].split()])
                )
            ]
            if not z:
                continue
            vals = [contributions(r) for r in z]

            def estimates(v):
                a, b, n, c, d, e, f = v.T
                with np.errstate(invalid="ignore", divide="ignore"):
                    return a / n, b / n, (a - b) / n, e / f - c / d

            first = estimates(np.asarray(vals).sum(axis=0))
            for key0 in ("linked", "year", "sic"):
                clusters = (
                    components([[r["cik"], *r["peers"].split()] for r in z])
                    if key0 == "linked"
                    else [r[key0] for r in z]
                )
                sim = estimates(pooled(clusters, vals))
                m, il, ih = summarize(sim[2])
                n, jl, jh = summarize(sim[3])
                res.append(
                    dict(
                        dataset=ds,
                        measure=key,
                        subset=sub,
                        n=len(z),
                        cluster=key0,
                        groups=len(set(clusters)),
                        brier=first[0],
                        constant=first[1],
                        difference=first[2],
                        diff_draws=m,
                        diff_lo=il,
                        diff_hi=ih,
                        high_minus_low=first[3] if math.isfinite(first[3]) else None,
                        accuracy_draws=n,
                        acc_lo=jl,
                        acc_hi=jh,
                    )
                )
    return res


def crossed(ds, base, rows, k):
    z = [r for r in rows if r["actual"] and r[k]]
    linked = components([union(r, k) for r in z])
    year = [r["year"] for r in z]
    nr = 5000
    for axis in ("linked", "sic"):
        groups = linked if axis == "linked" else [r["sic"] for r in z]
        x, xx = np.unique(groups, return_inverse=True)
        y, yy = np.unique(year, return_inverse=True)
        rng = np.random.default_rng(1102)

        def draws(size):
            return rng.multinomial(size, np.repeat(1 / size, size), size=nr)

        weights = draws(len(x))[:, xx] * draws(len(y))[:, yy]
        d = np.asarray(
            [int(r[k] == r["actual"]) - int(r[base] == r["actual"]) for r in z]
        )
        with np.errstate(invalid="ignore"):
            gains = (weights * d).sum(axis=1) / weights.sum(axis=1)
        nr1, l, h = summarize(gains)
        yield dict(
            dataset=ds,
            method=k,
            group=axis,
            groups=len(x),
            years=len(y),
            n=len(z),
            delta=d.mean(),
            draws=nr1,
            low=l,
            high=h,
        )


def overlap(rows, key, ds):
    r = [q for q in rows if q["actual"] and q.get(key)]
    sets = [union(q, key) for q in r]
    comp = components(sets)
    pairs = collections.Counter()
    for i, a in enumerate(r):
        for j, b in enumerate(r[:i]):
            pairs["total"] += 1
            for k in ["cik", "sic", "year"]:
                pairs[k] += a[k] == b[k]
            pairs["joint"] += a["year"] == b["year"] and a["sic"] == b["sic"]
            pairs["members"] += bool(set(sets[i]).intersection(sets[j]))
            pairs["peers"] += bool(set(sets[i][1:]).intersection(sets[j][1:]))
    return dict(
        dataset=ds,
        method=key,
        n=len(r),
        components=len(set(comp)),
        issuers=len(set(a["cik"] for a in r)),
        years=len(set(a["year"] for a in r)),
        industries=len(set(a["sic"] for a in r)),
        **{
            "pair_" + k: pairs[k]
            for k in ["total", "cik", "sic", "year", "joint", "members", "peers"]
        },
    )


def stability(ds, base, rows, method):
    ref = [r for r in rows if r.get(method)]
    current = {}
    length = flips = turn = lost = gained = denom = 0
    for r in sorted(ref, key=lambda v: v["year"]):
        k = r["cik"]
        if k in current and int(r["year"]) == int(current[k]["year"]) + 1:
            p = current[k]
            length += 1
            flips += p[method] != r[method]
            turn += set(r["choices"].get(method, r["peers"].split())) != set(
                p["choices"].get(method, p["peers"].split())
            )
            if p["actual"] and r["actual"]:
                denom += 1
                lost += p[method] == p["actual"] and r[method] != r["actual"]
                gained += p[method] != p["actual"] and r[method] == r["actual"]
        current[k] = r
    return dict(
        dataset=ds,
        id=method,
        consecutive=length,
        flips=flips,
        turnover=turn,
        both_graded=denom,
        lost=lost,
        gained=gained,
    )


def extra():
    cal = []
    cross = []
    over = []
    stab = []
    common = []
    sample = []
    for ds, base, rows, train, columns in load():
        for k in (base, "peer", "combined", "normalized"):
            over.append(overlap(rows, k, ds))
        if train:
            cal += diagnostic(ds, base, rows, train)
            for k in ["normalized", "peer", "combined", "two", "nine"]:
                cross += list(crossed(ds, base, rows, k))
            for k in columns:
                stab.append(stability(ds, base, rows, k))
            # Identical opportunities, including stability and coverage. No reward for abstention.
            for methods in [
                [base, "normalized", "peer", "combined"],
                [base, "two", "three", "five"],
            ]:
                z = [m for m in rows if all(m[p] for p in methods)]
                for p in methods:
                    q = [m for m in z if m["actual"]]
                    s = stability(ds, base, z, p)
                    common.append(
                        dict(
                            dataset=ds,
                            set=" ".join(methods),
                            method=p,
                            attempts=len(z),
                            **counts(q, p),
                            consecutive=s["consecutive"],
                            flips=s["flips"],
                            turnover=s["turnover"],
                        )
                    )
    for row in read("metrics.csv"):
        if (
            row["id"] not in ["normalized", "peer", "combined", "two", "five"]
            or not row["n"]
        ):
            continue
        p = float(row["discord"])
        for d in [0.01, 0.03, 0.05]:
            n = power(p, d)
            for m, rho in [(1, 0), (4, 0.1), (10, 0.2)]:
                design = 1 + (m - 1) * rho
                sample.append(
                    dict(
                        dataset=row["dataset"],
                        id=row["id"],
                        p=p,
                        d=d,
                        size=m,
                        rho=rho,
                        design=design,
                        independent=n,
                        complete=math.ceil(design * n) if n else None,
                        attempts=math.ceil(
                            design * n * int(row["attempts"]) / int(row["n"])
                        )
                        if n
                        else None,
                    )
                )
    dump("calibration.csv", cal)
    dump("crossed.csv", cross)
    dump("overlap.csv", over)
    dump("stability.csv", stab)
    dump("common.csv", common)
    dump("power.csv", sample)


if __name__ == "__main__":
    extra()
