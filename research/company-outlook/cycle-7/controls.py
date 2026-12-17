"""Seal independent expectations from synthetic USD statements, then exercise the actual rule."""
from decimal import Decimal as D
from itertools import product
import sys
from population import HERE, store
from periods import amounts, compare, fourth, SALES
import control as old
from engine import forecast, direction
from forecast import member
from evidence import origin

store.HERE = HERE
ANNUAL = [(9000, 6, 10, 0, 60, 400), (10000, 10, 10, 10, 30, 1200),
          (11000, 14, 10, 20, 0, 2000)]


def expected(g, m):
    if g > 1 and m > 10.5:
        return "positive"
    if g < -1 and m < 9.5:
        return "negative"
    return "neutral"


def flows(key, sales, growth, margin):
    now = D(sales) * (100 + D(growth)) / 100
    return {key+"_prior": sales, key+"_sales": now, key+"_net": now * D(margin) / 100}


def freeze():
    grid = product([-20,-2,-1,0,1,2,20], [-2,8,9.5,10,10.5,12,22],
                   [-15,-1,0,1,15], [-4,9.5,10,10.5,24], range(len(ANNUAL)))
    profiles = []
    for n, (g, m, h, p, j) in enumerate(grid, 1):
        base = old.raw(*ANNUAL[j])
        oracle = old.expected(base)
        profiles.append(dict(case=n, **base, **flows("nine",3000,g,m), **flows("third",1000,h,p),
                             expected_score=oracle["expected_score"], expected_v6=oracle["expected_v6"],
                             expected_persistence=oracle["expected_persistence"],
                             expected_nine=expected(g,m), expected_third=expected(h,p)))
    peers = [dict(cik=i, **old.raw(*v), **flows("nine", s*3, g, m), **flows("third", s, g, m))
             for i, (v,s,g,m) in enumerate(zip([(9800,8,10,6,15,400), (10000,10,10,10,30,1200),
                                               (10200,12,10,14,45,2000)],
                                              [500,900,1250], [-5,0,5], [7,10,13]), 2)]
    store.write("simulations.csv", profiles)
    store.write("simulation-peers.csv", peers)
    store.seal("controls.sha256", ["controls.py", "periods.py", "../cycle-6/control.py",
                                  "simulations.csv", "simulation-peers.csv"])
    print(len(profiles), store.stamp("controls", "controls.sha256"))


def interim(r):
    facts = []
    for key, month in (("nine","01"), ("third","07")):
        facts.extend([[SALES[0], f"2020-{month}-01", "2020-09-30", float(r[key+"_sales"])],
                      [SALES[0], f"2019-{month}-01", "2019-09-30", float(r[key+"_prior"])],
                      ["NetIncomeLoss", f"2020-{month}-01", "2020-09-30", float(r[key+"_net"])]])
    return dict(fiscal_year=2020, accession="synthetic", facts=facts)


def test():
    store.recorded("controls", "controls.sha256")
    peers = list(store.entries("simulation-peers.csv"))
    annual = {r["cik"]:old.statement(r["cik"],r) for r in peers}
    ids = list(annual)
    prior = {p: [amounts(interim(r), p) for r in peers] for p in ("nine","third")}
    passed, unique = [], set()
    for row in store.entries("simulations.csv"):
        unique.add(tuple(v for k, v in row.items() if not k.startswith("expected_") and k != "case"))
        annual["1"] = old.statement("1",row)
        live = forecast(annual, "1", ids, origin(2020))
        result = dict(score=live["score"], v6=live["direction"],
                      persistence=direction([member(annual[k]) for k in ["1", *ids]]))
        for p, group in prior.items():
            result[p] = compare([amounts(interim(row), p), *group])[0]
        for key, value in result.items():
            expected_value = row["expected_"+key]
            assert value == (float(expected_value) if key=="score" else expected_value), (row,result)
        passed.append(dict(case=row["case"], **result, passed=True))
    assert len(unique)==len(passed)==3675
    sample = interim(peers[0])
    for i in range(6):
        bad = [v[:] for v in sample["facts"]]
        for value in (None, True, float("inf"), float("nan")):
            bad[i][-1] = value
            assert isinstance(amounts(dict(sample, facts=bad), "nine" if i<3 else "third"), str)
    for v in (None, 0, -1):
        bad = [v[:] for v in sample["facts"]]
        bad[0][-1] = v
        assert isinstance(amounts(dict(sample, facts=bad), "nine"), str)
    conflict = [*sample["facts"], [store.ADDITIONAL, "2020-01-01", "2020-09-30", 5]]
    assert isinstance(amounts(dict(sample,facts=conflict),"nine"),str)
    assert compare([*prior["nine"][:2], "no_original"]) is None
    annual["1"] = old.statement("1",dict(row, debt=None))
    assert forecast(annual,"1",ids,origin(2020))["score"] is None
    fy = dict(sample, facts=[[t,s,e.replace("09-30","12-31"),v] for t,s,e,v in sample["facts"]])
    assert fourth(fy,sample,1500) == "nonpositive_residual"
    assert fourth(fy,sample,1200) == "annual_recast"
    store.write("simulation-results.csv",passed)
    print(len(passed), "passed,",sum(r["nine"]!=r["third"] for r in passed),"quarter disagreements")


if __name__=="__main__":
    freeze() if sys.argv[1:]==["freeze"] else test()
