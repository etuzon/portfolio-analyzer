"""Independent aggregation and uncertainty checks on the matched historical observations."""

from verify import *
from statistics import fmean

methods = dict(
    own=["q3", "season", "reverse", "flat", "mode"],
    peer=["third", "v6", "nine", "persistence", "neutral"],
)
labels = ["down", "flat", "up"]


def ratio(n, d):
    return n / d if d else None


def score(g, k):
    grid = Counter((e["actual"], e[k]) for e in g)
    assert all(t in labels and p in labels for t, p in grid)
    hits = sum(grid[i, i] for i in labels)
    n = len(g)
    recalls = []
    fs = []
    for v in labels:
        count = sum(grid[v, i] for i in labels)
        pred = sum(grid[i, v] for i in labels)
        if count:
            recalls.append(grid[v, v] / count)
        if count + pred:
            fs.append(2 * grid[v, v] / (count + pred))
    counts = {a + "_" + b: grid[a, b] for a in labels for b in labels}
    return dict(
        hits=hits,
        accuracy=ratio(hits, n),
        balanced=fmean(recalls) if len(recalls) == 3 else None,
        macro_f1=fmean(fs) if len(fs) == 3 else None,
        severe=grid["down", "up"] + grid["up", "down"],
        **counts,
    )


def settlements(d):
    verify(C / "scored.sha256")
    rows = defaultdict(list)
    seen = {
        (int(r["year"]), r["cik"])
        for r in read(P / "cycle-12/following.csv")
        if r["actual"]
    }
    assert len(seen) == 133
    for panel in ("own", "peer"):
        for r, f, m in zip(
            read(panel + ".csv"),
            read(panel + "_calls.csv"),
            read(panel + "_mix.csv"),
            strict=True,
        ):
            same(r, **(f | m))
            h = r["horizon"]
            y, c = key(r)
            x = d[y, c]
            if panel == "own":
                t = h.upper()
                z = operating(c, t, y + 1, IDX)
                a, b = IDX[c, t, y + 1], IDX[c, t, y]
                cr = (
                    z is not None and b["sales"] and b["operating"] and not b["problem"]
                )
                same(
                    r,
                    actual=x[t + "_oper"],
                    change=z,
                    strict=int(bool(cr)),
                    source=a["url"],
                )
            else:
                sel = {"q1": "q1", "year": "ann", "future": "fy"}[h]
                same(r, actual=translate[x[sel]])
                if h == "future":
                    same(
                        r,
                        previous_sample=int((y, c) in seen),
                        strict=int(x["strict"]) if x["fy"] else "",
                    )
                    if x["fy"]:
                        g, profit = zip(
                            *(profile(j, y + 1) for j in [c, *x["peers"].split()])
                        )
                        same(r, growth_gap=gap(g), margin_gap=gap(profit))
                if r["actual"]:
                    assert (
                        translate[joint(F(r["growth_gap"]), F(r["margin_gap"]))]
                        == r["actual"]
                    )
            assert bool(r["reason"]) != bool(r["actual"])
            rows[panel, h].append(r)
    print(
        "Reconciled both historical study groups, all",
        sum(map(len, rows.values())),
        "results, reasons present for missing outcomes.",
    )
    return rows


def annual_text(attempts):
    """Check the specific annual claims in both language editions."""
    all_controls = [
        r for r in attempts if r["actual"] and all(r[k] for k in methods["own"])
    ]
    assert len(attempts) == 781 and len(all_controls) == 509
    channels = dict(
        finished=(165, 86, 75),
        capital=(165, 71, 66),
        cash50=(414, 156, 174),
        cash100=(414, 169, 174),
        demand=(398, 193, 168),
        rates=(483, 153, 205),
    )
    observed = {}
    print(
        "Annual operating comparison. Attempts, complete controls with outcomes",
        len(attempts),
        len(all_controls),
    )
    for k, expected in channels.items():
        g = [r for r in all_controls if r[k]]
        observed[k] = {key(r) for r in g}
        a, b = score(g, k), score(g, "season")
        counts = len(g), a["hits"], b["hits"]
        assert counts == expected, (k, counts)
        print(
            k,
            "graded, test and last annual hits",
            counts,
            "opposite",
            a["severe"],
            b["severe"],
        )
        if k in ["finished", "demand"]:
            delta = np.array(
                [int(r[k] == r["actual"]) - int(r["season"] == r["actual"]) for r in g]
            )
            iv = bounds(g, k == "demand", delta)
            interval = tuple(round(float(iv[t]) * 100, 1) for t in ["cross_low", "cross_high"])
            assert interval == ((-11.0, 24.3) if k == "finished" else (-7.2, 19.7))
            print(k, "crossed 95% range in percentage points", interval)
        if k == "capital":
            assert a["severe"] - b["severe"] == 4 and [
                round(x["balanced"] * 100, 1) for x in [a, b]
            ] == [32.1, 39.3]
        if k == "finished":
            third = score(g, "q3")
            assert (third["hits"], a["severe"], b["severe"], third["severe"]) == (
                67,
                50,
                61,
                69,
            )
            assert round(100 * (a["accuracy"] - b["accuracy"]), 1) == 6.7
            for test, n, h, c in [
                ("production", 133, 71, 60),
                ("other", 32, 15, 15),
                ("2021", 35, 13, 17),
            ]:
                group = [
                    r
                    for r in g
                    if (
                        r["year"] == "2021"
                        if test == "2021"
                        else (2000 <= int(r["sic"]) <= 3999) == (test == "production")
                    )
                ]
                assert (
                    len(group) == n
                    and score(group, k)["hits"] == h
                    and score(group, "season")["hits"] == c
                )
                print(
                    "Annual finished",
                    test,
                    "graded, test and last annual hits",
                    n,
                    h,
                    c,
                )
            assert (
                n >= 30 and (h - c) / n < -0.05 and round(100 * (h - c) / n, 1) == -11.4
            )
    assert observed["cash50"] == observed["cash100"]


def linked(obs, peers):
    # Relabel full equivalence classes at each merge. The label ordering matters for seeded draws.
    sets = {}
    for r in obs:
        home = r["cik"]
        sets.setdefault(home, home)
        for added in r["peers"].split() if peers else []:
            prev = sets.setdefault(added, added)
            if prev != sets[home]:
                for k in sets:
                    if sets[k] == prev:
                        sets[k] = sets[home]
    return [sets[r["cik"]] for r in obs]


def bounds(rr, peers, treatment):
    rng = np.random.default_rng(1102)
    out = {}
    layers = []

    def store(axis, weights):
        n = weights.sum(1)
        observed = n > 0
        delta = (weights @ treatment)[observed] / n[observed]
        if len(delta) == 0:
            a = b = None
        else:
            a, b = np.percentile(delta, [2.5, 97.5])
        out[axis + "_low"] = a
        out[axis + "_high"] = b

    for axis, cols in [
        ("issuer", [r["cik"] for r in rr]),
        ("sic", [r["sic"] for r in rr]),
        ("year", [r["year"] for r in rr]),
        ("linked", linked(rr, peers)),
    ]:
        mapping = {k: i for i, k in enumerate(sorted(set(cols)))}
        n = len(mapping)
        out[axis] = n
        if n <= 1:
            out[axis + "_low"] = out[axis + "_high"] = None
            continue
        # Expanded frequencies applied to each pair, retaining exact paired dependence.
        draws = rng.choice(n, size=(5000, n), replace=True)
        indices = draws + np.arange(5000)[:, None] * n
        weights = np.bincount(indices.ravel(), minlength=5000 * n).reshape(5000, n)[
            :, [mapping[x] for x in cols]
        ]
        store(axis, weights)
        if axis in ("year", "linked"):
            layers.append(weights)
    if len(layers) == 2:
        store("cross", layers[0] * layers[1])
    else:
        out["cross_low"] = out["cross_high"] = None
    return out


def summaries(rows):
    verify(C / "analysis.sha256")
    grouped = {}
    keys = ("panel", "horizon", "method", "control", "sample")
    ms = read("metrics.csv")
    assert len(ms) == 361
    for rec in ms:
        panel, h, k, b, s = (rec[x] for x in keys)
        universe = rows[panel, h]
        if s == "corroborated":
            universe = [
                dict(r, actual="" if r["strict"] != "1" else r["actual"])
                for r in universe
            ]
        elif s in ("old", "other"):
            universe = [
                r for r in universe if (r["previous_sample"] == "1") == (s == "old")
            ]
        else:
            assert s in ("common", "pair")
        chosen = [r for r in universe if r[k]]
        support = [
            r
            for r in chosen
            if r[b] and (s == "pair" or all(r[t] for t in methods[panel]))
        ]
        final = [r for r in support if r["actual"]]
        n = len(final)
        u = sum(not r["actual"] and r[k] != r[b] for r in support)
        change = np.asarray(
            [int(r[k] == r["actual"]) - int(r[b] == r["actual"]) for r in final],
            dtype=int,
        )
        gain = change.sum().item()
        size = len(support)
        same(
            rec,
            attempted=len(universe),
            issued=len(chosen),
            paired=size,
            graded=n,
            wins=(change == 1).sum(),
            losses=(change == -1).sum(),
            coverage=size / len(universe),
            graded_share=n / len(universe),
            unresolved=u,
            lower=ratio(gain - u, size),
            upper=ratio(gain + u, size),
            gain=ratio(gain, n),
        )
        same(rec, **score(final, k))
        same(rec, **{"base_" + x: y for x, y in score(final, b).items()})
        same(rec, **bounds(final, panel == "peer" or k == "demand", change))
        if s == "common" and b == (
            {"q1": "third"}.get(h, "persistence")
            if panel == "peer"
            else {"q1": "q3"}.get(h, "season")
        ):
            parts = defaultdict(list)
            for r in final:
                for name, val in [
                    ("sic", r["sic"]),
                    ("year", r["year"]),
                    (
                        "sector",
                        "production" if 2000 <= int(r["sic"]) <= 3999 else "other",
                    ),
                ]:
                    parts[name, val].append(r)
            for (group, cell), sel in parts.items():
                grouped[panel, h, k, b, s, group, cell] = sel
    for rec in read("groups.csv"):
        g = grouped.pop(tuple(rec[t] for t in (*keys, "group", "cell")))
        p = score(g, rec["method"])
        b = score(g, rec["control"])
        keep = ["hits", "accuracy", "severe", "balanced"]
        same(
            rec,
            graded=len(g),
            diff=p["hits"] - b["hits"],
            **{k: p[k] for k in keep},
            **{"base_" + k: b[k] for k in keep},
        )
    assert not grouped
    for rec in read("benchmarks.csv"):
        panel, k = rec["panel"], rec["method"]
        a = rows[panel, rec["horizon"]]
        b = [
            r
            for r in a
            if r[k] and (rec["common"] == "0" or all(r[i] for i in methods[panel]))
        ]
        graded = [r for r in b if r["actual"]]
        same(
            rec, attempted=len(a), issued=len(b), graded=len(graded), **score(graded, k)
        )
    print(
        "Rebuilt",
        len(ms),
        "paired comparisons, 5,000 paired bootstrap draws per eligible axis,",
        len(read("groups.csv")),
        "subgroups and",
        len(read("benchmarks.csv")),
        "standalone benchmark cuts.",
    )


def regression_checks(rows):
    table = {
        (t["horizon"], t["method"]): t
        for t in read("models.csv") + read("mix_models.csv")
    }
    for r in read("regressions.csv"):
        h, k = r["horizon"], r["method"]
        same(r, **table.pop((h, k)))
        tests = [
            dict(t, fit=class_of(F(t["est_" + k])))
            for t in rows["own", h]
            if t["actual"] and t["est_" + k]
        ]
        same(r, test=len(tests), **score(tests, "fit"))
        if not tests:
            continue
        for prefix in ("", "bounded_"):
            v = np.array([float(t["est_" + k]) for t in tests])
            truth = np.array([float(t["change"]) for t in tests])
            if prefix:
                truth = np.clip(truth, -20, 20)
            baseline = float(r["constant"])
            denom = np.linalg.norm(truth - baseline)
            ks = {
                "mae": np.abs(truth - v).mean(),
                "naive": np.abs(truth - baseline).mean(),
                "r2": 1 - (np.linalg.norm(truth - v) / denom) ** 2 if denom else None,
            }
            same(r, **{prefix + k: v for k, v in ks.items()})
    assert not table
    print(
        "Verified all held-out regression errors and 3×3 direction cells, with the original and bounded outcome definitions. Historical outcomes remain exposed."
    )


if __name__ == "__main__":
    observations = settlements(verify_all())
    regression_checks(observations)
    summaries(observations)
