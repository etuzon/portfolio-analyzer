"""Exact rational expectations for the synthetic grid and the earlier calls."""

from collections import Counter
from fractions import Fraction as F
from math import prod

from review import C2, C3, C4, HERE, PHASES, SIGN, filtered, records, verify
from checks import ledger
from ledgers import check_forward
from controls_check import measures, compare


def controls():
    verify(HERE / "controls.sha256")
    peers = [measures(r) for r in records(HERE / "simulation-peers.csv")]
    assert len(set(peers)) == len(peers) == 3
    reference = tuple(sorted(v)[1] for v in zip(*peers))
    raw, results = (records(HERE / f"{k}.csv") for k in ("simulations", "simulation-results"))
    raw_inputs, seen, directions = set(), set(), Counter()
    for number, (row, out) in enumerate(zip(raw, results, strict=True), 1):
        raw_inputs.add(
            tuple(F(row[k]) for k in ("sales", "income", "ocf", "capex", "debt", "assets", "liabilities"))
        )
        case = measures(row)
        seen.add(case)
        value, direction = compare(case, peers)
        g, _, m, c, *_ = [x - y for x, y in zip(case, reference)]
        repeat = "positive" if g > 1 and 2 * m > 1 else "negative" if g < -1 and 2 * m < -1 else "neutral"
        cash = "neutral" if c * SIGN[repeat] < -F(1, 10**10) else repeat
        assert int(out["case"]) == int(row["case"]) == number and out["passed"] == "True"
        assert F(row["cash_gap_pp"]) == c
        assert F(row["expected_score"]) == value == F(out["score"])
        for key, v in dict(v6=direction, persistence=repeat, cash_persistence=cash).items():
            assert row["expected_" + key] == out[key] == v
        directions[repeat, cash] += 1
    assert len(raw_inputs) == len(raw) == 2940
    spans = [len({r[i] for r in seen}) for i in (0, 2, 4, 5)]
    cash = {x - abs(y) for x in [-5, 10, 15, 20, 30] for y in [0, 5, -10]}
    assert spans == [7, 7, 2, 2] and prod(spans) * len(cash) == len(seen)
    print("Raw profiles", len(raw_inputs), "unique v6 vectors", len(seen), "transitions", dict(directions))


def boundaries():
    """Exercise the research-only function with synthetic threshold and invalid inputs."""
    from runpy import run_path
    from math import nextafter, inf

    rules = run_path(HERE / "method.py")
    for label, sign in SIGN.items():
        for spacing in (0, nextafter(1e-10, 0), 1e-10, nextafter(1e-10, inf), 1):
            assert rules["filtered"](label, sign * spacing) == label
            expected = "neutral" if spacing > 1e-10 else label
            assert rules["filtered"](label, -sign * spacing) == expected
        for bad in (True, False, None, "1", float("nan"), inf, -inf):
            assert rules["filtered"](label, bad) is None
    latest = dict(fiscal_date="2014-03-31", revenue=1, net_income=-1, operating_cash_flow=0)
    sample = {k: latest for k in ("10", "20", "30")}
    for field in latest:
        sample["missing_" + field] = dict(latest, **{field: None})
    for value in (0, -10):
        sample["nonpositive_" + str(value)] = dict(latest, revenue=value)
    assert rules["overlap"](sample) == {k: "10 20 30" for k in ("10", "20", "30")}


def opportunity():
    computed = []
    for cycle, path in enumerate([C2, C3, C4], 2):
        for phase in PHASES:
            rows = records(path / f"{phase}-predictions.csv")
            assert all("actual" not in r for r in rows)
            disagreement = sum(SIGN[r["persistence"]] * SIGN[r["v6"]] == -1 for r in rows)
            conflicts = sum(
                filtered(r["persistence"], float(r["cash_spread"])) != r["persistence"] for r in rows
            )
            computed.append(
                dict(
                    cycle=str(cycle),
                    phase=phase,
                    calls=str(len(rows)),
                    opposite_v6=str(disagreement),
                    opposite_fcf=str(conflicts),
                )
            )
    assert computed == records(HERE / "finance/opportunity.csv")
    print(
        "Prior opportunities",
        {k: sum(int(r[k]) for r in computed) for k in ("calls", "opposite_v6", "opposite_fcf")},
    )


if __name__ == "__main__":
    controls()
    boundaries()
    opportunity()
    ledger()
    check_forward()
