"""Separate decimal oracle, then execution of the sealed raw data through v6."""

import sys
from decimal import Decimal as D
from itertools import product

from method import filtered, opposed, overlap
from sample import HERE, rows
from records import digest, save
from forecast import hypotheses, member, save_rows
from engine import forecast
from evidence import origin
from simulate import mock_report


def raw(sales, margin, ocf, capex, debt, assets):
    def dollars(percent):
        return D(str(percent)) * sales / 100
    return dict(sales=sales, income=dollars(margin), ocf=dollars(ocf),
                capex=dollars(capex), debt=dollars(debt), assets=assets, liabilities=1000)


def expected(r):
    # Peer medians: growth 0%, earnings growth 0%, margin 10%, FCF margin 10%,
    # debt/sales 30%, current ratio 1.2, change 0. All previous sales/profit 10,000/1,000.
    s, profit, cash, capex, debt, a, b = map(D, r.values())
    g = s/100-100
    m = 100*profit/s-10
    f = 100*(cash-abs(capex))/s-10
    components = [(6+g*3/10, 12), (5+(profit/10-100)/6, 10), (5+m/4, 10),
                  (D('2.5')+f/6, 5), (1+(30-100*debt/s)/30, 2),
                  (D('0.5')+(a/b-D('1.2'))*5/8, 1), (D('2.5')+m/2, 5)]
    points = sum(round(min(D(w), max(D(0), x)), 1) for x, w in components)
    score = round(points*100/45, 1)
    v6 = "positive" if score >= 65 else "negative" if score < 35 else "neutral"
    repeat = "positive" if g > 1 and m > D('.5') else "negative" if g < -1 and m < D('-.5') else "neutral"
    conflict = (repeat == "positive" and f < 0) or (repeat == "negative" and f > 0)
    return dict(expected_score=score, expected_v6=v6, expected_persistence=repeat, cash_gap_pp=f,
                expected_cash_persistence="neutral" if conflict else repeat)


def freeze():
    peers = [raw(9800, 8, 12, 6, 15, 400), raw(10000, 10, 15, 5, 30, 1200),
             raw(10200, 12, 18, 4, 45, 2000)]
    save_rows(HERE / "simulation-peers.csv", [dict(cik=str(i), **p) for i, p in enumerate(peers, 2)])
    examples = []
    grid = product([8000, 9800, 9900, 10000, 10100, 10200, 12000], [0, 8, 9.5, 10, 10.5, 12, 20],
                   [-5, 10, 15, 20, 30], [0, 5, -10], [0, 60], [400, 2000])
    for i, values in enumerate(grid, 1):
        case = raw(*values)
        examples.append(dict(case=i, **case, **expected(case)))
    save_rows(HERE / "simulations.csv", examples)
    names = ["grid.py", "method.py", "simulations.csv", "simulation-peers.csv", "../cycle-2/simulate.py"]
    save(HERE / "controls.sha256", "".join(f"{digest(HERE/n)}  {n}\n" for n in names).encode())


def boundaries():
    for p, sign in [("positive", 1), ("negative", -1)]:
        for diff in (0, 1e-11, 1e-10, 1.01e-10, 1):
            assert filtered(p, -sign*diff) == (p if diff <= 1e-10 else "neutral")
            assert filtered(p, sign*diff) == p
            assert filtered("neutral", diff) == "neutral"
        for gap in (None, False, float("nan"), -float("inf")):
            assert filtered(p, gap) is None
        assert opposed(p, "neutral") == p
    assert opposed("positive", "negative") == opposed("negative", "positive") == "neutral"
    one = dict(fiscal_date="2020-12-31", revenue=20, net_income=2, operating_cash_flow=3)
    assert overlap({"A": one, "B": one}) == {"A": "A B", "B": "A B"}
    for k in one:
        assert not overlap({"A": one, "B": dict(one, **{k: None})})
    assert not overlap({"A": one, "B": dict(one, operating_cash_flow=4)})


def run():
    for line in (HERE / "controls.sha256").read_text().splitlines():
        expected_hash, name = line.split("  ")
        assert expected_hash == digest(HERE / name)
    boundaries()
    reports = {r["cik"]: mock_report(r["cik"], r) for r in rows(HERE / "simulation-peers.csv")}
    peers = list(reports)
    results, seen = [], set()
    for r in rows(HERE / "simulations.csv"):
        seen.add(tuple(list(r.values())[1:8]))
        reports["1"] = mock_report("1", r)
        base = forecast(reports, "1", peers, origin(2020))
        calls = hypotheses(base["direction"], [member(reports[k]) for k in ("1", *peers)], 2020, "3559")
        observed = dict(score=base["score"], v6=calls["v6"], persistence=calls["persistence"],
                        cash_persistence=filtered(calls["persistence"], calls["cash_spread"]))
        assert abs(float(r["cash_gap_pp"]) - calls["cash_spread"]) < 1e-10
        for key, value in observed.items():
            expect = r["expected_"+key]
            assert (float(expect) if key == "score" else expect) == value, (r, observed)
        results.append(dict(case=r["case"], **observed, passed=True))
    assert len(results) == len(seen) == 2940
    for field in raw(10000, 10, 15, 5, 30, 1200):
        reports["1"] = mock_report("1", {**raw(10000, 10, 15, 5, 30, 1200), field: None})
        assert forecast(reports, "1", peers, origin(2020))["score"] is None
    save_rows(HERE / "simulation-results.csv", results)
    print(len(results), "distinct raw profiles passed")


if __name__ == "__main__":
    freeze() if sys.argv[1:] == ["freeze"] else run()
