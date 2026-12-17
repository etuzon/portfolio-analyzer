"""Denominators, paired multi-way sensitivity, calibration and opportunity costs."""

from collections import Counter, defaultdict
from statistics import mean

import numpy as np

from checkpoint12 import D, read, write
from experiments12 import generate

CLASSES = ["positive", "neutral", "negative"]
HORIZONS = ["annual", "fourth", "q1", "q2"]
COMMON = "v6 third nine persistence neutral growth margin both previous two_avg smooth_growth smooth_margin sequential operating_only gross orders accel net operating cash debt stability industry normalized strict verified verified_group peer combined two three five no_event no_conflict complete suitable cautious supported restricted unanimous".split()
HUMAN = ["auto_two", "expert", "expert_all", "expert_checked", "expert_both"]


def severe(x, y):
    return {x, y} == {"positive", "negative"}


def frac(a, b):
    return a / b if b else None


def conf(pairs):
    c = Counter(pairs)
    n = sum(c.values())
    hits = sum(c[x, x] for x in CLASSES)
    d = dict(n=n, hits=hits, accuracy=frac(hits, n))
    recall = []
    f1 = []
    for x in CLASSES:
        fp = sum(c[z, x] for z in CLASSES if z != x)
        fn = sum(c[x, z] for z in CLASSES if z != x)
        recall.append(frac(c[x, x], c[x, x] + fn))
        f1.append(frac(2 * c[x, x], 2 * c[x, x] + fp + fn))
        d[x + "_fp"] = fp
        d[x + "_fn"] = fn
        for z in CLASSES:
            d[x + "_as_" + z] = c[x, z]
    d.update(
        balanced=mean(recall) if None not in recall else None,
        macro_f1=mean(f1) if None not in f1 else None,
        severe=c["negative", "positive"] + c["positive", "negative"],
    )
    return d


from functools import lru_cache


@lru_cache
def selected():
    return {(r["year"], r["cik"]): r for r in read(D.parent / "cycle-11/selection.csv")}


@lru_cache
def frame():
    items = defaultdict(list)
    for r in read(D / "expert_inputs.csv"):
        items[r["sic"]].append(r["cik"])
    return items


def related(rows, method):
    uf = {}

    def root(k):
        uf.setdefault(k, k)
        while uf[k] != k:
            uf[k] = uf[uf[k]]
            k = uf[k]
        return k

    for r in rows:
        extra = (
            r["eligible"]
            if method in HUMAN
            else r["text_peers"]
            if method in ("peer", "combined")
            else ""
        )
        if method in ("two", "three", "five"):
            extra = selected()[r["year"], r["cik"]][method]
        elif method == "auto_two":
            extra = " ".join(frame()[r["sic"]])
        for i in (r["peers"] + " " + extra).split():
            uf[root(i)] = root(r["cik"])
    return [root(r["cik"]) for r in rows]


def intervals(rows, method, diff):
    rng = np.random.default_rng(1212)
    out = {}
    for name, keys in [
        ("linked", related(rows, method)),
        ("year", [r["year"] for r in rows]),
        ("sic", [r["sic"] for r in rows]),
        ("issuer", [r["cik"] for r in rows]),
    ]:
        unique, ix = np.unique(keys, return_inverse=True)
        k = len(unique)
        out[name] = k
        low = high = None
        if k > 1:
            b = rng.integers(0, k, size=(5000, k))
            z = np.bincount(ix, weights=diff)[b].sum(axis=1) / np.bincount(ix)[b].sum(axis=1)
            low, high = np.quantile(z, [0.025, 0.975])
            if name in ["linked", "year"]:
                w = np.zeros((5000, k), dtype=np.int16)
                np.add.at(w, (np.arange(5000)[:, None], b), 1)
                if name == "linked":
                    first = w[:, ix]
                else:
                    both = first * w[:, ix]
                    den = both.sum(axis=1)
                    cross = both[den > 0] @ np.array(diff, dtype=float) / den[den > 0]
                    out["cross_low"], out["cross_high"] = np.quantile(cross, [0.025, 0.975])
        out[name + "_low"] = low
        out[name + "_high"] = high
    for x in ["cross_low", "cross_high"]:
        out.setdefault(x, None)
    return out


def measure(h, m, rows):
    available = [r for r in rows if r["actual"]]
    graded = [r for r in available if r[m]]
    correct = [r[m] == r["actual"] for r in graded]
    base = [r["reference"] == r["actual"] for r in graded]
    diff = [int(x) - int(y) for x, y in zip(correct, base)]
    a = sum(bool(r[m]) for r in rows)
    uncertain = sum(bool(r[m]) and not r["actual"] and r[m] != r["reference"] for r in rows)
    return dict(
        horizon=h,
        method=m,
        attempted=len(rows),
        issued=a,
        coverage=frac(a, len(rows)),
        available=len(available),
        missing_results=len(rows) - len(available),
        **conf((r["actual"], r[m]) for r in graded),
        reference_hits=sum(base),
        reference_severe=sum(severe(r["actual"], r["reference"]) for r in graded),
        base_accuracy=frac(sum(base), len(base)),
        gain=mean(diff) if diff else None,
        wins=diff.count(1),
        losses=diff.count(-1),
        unknown_disagreements=uncertain,
        best_gain=frac(sum(diff) + uncertain, a),
        worst_gain=frac(sum(diff) - uncertain, a),
        **intervals(graded, m, diff),
    )


def withheld(h, m, rows):
    keep = [r for r in rows if r[m]]
    lost = [r for r in rows if not r[m] and r["actual"]]
    assert all(r[m] == r["reference"] for r in keep)
    good = [r for r in lost if r["actual"] == r["reference"]]
    wrong = len(lost) - len(good)
    return dict(
        horizon=h,
        method=m,
        attempts=len(rows),
        issued=len(keep),
        known_withheld=len(lost),
        unknown_withheld=len(rows) - len(keep) - len(lost),
        hits_withheld=len(good),
        errors_avoided=wrong,
        positive_hits=sum(r["actual"] == "positive" for r in good),
        negative_hits=sum(r["actual"] == "negative" for r in good),
        positive_outcomes=sum(r["actual"] == "positive" for r in lost),
        negative_outcomes=sum(r["actual"] == "negative" for r in lost),
        severe_avoided=sum(severe(r["actual"], r["reference"]) for r in lost),
        break_even=frac(len(good), wrong),
        equal_value_net=wrong - len(good),
        double_error_net=2 * wrong - len(good),
    )


def calibration(h, rows, field):
    train = [r for r in rows if r["year"] <= "2018" and r["actual"]]
    later = [r for r in rows if r["year"] >= "2020" and r["actual"]]

    def ix(r):
        return r[field] if field else "all"

    levels = sorted({ix(r) for r in later + train})
    out = []
    for level in levels:
        x, y = [
            [r["reference"] == r["actual"] for r in cohort if ix(r) == level]
            for cohort in [train, later]
        ]
        p = mean(x) if x else None
        out.append(
            dict(
                horizon=h,
                dimension=field or "constant",
                level=level,
                train=len(x),
                train_hits=sum(x),
                estimate=p,
                n=len(y),
                hits=sum(y),
                rate=mean(y) if y else None,
                brier=mean((p - t) ** 2 for t in y) if x and y else None,
                absolute=abs(mean(y) - p) if x and y else None,
            )
        )
    valid = [r for r in out if r["brier"] is not None]
    n = sum(r["n"] for r in valid)
    return out, dict(
        horizon=h,
        dimension=field or "constant",
        available=len(later),
        graded=n,
        brier=frac(sum(r["brier"] * r["n"] for r in valid), n),
        ece=frac(sum(r["absolute"] * r["n"] for r in valid), n),
    )


def run(rows, preview=False):
    metric = []
    holds = []
    segments = []
    bands = []
    loss = []
    common = []
    for h in HORIZONS:
        allh = [r for r in rows if r["horizon"] == h]
        rr = [r for r in allh if r["year"] >= "2020"]
        assert len(rr) == 850
        for m in (
            COMMON
            + (["debtBasis"] if h == "annual" else ["continuing"])
            + (["seasonal"] if h == "q2" else [])
            + HUMAN
        ):
            scope = [r for r in rr if str(r["reviewed"]) == "1"] if m in HUMAN else rr
            metric.append(measure(h, m, scope))
        for m in (
            "no_event",
            "no_conflict",
            "complete",
            "suitable",
            "cautious",
            "supported",
            "restricted",
            "unanimous",
            "verified",
        ):
            holds.append(withheld(h, m, rr))
        for f in ("constant", "tier", "support", "evidence"):
            a, b = calibration(h, allh, "" if f == "constant" else f)
            bands += a
            loss.append(b)
        for fld in [
            "year",
            "sic",
            "size",
            "condition",
            "labor",
            "financing",
            "statement",
            "evidence",
            "tier",
            "support",
            "delete",
            "attribution",
            "event",
            "weak_peers",
            "bridge",
            "explicit",
            "issues",
            "missing",
        ]:
            for v in sorted({r[fld] for r in rr}):
                group = [r for r in rr if r[fld] == v]
                for m in (
                    "reference",
                    "v6",
                    "third",
                    "nine",
                    "neutral",
                    "verified_group",
                    "two_avg",
                    "persistence",
                ):
                    segments.append(
                        dict(
                            horizon=h,
                            dimension=fld,
                            level=v,
                            method=m,
                            attempted=len(group),
                            issued=sum(bool(r[m]) for r in group),
                            **conf((r["actual"], r[m]) for r in group if r["actual"] and r[m]),
                        )
                    )
        for panel, ms in [
            (
                "core",
                [
                    "v6",
                    "third",
                    "nine",
                    "persistence",
                    "neutral",
                    "both",
                    "growth",
                    "margin",
                    "previous",
                    "two_avg",
                    "sequential",
                ],
            ),
            (
                "expert",
                [
                    "reference",
                    "verified_group",
                    "auto_two",
                    "expert",
                    "expert_checked",
                    "expert_both",
                ],
            ),
            ("text", ["reference", "verified_group", "peer", "combined"]),
        ]:
            scope = [r for r in rr if r["actual"] and all(r[m] for m in ms)]
            for m in ms:
                common.append(
                    dict(
                        horizon=h, panel=panel, method=m, **conf((r["actual"], r[m]) for r in scope)
                    )
                )
    for name, items in [
        ("metrics", metric),
        ("abstention", holds),
        ("calibration", bands),
        ("loss", loss),
        ("subgroups", segments),
        ("common", common),
    ]:
        if not preview:
            write(D / (name + ".csv"), items)
    for m in metric:
        if m["method"] in (
            "v6",
            "third",
            "nine",
            "two_avg",
            "sequential",
            "verified",
            "verified_group",
            "expert",
            "expert_both",
            "restricted",
            "previous",
            "gross",
            "orders",
            "operating_only",
        ):
            print(
                *(
                    m[k]
                    for k in (
                        "horizon",
                        "method",
                        "issued",
                        "n",
                        "hits",
                        "reference_hits",
                        "severe",
                    )
                )
            )


if __name__ == "__main__":
    import sys

    if "--preview" in sys.argv:
        run(generate(None), True)
    else:
        run(read(D / "experiments.csv"))
