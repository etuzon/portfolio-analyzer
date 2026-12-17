"""Independent sensitivity of the frozen two-sided percentile check, no actuals."""
import csv
from itertools import product
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parents[1] / "cycle-7" / "q2-screened.csv"


def links(rows):
    membership = {}
    for row in rows:
        group = {row["cik"], *row["peers"].split()}
        joined = group.union(*(membership.get(c, set()) for c in group))
        for c in joined:
            membership[c] = joined
    return {c: min(v) for c, v in membership.items()}


def samples(labels, changes):
    groups = sorted(set(labels))
    n = len(groups)
    labels = np.asarray([groups.index(v) for v in labels])
    sample = np.random.default_rng(1102).integers(n, size=(5000, n))
    weights = np.array([(sample == g).sum(axis=1) for g in range(n)])
    sizes = np.bincount(labels, minlength=n) @ weights
    return weights[labels[changes]], sizes


def check():
    with SOURCE.open() as file:
        rows = list(csv.DictReader(file))
    assert all(r["status"] == "pending" for r in rows)
    units = links(rows)
    issuers = [r["cik"] for r in rows]
    linked = [units[t] for t in issuers]
    assert len(set(issuers)) == len(rows) == 31 and len(set(linked)) == 9
    diff = [i for i, r in enumerate(rows) if r["third"] != r["nine"]]
    assert len(diff) == len({linked[i] for i in diff}) == 4
    designs = {key: samples(labels, diff) for key, labels in (("issuer", issuers), ("linked", linked))}
    passing = []
    for hypothetical in product((1, 0, -1), repeat=4):
        row = dict(zip((issuers[i] for i in diff), hypothetical))
        row["hypothetical_gain_pp"] = 100 * sum(hypothetical) / len(rows)
        for key, (weights, sizes) in designs.items():
            gains = 100 * (hypothetical @ weights) / sizes
            row[key + "_nonpositive_draws"] = (gains <= 0).sum()
            row[key + "_low_pp"] = float(np.quantile(gains, .025))
        if row["issuer_low_pp"] > 0 and row["linked_low_pp"] > 0:
            passing.append(hypothetical)
        yield row
    assert passing == [(1, 1, 1, 1)]


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled.")
    rows = list(check())
    path = HERE / "q2-hypothetical.csv"
    if path.exists():
        with path.open() as file:
            assert list(csv.DictReader(file)) == [{k: str(v) for k, v in r.items()} for r in rows]
    else:
        with path.open("x") as file:
            writer = csv.DictWriter(file, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    print("81 hypothetical patterns, only four Q3 wins give both strictly positive lower bounds.")
