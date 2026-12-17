"""Distinct controlled USD statements. Compute the decimal oracle before invoking v6."""
from itertools import product
import sys
from panel import entries, write, seal, verify
from simulate import PEER, amounts, mock_report, oracle
from calls import alternatives, stress
from engine import forecast
from forecast import member, origin, confirm


def freeze():
    rows = []
    for values in product([7000,8500,10000,11500,13000], [-2,4,10,16,22], [-8,-2,4,10,16,22,28],
                          [15,30,60], ["0.4","1.2","2"]):
        inputs = amounts(*values)
        expected = oracle(inputs)
        v6 = expected["expected_v6"]
        fcf = inputs["ocf"] - inputs["capex"]
        above = 10 * fcf > inputs["sales"]
        below = 10 * fcf < inputs["sales"]
        cash = v6 if (above and v6 == "positive") or (below and v6 == "negative") else "neutral"
        test = "neutral" if v6 == "positive" and fcf < 1000 else v6
        if inputs["debt"] * 100 == 30 * inputs["sales"]:
            inputs["capex"] *= -1  # same outflow, other presentation
        rows.append(dict(**inputs, **expected, expected_cash=cash, expected_current_debt=test))
    write("simulations.csv", rows)
    seal("controls.sha256", ["controls.py", "../cycle-2/simulate.py", "simulations.csv"])


def run():
    verify("controls.sha256")
    peers = ["2", "3"]
    reports = {k: mock_report(k, amounts(*PEER)) for k in peers}
    inputs = list(entries("simulations.csv"))
    assert len({tuple(list(r.values())[:7]) for r in inputs}) == len(inputs) == 1575
    results = []
    for i, case in enumerate(inputs, 1):
        reports["1"] = mock_report("1", case)
        result = forecast(reports, "1", peers, origin(2020))
        source = dict(year=2020, sic="3559", end="2019-12-31",
                      facts=[["LongTermDebtCurrent", None, "2019-12-31", 1000]])
        companies = [member(reports[k]) for k in ["1", *peers]]
        variants = alternatives(result["direction"], companies, source)
        actual = dict(score=result["score"], **{k: variants[k] for k in ("v6", "margin", "cash", "current_debt")})
        assert all(str(v) == case["expected_" + k] for k, v in actual.items()), (i, case, actual)
        results.append(dict(case=i, **actual, passed=True))
    for key in ("debt", "sales", "income", "ocf", "capex", "assets", "liabilities"):
        reports["1"] = mock_report("1", {**amounts(*PEER), key:None})
        assert forecast(reports, "1", peers, origin(2020))["score"] is None
    for sign, label in ((1, "positive"), (-1, "negative")):
        for difference in (-1, 0, 1e-11, 1e-10, 1.01e-10, 1):
            assert confirm(label, sign*difference, 0) == (label if difference > 1e-10 else "neutral")
        assert confirm(label, None, 0) is None
    for value, denom in [(1,None), (None,1), (1,0), (1,-1)]:
        assert stress("positive", value, denom) == (None, None)
    assert stress("positive", 10, 10) == (1, "positive")
    assert stress("positive", -2, 10) == (-.2, "neutral")
    assert stress("negative", -2, 10) == (-.2, "negative")
    write("simulation-results.csv", results)
    print(len(results), "controlled statements plus missing, stress and equality checks passed")


if __name__ == "__main__":
    freeze() if sys.argv[1] == "freeze" else run()
