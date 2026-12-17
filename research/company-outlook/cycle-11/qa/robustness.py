"""Post hoc robustness checks. Original peers always determine actual outcomes."""

from results import agrees, table, clusters, power, np, classes, interval
from domestic import v6, num, call
from statistics import mean
from collections import Counter
import math


def check():
    rows = table("replay.csv")
    choices = {(r["year"], r["cik"]): r for r in table("selection.csv")}
    annual = {(r["year"], r["cik"]): r for r in table("inputs.csv")}
    for r in annual.values():
        for k in list(r)[10:-2]:
            r[k] = num(r[k])
    ids = {(r["mode"], r["year"], r["cik"]): r for r in rows}
    for r in table("structural-calls.csv"):
        k = r["cik"]
        y = r["year"]
        m = r["mode"]
        if m != "open":
            prev = ids[m, y, k]
            assert prev["actual"] == r["actual"] and prev["peer"] == r["text"]
        unit = [annual[y, c] for c in [k, *r["proposed"].split()]]
        expected = (
            v6(unit, "base")[0]
            if m == "annual"
            else call(unit, "base", "qs", "qp", "qn", "qg")
        )
        assert expected == (r["anchored"] or None)
        if m != "open":
            prev.update(anchored=r["anchored"], newpeers=r["proposed"])
    metrics = {(r["dataset"], r["id"]): r for r in table("metrics.csv")}
    for d, ref in [("annual", "v6"), ("q1", "third")]:
        final = [r for r in rows if r["mode"] == d and r["year"] >= "2020"]
        graded = [r for r in final if r["actual"]]
        early = [
            r for r in rows if r["mode"] == d and r["year"] < "2019" and r["actual"]
        ]
        group = lambda r: {r["cik"], *r["peers"].split()}
        seen = set.union(*map(group, early))
        for x in table("common.csv"):
            if x["dataset"] != d:
                continue
            relevant = [r for r in final if all(r[k] for k in x["set"].split())]
            agrees(
                x,
                attempts=len(relevant),
                **classes([r for r in relevant if r["actual"]], x["method"]),
            )
        for x in table("calibration.csv"):
            if x["dataset"] != d:
                continue
            measure = x["measure"]
            sub = x["subset"]
            take = [
                r
                for r in graded
                if {
                    "all": True,
                    "new_members": not seen & group(r),
                    "directional": r[ref] != "neutral",
                    "neutral": r[ref] == "neutral",
                }[sub]
            ]
            y = lambda r: int(r["actual"] == r[ref])
            p = mean(map(y, early))
            predict = {
                i: mean(y(a) for a in early if a[measure] == i)
                for i in {r[measure] for r in take}
            }
            baseline = mean((p - y(r)) ** 2 for r in take)
            losses = [(predict[r[measure]] - y(r)) ** 2 for r in take]
            low = [
                y(r) for r in take if r[measure] == ("0" if measure == "tier" else "2")
            ]
            high = [
                y(r) for r in take if r[measure] == ("2" if measure == "tier" else "4")
            ]
            diff = [a - (p - y(r)) ** 2 for r, a in zip(take, losses)]
            keys = (
                clusters(list(map(group, take)))
                if x["cluster"] == "linked"
                else [r[x["cluster"]] for r in take]
            )
            n, l, h = interval(keys, diff)
            agrees(
                x,
                n=len(take),
                brier=mean(losses),
                constant=baseline,
                difference=mean(diff),
                high_minus_low=mean(high) - mean(low) if high and low else None,
                groups=n,
                diff_lo=l,
                diff_hi=h,
            )
        for x in table("structural-metrics.csv") + table("crossed.csv"):
            if x["dataset"] != d:
                continue
            method = x.get("method", "anchored")
            take = [r for r in graded if r[method]]

            def members(r):
                if method == "anchored":
                    members = r["newpeers"]
                elif method in ("combined", "peer"):
                    members = r["proposed"]
                elif method == "two":
                    members = choices[r["year"], r["cik"]]["two"]
                else:
                    members = ""
                return group(r) | set(members.split())

            years = [r["year"] for r in take]
            linked = clusters(list(map(members, take)))
            impact = [
                int(r["actual"] == r[method]) - int(r["actual"] == r[ref]) for r in take
            ]
            if method == "anchored":
                n, l, h = interval(linked, impact)
                agrees(
                    x,
                    **classes(take, method),
                    delta=mean(impact),
                    linked_n=n,
                    linked_lo=l,
                    linked_hi=h,
                )
                print(
                    "alternate parser",
                    d,
                    len(take),
                    x["hits"],
                    x["ref_hits"],
                    x["delta"],
                )
                continue
            keys = linked if x["group"] == "linked" else [r["sic"] for r in take]
            g = sorted(set(keys))
            ys = sorted(set(years))
            a = np.zeros((len(g), len(ys)))
            b = np.zeros_like(a)
            for t, y, value in zip(keys, years, impact):
                a[g.index(t), ys.index(y)] += value
                b[g.index(t), ys.index(y)] += 1
            rng = np.random.default_rng(1102)
            fw = rng.multinomial(len(g), [1 / len(g)] * len(g), size=5000)
            yw = rng.multinomial(len(ys), [1 / len(ys)] * len(ys), size=5000)
            nume = ((fw @ a) * yw).sum(1)
            den = ((fw @ b) * yw).sum(1)
            ratio = nume[den > 0] / den[den > 0]
            lo, hi = np.percentile(ratio, [2.5, 97.5])
            agrees(
                x, n=len(take), delta=mean(impact), draws=len(ratio), low=lo, high=hi
            )
    for x in table("power.csv"):
        a = metrics[x["dataset"], x["id"]]
        p = (int(a["wins"]) + int(a["losses"])) / int(a["n"])
        effect = 1 + (int(x["size"]) - 1) * float(x["rho"])
        required = power(p, float(x["d"]))
        agrees(
            x,
            design=effect,
            independent=required,
            complete=math.ceil(required * effect) if required else None,
            attempts=math.ceil(effect * required * int(a["attempts"]) / int(a["n"]))
            if required
            else None,
        )
    print(
        "verified",
        [
            (f, len(table(f + ".csv")))
            for f in ("calibration", "common", "crossed", "power", "structural-calls")
        ],
    )


if __name__ == "__main__":
    check()
