"""Descriptive matched comparisons. Reuse the Cycle 13 cluster and confusion conventions."""

from collections import Counter, defaultdict
from statistics import mean
import math
import numpy as np
from files14 import read, save, verify, lock
from factors import KEYS, sign
from forecast import INV, clip, D
from mixes import EXTRA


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
    rng = np.random.default_rng(1102)
    # Each resampling axis uses the same paired rows for the two methods.
    blocks = linked(rows, control)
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


LABELS = ("down", "flat", "up")


def tabulate(data, k):
    v, _ = confusion(data, k, LABELS)
    c = Counter((r["actual"], r[k]) for r in data)
    return dict(v, **{t + "_" + p: c[t, p] for t in LABELS for p in LABELS})


def compare(data, k, ctrl, linked_peers, extra=()):
    rows = [r for r in data if r[k] and r[ctrl] and all(r[x] for x in extra)]
    known = [r for r in rows if r["actual"]]
    delta = [int(r["actual"] == r[k]) - int(r["actual"] == r[ctrl]) for r in known]
    u = sum(not r["actual"] and r[k] != r[ctrl] for r in rows)
    n = len(known)
    summary = dict(
        attempted=len(data),
        issued=sum(bool(r[k]) for r in data),
        paired=len(rows),
        graded=n,
        coverage=div(len(rows), len(data)),
        graded_share=div(n, len(data)),
        wins=delta.count(1),
        losses=delta.count(-1),
        gain=div(sum(delta), n),
        unresolved=u,
        lower=div(sum(delta) - u, len(rows)),
        upper=div(sum(delta) + u, len(rows)),
        **tabulate(known, k),
        **{"base_" + x: v for x, v in tabulate(known, ctrl).items()},
        **intervals(known, linked_peers, delta),
    )
    return summary, known


def groups(rows, k, ref):
    g = defaultdict(list)
    for row in rows:
        for t, a in [
            ("year", row["year"]),
            ("sic", row["sic"]),
            ("sector", "production" if 2000 <= int(row["sic"]) < 4000 else "other"),
        ]:
            g[t, a].append(row)
    for (t, name), data in sorted(g.items()):
        a = tabulate(data, k)
        b = tabulate(data, ref)
        yield dict(
            group=t,
            cell=name,
            graded=len(data),
            hits=a["hits"],
            base_hits=b["hits"],
            diff=a["hits"] - b["hits"],
            accuracy=a["accuracy"],
            base_accuracy=b["accuracy"],
            severe=a["severe"],
            base_severe=b["severe"],
            balanced=a["balanced"],
            base_balanced=b["balanced"],
        )


def evaluate(rows, tag):
    stats = []
    sub = []
    base = []
    for h in sorted({r["horizon"] for r in rows}):
        allrows = [r for r in rows if r["horizon"] == h]
        peer = tag == "peer"
        if peer:
            refs = ["third", "v6", "persistence", "neutral", "nine"]
            methods = (
                (INV + EXTRA + [k + "_pass" for k in INV + EXTRA])
                if h == "q1"
                else ["smooth", "latest"]
            )
            lead = "third" if h == "q1" else "persistence"
            primary = "finished" if h == "q1" else "smooth"
        else:
            refs = ["q3", "season", "reverse", "flat", "mode"]
            methods = KEYS + EXTRA
            lead = "q3" if h == "q1" else "season"
            primary = "finished" if h == "q1" else "reversion"
        for k in refs:
            for common in [False] if peer else [False, True]:
                required = refs if common else [k]
                available = [r for r in allrows if all(r[z] for z in required)]
                observed = [r for r in available if r["actual"]]
                base.append(
                    dict(
                        panel=tag,
                        horizon=h,
                        method=k,
                        common=int(common),
                        attempted=len(allrows),
                        issued=len(available),
                        graded=len(observed),
                        **tabulate(observed, k),
                    )
                )
        for k in methods:
            for ref in refs:
                if k.endswith("_pass") and ref != lead:
                    continue
                header = dict(
                    panel=tag, horizon=h, method=k, control=ref, sample="common"
                )
                summary, known = compare(allrows, k, ref, peer or k == "demand", refs)
                stats.append(header | summary)
                if ref == lead:
                    sub.extend(header | g for g in groups(known, k, ref))
                    if not peer:
                        other, _ = compare(allrows, k, ref, k == "demand")
                        stats.append(dict(header, sample="pair") | other)
                    if k == primary:
                        checks = (
                            {
                                "corroborated": [
                                    dict(
                                        r,
                                        actual=r["actual"]
                                        if r["strict"] == "1"
                                        else "",
                                    )
                                    for r in allrows
                                ]
                            }
                            if h != "year" and not (peer and h == "q1")
                            else {}
                        )
                        if h == "future":
                            checks.update(
                                {
                                    "old": [
                                        r
                                        for r in allrows
                                        if r["previous_sample"] == "1"
                                    ],
                                    "other": [
                                        r
                                        for r in allrows
                                        if r["previous_sample"] == "0"
                                    ],
                                }
                            )
                        for sample, group in checks.items():
                            x, _ = compare(group, k, ref, peer, refs)
                            stats.append(dict(header, sample=sample) | x)
    return stats, sub, base


def regression(own):
    for model in read("models.csv") + read("mix_models.csv"):
        h, k = model["horizon"], model["method"]
        v = [r for r in own if r["horizon"] == h and r["change"] and r["est_" + k]]
        errors = []
        naive = []
        bounded = []
        fixed = []
        for r in v:
            forecast = D(r["est_" + k])
            y = D(r["change"])
            null = D(model["constant"])
            r["fit"] = sign(forecast)
            errors.append(float(forecast - y))
            naive.append(float(null - y))
            bounded.append(float(forecast - clip(y)))
            fixed.append(float(null - clip(y)))

        def mae(e):
            return mean(map(abs, e)) if e else ""

        def r2(e, b):
            ss = math.fsum(x * x for x in b)
            return 1 - math.fsum(x * x for x in e) / ss if ss else ""

        yield dict(
            model,
            test=len(v),
            mae=mae(errors),
            naive=mae(naive),
            bounded_mae=mae(bounded),
            bounded_naive=mae(fixed),
            r2=r2(errors, naive),
            bounded_r2=r2(bounded, fixed),
            **tabulate(v, "fit"),
        )


def run():
    verify("scored")
    stats = []
    sub = []
    baseline = []
    for tag in ["peer", "own"]:
        rows = read(tag + ".csv")
        s, g, b = evaluate(rows, tag)
        stats += s
        sub += g
        baseline += b
        print(tag, len(s), flush=True)
        if tag == "own":
            save("regressions.csv", regression(rows))
    save("metrics.csv", stats)
    save("groups.csv", sub)
    save("benchmarks.csv", baseline)
    lock(
        "analysis",
        [
            "scored.sha256",
            "results.py",
            "metrics.csv",
            "groups.csv",
            "benchmarks.csv",
            "regressions.csv",
        ],
    )


if __name__ == "__main__":
    run()
