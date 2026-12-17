"""Independent recheck of the paired lower endpoints on fully observed panels."""
from itertools import combinations, product
from collections import Counter

import numpy as np

from filings import HERE, ROOT, read, verify


def component_ids(rows):
    # Independent transitive closure over peer group intersections.
    memberships = [{c["cik"], *c["peers"].split()} for c in rows]
    for _ in range(len(rows)):
        extended = [x.union(*(y for y in memberships if x & y)) for x in memberships]
        if memberships == extended:
            return [min(x) for x in memberships]
        memberships = extended
    raise ValueError("incomplete connectivity")


def resample(ids, disagreements):
    cells = sorted(set(ids))
    draws = np.random.default_rng(1102).choice(len(cells), size=(5000, len(cells)))
    sizes = np.array([ids.count(t) for t in cells])[draws].sum(axis=1)
    copied = np.array([(draws == cells.index(ids[i])).sum(axis=1) for i in disagreements])
    return copied, sizes


def endpoints(weights, sizes, alternatives):
    """Build distributions by addition of the signed bootstrap counts."""
    for start in range(0, len(alternatives), 128):
        block = alternatives[start:start + 128]
        values = np.zeros((len(block), len(sizes)), dtype=np.int16)
        for i, copies in enumerate(weights):
            values[block[:, i] == 1] += copies
            values[block[:, i] == -1] -= copies
        # Exact linear interpolation for the 2.5th percentile of 5,000 draws.
        pairs = np.partition(values / sizes, [124, 125], axis=1)[:, 124:126]
        yield from (pairs[:, 0] * 0.025 + pairs[:, 1] * 0.975)


def reversal_change(record, a, b, pattern):
    def reversal(x, y):
        return int({x, y} == {"positive", "negative"})
    y = record[a] if pattern == 1 else record[b]
    if pattern == 0:
        y, = {"positive", "neutral", "negative"} - {record[a], record[b]}
    return reversal(record[a], y) - reversal(record[b], y)


def test():
    expected = read(HERE.parent / "interval-design.csv")
    assert len(expected) == 6
    for r in expected:
        a, b = r["candidate"], r["reference"]
        q, panel = r["horizon"], r["panel"]
        source = "cycle-8" if q == "q1" else "cycle-7"
        rows = read(ROOT / source / f"{q}-{panel}.csv")
        ids = [t["cik"] for t in rows]
        connected = component_ids(rows)
        diff = [i for i,t in enumerate(rows) if t[a] != t[b]]
        d = len(diff)
        assert len(set(ids)) == int(r["calls"]) and len(set(connected)) == int(r["linked"])
        assert d == int(r["disagreements"])
        assert len({connected[i] for i in diff}) == int(r["linked_disagreements"])
        if d <= 10:
            patterns = list(product((1, 0, -1), repeat=d))
        else:
            patterns = [(1,) * d]
            for i in range(d):
                for val in (0,-1):
                    patterns.append((1,) * i + (val,) + (1,) * (d - i - 1))
        assert len(patterns) == int(r["patterns"])
        matrix = np.array(patterns, dtype=np.int16)
        good = np.ones(len(patterns), dtype=bool)
        for name, groups in [("issuer",ids), ("linked",connected)]:
            weights, sizes = resample(groups, diff)
            lo = np.array(list(endpoints(weights, sizes, matrix)))
            good &= lo > 0
            assert abs(100 * lo[0] - float(r[f"all_wins_{name}_lower_pp"])) < 1e-10
        assert good.sum() == int(r["interval_passes"])
        success = [p for p, ok in zip(patterns, good, strict=True) if ok]
        wins_losses = Counter((p.count(1),p.count(-1)) for p in success)
        assert min(w for w,l in wins_losses) == int(r["min_wins_among_tested"])
        assert max(l for w,l in wins_losses) == int(r["max_losses_among_tested"])
        assert wins_losses[d-1,0] == int(r["single_tie_passes"])
        assert wins_losses[d-1,1] == int(r["single_loss_passes"])
        severe = sum(sum(reversal_change(rows[i],a,b,s) for i,s in zip(diff,p,strict=True)) <= 0
                     for p in success)
        print(q,panel,a,b, "tested", len(patterns), "pass intervals",len(success),
              "and pairwise reversal limit",severe)
        if (a,b) != ("both","v6"):
            continue
        assert wins_losses == {(4,0):12,(5,0):6,(6,0):1}
        for winners in combinations(range(d),4):
            indices = [diff[w] for w in winners]
            signs = tuple(int(k in winners) for k in range(d))
            gain = np.take(weights, winners, axis=0).sum(axis=0)
            assert ((gain == 0).sum() <= 125) == (signs in success)
            yield dict(panel=panel, win_ciks=" ".join(ids[i] for i in indices),
                       win_components=len({connected[i] for i in indices}),
                       linked_zero_draws=int((gain==0).sum()), both_intervals_pass=int(signs in success))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled.")
    verify(HERE / "four-wins.csv",list(test()))
