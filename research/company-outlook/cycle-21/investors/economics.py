"""Offline reconstruction. No data requests and no interaction with any model or ledger."""
import argparse
import csv
import hashlib
import json
from datetime import datetime
from fractions import Fraction
from pathlib import Path

BASE = Path(__file__).resolve().parent


def rows(name):
    with (BASE / (name + ".csv")).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def table(name, rows):
    with (BASE / (name + ".csv")).open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows({k: round(v, 6) if isinstance(v, float) else v for k, v in row.items()} for row in rows)


def operations():
    data, result = {}, []
    for row in rows("results_inputs"):
        k = row["issuer"], row["period"]
        before_sales, before_gp, before_op, before_net, sales, gp, op, net = data[k] = [
            int(v) for v in list(row.values())[3:]
        ]
        base, current = Fraction(100 * before_op, before_sales), Fraction(100 * op, sales)
        decline = current - base < Fraction(-1, 2)
        # Exact, ordered accounting identity. Volume, prices and input costs
        # cannot be isolated with only consolidated sales and profits.
        sales_effect = Fraction((sales - before_sales) * before_op, before_sales)
        rate_effect = sales * (current - base) / 100
        assert sales_effect + rate_effect == op - before_op
        result.append(dict(
            issuer=k[0], period=k[1], sales_growth_pct=100*(sales/before_sales-1),
            gross_margin_pct=100*gp/sales, gross_margin_change_pp=100*(gp/sales-before_gp/before_sales),
            prior_op_margin_pct=float(base), op_margin_pct=float(current), op_margin_change_pp=float(current-base),
            worse_than_minus_half_pp=decline, serious=decline and before_op > 0 > op,
            gross_profit_change=gp-before_gp,
            residual_operating_effect=op-before_op-gp+before_gp,
            pretax_operating_change=op-before_op,
            sales_change_at_old_operating_margin=float(sales_effect),
            margin_change_on_current_sales=float(rate_effect),
            below_operating_effect=net-before_net-op+before_op, net_income_change=net-before_net,
            observed_op_change_per_sales_change_pct=100*(op-before_op)/(sales-before_sales),
            price_cut_to_zero_pct_fixed_units_costs=float(current) if current > 0 else None,
            volume_drop_pct_if_all_COGS_variable_and_other_costs_fixed=100*op/gp if op > 0 else None))
    for issuer in ("PCBT", "ELTK"):
        assert [sum(x) for x in zip(*(data[issuer, "2024Q"+str(i)] for i in (1,2,3)))] == data[issuer, "2024M9"]
        assert data[issuer,"2024FY"][4:] == data[issuer,"2025FY"][:4]
        diffs = [a-b-c for a,b,c in zip(data[issuer,"2024FY"][4:],data[issuer,"2024M9"][4:],data[issuer,"2025Q4"][:4])]
        # Preserve both published Eltek net figures. FY less 9M differs from Q4 by $1k.
        assert diffs == [0, 0, 0, -1 if issuer == "ELTK" else 0], diffs
    table("operations", result)
    cash = []
    for r in rows("cash_inputs"):
        cfo, ppe, intangible, leases = map(int, list(r.values())[3:])
        net = data.get((r["issuer"], r["period"]), [None])[-1]
        cash.append(dict(issuer=r["issuer"], period=r["period"], cash_before_capex=cfo-leases,
                         residual_after_investment=cfo-leases-ppe-intangible,
                         cfo_minus_net=cfo-net if net is not None else None))
    table("cash", cash)


def attribution():
    result = []
    for row in rows("prices_inputs"):
        def day(label):
            return datetime.strptime(row[label+"_date"], "%d/%m/%Y")
        assert day("immediate") < day("deferred") < day("pre") < day("ex") < day("paid") < day("exit")
        def price(k):
            return float(row[k])/int(row["divisor"])
        implied = price("pre_raw") - price("pre_adjusted")*price("ex_raw")/price("ex_adjusted")
        assert abs(implied-float(row["provider_dividend"])) < .000001
        for bps in [0, 10, 50]:
            f = bps/10000
            for source in ["issuer_dividend", "provider_dividend"]:
                d = float(row[source])
                def gain(entry):
                    return 100*((price("exit_close")*(1-f)+d)/(price(entry+"_open")*(1+f))-1)
                result.append(dict(issuer=row["issuer"], currency=row["ccy"], cost_bps_each_side=bps,
                                   distribution_basis=source, cash_per_share=d, implied_from_series=implied,
                                   immediate_pct=gain("immediate"), deferred_pct=gain("deferred"),
                                   deferred_minus_immediate_pp=gain("deferred")-gain("immediate")))
    table("returns", result)


def bridges():
    # USD thousands unless stated. Source identifiers resolve in sources.csv.
    output = []
    def add(source, name, unit, value):
        output.append(dict(source=source, measure=name, unit=unit, value=value))
    assert sum([12053576,10683800,11762624]) == 34500000
    assert -3594+1417+8+9719-5309-393+193-268 == 3801-2028
    assert sum([20584-20027,13991-6588,3403-1268]) == 37978-27883
    add("pcq24", "PCBT 9M24 excluding supplier credit increase", "USDk", 8986-4287-400-1115-10648)
    for source, period, assets, debt, k in [("pcq24","Q3 24",72864,44318,1.5),
                                            ("pc24","FY24",78946,48645,1.25),
                                            ("pc25","FY25",97460,62865,1)]:
        add(source,"PCBT "+period+" current ratio","x",assets/debt)
        add(source,"PCBT "+period+" current asset cushion at fixed liabilities","USDk",assets-k*debt)
        add(source,"PCBT "+period+" same at initial 1.5","USDk",assets-1.5*debt)
    add("pc25","PCBT 2025 assembly share of gross profit gain","%",100*(13991-6588)/(37978-27883))
    add("pc25","PCBT 2025 board gross margin change incl internal","pp",100*(20584/83399-20027/75140))
    add("pc25","PCBT customer B latest comparative growth","%",100*(20598/9853-1))
    add("pc24 pc25","PCBT rejected cross-report splice","%",100*(20598/16129-1))
    add("pc25","PCBT 2025 incremental delay stress","USDk",3801+18500-17190-8715)
    add("el25 el24","Eltek 2025 vs 2024 adding back estimated FX cost","pp",100*((2347+2200)/51790-4392/46527))
    add("r19 r25","Rekah initial","ILS/share",80000000/4134950)
    add("r19 r25","Rekah with adjustment","ILS/share",80000000/(4134950+1815317))
    add("r25","Rekah outside other income change","ILSk",(-7083+820)-(16366-22202))
    add("ibm13 ibm16","IBM repurchases 2012 to 2016","USDm",11995+13859+13679+4609+3502)
    for year, n, profit in [(2011,2182469838-1019287274,15855),(2016,2225116815-1279249412,11872)]:
        add("b11 ibm"+str(year)[2:],"IBM original block ownership "+str(year),"%",100*63905931/n)
        add("b11 ibm"+str(year)[2:],"IBM original block earnings "+str(year),"USDm",profit*63905931/n)
    for y, profit, shares in [(2018,59531,5000.109*4),(2019,55256,18595.651),(2020,57411,17528.214),(2021,94680,16864.919)]:
        add("a18 asplit" if y == 2018 else "a21", "Apple diluted EPS "+str(y),"USD",profit/shares)
    add("a21","Apple 2021 operating cash less investment","USDm",104038-11085)
    add("b20 b21","Apple mark change plus cash received 2021","%",100*((161155+785)/120424-1))
    add("b13","EFH implied basis from rounded amounts","USDm",259+837+873)
    add("efh","TCEH static gap before new cash","USDm",3809+42-1262)
    add("efh","Hedge spread illustration","USDm",146*(7.8-3.86))
    add("pc23 pc24","PCBT FY23 reclassified materials","USDk",72160-70013)
    assert 72160+1901 == 70013+4048
    for s,year,cap,usage in [("pc23",2023,17,.75),("pc24",2024,45,.65)]:
        add(s, "PCBT implied assembly placements "+str(year),"million/month",cap*usage)
    for s,y,start,period,sales in [("pc23 pc24",2024,62,7.1,75.196),
                                   ("pc24 pc25",2025,104,10,82.451)]:
        add(s,"PCBT scheduled sales vs prior full-year assembly sales "+str(y),"%",100*(start-period)/sales)
    add("pc25","PCBT volume drop with only direct materials variable","%",100*18066/(181632-89032))
    add("pc25","PCBT materials shock at steady volumes, other costs and prices","%",100*18066/89032)
    add("pc25","PCBT parallel +100bp on closing exposure","USDk",.01*17190)
    add("pc25","PCBT Q4 absolute profit distance to margin threshold","USDk",4087-48453*(3653/40900-.005))
    add("r25","Rekah 2024 cash residual excluding inventory release","ILSk",26541-8692-9-7538-14121)
    add("tgi","Tadir-Gan 2021 sales growth","%",100*(21918/17894-1))
    add("tgi","Tadir-Gan 2021 continuing loss before debt relief","USDk",-967-2299)
    add("tgi","Tadir-Gan 2021 continuing cash after equipment and leases","USDk",-284-1160-486)
    price = 161155/907.559761
    add("b21","Apple implied year-end 2021 price","USD", price)
    add("b21 a21","Apple price/preceding diluted EPS","x",price/(94680/16864.919))
    add("b21","Apple required cash for hypothetical 5% yield","USD/share",price*.05)
    add("a21","Apple 2021 cash less capex per diluted share","USD/share",(104038-11085)/16864.919)
    add("pc25", "PCBT 2025 replacement break-even after dividend", "USDk",7844-1844-5309)
    add("el25f", "Eltek 2025 replacement break-even after dividend", "USDk",1146-1276)
    add("pc25", "PCBT 2025 reported gross margin gain", "pp",100*(37978/181632-27883/152875))
    add("jnjq", "J&J 9M change in CFO holding payables and accruals contribution flat","USDm",17283-14928-2713+664)
    table("bridges", output)


def verify_sources():
    s = {r['source']: r for r in rows('sources')}
    for f in ['cash_inputs','prices_inputs','results_inputs','bridges']:
        for r in rows(f):
            for k,v in r.items():
                if k.endswith('source'):
                    assert all(i in s for i in v.split())
    for r in s.values():
        if r['date']:
            datetime.strptime(r['date'], "%d/%m/%Y")
        assert r['url'].startswith('https://')
        assert len(r['raw_sha256']) in (0,64)
    cases=json.loads((BASE/'cards.json').read_text(encoding='utf-8'))
    assert len(cases)==len({c['id'] for c in cases})
    for c in cases:
        assert len(c['en'].splitlines())==len(c['he'].splitlines())>=3
        for src in c['sources']:
            assert any(all(src[k]==r[k] for k in src) for r in s.values())


def check_raw_prices(directory):
    """Check externally saved responses by their source keys. Never fetch data."""
    records = []
    sources = {r["source"]:r for r in rows("sources")}
    def iso(day):
        return datetime.strptime(day, "%d/%m/%Y").date().isoformat()
    def local_day(day):
        return datetime.strptime(day, "%Y-%m-%d").strftime("%d/%m/%Y")
    for facts in rows("prices_inputs"):
        key = facts["price_source"]
        raw = (directory/key).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == sources[key]["raw_sha256"], key
        points = sorted((x for x in json.loads(raw)["data"]
                         if "2024-12-12" <= x["t"] <= "2025-12-31"), key=lambda x:x["t"])
        assert len(points) == len({x['t'] for x in points})
        dates = {x['t']:x for x in points}
        assert points[0]["t"] == "2024-12-12" and points[-1]["t"] == iso(facts["exit_date"])
        annual = sources[{"elp":"el24","pcp":"pc24"}[key]]
        for name, after in [("immediate","2024-12-12"), ("deferred",iso(annual["date"]))]:
            next_day = next(r for r in points if r["t"] > after)
            assert next_day["t"] == iso(facts[name+"_date"])
            assert next_day["o"] == float(facts[name+"_open"])
        assert points[-1]["c"] == float(facts["exit_close"])
        for name in ["pre","ex"]:
            day = dates[iso(facts[name+"_date"])]
            assert day["c"] == float(facts[name+"_raw"])
            assert day["a"] == float(facts[name+"_adjusted"])
        changes = sorted((abs(a["a"]/a["c"]-b["a"]/b["c"]),a["t"],b["t"])
                         for a,b in zip(points, points[1:]))
        assert changes[-1][1:] == (iso(facts["pre_date"]),iso(facts["ex_date"]))
        # This reports the two largest discontinuities without choosing a cutoff.
        records.append(dict(source=key, sessions_incl_anchor=len(points),
                            first=local_day(points[0]["t"]), last=local_day(points[-1]["t"]),
                            largest_factor_change=changes[-1][0], date_largest=local_day(changes[-1][2]),
                            next_largest_factor_change=changes[-2][0], date_second=local_day(changes[-2][2])))
    table("action_check", records)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw-price-dir", type=Path, help="Directory containing exact archived pcp and elp responses")
    args = parser.parse_args()
    for line in (BASE / "selection.sha256").read_text().splitlines():
        digest, name = line.split()
        assert hashlib.sha256((BASE/name).read_bytes()).hexdigest() == digest
    operations()
    attribution()
    bridges()
    verify_sources()
    if args.raw_price_dir:
        check_raw_prices(args.raw_price_dir)
