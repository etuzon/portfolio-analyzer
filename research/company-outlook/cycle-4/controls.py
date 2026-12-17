"""Freeze the raw USD grid and Decimal expectations before calling the application."""
from decimal import Decimal as D
from itertools import product
from statistics import median
import sys

from predictions import ADDITIONAL, SALES, choose, sales
from records import entries, origin, seal, verify, write
from engine import direction, forecast
from forecast import member
from simulate import amounts, mock_report

# Every company's prior revenue is 10,000 and prior income is 1,000.
PEERS = {"2": (8000,-6,4,15,"0.4"), "3": (9000,2,7,30,"1.2"), "4": (10000,10,10,30,"1.2"),
         "5": (11000,18,13,45,"2"), "6": (12000,26,16,45,"2")}
WEIGHTS = [(12,20), (10,30), (10,20), (5,15), (2,-30), (1,"0.8"), (5,5)]


def measures(row):
    revenue, profit, cash, capex, debt, assets, liabilities = map(D, row.values())
    margin = 100 * profit / revenue
    return (revenue/100-100, profit/10-100, margin, 100*(cash-abs(capex))/revenue,
            100*debt/revenue, assets/liabilities, margin-10)


def expected(target, peers, by_margin):
    values = measures(target)
    def order(k):
        ratio = D(peers[k]["sales"]) / target["sales"]
        gap = abs(measures(peers[k])[2] - values[2])
        return gap if by_margin else 0, max(ratio, 1/ratio), k
    group = sorted(peers, key=order)[:3]
    center = [median(column) for column in zip(*(measures(peers[k]) for k in group))]
    points = []
    for v, mid, (w, spread) in zip(values, center, WEIGHTS, strict=True):
        x = (1 + (v-mid)/D(spread))*w/2
        points.append(round(max(D(0), min(D(w), x)), 1))
    score = round(sum(points)*100/45, 1)
    label = "negative" if score < 35 else "positive" if score >= 65 else "neutral"
    return " ".join(group), score, label


def freeze():
    peers = {k: amounts(*args) for k,args in PEERS.items()}
    write("simulation-peers.csv", (dict(cik=k, **r) for k,r in peers.items()))
    examples = []
    for args in product(range(7500,12501,1000), [-8,0,8,10,16,24,32], [-5,4,10,16,25],
                        [0,30,60], ["0.4","1.2","2"]):
        raw = amounts(*args)
        if args[3] == 30:
            raw["capex"] *= -1
        group, score, label = expected(raw, peers, False)
        other, alternative, prediction = expected(raw, peers, True)
        examples.append(dict(**raw, peers=group, expected_score=score, expected_v6=label,
                             other_group=other, expected_other_score=alternative, expected_margin_peers=prediction))
    write("simulations.csv", examples)
    seal("controls.sha256", ["controls.py", "simulation-peers.csv", "simulations.csv", "../cycle-2/simulate.py"])


def boundaries():
    ends = ["2019-12-31","2018-12-31"]
    starts = ["2019-01-01","2018-01-01"]
    data = dict(reports=[dict(period_start=s, fiscal_date=e, revenue=120) for s,e in zip(starts,ends)])
    facts = [[SALES[0],s,e,120] for s,e in zip(starts,ends)]
    def check(extra, problem, base=facts):
        assert sales({"facts":base + extra}, data)[0] == problem
    check([], "")
    check([[SALES[1],starts[0],ends[0],120]], "")
    check([[SALES[1],starts[0],ends[0],119]], "conflicting_sales")
    check([[ADDITIONAL,starts[1],ends[1],121]], "conflicting_sales")
    check([[SALES[1],starts[0],ends[0],120]], "no_shared_sales_tag", facts[1:])
    for tag in ["InvestmentIncomeNet", "GrossInvestmentIncomeOperating", ADDITIONAL]:
        check([[tag, starts[0], ends[0], 120]], "unsupported_sales", facts[1:])
    check([[SALES[0],"2019-02-01",ends[0],120]], "unsupported_sales", facts[1:])
    for sign, label in [(1,"positive"),(-1,"negative")]:
        zero = dict(revenue_growth_percent=0, net_margin_percent=0)
        for delta in [0, 1e-11, 1e-8]:
            target = dict(revenue_growth_percent=sign*(1+delta), net_margin_percent=sign*(.5+delta))
            assert direction([target, zero, zero]) == (label if delta > 1e-10 else "neutral")
    reports = {k: mock_report(k, amounts(*args)) for k,args in PEERS.items()}
    raw = amounts(*PEERS["4"])
    for key in raw:
        reports["1"] = mock_report("1", dict(raw, **{key:None}))
        assert forecast(reports, "1", ["2","3"], origin(2020))["score"] is None


def run():
    verify("controls.sha256")
    boundaries()
    reports = {r["cik"]:mock_report(r["cik"],r) for r in entries("simulation-peers.csv")}
    companies = {k:member(r) for k,r in reports.items()}
    tested, seen = [], set()
    for i, row in enumerate(entries("simulations.csv"), 1):
        seen.add(tuple(list(row.values())[:7]))
        reports["1"] = mock_report("1", row)
        companies["1"] = member(reports["1"])
        result = dict(case=i)
        for flag, name, key, model in [(False,"peers","score","v6"),(True,"other_group","other_score","margin_peers")]:
            group = choose("1", list(PEERS), companies, flag)
            assert set(group) == set(row[name].split()), (i, group, row[name])
            value = forecast(reports, "1", group, origin(2020))
            result[key], result[model] = value["score"], value["direction"]
            assert result[key] == float(row["expected_"+key]), (i, row, result)
            assert result[model] == row["expected_"+model]
        tested.append(dict(**result, passed=True))
    assert len(tested) == len(seen) == 1890
    write("simulation-results.csv", tested)
    print(len(tested), "distinct statements passed for both methods")


if __name__ == "__main__":
    freeze() if sys.argv[1:] == ["freeze"] else run()
