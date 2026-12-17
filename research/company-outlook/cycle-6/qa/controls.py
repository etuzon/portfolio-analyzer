"""Exact rational oracle for all seven inputs. Exercise the research rule only on edge cases."""

from collections import Counter
from fractions import Fraction as F
from math import prod, nextafter, inf
from runpy import run_path
from statistics import median

from review6 import (
    HERE,
    C2,
    C3,
    C4,
    C5,
    SIGN,
    PHASES,
    PRIMARY,
    records,
    filtered,
    stamp,
)
from controls_check import compare


def vector(r):
    a, b, s, n, o, c, d, i, j = [
        F(r[k])
        for k in "previous_sales previous_earnings sales profit ocf outlay debt assets liabilities".split()
    ]
    assert a > 0 and b > 0 and s > 0 and d >= 0 and i >= 0 and j > 0
    return (
        100 * (s / a - 1),
        100 * (n / b - 1),
        100 * n / s,
        100 * (o - abs(c)) / s,
        -100 * d / s,
        i / j,
        100 * (n / s - b / a),
    )


def controls():
    assert stamp(HERE, "controls") < stamp(HERE, "method")
    peers = [vector(r) for r in records(HERE / "simulation-peers.csv")]
    center = tuple(map(median, zip(*peers)))
    assert compare(center, peers) == (50, "neutral")
    raw, results = (
        records(HERE / f"{k}.csv") for k in ("simulations", "simulation-results")
    )
    seen, counts = set(), Counter()
    for number, (row, out) in enumerate(zip(raw, results, strict=True), 1):
        target = vector(row)
        seen.add(target)
        score, mode = compare(target, peers)
        g, _, m, _, _, _, gap = (x - y for x, y in zip(target, center))
        label = (
            "positive"
            if g > 1 and 2 * m > 1
            else "negative"
            if g < -1 and 2 * m < -1
            else "neutral"
        )
        call = "neutral" if gap * SIGN[label] < -F(1, 10**10) else label
        assert (
            int(out["case"]) == int(row["case"]) == number and out["passed"] == "True"
        )
        assert F(row["gap_pp"]) == gap
        assert F(row["expected_score"]) == score == F(out["score"])
        for k, v in (("v6", mode), ("persistence", label), (PRIMARY, call)):
            assert row["expected_" + k] == out[k] == v
        counts[label, call] += 1
    assert len(seen) == len(raw) == prod([7, 7, 5, 3, 3, 2])
    print(len(seen), "profiles", counts)
    rules = run_path(HERE / "rule.py")
    for label, sign in SIGN.items():
        for gap in (0, nextafter(1e-10, 0), 1e-10, nextafter(1e-10, inf), 1):
            assert rules["confirm"](label, sign * gap) == label
            assert rules["confirm"](label, -sign * gap) == (
                "neutral" if gap > 1e-10 else label
            )
        for bad in (True, False, None, "1", float("nan"), inf, -inf):
            assert rules["confirm"](label, bad) is None
    sample = {
        k: dict(fiscal_date="2014-03-31", revenue=1, net_income=int(k))
        for k in ("10", "20", "30")
    }
    sample["other"] = dict(fiscal_date="2014-03-30", revenue=1)
    for v in (0, -10, None):
        for k in (1, 2):
            sample[str((v, k))] = dict(fiscal_date="2014-03-31", revenue=v)
    assert rules["duplicates"](sample) == {k: "10 20 30" for k in ("10", "20", "30")}


def opportunity():
    checks = records(HERE / "finance/opportunity.csv")
    for ix, folder in enumerate((C2, C3, C4, C5), 2):
        for phase in PHASES:
            item = checks.pop(0)
            assert int(item["cycle"]) == ix and item["phase"] == phase
            calls = records(folder / f"{phase}-predictions.csv")
            counts = Counter()
            for r in calls:
                repeat = r["persistence"]
                call = filtered(repeat, float(r["change_spread"]))
                if call != repeat:
                    counts[repeat + "_to_neutral"] += 1
                counts.update(
                    calls=1,
                    changed_vs_repetition=int(call != repeat),
                    changed_vs_v6=int(call != r["v6"]),
                    requiring_v6_agreement=int(
                        repeat != "neutral" and repeat != r["v6"]
                    ),
                    directly_opposed_by_v6=int(SIGN[repeat] * SIGN[r["v6"]] < 0),
                )
            assert all(int(item[k]) == n for k, n in counts.items())
    assert not checks


if __name__ == "__main__":
    controls()
    opportunity()
