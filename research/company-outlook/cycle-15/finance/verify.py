"""Secondary financial check of illustrative inputs, reported ratios and synthetic contrasts."""
from decimal import Decimal as D
import json

from audit import HERE, read


def check():
    folder = HERE.parent
    inputs = read(folder / "israel_inputs.csv")
    cases = json.loads((folder / "investors.json").read_text())
    for locale in ("en", "he"):
        days = next(r[locale]["test"] for r in cases if "15.31" in r[locale]["test"])
        assert "119" in days and "124" in days

    data = {(r["company"], r["period"], r["field"]): D(r["value"]) for r in inputs}
    assert data["Ham-Let", "2018", "finished_days"] == 119
    assert data["Ham-Let", "2019", "finished_days"] == 124
    for y, values in [("2018", [19859, 12989, 40030]), ("2019", [21587, 13462, 46159])]:
        assert [data["Ham-Let", y, k] for k in ("raw", "wip", "finished")] == values
        assert sum(values) == data["Ham-Let", y, "total_stock"]
    expected = {
        ("Ham-Let", "2018", "op_profit_to_annual_sales"): 100*D(17872)/182423,
        ("Ham-Let", "2019", "op_profit_to_annual_sales"): 100*D(7767)/187804,
        ("Ham-Let", "2019 vs 2018", "sales_change"): 100*D(187804-182423)/182423,
        ("Ham-Let", "2019 vs 2018", "finished_change"): 100*D(46159-40030)/40030,
        ("Ham-Let", "2019 vs 2018", "op_cash_change"): D(14713-3338)/1000,
        ("Ham-Let", "2019 vs 2018", "finance_expense_change"): D(6595-3770)/1000,
        ("Gilat", "2015", "op_profit_before_restructuring_only"): D(1508-43701)/1000,
        ("Ormat Technologies", "2017 vs 2016", "electricity_gp_change"): D("41.9") - D("40.0"),
        ("Ormat Technologies", "2017 vs 2016", "product_gp_change"): D("32.2") - D("42.5"),
        ("Ormat Technologies", "2017 vs 2016", "group_gp_change"): D("38.7") - D("40.9"),
        ("Ormat Technologies", "26/02/2018 vs 27/02/2017", "reported_backlog_change_unequal_dates"): D(243-251),
        ("ISCAR group", "05/07/2006", "implied_equity_at_same_terms"): D(4)/D(".8")
    }
    got = {(r["company"], r["period"], r["measure"]): D(r["value"])
           for r in read(folder / "israel_results.csv")}
    for key, value in expected.items():
        assert got[key] == value.quantize(D(".0001")), key
    cash = next(r for r in read(folder / "leases.csv") if r["metric"] == "op_cash")
    assert int(cash["ifrs16_effect"]) == 14713 - 11125
    assert int(cash["change_ex_ifrs16"]) == 11125 - 3338

    studies = read(folder / "simulations.csv")
    assert len(studies) == 105 and sum(int(s["trials"]) for s in studies) == 525000
    assert [abs(120-y)-abs(100-y) for y in [80, 140]] == [20, -20]
    assert D(".55")*20 - D(".45")*20 == 2
    for s in studies:
        assert D(s["worst_gain"]) <= D(s["full_gain"])
        if s["scenario"] == "selective":
            assert not s["design_positive"] and not s["design_and_3pp"]
            if s["true_gain"] == "0":
                factor = 20 if s["method"] == "eps" else D(100)*81/201
                expected_bias = D(".1")*factor/D(".8")
                assert abs(D(s["observed_gain"])-expected_bias) < D(".2")
        if s["scenario"] == "independent":
            assert s["full_gain"] == s["observed_gain"] == s["worst_gain"]
        if s["method"] == "q1" and s["design_and_3pp"]:
            assert D(s["design_positive"]) >= D(s["design_and_3pp"])
    print("Investor illustration and simulated benefit checks complete")


if __name__ == "__main__":
    check()
