"""What can separate the locked calls? No realized labels are assigned or read here."""
from collections import Counter
from itertools import product

import numpy as np

from checkpoint import BASE, PANELS, rows, save, indexed

MODELS = ("v6", "third", "growth", "margin", "both", "nine", "persistence", "neutral")


def links(cases):
    """Transitive membership, using the minimum CIK including any peer-only company."""
    groups = {}
    for c in cases:
        ids = {c["cik"], *c["peers"].split()}
        union = ids.union(*(groups.get(k, set()) for k in ids))
        for k in union:
            groups[k] = union
    return [min(groups[r["cik"]]) for r in cases]


def draw(labels, index):
    units, membership = np.unique(labels, return_inverse=True)
    n = len(units)
    draws = np.random.default_rng(1102).integers(0, n, (5000, n))
    frequency = np.stack([(draws == i).sum(axis=1) for i in range(n)])
    totals = np.bincount(membership) @ frequency
    return frequency[membership[index]], totals


def patterns(d):
    if d <= 10:
        return np.array(list(product([1, 0, -1], repeat=d)), dtype=np.int16)
    unit = np.eye(d, dtype=np.int16)
    return np.vstack((np.ones((1, d), dtype=np.int16), 1 - unit, 1 - 2 * unit))


def conditions(cases, horizon, panel, a, b, groups):
    """Only the two interval conditions. Other acceptance checks remain separate."""
    idx = [i for i, c in enumerate(cases) if c[a] != c[b]]
    d = len(idx)
    choices = patterns(d)
    details = dict(horizon=horizon, panel=panel, candidate=a, reference=b,
                   calls=len(cases), linked=len(set(groups)), disagreements=d,
                   linked_disagreements=len({groups[i] for i in idx}),
                   max_gain_pp=100*d/len(cases), exhaustive=int(d <= 10), patterns=len(choices))
    passes = np.ones(len(choices), dtype=bool)
    for tag, labels in (("issuer", [r["cik"] for r in cases]), ("linked", groups)):
        weights, sizes = draw(labels, idx)
        lower = np.empty(len(choices))
        for start in range(0, len(choices), 256):
            chunk = choices[start:start+256]
            gains = (chunk @ weights) / sizes
            lower[start:start+len(chunk)] = np.quantile(gains, 0.025, axis=1)
        assert np.all(lower <= lower[0])
        passes &= lower > 0
        details[f"all_wins_{tag}_lower_pp"] = 100*lower[0]
    wins, losses = (choices == 1).sum(axis=1), (choices == -1).sum(axis=1)
    counts = Counter(zip(wins.tolist(), losses.tolist()))
    accepted = Counter(zip(wins[passes].tolist(), losses[passes].tolist()))
    details.update(interval_passes=int(passes.sum()),
                   min_wins_among_tested=int(wins[passes].min()) if passes.any() else None,
                   max_losses_among_tested=int(losses[passes].max()) if passes.any() else None,
                   single_tie_passes=accepted[d-1, 0], single_loss_passes=accepted[d-1, 1])
    cells = [dict(horizon=horizon, panel=panel, candidate=a, reference=b, wins=w,
                  both_wrong=d-w-l, losses=l, patterns=n, interval_passes=accepted[w, l])
             for (w, l), n in sorted(counts.items(), reverse=True)]
    return details, cells


def main():
    matrix, constraints, scenarios, groups, distributions = [], [], [], [], []
    for panel, (file, n, eligible) in PANELS.items():
        annual = indexed(rows(BASE / file))
        history = [indexed(rows(BASE / f"cycle-{i}/shadow-{panel}.csv")) for i in (5, 6, 7)]
        for cik, c in annual.items():
            cash, change, interim = (table[cik] for table in history)
            assert all(t[k] == c[k] for t in (cash, change, interim)
                       for k in ("peers", "accession", "score", "v6", "neutral", "persistence"))
            c.update(annual_margin=c["margin"], cash_persistence=cash["cash_persistence"],
                     change_persistence=change["change_persistence"])
        for h in ("annual", "q1", "q2"):
            pairs = rows(BASE / f"cycle-8/{h}-{panel}.csv")
            assert len(pairs) == eligible and len(annual) == n
            linked = links(pairs)
            for cluster, x in zip(linked, pairs, strict=True):
                assert x["status"] == "pending"
                groups.append(dict(horizon=h, panel=panel, cluster=cluster,
                                   **{k: x[k] for k in ("cik", "name", "peers", *MODELS)}))
            for a in MODELS:
                for b in MODELS:
                    if a == b:
                        continue
                    ix = [i for i, c in enumerate(pairs) if c[a] != c[b]]
                    matrix.append(dict(horizon=h, panel=panel, method=a, reference=b,
                                       calls=eligible, disagreements=len(ix),
                                       opposite_calls=sum("neutral" not in (pairs[i][a], pairs[i][b]) for i in ix),
                                       clusters=len(set(linked)), affected_clusters=len({linked[i] for i in ix}),
                                       max_abs_gain_pp=100*len(ix)/eligible))
            base = ["v6", "persistence", "neutral", "annual_margin", "cash",
                    "cash_persistence", "change_persistence"]
            if panel == "screened":
                base.append("operating")
            else:
                base.extend("other_peers sales earnings change leverage liquidity service sector cycle".split())
            for m in (base + [x for x in MODELS if x not in base] if h == "annual" else MODELS):
                annual_only = h == "annual" and m in base
                candidates = list(annual.values()) if annual_only else pairs
                ready = [r for r in candidates if r[m]]
                dist = Counter(r[m] for r in ready)
                assert set(dist) <= {"positive", "negative", "neutral"}
                distributions.append(dict(horizon=h, panel=panel, method=m,
                                          frozen=n if h == "annual" else eligible,
                                          available=len(ready), positive=dist["positive"],
                                          neutral=dist["neutral"], negative=dist["negative"],
                                          differs_v6=sum(r[m] != r["v6"] for r in ready),
                                          graded=0, accuracy="", severe="", fp="", fn="", ci=""))
            if h == "annual":
                continue
            for a, b in ([("both", "v6"), ("both", "third")] if h == "q1" else [("third", "nine")]):
                item, cells = conditions(pairs, h, panel, a, b, linked)
                constraints.append(item)
                scenarios.extend(cells)
    for file, items in (("calls.csv", groups), ("disagreements.csv", matrix),
                        ("distribution.csv", distributions), ("interval-design.csv", constraints),
                        ("hypothetical-patterns.csv", scenarios)):
        save(file, items)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions required")
    main()
