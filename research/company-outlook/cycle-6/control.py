"""Freeze a raw USD grid with independent decimal expectations before testing v6."""
from decimal import Decimal as D
from itertools import product
import sys
from universe6 import HERE, rows
from rule import PRIMARY, confirm, duplicates
import records as store
from forecast import member, hypotheses
from engine import forecast, main
from evidence import origin


def raw(sales, current, prior, cash, debt, assets):
    def amount(pct):
        return D(str(pct))*sales/100
    return dict(previous_sales=10000, previous_earnings=100*prior, sales=sales, profit=amount(current),
                ocf=amount(cash+5), outlay=amount(-5), debt=amount(debt), assets=assets, liabilities=1000)


def expected(r):
    # Peers have median 0 growth, 10% profit and cash margins, 30% debt/sales,
    # 1.2 current ratio, zero earnings growth and zero change in net margin.
    s0, n0, s, n, ocf, outlay, debt, assets, due = map(D, r.values())
    growth, income = 100*(s-s0)/s0, 100*(n-n0)/n0
    margin, cash = 100*n/s, 100*(ocf-abs(outlay))/s
    gap = margin - 100*n0/s0
    parts = [(6+growth*3/10,12), (5+income/6,10), (5+(margin-10)/4,10),
             (D('2.5')+(cash-10)/6,5), (1+(30-100*debt/s)/30,2),
             (D('.5')+(assets/due-D('1.2'))*5/8,1), (D('2.5')+gap/2,5)]
    pts = sum(round(min(D(w), max(D('0'), p)),1) for p,w in parts)
    score = round(100*pts/45,1)
    positive = growth > 1 and margin > D('10.5')
    negative = growth < -1 and margin < D('9.5')
    repeat = 'positive' if positive else 'negative' if negative else 'neutral'
    return dict(expected_score=score,
                expected_v6="positive" if score >= 65 else "negative" if score < 35 else "neutral",
                expected_persistence=repeat, gap_pp=gap,
                expected_change_persistence="neutral" if (positive and gap < 0) or (negative and gap > 0) else repeat)


def freeze():
    peers = [raw(9800,8,10,6,15,400), raw(10000,10,10,10,30,1200), raw(10200,12,10,14,45,2000)]
    examples = []
    for i, values in enumerate(product([8000,9800,9900,10000,10100,10200,12000],
                                       [0,8,9.5,10,10.5,12,20], [5,10,15,20,25],
                                       [-5,10,25], [0,30,60], [400,2000]),1):
        r = raw(*values)
        examples.append(dict(case=i,**r,**expected(r)))
    store.write("simulation-peers.csv", [dict(cik=str(k),**v) for k,v in enumerate(peers,2)])
    store.write("simulations.csv",examples)
    store.seal("controls.sha256",["control.py","rule.py","simulations.csv","simulation-peers.csv"])
    print("Sealed",len(examples),"profiles",store.stamp("controls","controls.sha256"))


def statement(k,r):
    reports = [dict(fiscalDateEnding="2018-12-31",filingDate="2019-02-15",reportedCurrency="USD",
                    totalRevenue=r["previous_sales"],netIncome=r["previous_earnings"]),
               dict(fiscalDateEnding="2019-12-31",filingDate="2020-02-15",reportedCurrency="USD",
                    totalRevenue=r["sales"],netIncome=r["profit"],operatingCashFlow=r["ocf"],
                    capitalExpenditures=r["outlay"],longTermDebt=r["debt"],
                    totalCurrentAssets=r["assets"],totalCurrentLiabilities=r["liabilities"])]
    rr = main._annual_report_rows(dict(income_statement=dict(annualReports=reports)),6,origin(2020))
    return dict(symbol=k,profile=dict(cik=k,sic="3559",industry="SIC 3559"),reports=rr,latest=rr[0])


def run():
    store.recorded("controls","controls.sha256")
    profiles, results = set(), []
    members = {r["cik"]:statement(r["cik"],r) for r in store.entries("simulation-peers.csv")}
    peers = list(members)
    for r in store.entries("simulations.csv"):
        members["1"] = statement("1",r)
        base = forecast(members,"1",peers,origin(2020))
        cols = [member(members[k]) for k in ("1",*peers)]
        profiles.add(tuple(cols[0][key] for key in ("revenue_growth_percent","net_income_growth_percent",
                     "net_margin_percent","free_cash_flow_margin_percent","debt_to_revenue_percent",
                     "current_ratio","net_margin_change_percent")))
        c = hypotheses(base["direction"],cols,2020,"3559")
        assert abs(float(r["gap_pp"])-c["change_spread"]) <= 1e-10
        observed = dict(score=base["score"],v6=c["v6"],persistence=c["persistence"],
                        change_persistence=confirm(c["persistence"],c["change_spread"]))
        for key,value in observed.items():
            e = r["expected_"+key]
            assert value == (float(e) if key=="score" else e),(r,observed)
        results.append(dict(case=r["case"],**observed,passed=True))
    assert len(results)==len(profiles)==4410
    sample = raw(11000,12,15,10,30,1200)
    for field in sample:
        members["1"] = statement("1",dict(sample,**{field:None}))
        assert forecast(members,"1",peers,origin(2020))["score"] is None
    for d,sign in [("positive",1),("negative",-1)]:
        for v in (0,1e-11,1e-10,1.01e-10,1):
            assert confirm(d,-sign*v) == (d if v<=1e-10 else "neutral")
            assert confirm(d,sign*v) == d and confirm("neutral",v)=="neutral"
        for v in (None,True,float("inf"),float("nan")):
            assert confirm(d,v) is None
    ref = dict(fiscal_date="2020-06-30",revenue=80,net_income=9)
    assert duplicates({"a":ref,"b":dict(ref,net_income=11)}) == {"a":"a b","b":"a b"}
    for v in (None,0,90):
        assert not duplicates({"a":ref,"b":dict(ref,revenue=v)})
    store.write("simulation-results.csv",results)
    print(len(profiles),"passed",sum(r[PRIMARY]!=r["persistence"] for r in results),"conflicts")


if __name__ == "__main__":
    store.HERE = HERE
    freeze() if sys.argv[1:]==["freeze"] else run()
