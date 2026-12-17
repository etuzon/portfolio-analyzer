"""Exact expected correct count for changing the same number of calls at random."""

from collections import defaultdict
from fractions import Fraction


def expected_hits(n, base, neutral, changes):
    return base + Fraction(changes * (neutral - base), n)


def selection(rows, industry=False):
    assert expected_hits(10, 4, 5, 2) == Fraction(21, 5)
    cells = defaultdict(list)
    for r in rows:
        assert r["cash"] in ("neutral", r["v6"])
        if r["v6"] != "neutral":
            cells[r["year"], r["v6"], r["sic"] if industry else ""].append(r)
    base = sum(r["v6"] == r["actual"] for r in rows)
    cash = sum(r["cash"] == r["actual"] for r in rows)
    reference = Fraction(base)
    changed = variable = variable_changes = 0
    for group in cells.values():
        n = len(group)
        k = sum(r["cash"] == "neutral" for r in group)
        b = sum(r["v6"] == r["actual"] for r in group)
        z = sum(r["actual"] == "neutral" for r in group)
        reference += expected_hits(n, b, z, k) - b
        changed += k
        if 0 < k < n:
            variable += 1
            variable_changes += k
    return dict(
        cells="year × direction × SIC" if industry else "year × direction",
        n=len(rows), directional_cells=len(cells), mixed_cells=variable, changes=changed,
        changes_in_mixed_cells=variable_changes, v6=base, cash=cash,
        expected_hits=round(float(reference), 6),
        cash_minus_expected_pp=round(float((cash - reference) * 100 / len(rows)), 6),
    )
