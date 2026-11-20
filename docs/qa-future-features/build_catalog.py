"""Freeze requirements-derived economic fixtures before running application code.

This file imports only the standard library.  It never imports or executes the
application.  Values are synthetic USD unless a record explicitly says otherwise.
"""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).parent
CUTOFF = "2026-11-20"
MODEL = "financial-risk-v1"


def stock(value=100.0, *, key="S", issuer="issuer:alpha", account="a", **extra):
    return dict(key=key, account=account, kind="equity", currency="USD",
                quantity=value, price=1.0, market_value=value, issuer=issuer,
                sector="technology", country="US", **extra)


def portfolio(items=None, cash=None, **extra):
    return dict(holdings=items if items is not None else [stock()],
                cash=cash if cash is not None else [{"account": "a", "currency": "USD", "value": 0}],
                base_currency="USD", as_of=CUTOFF, **extra)


def report(**changes):
    metrics = dict(revenue=1000, net_income=100, operating_income=150,
                   interest_expense=10, operating_cash_flow=120,
                   capital_expenditures=20, cash=50, current_assets=200,
                   current_liabilities=100, total_debt=150, long_term_debt=120,
                   debt_due_12m=40, committed_facilities=10)
    metrics.update(changes.pop("metrics", {}))
    return dict(as_of=CUTOFF, fiscal_date="2025-12-31", filing_date="2026-02-15",
                period_start="2025-01-01", currency="USD", sector="technology",
                industry="Software", source_kind="annual_report",
                verification_status="user_entered", notes="Synthetic independent QA annual report",
                metrics=metrics, **changes)


def contract(kind="option", **changes):
    fields = dict(kind=kind, as_of=CUTOFF, notes="Synthetic contractual terms",
                  verification_status="user_entered", underlying_key="issuer:alpha",
                  underlying_price=100, multiplier=100, maturity_date=CUTOFF,
                  option_type="call", strike=100, exercise_style="european",
                  settlement="cash", implied_volatility=.2, risk_free_rate=0,
                  dividend_yield=0, premium_fully_paid=True, quote_basis="per_unit",
                  market_value_basis="market_value", margin_posted=0,
                  futures_price=100)
    fields.update(changes)
    return fields


def derivative(q=1, mark=5, *, key="D", account="a", terms=None):
    terms = terms or contract()
    return stock(q * terms["multiplier"] * mark, key=key, account=account,
                 contract=terms) | dict(kind=terms["kind"], quantity=q, price=mark)


CASES = []


def add(family, index, purpose, baseline, projected, oracle):
    CASES.append(dict(id=f"{family}-{index:02d}", family=family,
                      purpose=purpose, units="USD money; percent of positive net equity; annual rates as fractions",
                      model=MODEL, cutoff=CUTOFF,
                      assumptions=["Synthetic observations are arithmetic evidence, not forecast validation.",
                                   "No transaction fees; quantities and cash fully reconcile before any declared change.",
                                   "Unknown evidence remains unknown; no cross-account cash access is assumed."],
                      baseline=baseline, projected=projected, oracle=oracle))


for j, n in enumerate([2, 3, 4, 5, 10, 20, 25, 50, 75, 100], 1):
    add("01-diversification", j, f"Spread 100 equity units across {n} independent legal issuers; common market loss remains.",
        portfolio(), portfolio([stock(100/n, key=f"S{k}", issuer=f"issuer:{k}") for k in range(n)]),
        dict(type="equity", baseline_equity=100, projected_equity=100,
             baseline_issuer_loss=99, projected_issuer_loss=99/n,
             issuer="issuer:0", projected_largest_issuer=100/n, common_market_loss=40))

for j, n in enumerate(range(2, 12), 1):
    add("02-same-issuer-lots", j, f"Split the same issuer into {n} lots; symbol count must not diversify issuer loss.",
        portfolio(), portfolio([stock(100/n, key=f"LOT{k}") for k in range(n)]),
        dict(type="equity", baseline_equity=100, projected_equity=100,
             baseline_issuer_loss=99, projected_issuer_loss=99, issuer="issuer:alpha",
             projected_largest_issuer=100))

for j, weight in enumerate([.1, .2, .3, .4, .5, .6, .7, .8, .9, .95], 1):
    add("03-dominant-position", j, f"Move {weight:.0%} to one dominant issuer while retaining nine distinct minor issuers.",
        portfolio([stock(10, key=f"B{k}", issuer=f"issuer:{k}") for k in range(10)]),
        portfolio([stock(100*weight)] + [stock(100*(1-weight)/9, key=f"M{k}", issuer=f"minor:{k}") for k in range(9)]),
        dict(type="equity", baseline_equity=100, projected_equity=100,
             baseline_issuer_loss=9.9, baseline_issuer="issuer:0", projected_issuer_loss=99*weight,
             issuer="issuer:alpha", projected_largest_issuer=100*max(weight, (1-weight)/9)))

for j, weight in enumerate([10,20,30,40,55,60,70,80,90,100], 1):
    base = [stock(50, key="A", issuer="issuer:a"), stock(50, key="B", issuer="issuer:b") | {"sector": "healthcare"}]
    after = [stock(weight, key="A", issuer="issuer:a"), stock(100-weight, key="B", issuer="issuer:b") | {"sector": "healthcare"}]
    add("04-sector-concentration", j, f"Change technology sector weight to {weight}%; keep issuer and sector concepts separate.",
        portfolio(base), portfolio(after), dict(type="exposure", dimension="sectors", key="technology", baseline=50, projected=weight, equity=100))

for j, weight in enumerate([10,20,30,40,55,60,70,80,90,100], 1):
    base = [stock(50, key="A", issuer="issuer:a"), stock(50, key="B", issuer="issuer:b") | {"country": "IL"}]
    after = [stock(weight, key="A", issuer="issuer:a"), stock(100-weight, key="B", issuer="issuer:b") | {"country": "IL"}]
    add("05-country-concentration", j, f"Change supported US economic exposure to {weight}%; FX stays USD.",
        portfolio(base), portfolio(after), dict(type="exposure", dimension="countries", key="US", baseline=50, projected=weight, equity=100))

for j, cash in enumerate(range(10, 101, 10), 1):
    add("06-native-cash", j, f"Sell {cash} of a concentrated stock into native cash; preserve account equity and reduce market loss.",
        portfolio(), portfolio([stock(100-cash)], [{"account":"a","currency":"USD","value":cash}]),
        dict(type="equity", baseline_equity=100, projected_equity=100, baseline_issuer_loss=99,
             projected_issuer_loss=.99*(100-cash), issuer="issuer:alpha", projected_largest_issuer=100-cash))

for j, debt in enumerate([10, 20, 40, 60, 80, 100, 150, 200, 300, 500], 1):
    funding = {"a":dict(as_of=CUTOFF, notes="Synthetic loan", verification_status="user_entered", cash_status="confirmed_borrowing", annual_rate=.05)}
    add("07-borrowing-leverage", j, f"Borrow {debt} to buy the same stock: E stays 100 and severe loss can exceed equity.",
        portfolio(), portfolio([stock(100+debt)], [{"account":"a","currency":"USD","value":-debt}], funding=funding),
        dict(type="debt", baseline_equity=100, projected_equity=100, projected_issuer_loss=.99*(100+debt),
             issuer="issuer:alpha", debt=debt, annual_interest=debt*.05))

for j, othercash in enumerate(range(10, 101, 10), 1):
    a = portfolio([stock(200)], [{"account":"a","currency":"USD","value":-100}], funding={"a":{"cash_status":"unknown"}})
    b = copy.deepcopy(a)
    b["cash"].append({"account":"b","currency":"USD","value":othercash})
    add("08-ringfenced-cash", j, f"Add {othercash} cash at a different account; account a still owes 100 without transfer evidence.",
        a, b, dict(type="ringfence", baseline_equity=100, projected_equity=100+othercash, account="a", negative_cash=100, account_equity=100))

for j, fx in enumerate([.5, .75, 1.1, 1.25, 1.5, 2, 2.5, 3, 4, 5], 1):
    b=portfolio([stock(100) | {"currency":"EUR","fx_to_base":1}])
    a=portfolio([stock(100) | {"currency":"EUR","fx_to_base":fx}])
    add("09-fx-conversion",j,f"Revalue 100 EUR at USD/EUR={fx}; identical economic quantities must convert once.",b,a,
        dict(type="fx", baseline_equity=100, projected_equity=100*fx, local_value=100, fx=fx, currency="EUR"))

for j, overlap in enumerate(range(10, 101, 10), 1):
    look=[{"issuer":"issuer:alpha","weight":overlap/100,"kind":"equity","sector":"technology","country":"US"},
          {"issuer":"issuer:beta","weight":1-overlap/100,"kind":"equity","sector":"healthcare","country":"US"}]
    add("10-fund-lookthrough",j,f"A supported fund holds {overlap}% of the same issuer as the direct holding; manager identity is not underlying issuer.",
        portfolio([stock(50), stock(50,key="F",issuer="manager:fund") | {"kind":"fund"}]),
        portfolio([stock(50), stock(50,key="F",issuer="manager:fund") | {"kind":"fund","look_through":look}]),
        dict(type="fund", projected_equity=100, issuer="issuer:alpha", projected_issuer=50+.5*overlap, manager="manager:fund"))

for j,duration in enumerate([.25,.5,1.5,2,3,4,5,7,10,20],1):
    add("11-bond-duration",j,f"Change documented bond duration from one year to {duration}; sensitivity must identify rate/credit evidence without an equity-company score.",
        portfolio([stock() | {"kind":"bond","duration":1,"credit_rating":"AA","issuer":"bond:alpha"}]),
        portfolio([stock() | {"kind":"bond","duration":duration,"credit_rating":"AA","issuer":"bond:alpha"}]),
        dict(type="instrument",kind="bond",projected_equity=100,duration=duration,requires_missing_data_label=True))

for j,rating in enumerate(["AA+","AA","AA-","A+","A","A-","BBB+","BBB","BB","B"],1):
    add("12-bond-credit",j,f"Vary actual obligation rating to {rating}; issuer financial strength and credit evidence stay distinct.",
        portfolio([stock() | {"kind":"bond","duration":5,"credit_rating":"AAA"}]),
        portfolio([stock() | {"kind":"bond","duration":5,"credit_rating":rating}]),
        dict(type="instrument",kind="bond",projected_equity=100,credit_rating=rating,requires_missing_data_label=True))

for j,debt in enumerate([0,50,100,175,200,250,300,350,400,450],1):
    add("13-company-debt",j,f"Change reported total debt to {debt}; net debt uses total debt, never long-term debt as a substitute.",
        portfolio([stock(company=report())]),portfolio([stock(company=report(metrics={"total_debt":debt}))]),
        dict(type="company", expected={"net_debt":debt-50,"interest_coverage":15,"free_cash_flow":100},equity=100))

for j,liabilities in enumerate([20,40,50,80,110,125,160,200,250,400],1):
    add("14-company-liquidity",j,f"Change annual current liabilities to {liabilities}; ratio is an evidence-backed dimension, not a share-return probability.",
        portfolio([stock(company=report())]),portfolio([stock(company=report(metrics={"current_liabilities":liabilities}))]),
        dict(type="company",expected={"current_ratio":200/liabilities,"free_cash_flow":100},equity=100))

for j,filing in enumerate([None,"2026-11-21","2027-02-01","2024-01-01","invalid","2026-11-20","2026-11-19","2026-02-14","2026-01-01","2025-12-31"],1):
    co=report();co["filing_date"]=filing
    if filing=="2024-01-01":co.update(fiscal_date="2023-12-31",period_start="2023-01-01")
    eligible=filing in ["2026-11-20","2026-11-19","2026-02-14","2026-01-01","2025-12-31"]
    add("15-publication-cutoff",j,f"Exercise publication eligibility with filing_date={filing}; absent/future/invalid/stale facts cannot count as current evidence.",
        portfolio([stock(company=report())]),portfolio([stock(company=co)]),dict(type="company_eligibility",eligible=eligible,equity=100))

for j,sector in enumerate(["bank","banks","insurance","insurer","REIT","real estate investment trust","banking","financial services","capital markets","consumer finance"],1):
    co=report();co["sector"]=sector
    add("16-specialized-evidence",j,f"Industrial ratios do not establish financial-business safety for {sector}; no specialized evidence supplied.",
        portfolio([stock(company=report())]),portfolio([stock(company=co)]),dict(type="specialized",sector=sector,equity=100))

for j,n in enumerate([20,21,22,23,24,25,26,27,30,40],1):
    losses=list(range(n)); c=.95; rank=__import__("math").ceil(c*n)-1
    mass=(1-c)*n; whole=int(mass); fraction=mass-whole
    es=(sum(losses[n-whole:])+(losses[n-whole-1]*fraction if fraction else 0))/mass
    add("17-historical-tail",j,f"Use {n} unequal observed losses; fractional-tail ES and nearest-rank VaR must agree with independent arithmetic.",
        portfolio(historical_samples=[{"loss":0}]),portfolio(historical_samples=[{"loss":x} for x in losses]),
        dict(type="historical_statistics",losses=losses,var=losses[rank],expected_shortfall=es,
             threshold_pct=20,event_count=sum(x>=20 for x in losses),sample_count=n,equity=100))

for j,trough in enumerate([.99,.95,.90,.85,.80,.75,.70,.60,.50,.20],1):
    path=[100,120,100*trough,110]
    add("18-historical-path",j,f"Initial 100 peaks at 120 then falls to {100*trough}; drawdown means maximum loss from window start, with equality included.",
        portfolio(history_path=[100,110,120,110]),portfolio(history_path=path),
        dict(type="historical_path",path=path,expected_path_loss_pct=100*(1-trough),
             threshold_pct=20,threshold_crossed=trough<=.80,terminal_loss_pct=-10,equity=100))

for j,spot in enumerate([0,25,50,75,90,100,105,110,150,300],1):
    terms=contract();d=derivative(1,5,terms=terms)
    add("19-long-call",j,f"Fully paid long call at expiry with spot {spot}; premium-loss limit is 500, exercise payoff is contractual.",
        portfolio([d],[{"account":"a","currency":"USD","value":9500}]),
        portfolio([d],[{"account":"a","currency":"USD","value":9500}],reprice={"spot":spot}),
        dict(type="contract",terms=terms,quantity=1,mark=5,spot=spot,pnl=100*(max(spot-100,0)-5),equity=10000))

for j,spot in enumerate([0,50,90,100,105,110,150,200,300,1000],1):
    terms=contract(premium_fully_paid=False);d=derivative(-1,5,terms=terms)
    add("20-short-call",j,f"Written call at expiry spot {spot}; liability can exceed net equity with no finite loss ceiling.",
        portfolio([d],[{"account":"a","currency":"USD","value":1500}]),
        portfolio([d],[{"account":"a","currency":"USD","value":1500}],reprice={"spot":spot}),
        dict(type="contract",terms=terms,quantity=-1,mark=5,spot=spot,pnl=-100*(max(spot-100,0)-5),equity=1000))

for j,spot in enumerate([0,10,25,50,75,85,90,95,100,120],1):
    terms=contract(option_type="put",strike=90);s=stock(10000,quantity_override=100);s.update(quantity=100,price=100)
    put=derivative(1,3,terms=terms)
    add("21-protective-put",j,f"Reprice 100 shares and one 90 put jointly at spot {spot}; put must offset underlying losses below strike.",
        portfolio([s],[{"account":"a","currency":"USD","value":300}]),portfolio([s,put]),
        dict(type="hedge",spot=spot,terms=terms,quantity=1,mark=3,stock_quantity=100,stock_mark=100,
             expected_joint_pnl=100*(spot-100)+100*(max(90-spot,0)-3),equity=10300))

for j,spot in enumerate([0,50,90,100,105,110,115,120,150,300],1):
    low=contract(strike=100);high=contract(strike=110,premium_fully_paid=False)
    spread=[derivative(1,5,key="LONG",terms=low),derivative(-1,2,key="SHORT",terms=high)]
    add("22-call-spread",j,f"Long 100 call/short 110 call at expiry spot {spot}; defined-risk payoff equals both legs, not sum of stand-alone worst cases.",
        portfolio([derivative(1,5,terms=low)],[{"account":"a","currency":"USD","value":500}]),
        portfolio(spread,[{"account":"a","currency":"USD","value":700}]),
        dict(type="spread",spot=spot,low=low,high=high,
             expected_joint_pnl=100*(max(spot-100,0)-max(spot-110,0)-3),equity=1000))

for j,(q,m,spot) in enumerate([(1,10,80),(-1,10,80),(2,10,80),(1,100,80),(1,10,120),(-1,10,120),(1,10,0),(5,100,50),(-2,100,300),(10,1,99)],1):
    terms=contract("future",multiplier=m,market_value_basis="unsettled_pnl",margin_posted=100,
                   margin_in_cash=True,margin_account_id="a")
    d=derivative(q,0,terms=terms)
    add("23-futures-margin",j,f"Future q={q}, multiplier={m}, settlement 100 to {spot}; posted margin 100 cannot cap economic loss.",
        portfolio([], [{"account":"a","currency":"USD","value":1000}]),
        portfolio([d],[{"account":"a","currency":"USD","value":1000}],reprice={"spot":spot}),
        dict(type="contract",terms=terms,quantity=q,mark=0,spot=spot,pnl=q*m*(spot-100),equity=1000,notional=q*m*100,margin=100))

for j,missing in enumerate(["underlying_key","underlying_price","multiplier","maturity_date","option_type","strike","exercise_style","settlement","quote_basis","market_value_basis"],1):
    terms=contract();terms.pop(missing)
    d=derivative(1,5,terms=terms) if missing!="multiplier" else derivative(1,5,terms=contract()) | {"contract":terms}
    add("24-missing-contract",j,f"Remove {missing}; unsupported payoff must remain unavailable without a fabricated default.",
        portfolio([derivative(1,5)]),portfolio([d]),dict(type="unsupported",missing=missing,expected_unavailable=True))


assert len(CASES)==240
assert len({c["id"] for c in CASES})==240
payload=dict(schema="independent-economic-cases-v1", frozen_on=CUTOFF,
             freeze_rule="Raw inputs/oracles were generated without importing or executing application code.",
             cases=CASES)
encoded=json.dumps(payload,indent=2,sort_keys=True,allow_nan=False).encode()+b"\n"
if __name__=="__main__":
    target=ROOT/"catalog.json"
    target.write_bytes(encoded)
    (ROOT/"catalog.sha256").write_text(hashlib.sha256(encoded).hexdigest()+"  catalog.json\n")
    print(f"Frozen {len(CASES)} cases; sha256={hashlib.sha256(encoded).hexdigest()}")
