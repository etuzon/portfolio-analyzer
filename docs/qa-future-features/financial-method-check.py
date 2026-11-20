"""Independent financial-method examples, separate from the 240-case QA gate.

Run from repository root: ./.venv/bin/python docs/qa-future-features/financial-method-check.py
Synthetic inputs only. No application stores, credentials or network access.
"""
from copy import deepcopy
from datetime import date
import json
import math
from pathlib import Path
import subprocess

AS_OF = "2026-11-20"
ROOT = Path(__file__).resolve().parents[2]


def stock(symbol="ACME", value=100, quantity=1, issuer="sec:123", account="A"):
    return {"holding": {"symbol": symbol, "stock_market": "PRIVATE", "currency": "ILS", "asset_class": "EQUITY",
        "quantity": quantity, "market_value": value, "account_id": account},
        "price_ranges": {"1m": {"current": value / quantity, "current_date": AS_OF}},
        "stress_risk": {"security_key": symbol+"|PRIVATE|ILS", "issuer_id": issuer, "issuer_name_key": issuer,
            "issuer_identity_verified": True, "currency_exposures": {"ILS": 1}},
        "financial_risk": {"security_key": symbol+"|PRIVATE|ILS", "as_of": AS_OF}}


def derivative(kind, quantity=1, value=0, **updates):
    item = stock("DERIV", value or 1, quantity, "sec:456")
    item["holding"].update(asset_class=kind.upper(), market_value=value)
    item["financial_risk"]["contract"] = {"kind": kind, "as_of": AS_OF, "notes": "Synthetic contract fixture",
        "underlying_key": "ACME|PRIVATE|ILS", "underlying_price": 100, "futures_price": 100,
        "multiplier": 10 if kind == "future" else 100, "maturity_date": AS_OF if kind == "option" else "2027-11-20",
        "option_type": "put", "strike": 90, "exercise_style": "european", "settlement": "cash",
        "quote_basis": "per_unit", "market_value_basis": "unsettled_pnl" if kind == "future" else "market_value",
        "premium_fully_paid": True, **updates}
    return item


def options(cash=0, accounts=None):
    return {"baseCurrency": "ILS", "asOf": AS_OF,
        "cashAccounts": accounts or [{"account_id": "A", "currency": "ILS", "value": cash}]}


cases = []


def calculate_case(name, purpose, items, config, expected):
    cases.append({"name": name, "purpose": purpose, "operation": "calculate", "items": items,
                  "options": config, "expected": expected})


calculate_case("one_stock", "Near-total issuer loss is separate from legacy 60% stress.",
    [stock()], options(), {"net_equity": 100, "severe.loss": 99, "severe.loss_pct": 99})
calculate_case("hundred_issuers", "Common market shock remains despite issuer diversification.",
    [stock("S"+str(i), 1, 1, "sec:"+str(1000+i)) for i in range(100)], options(),
    {"net_equity": 100, "severe.loss": 40, "severe.loss_pct": 40})
calculate_case("duplicate_lots", "Two lots do not diversify one legal issuer.",
    [stock("A", 50), stock("B", 50)], options(), {"net_equity": 100, "severe.loss": 99})
euro_exposure = stock()
euro_exposure["holding"]["currency"] = "USD"
euro_exposure["stress_risk"]["currency_exposures"] = {"EUR": 1}
calculate_case("quote_currency_is_not_economic_fx", "USD quote does not replace declared EUR economic FX sensitivity.",
    [euro_exposure], {"baseCurrency": "USD", "asOf": AS_OF,
        "cashAccounts": [{"account_id": "A", "currency": "USD", "value": 0}]},
    {"net_equity": 100, "severe.loss": 100*(1-.01*.85), "severe.loss_pct": 99.15})
calculate_case("borrowing", "Loss may exceed account equity without clipping.",
    [stock(value=200)], options(-100), {"net_equity": 100, "severe.loss": 198, "severe.loss_pct": 198})
calculate_case("cash_elsewhere", "Another account's cash dilutes pooled loss but does not erase the first debt.",
    [stock(value=200)], options(accounts=[{"account_id": "A", "currency": "ILS", "value": -100},
                                        {"account_id": "B", "currency": "ILS", "value": 100}]),
    {"net_equity": 200, "severe.loss": 198, "funding.0.negative_cash": 100})
calculate_case("future_long", "Futures notional uses actual settlement, distinct from zero marked P&L.",
    [derivative("future", futures_price=110)], options(1000),
    {"net_equity": 1000, "securities.0.notional": 1100, "severe.loss": 1089})
calculate_case("future_short", "Short futures upward shock can exceed initial equity.",
    [derivative("future", quantity=-1)], options(1000),
    {"net_equity": 1000, "severe.loss": 2000, "severe.loss_pct": 200})
calculate_case("protective_put_expiry", "Shared underlying/put payoff limits joint loss under the specified expiry shock.",
    [stock(value=10000, quantity=100), derivative("option", value=300)], options(),
    {"net_equity": 10300, "severe.loss": 1300, "severe.loss_pct": 1300/10300*100})
calculate_case("short_call_expiry", "Short call payoff has no finite maximum; illustrative +200% loss is uncapped.",
    [derivative("option", quantity=-1, value=-500, option_type="call", strike=100)], options(1500),
    {"net_equity": 1000, "severe.loss": 19500, "severe.loss_pct": 1950})
bond = stock("ZERO", 100)
bond["holding"]["asset_class"] = "BOND"
bond["stress_risk"]["parameters"] = {"instrument_kind": "corporate_bond", "as_of": AS_OF,
    "plain_nominal_noncallable": True, "zero_coupon_confirmed": True, "pricing_model": "zero_coupon_continuous",
    "maturity_date": "2031-11-20"}
years = (date(2031, 11, 20)-date.fromisoformat(AS_OF)).days/365.25
calculate_case("zero_coupon_curve", "Zero-coupon curve-only repricing uses actual maturity, not proxy duration.",
    [bond], options(), {"severe.loss": 100*(1-math.exp(-years*.02))})
coupon = deepcopy(bond)
coupon["stress_risk"]["parameters"].update(pricing_model="cashflows_continuous", continuous_yield=.03,
    cashflows=[{"date": "2027-11-20", "amount": 5}, {"date": "2028-11-20", "amount": 105}])
pv = lambda rate: sum(row["amount"]*math.exp(-rate*(date.fromisoformat(row["date"])-date.fromisoformat(AS_OF)).days/365.25)
                      for row in coupon["stress_risk"]["parameters"]["cashflows"])
calculate_case("coupon_curve", "Coupon cash-flow repricing retains continuous yield and exact dates.",
    [coupon], options(), {"severe.loss": 100*(1-pv(.05)/pv(.03))})
cases.append({"name": "fractional_tail", "purpose": "ES includes fractional probability mass at boundary.",
    "operation": "statistics", "samples": list(range(21)), "selection": {"threshold_pct": 20, "horizon_days": 365,
    "loss_definition": "drawdown"}, "equity": 100, "expected": {"var": 19, "expected_shortfall": (20+.05*19)/1.05}})
option = derivative("option", value=300, maturity_date="2027-11-20", implied_volatility=.2, risk_free_rate=.03,
    dividend_yield=.01)["financial_risk"]["contract"]
cases.append({"name": "option_unchanged_factors", "purpose": "Calibration gap is not unchanged-factor market P&L.",
    "operation": "contract", "contract": option, "quantity": 1, "spot": 100, "mark": 3, "expected": {"pnl": 0}})
cases.append({"name": "fully_paid_long_call", "purpose": "Price floor preserves the current paid premium loss bound.",
    "operation": "contract", "contract": {**option, "option_type": "call", "strike": 100},
    "quantity": 1, "spot": 0, "mark": 3, "expected": {"pnl": -300}})
company = {"as_of": "2026-02-15", "fiscal_date": "2025-12-31", "filing_date": "2026-02-15", "period_start": "2025-01-01",
    "currency": "ILS", "sector": "Industrials", "industry": "Manufacturing", "notes": "Synthetic local company report",
    "metrics": {"revenue": 100000, "net_income": 10000, "operating_income": 15000, "interest_expense": 3000,
        "operating_cash_flow": 14000, "capital_expenditures": 4000, "cash": 15000, "current_assets": 40000,
        "current_liabilities": 20000, "total_debt": 25000, "debt_due_12m": 5000, "committed_facilities": 0},
    "business_exposures": [{"dimension": "customer", "key": "Disclosed customer", "weight": .5}]}
cases.append({"name": "industrial_company_dimensions", "purpose": "Reported financial ratios retain actual units without a generic risk score.",
    "operation": "company", "company": company,
    "expected": {"ratios.interest_coverage": 5, "ratios.current_ratio": 2, "ratios.free_cash_flow": 10000,
        "ratios.net_margin_pct": 10, "ratios.net_debt": 10000, "ratios.refinancing_gap": 0}})
cases.append({"name": "bank_dimensions", "purpose": "Bank uses disclosed specialized dimensions, not industrial interest/current ratios.",
    "operation": "company", "company": {**company, "sector": "Financials", "industry": "Banks",
        "specialized": {"cet1_ratio": .12, "liquidity_coverage_ratio": 1.3, "nonperforming_assets_ratio": .02,
            "net_interest_margin": .03}},
    "expected": {"specialized": True, "ratios.interest_coverage": None, "specialized_metrics.cet1_ratio": .12}})
cases.append({"name": "zero_interest_expense", "purpose": "Zero disclosed interest does not become infinite coverage.",
    "operation": "company", "company": {**company, "metrics": {**company["metrics"], "interest_expense": 0}},
    "expected": {"ratios.interest_coverage": None, "metrics.interest_expense": 0}})

node = r"""
const fs=require('fs'),engine=require('./web/financial-risk.js');
const cases=JSON.parse(fs.readFileSync(0,'utf8'));
const result=cases.map(c=>({...c,actual:c.operation==='calculate'?engine.calculate(c.items,c.options):
 c.operation==='statistics'?engine.historicalStatistics(c.samples,c.selection,c.equity):
 c.operation==='company'?engine.companyAssessment(c.company,'2026-11-20'):
 {pnl:engine.repriceContract(c.contract,c.quantity,c.spot,'2026-11-20',c.mark)}}));
process.stdout.write(JSON.stringify(result));
"""
completed = subprocess.run(["node", "-e", node], cwd=ROOT, input=json.dumps(cases), capture_output=True, text=True, check=True)
results = json.loads(completed.stdout)
for row in results:
    findings = []
    for path, expected in row["expected"].items():
        actual = row["actual"]
        for key in path.split("."):
            actual = actual[int(key)] if isinstance(actual, list) else actual.get(key)
        passed = actual is None if expected is None else actual is expected if isinstance(expected, bool) else (
            isinstance(actual, (int, float)) and math.isfinite(actual) and math.isclose(actual, expected, rel_tol=1e-9, abs_tol=1e-7))
        findings.append({"field": path, "expected": expected, "actual": actual, "passed": passed})
    row["checks"] = findings
    row["passed"] = all(check["passed"] for check in findings)
    # The exact raw fixtures and runner reproduce all intermediate paths. Keep
    # the reviewed financial outputs, rather than duplicating every generated
    # 100-issuer contribution matrix in this separate method-review artifact.
    row["actual"] = {check["field"]: check["actual"] for check in findings}
    row["units"] = "ILS; percentage of positive net equity; notional separate from delta"
    row["cutoff"] = AS_OF
    row["model"] = "financial-risk-assessment-v1"
    row["assumptions"] = "Synthetic frozen contract fixtures and declared illustrative shocks; not predictive validation."
report = {"reviewer": "financial-method review independent of core JS implementer; backend authored by reviewer is separately subject to QA",
    "command": "./.venv/bin/python docs/qa-future-features/financial-method-check.py", "all_passed": all(row["passed"] for row in results), "cases": results}
(Path(__file__).parent/"financial-method-results.json").write_text(json.dumps(report, indent=2)+"\n")
for row in results:
    print(("PASS " if row["passed"] else "FAIL ")+row["name"])
raise SystemExit(0 if report["all_passed"] else 1)
