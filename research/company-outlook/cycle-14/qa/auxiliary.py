"""Independent checks of full-sample Q3 challenges and the continuous forecast tests."""

from stats import *
from challenge import maximum


def review():
    verify(C / "checks.sha256")
    rr = read("peer.csv")

    def common(h, sample):
        base = [v for v in rr if v["horizon"] == h]
        if sample == "strict":
            return [
                dict(v, actual="" if v["strict"] != "1" else v["actual"]) for v in base
            ]
        if sample == "all":
            return base
        return [v for v in base if (v["previous_sample"] == "1") == (sample == "old")]

    support = {}
    remaining = {}
    for z in read("q3.csv"):
        h, s, b = z["horizon"], z["sample"], z["control"]
        u = common(h, s)
        g = [v for v in u if v["actual"]]
        if (h, s) not in support:
            support[h, s] = maximum(g, True)[1]
        same(z, disjoint=support[h, s])
        p = score(g, "third")
        c = score(g, b)
        d = np.array(
            [int(r["third"] == r["actual"]) - int(r[b] == r["actual"]) for r in g]
        )
        incomplete = sum(r["third"] != r[b] and not r["actual"] for r in u)
        n = len(u)
        same(
            z,
            attempted=n,
            issued=n,
            paired=n,
            graded=len(g),
            coverage=1,
            graded_share=len(g) / n,
            unresolved=incomplete,
            lower=(sum(d) - incomplete) / n,
            upper=(sum(d) + incomplete) / n,
            gain=d.mean(),
            wins=(d > 0).sum(),
            losses=(d < 0).sum(),
            **p,
            **{"base_" + x: y for x, y in c.items()},
            **bounds(g, True, d),
        )
        gmap = defaultdict(list)
        for r in g:
            gmap[
                "sector", "production" if 2000 <= int(r["sic"]) <= 3999 else "other"
            ].append(r)
            for dim in ["year", "sic"]:
                gmap[dim, r[dim]].append(r)
        for t, x in gmap.items():
            remaining[h, s, b, *t] = x
    for z in read("q3_groups.csv"):
        v = remaining.pop(
            tuple(z[k] for k in ["horizon", "sample", "control", "group", "cell"])
        )
        a = score(v, "third")
        b = score(v, z["control"])
        fields = ("hits", "accuracy", "severe", "balanced")
        same(
            z,
            **{k: a[k] for k in fields},
            **{"base_" + k: b[k] for k in fields},
            graded=len(v),
            diff=a["hits"] - b["hits"],
        )
    assert not remaining
    print(
        "Full Q3 checks",
        len(read("q3.csv")),
        "paired comparisons and",
        len(read("q3_groups.csv")),
        "group diagnostics. Maximum issuer-disjoint by sample",
        support,
    )
    own = read("own.csv")
    baselines = {
        (x["horizon"], x["method"]): F(x["constant"])
        for x in read("models.csv")
        if x["constant"]
    }
    expected = {}
    for z in read("loss.csv"):
        h, k, ctrl = z["horizon"], z["method"], z["control"]
        v = []
        for r in own:
            if r["horizon"] != h or not r["est_" + k] or not r["change"]:
                continue
            y, c = key(r)
            inp = {
                "nothing": F(0),
                "constant": baselines[h, k],
                "quarter": operating(c, "Q3", y, IDX),
                "prior": operating(c, h.upper(), y - (h == "fy"), IDX),
            }[ctrl]
            if inp is None:
                continue
            v.append(
                dict(
                    r,
                    con=class_of(inp),
                    pred=class_of(F(r["est_" + k])),
                    error=float(abs(F(r["est_" + k]) - F(r["change"]))),
                    naive=float(abs(F(r["change"]) - inp)),
                )
            )
        a, b = score(v, "pred"), score(v, "con")
        x = np.array([t["error"] for t in v])
        y = np.array([t["naive"] for t in v])
        diff = y - x
        same(
            z,
            n=len(v),
            mae=x.mean(),
            base_mae=y.mean(),
            gain=diff.mean(),
            median=median(x),
            base_median=median(y),
            hits=a["hits"],
            base_hits=b["hits"],
            opposite=a["severe"],
            base_opposite=b["severe"],
            **bounds(v, False, diff),
        )
        for field in ("sic", "year", "cik"):
            sums = defaultdict(list)
            for t, w in zip(v, diff):
                sums[t[field]].append(w)
            for val, f in sums.items():
                n = len(v) - len(f)
                expected[h, k, ctrl, field, val] = (n, (fsum(diff) - fsum(f)) / n)
    for z in read("omissions.csv"):
        n, gain = expected.pop(
            tuple(z[t] for t in ["horizon", "method", "control", "field", "omitted"])
        )
        same(z, n=n, gain=gain)
    assert not expected
    print(
        "Inventory continuous controls",
        len(read("loss.csv")),
        "paired loss checks,",
        len(read("omissions.csv")),
        "omission checks and uncertainty reproduced.",
    )


if __name__ == "__main__":
    review()
