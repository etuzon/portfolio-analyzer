"""Independent F-012 predictions from USD statements. No study or app engine."""

import sys
from collections import Counter
from fractions import Fraction as Q
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parents[1]
SEVEN = HERE.parent / "cycle-7"
sys.path.insert(0, str(SEVEN / "qa"))
from cases import calls, direction, series
from contracts import (
    DIMS,
    PANELS,
    data,
    ids,
    inputs,
    ledgers,
    position,
    quarterlies,
    records,
    same,
    spread,
    stamp,
)

WEIGHTS = (12, 10, 10, 5, 2, 1, 5)
SPREADS = (20, 30, 20, 15, 30, Q(4, 5), 5)
SCORED = ("v6", "growth", "margin", "both", "flat_growth", "flat_margin", "flat_both")
ALL = (*SCORED, "third", "persistence", "neutral", "nine")


def rows(name):
    return records(HERE / (name + ".csv"))


def band(v):
    return "negative" if v < 35 else "positive" if v >= 65 else "neutral"


def points(x, w, width):
    # Preserve exact half-even tenths for synthetic profiles. The historical
    # annual model uses Python floats. There the order of operations matters.
    half = Q(w, 2) if isinstance(x, Q) else w / 2
    width = width if isinstance(x, Q) else float(width)
    return round(max(0, min(w, half + (x / width) * half)), 1)


def combine(a, g, m):
    pg, pm = points(g, 12, 20), points(m, 10, 20)
    metrics = {"annual_points": a, "growth_points": pg, "margin_points": pm}
    for k, extra, denominator in zip(
        SCORED, [0, pg, pm, pg + pm, 6, 5, 11], [45, 57, 55, 67, 57, 55, 67]
    ):
        value = round(round(a + extra, 1) * 100 / denominator, 1)
        metrics[k + "_score"] = value
        metrics[k] = band(value)
    return metrics


def calculate(gaps, g, m):
    terms = [points(d, w, s) for d, w, s in zip(gaps, WEIGHTS, SPREADS, strict=True)]
    answer = combine(round(sum(terms), 1), g, m)
    answer.update(third=position(g, m), persistence=position(gaps[0], gaps[2]), neutral="neutral")
    return answer, terms


def check(candidate, expected):
    for k, v in expected.items():
        if isinstance(v, str):
            assert candidate[k] == v, (k, candidate[k], v)
        else:
            same(candidate[k], float(v), "1e-9")


def usd(row):
    fields = (
        "previous_sales previous_earnings sales profit ocf outlay debt assets liabilities "
        "q_prior q_sales q_net"
    )
    s0, e0, s, e, op, investment, debt, ca, cl, q0, q, n = (Q(row[f]) for f in fields.split())
    assert min(s0, e0, s, cl, q0, q) > 0 and min(ca, debt) >= 0
    return (
        100 * (s / s0 - 1),
        100 * (e / e0 - 1),
        100 * e / s,
        100 * (op - abs(investment)) / s,
        -100 * debt / s,
        ca / cl,
        100 * (e / s - e0 / s0),
        100 * (q / q0 - 1),
        100 * n / q,
    )


def synthetic():
    assert [band(x) for x in (0, 34.9, 35, 64.9, 65, 100)] == [
        "negative",
        "negative",
        "neutral",
        "neutral",
        "positive",
        "positive",
    ]
    check(
        combine(28.8, 10, 4),
        {
            "v6_score": 64,
            "growth_score": 66.3,
            "margin_score": 63.3,
            "both_score": 65.4,
            "growth_points": 9,
            "margin_points": 6,
        },
    )
    assert all(combine(22.5, 0, 0)[m + "_score"] == 50 for m in SCORED)
    print("Control seal", stamp(HERE, "controls"))
    peers = rows("simulation-peers")
    assert len({r["cik"] for r in peers}) == len(peers) >= 2
    center = tuple(map(median, zip(*map(usd, peers))))
    test, result = rows("simulations"), rows("simulation-results")
    unique, v6_changes, third_changes, edges = set(), 0, 0, 0
    for i, (r, out) in enumerate(zip(test, result, strict=True), 1):
        assert str(i) == r["case"] == out["case"] and out["passed"] == "True"
        case = usd(r)
        unique.add(case)
        delta = [x - c for x, c in zip(case, center, strict=True)]
        expected, terms = calculate(delta[:7], *delta[7:])
        check(out, expected)
        assert list(map(Q, out["annual_parts"].split())) == terms
        check(r, {"expected_" + k: v for k, v in expected.items() if k != "neutral"})
        v6_changes += expected["both"] != expected["v6"]
        third_changes += expected["both"] != expected["third"]
        edges += abs(delta[-2]) == 1 or abs(delta[-1]) * 2 == 1
    assert len(unique) == len(test) >= 1000
    print(
        len(unique),
        "distinct controlled cases,",
        edges,
        "direction boundaries, both changes",
        v6_changes,
        "against v6,",
        third_changes,
        "against Q3",
    )


def estimates():
    quarterlies(ledgers())
    historical, pending, annual, periods, _ = calls()
    for folder, name, _, _ in PANELS.values():
        for report in inputs(folder / f"{name}-baseline.jsonl.gz"):
            key = (2026, report["cik"])
            if key in pending:
                assert pending[key]["accession"] == report["accession"]
                annual[key] = data({"roster_end": report["end"], **report})
    estimates = {}
    for key, r in (historical | pending).items():
        if r["unavailable"]:
            assert key[0] == 2026 and not r["third"]
            continue
        members = [(key[0], cik) for cik in ids(r)]
        group = [annual[k] for k in members]
        gaps = [spread(group, dim) for dim in DIMS]
        q, g, m = direction([periods[k]["third"] for k in members])
        nine, ng, nm = direction([periods[k]["nine"] for k in members])
        answer, parts = calculate(gaps, g, m)
        assert answer["v6_score"] == float(r["score"])
        assert answer["v6"] == r["v6"] and answer["persistence"] == r["persistence"]
        assert q == answer["third"] == r["third"] and nine == r["nine"]
        answer.update(nine=nine, third_growth=g, third_margin=m, nine_growth=ng, nine_margin=nm)
        estimates[key] = answer, parts
    assert len(historical) == 1680 and len(estimates) - len(historical) == 29 + 31
    print("Complete historical and future forecasts", len(estimates))
    for phase in ("early", "final", "open"):
        subset = [
            a
            for (year, k), (a, _) in estimates.items()
            if phase == ("early" if year < 2020 else "final" if year < 2026 else "open")
        ]
        print(
            phase,
            len(subset),
            "both",
            dict(Counter(r["both"] for r in subset)),
            "switches vs v6",
            sum(r["both"] != r["v6"] for r in subset),
        )
    return historical, pending, estimates


def forecasts():
    assert stamp(HERE, "controls") < stamp(HERE, "method") < stamp(HERE, "forecasts")
    historical, pending, expected = estimates()
    locked = series(rows("predictions"))
    assert historical.keys() == locked.keys()
    for panel, n in (("original", 29), ("screened", 31)):
        originals = records(SEVEN / ("q2-" + panel + ".csv"))
        current = rows("q1-" + panel)
        assert len(current) == n
        assert panel in PANELS
        for prev, r, next_q, fy in zip(
            originals, current, rows("q2-" + panel), rows("annual-" + panel), strict=True
        ):
            assert r["panel"] == panel and r["status"] == "pending"
            assert next_q == dict(r, start="01/04/2027", end="30/06/2027", by="30/09/2027")
            assert fy == dict(r, start="01/01/2026", end="31/12/2026", by="06/03/2028")
            assert prev["baseline"] == r["accession"]
            assert all(next_q[k] == prev[k] for k in prev if k != "baseline")
        locked.update(series(current))
    assert expected.keys() == locked.keys()
    old = historical | pending
    for (y, k), r in locked.items():
        baseline = old[y, k]
        assert not {"actual", "grade", "outcome"}.intersection(r)
        assert r["annual_accessions"].split() == [old[y, h]["accession"] for h in ids(r)]
        for field in baseline.keys() & r.keys() - {"growth", "margin"}:
            assert r[field] == baseline[field], (y, k, field)
        assert (r["start"], r["end"], r["by"]) == (f"01/01/{y + 1}", f"31/03/{y + 1}", f"30/06/{y + 1}")
        metrics, parts = expected[y, k]
        check(r, metrics)
        assert list(map(float, r["annual_parts"].split())) == parts
    print("Sealed historical and pending results match independently calculated forecasts")


if __name__ == "__main__":
    synthetic()
    forecasts()
