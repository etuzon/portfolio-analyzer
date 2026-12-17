"""Exploratory falsification of signals on historical paired support only. No selection, new model or grades."""

from primary import *
from scipy.optimize import milp, LinearConstraint
import numpy as np


def maximum(rr, peers):
    groups = {frozenset([r["cik"]] + (r["peers"].split() if peers else [])) for r in rr}
    firms = set().union(*groups)
    a = np.array([[i in g for g in groups] for i in sorted(firms)], dtype=int)
    fit = milp(
        -np.ones(len(groups)),
        integrality=np.ones(len(groups)),
        constraints=LinearConstraint(a, 0, 1),
        options=dict(mip_rel_gap=0),
    )
    assert fit.success and fit.mip_gap < 1e-7
    assert np.all(a @ np.rint(fit.x) <= 1)
    return len(firms), int(round(-fit.fun))


def partition(d, t, v, p, candidates, tests):
    pool = [
        r
        for (y, _), r in d.items()
        if y >= 2020 and r.get(t) and r[v] and all(r[k] for k in tests)
    ]
    peer = t != "Q1_oper"
    print(
        t,
        len(pool),
        "grades. Distinct issuers and maximum disjoint groups",
        maximum(pool, peer),
    )
    for k in candidates:
        assert all(r[k] for r in pool)
        ok = sum(r[k] == r[t] for r in pool)
        opposite = sum(
            {r[k], r[t]} in ({"up", "down"}, {"positive", "negative"}) for r in pool
        )
        print(
            k,
            "hits",
            ok,
            "opposite",
            opposite,
            "illustrative cost at 3:1",
            len(pool) - ok + 2 * opposite,
        )
    classes = [("all", pool)]
    if peer and t == "fy":
        classes.extend(
            [
                ("strict", [r for r in pool if r["strict"]]),
                ("other", [r for r in pool if not r["strict"]]),
            ]
        )
    if t == "Q1_oper":
        classes.extend(
            [
                (
                    "explicit net",
                    [r for r in pool if r["fg_tag"].endswith("NetOfReserves")],
                ),
                (
                    "plain",
                    [r for r in pool if not r["fg_tag"].endswith("NetOfReserves")],
                ),
            ]
        )

    def gain(r):
        return int(r[t] == r[v]) - int(r[t] == r[p])

    for label, g in classes:
        print(label, len(g), "wins - losses", sum(map(gain, g)))
    areas = defaultdict(list)
    for r in pool:
        for k in ("year", "cik", "sic"):
            areas[k, r[k]].append(gain(r))
    total = sum(map(gain, pool))
    for k in ("year", "cik", "sic"):
        parts = {x: a for (q, x), a in areas.items() if q == k}
        omitted = [total - sum(a) for a in parts.values()]
        print(
            k,
            len(parts),
            "wins/losses/ties",
            sum(sum(a) > 0 for a in parts.values()),
            sum(sum(a) < 0 for a in parts.values()),
            sum(sum(a) == 0 for a in parts.values()),
            "balanced pp",
            round(mean(mean(a) for a in parts.values()) * 100, 4),
            "leave-one-out net hits",
            min(omitted),
            max(omitted),
        )
        if k == "year":
            print(
                "year, cases, net hits",
                [(y, len(a), sum(a)) for y, a in sorted(parts.items())],
            )
    print()


def check(d):
    for r in d.values():
        r.update(neutral="neutral", flat="flat")
    partition(
        d,
        "fy",
        "robust",
        "persistence",
        ["robust", "persistence", "v6", "q3", "nine", "neutral"],
        [],
    )
    partition(
        d,
        "Q1_oper",
        "fg",
        "Q3_oper",
        ["fg", "Q3_oper", "Q1_season", "Q1_reverse", "flat"],
        ["Q3_oper", "Q1_season"],
    )
    partition(
        d,
        "q1",
        "fg_veto",
        "q3",
        ["fg_veto", "q3", "persistence", "v6", "nine", "neutral"],
        [],
    )


if __name__ == "__main__":
    check(expected(raw(NAMES)))
