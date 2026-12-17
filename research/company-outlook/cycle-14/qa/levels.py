"""Post-result challenge. Classify level, improvement and joint direction independently."""

from stats import *
from challenge import maximum


def pattern(c, y):
    a, b = IDX[c, "FY", y - 1], IDX[c, "FY", y - 2]
    if not (sales_basis(a, b) & sales_basis(b)) or F(a["prev_operating"]) != F(
        b["operating"]
    ):
        raise No()
    return [
        100 * F(u[p + "operating"]) / F(u[p + "sales"])
        for u, p in [(a, ""), (b, ""), (b, "prev_")]
    ]


def completed(c, y):
    a = IDX[c, "FY", y + 1]
    if a["problem"] or not a["sales_tags"] or F(a["sales"]) <= 0:
        raise No()
    return 100 * F(a["operating"]) / F(a["sales"])


def evaluate():
    for n in ("qualityplan", "qualitycalls", "quality"):
        verify(C / (n + ".sha256"))
    locked = read("quality_calls.csv")
    mapped = read("quality.csv")
    assert len(mapped) == len({key(r) for r in mapped}) == 781
    for r, p in zip(mapped, locked, strict=True):
        same(r, **p)
        y, c = key(r)
        members = [c, *r["peers"].split()]
        try:
            g = [gap(v) for v in zip(*(pattern(k, y) for k in members))]
            label = (
                "up"
                if min(g) > F("0.5000000001")
                else "down"
                if max(g) < -F("0.5000000001")
                else "flat"
            )
            same(
                r,
                gap1=g[0],
                gap2=g[1],
                gap3=g[2],
                signal=label,
                latest=class_of(g[0]),
                why="",
            )
        except ValueError:
            same(r, signal="", latest="", gap1="", gap2="", gap3="")
            assert r["why"]
        try:
            actual = gap([completed(k, y) for k in members])
        except ValueError:
            actual = None
        same(
            r,
            actual_gap=actual,
            relative=class_of(actual),
            own=class_of(operating(c, "FY", y + 1, IDX)),
            joint=translate[future(members, y)[0]],
        )
    labels = ["relative", "own", "joint"]
    issued = [r for r in mapped if r["signal"]]
    eligible = [r for r in issued if all(r[k] for k in labels)]
    print(
        "Quality coverage",
        len(issued),
        len(eligible),
        "maximum issuer-disjoint",
        maximum(eligible, True),
    )
    leaders = [r for r in eligible if r["signal"] == "up"]
    assert sum(r["signal"] == "up" for r in issued) == 74 and len(leaders) == 43
    assert sum(all(r[k] == "up" for k in labels) for r in leaders) == 7
    assert sum(r["relative"] == "up" and r["own"] == "down" for r in leaders) == 13
    for label in ["up", "down", "flat"]:
        sub = [r for r in eligible if r["signal"] == label]
        print(
            "Historical operating level",
            label,
            len(sub),
            "unique targets",
            len({r["cik"] for r in sub}),
            {k: dict(Counter(r[k] for r in sub)) for k in labels},
        )
    for z in read("quality_stats.csv"):
        t, base = z["target"], z["control"]
        g = [dict(r, actual=r[t]) for r in eligible]
        delta = np.asarray([int(r["signal"] == r[t]) - int(r[base] == r[t]) for r in g])
        u = sum(
            r["signal"] != r[base] and not all(r[k] for k in labels) for r in issued
        )
        same(
            z,
            attempted=len(mapped),
            issued=len(issued),
            paired=len(issued),
            graded=len(g),
            coverage=len(issued) / len(mapped),
            graded_share=len(g) / len(mapped),
            wins=(delta == 1).sum(),
            losses=(delta == -1).sum(),
            gain=delta.mean(),
            unresolved=u,
            lower=(delta.sum() - u) / len(issued),
            upper=(delta.sum() + u) / len(issued),
            **score(g, "signal"),
            **{"base_" + k: v for k, v in score(g, base).items()},
            **bounds(g, True, delta),
        )
    print("Verified all 6 paired quality results.")


if __name__ == "__main__":
    evaluate()
