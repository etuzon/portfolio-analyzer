"""Independent-unit counts, matched controls, cluster sensitivities and out-of-time calibration."""

from collections import Counter
from itertools import product
from statistics import mean

import numpy as np

from change13 import Q, classify
from files13 import read, save, verify
from register13 import HORIZONS, INDICATORS, codes

CONTROLS = ("season", "flat", "mode", "combined")


def div(a, b):
    return a / b if b else None


def confusion(rows, key, labels):
    cells = Counter((r["actual"], r[key]) for r in rows)
    n = len(rows)
    hits = sum(cells[k, k] for k in labels)
    recall = []
    f1 = []
    stats = []
    for k in labels:
        hit = cells[k, k]
        fn = sum(cells[k, c] for c in labels if c != k)
        fp = sum(cells[c, k] for c in labels if c != k)
        recall.append(div(hit, hit + fn))
        f1.append(div(2 * hit, 2 * hit + fp + fn))
        stats.append(dict(label=k, tp=hit, fn=fn, fp=fp, tn=n - hit - fn - fp))
    return dict(
        hits=hits,
        accuracy=div(hits, n),
        balanced=mean(recall) if None not in recall else None,
        macro_f1=mean(f1) if None not in f1 else None,
        severe=None if len(labels) == 2 else cells["down", "up"] + cells["up", "down"],
    ), stats


def linked(rows, usepeers):
    uf = {}

    def root(k):
        uf.setdefault(k, k)
        while uf[k] != k:
            uf[k] = uf[uf[k]]
            k = uf[k]
        return k

    if usepeers:
        for r in rows:
            for v in r["peers"].split():
                uf[root(v)] = root(r["cik"])
    return [root(r["cik"]) for r in rows]


def intervals(rows, control, diff):
    out = {}
    rng = np.random.default_rng(1313)
    # Each resampling axis uses the same paired rows for the two methods.
    blocks = linked(rows, control == "combined")
    axes = [
        ("issuer", [r["cik"] for r in rows]),
        ("sic", [r["sic"] for r in rows]),
        ("year", [r["year"] for r in rows]),
        ("linked", blocks),
    ]
    crossed = {}
    for name, keys in axes:
        unique, index = np.unique(keys, return_inverse=True)
        count = len(unique)
        out[name] = count
        low = high = None
        if count > 1:
            ix = rng.integers(0, count, size=(5000, count))
            numerator = np.bincount(index, weights=diff)[ix].sum(axis=1)
            sizes = np.bincount(index)[ix].sum(axis=1)
            low, high = np.quantile(numerator / sizes, [0.025, 0.975])
            if name in ("linked", "year"):
                counts = np.zeros((5000, count), dtype=np.int16)
                np.add.at(counts, (np.arange(5000)[:, None], ix), 1)
                crossed[name] = counts[:, index]
        out[name + "_low"] = low
        out[name + "_high"] = high
    low = high = None
    if len(crossed) == 2:
        w = crossed["linked"] * crossed["year"]
        count = w.sum(axis=1)
        keep = count > 0
        low, high = np.quantile(
            (w @ np.array(diff, dtype=float))[keep] / count[keep], [0.025, 0.975]
        )
    return dict(out, cross_low=low, cross_high=high)


def compare(h, i, control, rows):
    paired = [r for r in rows if r["call"] and r[control]]
    rr = [r for r in paired if r["actual"]]
    uncertain = sum(not r["actual"] and r["call"] != r[control] for r in paired)
    delta = [int(r["call"] == r["actual"]) - int(r[control] == r["actual"]) for r in rr]
    labels = codes(i)
    base, a = confusion(rr, "call", labels)
    ref, b = confusion(rr, control, labels)
    head = dict(horizon=h, indicator=i, control=control)
    result = dict(
        head,
        attempted=len(rows),
        issued=sum(bool(r["call"]) for r in rows),
        control_issued=sum(bool(r[control]) for r in rows),
        paired=len(paired),
        graded=len(rr),
        **base,
        **{"control_" + k: v for k, v in ref.items()},
        gain=div(sum(delta), len(rr)),
        wins=delta.count(1),
        losses=delta.count(-1),
        unknown_disagreements=uncertain,
        worst_gain=div(sum(delta) - uncertain, len(paired)),
        best_gain=div(sum(delta) + uncertain, len(paired)),
    )
    return (
        result,
        [dict(head, method=m, **entry) for m, s in [("call", a), ("control", b)] for entry in s],
        rr,
        delta,
    )


def calibration(h, i, rows, training):
    train = {
        r["level"]: div(int(r["hits"]), int(r["n"]))
        for r in training
        if r["horizon"] == h and r["indicator"] == i
    }
    data = []
    details = []
    for c in codes(i):
        x = train[c]
        actual = [int(r["call"] == r["actual"]) for r in rows if r["actual"] and r["call"] == c]
        details.append(
            dict(
                horizon=h,
                indicator=i,
                level=c,
                n=len(actual),
                hits=sum(actual),
                early_rate=x,
                observed=div(sum(actual), len(actual)),
            )
        )
        if x is not None and actual:
            data.extend((x, t, abs(x - mean(actual))) for t in actual)
    a = b = e = d = None
    if data:
        a = mean((x - t) ** 2 for x, t, _ in data)
        b = mean((train["all"] - t) ** 2 for x, t, _ in data)
        e = mean(err for x, t, err in data)
        d = abs(train["all"] - mean(t for x, t, _ in data))
    return dict(
        horizon=h, indicator=i, n=len(data), brier=a, constant_brier=b, ece=e, constant_gap=d
    ), details


def split():
    inputs = [r for r in read("../cycle-8/early-grades.csv") if r["year"] <= "2018" and r["actual"]]
    known = [r for r in read("../cycle-8/final-grades.csv") if r["actual"]]
    labels = codes("net")

    def parts(r, key, i):
        g = classify(Q(r[key + "_growth"]), Q(1))
        m = classify(Q(r[key + "_margin"]), Q(".5"))
        joint = g if g == m else "flat"
        assert joint == {"positive": "up", "negative": "down", "neutral": "flat"}[r[key]]
        return {"relative_sales": g, "relative_margin": m, "joint": joint}[i]

    rows = []
    cases = []
    for i in ("relative_sales", "relative_margin", "joint"):
        early = Counter(parts(r, "actual", i) for r in inputs)
        mode = max(labels, key=lambda k: early[k])
        sample = [
            dict(
                year=r["year"],
                cik=r["cik"],
                sic=r["sic"],
                peers=r["peers"],
                indicator=i,
                call=parts(r, "third", i),
                actual=parts(r, "actual", i),
                combined=parts(r, "third", "joint"),
                mode=mode,
            )
            for r in known
        ]
        a, _ = confusion(sample, "call", labels)
        b, _ = confusion(sample, "combined", labels)
        diff = [int(r["call"] == r["actual"]) - int(r["combined"] == r["actual"]) for r in sample]
        rows.append(
            dict(
                indicator=i,
                n=len(sample),
                hits=a["hits"],
                proxy_hits=b["hits"],
                mode_hits=sum(r["actual"] == mode for r in sample),
                balanced=a["balanced"],
                proxy_balanced=b["balanced"],
                severe=a["severe"],
                proxy_severe=b["severe"],
                mode=mode,
                **intervals(sample, "combined", diff),
            )
        )
        cases += sample
    save("split.csv", rows)
    save("parts.csv", cases)


def run():
    verify("known")
    data = read("history.csv")
    training = read("training.csv")
    metrics = []
    counts = []
    segments = []
    cal = []
    details = []
    strict = []
    same = []
    for h, i in product(HORIZONS, INDICATORS):
        rows = [r for r in data if r["horizon"] == h and r["indicator"] == i]
        a, b = calibration(h, i, rows, training)
        cal.append(a)
        details += b
        for control in CONTROLS:
            r, cm, rr, diff = compare(h, i, control, rows)
            metrics.append(dict(r, **intervals(rr, control, diff)))
            counts += cm
            if control == "season":
                checks = [
                    r
                    for r in rows
                    if r["corroborated"]
                    == r["season_corroborated"]
                    == r["actual_corroborated"]
                    == "1"
                ]
                strict.append(compare(h, i, control, checks)[0])
                for field in ("year", "sic"):
                    for group in sorted({r[field] for r in rows}):
                        x = compare(h, i, control, [r for r in rows if r[field] == group])[0]
                        segments.append(dict(axis=field, level=group, **x))
        for available in [("season", "flat", "combined"), CONTROLS]:
            common = [r for r in rows if all(r[k] for k in ("call", "actual", *available))]
            for k in ("call", *available):
                same.append(
                    dict(
                        horizon=h,
                        indicator=i,
                        with_mode=int("mode" in available),
                        method=k,
                        n=len(common),
                        **confusion(common, k, codes(i))[0],
                    )
                )
        print(
            h,
            i,
            "season and joint",
            [
                (x["graded"], x["hits"], x["control_hits"], round(x["gain"] or 0, 3))
                for x in metrics[-4:]
            ],
        )
    for name, items in [
        ("metrics", metrics),
        ("confusion", counts),
        ("subgroups", segments),
        ("calibration", cal),
        ("levels", details),
        ("strict", strict),
        ("common", same),
    ]:
        save(name + ".csv", items)
    split()


if __name__ == "__main__":
    run()
