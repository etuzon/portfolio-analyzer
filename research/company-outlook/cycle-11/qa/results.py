"""Independent confusion, paired bootstrap and confidence calculations."""

from evidence import *
import numpy as np
from scipy.special import ndtri
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components
from statistics import mean

labels = ["negative", "neutral", "positive"]


def agrees(r, **values):
    for key, val in values.items():
        same = (
            (not r[key])
            if val is None
            else r[key] != "" and abs(float(r[key]) - val) < 1e-10
        )
        assert same, (r.get("dataset"), r.get("id"), key, val, r[key])


def rate(a, n):
    return a / n if n else None


def severe(r, method):
    return abs(labels.index(r["actual"]) - labels.index(r[method])) == 2


def classes(records, method):
    mat = np.zeros((3, 3), dtype=int)
    for x in records:
        mat[labels.index(x["actual"]), labels.index(x[method])] += 1
    actual = mat.sum(axis=1)
    pred = mat.sum(axis=0)
    diag = mat.diagonal()
    result = {
        x + "_" + y: mat[i, j]
        for i, x in enumerate(labels)
        for j, y in enumerate(labels)
    }
    for side, vec in [("fp", pred - diag), ("fn", actual - diag)]:
        result.update({s + side: v for s, v in zip("nmp", vec)})
    result.update(
        hits=mat.trace(),
        n=len(records),
        severe=mat[0, 2] + mat[2, 0],
        accuracy=rate(mat.trace(), len(records)),
        balanced=(diag / actual).mean() if all(actual) else None,
        f1=(2 * diag / (actual + pred)).mean() if all(actual + pred) else None,
    )
    return result


def clusters(groups):
    if not groups:
        return []
    ids = sorted(set.union(*groups))
    lookup = {k: i for i, k in enumerate(ids)}
    edges = [(lookup[min(g)], lookup[i]) for g in groups for i in g]
    rows, cols = zip(*edges)
    n = len(lookup)
    cnt, vec = connected_components(
        csr_matrix(([1] * len(edges), (rows, cols)), shape=(n, n)), directed=False
    )
    first = {v: ids[i] for i, v in reversed(list(enumerate(vec)))}
    return [first[vec[lookup[min(g)]]] for g in groups]


def interval(keys, deltas):
    unique = sorted(set(keys))
    size = len(unique)
    if size < 2:
        return size, None, None
    if not any(deltas):
        return size, 0, 0
    lookup = {k: i for i, k in enumerate(unique)}
    ids = [lookup[k] for k in keys]
    den = np.bincount(ids)
    num = np.bincount(ids, weights=deltas)
    rng = np.random.Generator(np.random.PCG64(1102))
    vals = []
    for _ in range(50):
        draw = rng.integers(size, size=(100, size), dtype="int32")
        vals.extend(num[draw].sum(1) / den[draw].sum(1))
    vals.sort()

    def interp(p):
        j = 4999 * p
        k = int(j)
        return vals[k] + (j - k) * (vals[k + 1] - vals[k])

    return size, interp(0.025), interp(0.975)


def power(p, gain):
    if p is not None and p >= gain:
        return math.ceil(
            (ndtri(0.975) * math.sqrt(p) + ndtri(0.8) * math.sqrt(p - gain**2)) ** 2
            / gain**2
        )


def check_stats():
    methods = table("metrics.csv")
    choices = {(r["year"], r["cik"]): r for r in table("selection.csv")}
    replay = table("replay.csv")
    cohorts = {
        k: [r for r in replay if r["mode"] == k and r["year"] >= "2020"]
        for k in ("annual", "q1")
    }
    for y in (2018, 2021, 2024):
        cohorts["f" + str(y)] = table(f"blind/grades-{y}.csv")
    for y in (2011, 2026):
        rows = packed(f"quarter/outcome-{y}.json.gz")["rows"]
        for r in rows:
            r["thirdQ2"] = r["persistence"]
        cohorts["q" + str(y)] = rows
    sub = {
        (r["dataset"], r["id"], r["level"], r["label"]): r
        for r in table("subgroups.csv")
    }
    refs = {}
    for result in methods:
        d, m, ref = [result[k] for k in ["dataset", "id", "base"]]
        assert refs.setdefault(d, ref) == ref
        data = cohorts[d]
        active = [r for r in data if r[m]]
        both = [r for r in active if r["actual"]]
        n = len(both)
        skipped = [x for x in data if x["actual"] and not x[m]]
        agrees(result, **classes(both, m))
        reference = classes(both, ref)
        agrees(
            result,
            **{"ref_" + k: reference[k] for k in ("hits", "severe", "balanced", "f1")},
        )
        differences = [
            int(x[m] == x["actual"]) - int(x[ref] == x["actual"]) for x in both
        ]
        w, l = differences.count(1), differences.count(-1)
        miss = sum(not x["actual"] and x[m] != x[ref] for x in active)
        dsc = rate(w + l, n)
        agrees(
            result,
            attempts=len(data),
            issued=len(active),
            graded=n + len(skipped),
            wins=w,
            losses=l,
            delta=rate(w - l, n),
            changed=sum(x[m] != x[ref] for x in both),
            unresolved_changed=miss,
            missed=sum(x[ref] == x["actual"] for x in skipped),
            lost_signals=sum(
                x[ref] == x["actual"] and x["actual"] != "neutral" for x in skipped
            ),
            skipped_positive=sum(x["actual"] == "positive" for x in skipped),
            skipped_negative=sum(x["actual"] == "negative" for x in skipped),
            avoided=sum(severe(x, ref) for x in skipped),
            discord=dsc,
            power=power(dsc, 0.03),
            power5=power(dsc, 0.05),
            worst=rate(w - l - miss, len(active)),
            best=rate(w - l + miss, len(active)),
        )
        groups = []
        changed = 0
        for r in both:
            original = set(r["peers"].split())
            if d in {"annual", "q1"}:
                s = choices[r["year"], r["cik"]]
                opt = s.get("peer" if m == "combined" else m)
                peers = set(opt.split()) if opt else original
            else:
                peers = (
                    set(r["proposed"].split())
                    if m in ("peer", "combined")
                    else original
                )
            groups.append(peers | original | {r["cik"]})
            changed += int(peers != original)
        components = clusters(groups)
        sizes = collections.Counter(components)
        agrees(
            result,
            largest=max(sizes.values(), default=0),
            kish=rate(n * n, sum(s**2 for s in sizes.values())),
            distinct_members=len(set().union(*groups)),
            distinct_sets=len(set(map(frozenset, groups))),
            changed_peers=changed,
        )
        for k in ("year", "cik", "sic", "linked"):
            names = (
                components
                if k == "linked"
                else [str(r.get(k, r.get("y"))) for r in both]
            )
            ni, lo, hi = interval(names, differences)
            agrees(result, **{k + "_n": ni, k + "_lo": lo, k + "_hi": hi})
            if k in ("year", "sic"):
                for z in set(names):
                    sample = [r for label, r in zip(names, both) if label == z]
                    ds = [x for name, x in zip(names, differences) if name == z]
                    agrees(
                        sub.pop((d, m, k, z)),
                        n=len(sample),
                        hits=sum(r[m] == r["actual"] for r in sample),
                        wins=ds.count(1),
                        losses=ds.count(-1),
                        gain=sum(ds),
                        delta=mean(ds),
                        severe=sum(severe(r, m) for r in sample),
                    )
        if m in {"normalized", "peer", "combined", "strict"}:
            print(
                d,
                m,
                "issued",
                len(active),
                "grades",
                n,
                "hits",
                result["hits"],
                "wins/losses",
                w,
                l,
                "components",
                len(sizes),
                "power",
                result["power"],
            )
    assert not sub
    for row in table("bands.csv"):
        d, t, z = [row[k] for k in ["dataset", "measure", "tier"]]
        ref = refs[d]
        train = [
            r for r in replay if r["mode"] == d and r["year"] < "2019" and r["actual"]
        ]
        relevant = [r for r in train if r[t] == z]
        sample = [r for r in cohorts[d] if str(r[t]) == z and r["actual"]]
        correct = lambda s: [int(r[ref] == r["actual"]) for r in s]
        hit = lambda s: mean(correct(s)) if s else None
        p = hit(relevant)
        q = hit(train)
        loss = lambda a: (
            mean((x - a) ** 2 for x in correct(sample))
            if a is not None and sample
            else None
        )
        agrees(
            row,
            train_n=len(relevant),
            n=len(sample),
            hits=sum(correct(sample)),
            accuracy=hit(sample),
            predicted=p,
            constant=q,
            brier=loss(p),
            brier_constant=loss(q),
            severe=sum(severe(r, ref) for r in sample),
            abs_gap=abs(p - hit(sample)) if p is not None and sample else None,
        )
    for row in table("calibration-checks.csv"):
        sample = [
            r
            for r in cohorts[row["dataset"]]
            if r["actual"]
            and r[row["key"]] == row["tier"]
            and r[row["dimension"]] == row["value"]
        ]
        agrees(row, **classes(sample, refs[row["dataset"]]))
    print(
        "verified",
        len(methods),
        "summary rows",
        len(table("subgroups.csv")),
        "subgroups",
        len(table("bands.csv")),
        "bands",
        len(table("calibration-checks.csv")),
        "stratified calibration rows",
    )


if __name__ == "__main__":
    check_stats()
