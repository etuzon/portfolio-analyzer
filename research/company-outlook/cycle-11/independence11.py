"""Descriptive company reuse bounds. No optimization on hits or selection for grading."""

from collections import defaultdict
from itertools import chain, combinations

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import csc_matrix

from capacity11 import remaining_pools
from statistics11 import components, dump, load, read, union


def bound(name, sets):
    # At most one occurrence for a CIK, whether as a target, original peer or input peer.
    unique = sorted(set(tuple(sorted(set(s))) for s in sets))
    assert all(all(len(k) == 10 and k.isdigit() for k in group) for group in unique)
    identifiers = sorted(set(chain.from_iterable(unique)))
    ix = {k: i for i, k in enumerate(identifiers)}
    edges = [(ix[k], j) for j, s in enumerate(unique) for k in s]
    rows, cols = zip(*edges)
    m = csc_matrix(
        (np.ones(len(edges)), (rows, cols)), shape=(len(identifiers), len(unique))
    )
    result = milp(
        -np.ones(len(unique)),
        integrality=1,
        bounds=Bounds(0, 1),
        constraints=LinearConstraint(m, 0, 1),
        options={"mip_rel_gap": 0.0},
    )
    chosen = np.rint(result.x)
    assert result.success and result.mip_gap < 1e-8
    assert np.all(m @ chosen <= 1) and abs(result.fun + chosen.sum()) < 1e-7
    return dict(
        sample=name,
        rows=len(sets),
        unique_sets=len(unique),
        companies=len(ix),
        connected=len(set(components(unique))),
        max_without_company_reuse=int(chosen.sum()),
    )


def describe():
    waves = defaultdict(list)
    for ds, ref, rows, _, _ in load():
        sample = [union(r, ref) for r in rows if r["actual"]]
        yield bound(ds, sample)
        yield bound(
            ds + "-including-proposed",
            [union(r, "peer") for r in rows if r["actual"] and r["peer"]],
        )
        if ds not in ("annual", "q1"):
            waves[ds[0]].extend(sample)
    for label, sample in waves.items():
        yield bound(
            "foreign-across-years" if label == "f" else "standalone-across-years",
            sample,
        )
    pending = read("forward/pending.csv")
    new = read("forward/forecasts.csv")
    for period in ["annual", "q1", "q2", "guidance"]:
        sample = [
            [r["cik"], *r["peers"].split()]
            for r in pending + new
            if r["panel"].lower().startswith(period)
            or (period == "q1" and r["panel"].startswith("forward"))
        ]
        yield bound("pending-" + period, sample)
    yield bound(
        "pending-all",
        [
            [r["cik"], *r["peers"].split(), *r.get("alternate", "").split()]
            for r in pending + new
        ],
    )
    # A feasibility bound over all allowed triples. No financial outcomes requested.
    cells = [
        s for group in remaining_pools().values() for s in group.values() if len(s) >= 3
    ]
    yield bound(
        "possible-index-triples", [c for s in cells for c in combinations(sorted(s), 3)]
    )


if __name__ == "__main__":
    dump("independence.csv", describe())
