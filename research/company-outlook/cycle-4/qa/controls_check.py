"""An exact rational oracle for both v6 peer choices and both frozen research ledgers."""
from collections import Counter
from fractions import Fraction as F
from statistics import median

from spec import C4, records, verify
from checks import ledger
from ledgers import check_forward


def measures(row):
    s, n, o, c, d, a, l = (F(row[k]) for k in ("sales", "income", "ocf", "capex", "debt", "assets", "liabilities"))
    assert s > 0 and d >= 0 and a >= 0 and l > 0
    return ((s - 10000) / 100, (n - 1000) / 10, 100*n/s, 100*(o-abs(c))/s, -100*d/s, a/l, 100*n/s - 10)


def compare(t, group):
    points = 0
    for current, group_values, weight, span in zip(t, zip(*group), (12, 10, 10, 5, 2, 1, 5),
                                                  (20, 30, 20, 15, 30, F(4, 5), 5), strict=True):
        delta = (current - median(group_values)) / span
        points += round(weight * (1 + min(1, max(-1, delta))) * 5)
    score = F(round(F(100 * points, 45)), 10)
    mode = "negative" if score < 35 else "positive" if score >= 65 else "neutral"
    return score, mode


def controls():
    verify(C4 / "controls.sha256")
    peers = {r["cik"]: measures(r) for r in records(C4 / "simulation-peers.csv")}
    outcomes = records(C4 / "simulation-results.csv")
    seen = set()
    totals = Counter()
    for i, (r, out) in enumerate(zip(records(C4 / "simulations.csv"), outcomes, strict=True), 1):
        t = measures(r)
        seen.add(t)
        assert out["passed"] == "True" and int(out["case"]) == i
        for method, order, val in (("v6", "peers", "score"), ("margin_peers", "other_group", "other_score")):
            def distance(k):
                ratio = (peers[k][0] + 100) / (t[0] + 100)
                return abs(peers[k][2] - t[2]) if method == "margin_peers" else 0, max(ratio, 1/ratio), k
            ids = sorted(peers, key=distance)[:3]
            score, mode = compare(t, [peers[k] for k in ids])
            assert ids == r[order].split()
            assert score == F(r["expected_" + val]) == F(out[val])
            assert mode == r["expected_" + method] == out[method]
        totals[(out["v6"], out["margin_peers"])] += 1
    assert len(seen) == len(outcomes) == 1890
    print(len(seen), "distinct financial profiles and both forecasts", totals)


if __name__ == "__main__":
    ledger()
    check_forward()
    controls()
