"""Synthetic securities only. Cross the published workflow nodes with known economic identities."""
import json
from datetime import date, datetime, timedelta, timezone
from itertools import product
from pathlib import Path
import subprocess

import pytest

from app import macro_monitor


ROOT = Path(__file__).resolve().parents[1]
RUN = """
const fs = require("node:fs");
const model = require("./web/scenario-model.js");
const outcomes = new Map(model.WORKFLOWS.flatMap(workflow =>
  model.calculateScenario(workflow.id, {}).nodes.map(node => [node.id, node])));
const result = JSON.parse(fs.readFileSync(0, "utf8")).map(test => {
  if (!outcomes.has(test.id)) throw Error(test.id);
  const entry = {...outcomes.get(test.id), ...test.inputs};
  const gross = test.positions.reduce((sum, row) => sum + Math.abs(row.value), 0);
  const row = model.portfolioExposure(entry, gross, test.positions);
  return {matched:row.holdings.map(item=>item.holding.symbol),
    unknown:row.unclassifiedHoldings.map(item=>item.holding.symbol),
    kind:entry.impactKind, coverage:row.coverage, amount:row.estimatedImpact, negativeZero:Object.is(row.estimatedImpact,-0),
    reason:row.impactReason, probability:row.probability, basis:row.probabilityBasis,
    gross:row.exposedValue, net:row.netValue, share:row.exposurePercent,
    duration:row.durationCoverage, unknownDuration:row.missingDurationHoldings.map(item=>item.holding.symbol)};
});
process.stdout.write(JSON.stringify(result));
"""


def evaluate(cases):
    return json.loads(subprocess.run(["node", "-e", RUN], cwd=ROOT, input=json.dumps(cases),
                                     text=True, capture_output=True, check=True).stdout)


def position(symbol, name, asset, currency="USD", country="US", *, value=100_000, **evidence):
    return {"item": {"holding": {"symbol": symbol, "name": name, "asset_class": asset,
                                 "country": country, "currency": currency}, **evidence}, "value": value}


def rating(bucket, **overrides):
    return {"scope": "issue", "status": "rated", "scale": "global", "term": "long_term",
            "eligible": True, "verified": True, "bucket": bucket, **overrides}


MONEY, BOND_FUND = "inc_money_fund", "inc_bond_fund"
HY, IG = "gcr_hy", "inc_ig_bond"
IL_BOND, LONG_US = "ilcut_matched_price", "uscpi_duration"
GOLD, US_INDEX = "ruk_gold", "usrec_equities"


def test_confirmed_instrument_matrix():
    instruments = [
        (position("IS-SHARE", "Local ordinary share", "EQUITY", "ILS", "Israel"), set()),
        (position("GOLD-NAME", "Marigold Rail", "EQUITY", "GBP", "UK"), set()),
        (position("SHEKEL", "Shekel Money-Market Fund", "MUTUALFUND", "ILS", "IL"), {MONEY}),
        (position("HEBREW-CASH", "קרן כספית שקלית", "MUTUALFUND", "ILS", "ישראל"), {MONEY}),
        (position("FOREIGN-CASH", "כספית דולרית", "MUTUALFUND", "ILS", "ישראל"), set()),
        (position("FOCUS", "ILS Cash Fund", "ETF", exposure_profile={"asset_focus": "money_market"}), {MONEY}),
        (position("SHEKEL-BONDS", "Shekel corporate bond fund", "MUTUALFUND", "ILS", "IL"), {BOND_FUND}),
        (position("SHEKEL-SHARES", "Shekel equities", "EQUITY_FUND", "ILS", "IL"), set()),
        (position("UST", "US Treasury note", "BOND"), set()),
        (position("HY", "High Yield Corporate Bond", "BOND"), {HY}),
        (position("HEBREW-HY", "אג״ח קונצרני בתשואה גבוהה", "BOND", "ILS", "IL"), {HY}),
        (position("RATED", "Unrelated issuer 2029", "CORPORATE_BOND",
                  stress_risk={"credit_rating": rating("BB")}), {HY}),
        (position("ISSUE-IG", "5.25% 2030", "BOND", "ILS", "IL",
                  stress_risk={"parameters": {"instrument_kind": "corporate_bond"}, "credit_rating": rating("BBB")}), {IG}),
        (position("STALE", "Corporate bond", "BOND", stress_risk={"credit_rating": rating("B", stale=True)}), set()),
        (position("FUND-HY", "High yield corporate bond fund", "ETF"), set()),
        (position("IS-FIXED", "Israeli fixed-rate government bond", "BOND", "ILS", "IL"), {IL_BOND}),
        (position("IS-HEBREW", "ממשל שקלית 0330", "BOND", "ILS", ""), {IL_BOND}),
        (position("IS-FLOAT", "Israeli floating-rate government bond", "BOND", "ILS", "IL"), set()),
        (position("IS-TIPS", "אגח ממשלתי צמודה מדד", "GOVERNMENT_BOND", "ILS", "IL"), set()),
        (position("LONG", "Long-Term US Treasury Bond", "BOND"), {LONG_US}),
        (position("LONG-TIPS", "Long-Term US Treasury TIPS", "GOVERNMENT_BOND"), set()),
        (position("TREASURY-DATE", "U.S. Treasury 4.00% 2055", "BOND"), set()),
        (position("PHYSICAL", "Physical gold bullion fund", "ETF"), {GOLD}),
        (position("MINERS", "Gold Mining Companies Fund", "ETF"), set()),
        (position("LEVERED", "2x Physical Gold Fund", "ETF"), set()),
        (position("US-INDEX", "S&P 500 index fund", "INDEX_FUND"), {US_INDEX}),
        (position("NOT-INDEX", "S&P 500", "EQUITY"), set()),
        (position("OTHER-INDEX", "FTSE 100 Index Fund", "ETF", "GBP", "UK"), set()),
    ]
    checks = [(node, holding, node in matches) for holding, matches in instruments
              for node in (MONEY, BOND_FUND, HY, IG, IL_BOND, LONG_US, GOLD, US_INDEX)]
    assert len(checks) == 224
    rows = evaluate([{"id": node, "positions": [holding]} for node, holding, _ in checks])
    for (node, holding, expected), row in zip(checks, rows, strict=True):
        symbol = holding["item"]["holding"]["symbol"]
        assert row["matched"] == ([symbol] if expected else []), (node, symbol, row)


def test_income_grid_accrues_signed_simple_income_on_matched_net_value():
    long = position("LONG", "Shekel Money Market Fund", "MUTUALFUND", "ILS", "IL")
    short = position("SHORT", "קרן כספית שקלית", "MUTUALFUND", "ILS", "IL", value=-40_000)
    share = position("SHARE", "Local ordinary share", "EQUITY", "ILS", "IL", value=60_000)
    cases, expected = [], []
    for probability, change, months in product((0, .2, .5, .8, 1), (-.025, -.01, 0, .005, .015, .03), (1, 3, 6, 12, 24)):
        node = "dec_money_fund" if change < 0 else MONEY
        cases.append({"id": node, "positions": [long, short, share], "inputs": {
            "absolute": probability, "conditional": 1, "probabilityBasis": "Absolute", "impactMagnitude": .05,
            "incomeAssumption": {"annualYieldChange": change, "months": months}}})
        expected.append(60_000 * change * months / 12 * probability)
    assert len(cases) == 150
    for row, income in zip(evaluate(cases), expected, strict=True):
        assert row["kind"] == "income" and row["matched"] == ["LONG", "SHORT"]
        assert row["unknown"] == [] and row["coverage"] == "complete" and row["reason"] is None
        assert (row["gross"], row["net"], row["share"]) == (140_000, 60_000, .7)
        assert row["amount"] == pytest.approx(income)


def test_yield_shift_matches_event_while_position_sign_controls_income():
    events = ((MONEY, 1), ("dec_money_fund", -1), ("flat_money_fund", 1), ("isf_money_fund", 1))
    cases, expected = [], []
    for (node, direction), value, change in product(events, (-100_000, 100_000), (-1.05, -1, -.024, 0, .024, 1, 1.05)):
        position_row = position("CASH", "Shekel Money Market Fund", "MUTUALFUND", "ILS", "IL", value=value)
        cases.append({"id": node, "positions": [position_row], "inputs": {
            "probabilityBasis": "Absolute", "absolute": .4, "incomeAssumption": {"annualYieldChange": change, "months": 3}}})
        reason = "missing_income_inputs" if abs(change) > 1 else "income_direction" if change * direction < 0 else None
        expected.append((reason, None if reason else .4 * value * change * 3 / 12))
    assert len(cases) == 56
    for row, (reason, amount) in zip(evaluate(cases), expected, strict=True):
        assert row["reason"] == reason
        assert not row["negativeZero"]
        if reason:
            assert row["amount"] is None
        else:
            assert row["amount"] == pytest.approx(amount)


def test_unknowns_and_economic_outcomes_remain_unpriced():
    fund = position("CASH", "קרן כספית שקלית", "MUTUALFUND", "ILS", "IL")
    hy = position("HY", "High yield corporate bond", "BOND")
    unknown = position("BOND", "9% 2035", "BOND")
    stock = position("ORD", "Local ordinary share", "STOCK", "ILS", "IL")
    energy = position("OILCO", "Energy producer", "EQUITY")
    inputs = {"absolute": .4, "conditional": .8, "probabilityBasis": "Absolute", "impactMagnitude": .14}
    def case(node, positions, **fields):
        return {"id": node, "positions": positions, "inputs": {**inputs, **fields}}

    for node in (MONEY, "dec_money_fund", "flat_money_fund", "isf_money_fund"):
        for row in evaluate([case(node, [fund], incomeAssumption=income) for income in
                             (None, {}, {"months": 3}, {"annualYieldChange": .01}, {"annualYieldChange": .01, "months": 0})]):
            assert (row["kind"], row["amount"], row["reason"]) == ("income", None, "missing_income_inputs")

    rows = evaluate([
        case(HY, [unknown]), case(HY, [hy, unknown]), case(HY, [stock]), case(HY, [hy], impactMagnitude=None),
        case(HY, [hy], absolute=None), case(HY, [hy], absolute=0, conditional=None, probabilityBasis="Conditional"),
        case(HY, [hy], absolute=0, conditional=0, probabilityBasis="Conditional"),
        case(MONEY, [stock]), case("gcr_downgrades", [hy]), case("ias_demand", [energy]),
        case(MONEY, [position("HEDGED", "ILS-Hedged Money Market", "MUTUALFUND", "ILS",
                             exposure_profile={"asset_focus": "money_market", "fx_basis": "reported",
                                               "currency_exposures": [{"currency": "ILS", "percent": 100}]})]),
        case(LONG_US, [position("MATURITY", "US Treasury 2055", "BOND")]),
    ])
    assert (rows[0]["coverage"], rows[0]["unknown"], rows[0]["amount"]) == ("unknown", ["BOND"], None)
    assert (rows[1]["coverage"], rows[1]["unknown"], rows[1]["matched"]) == ("partial", ["BOND"], ["HY"])
    assert rows[1]["amount"] == pytest.approx(-5_600)
    assert rows[2]["reason"] == rows[7]["reason"] == "no_exposure"
    assert rows[3]["reason"] == "missing_magnitude"
    assert rows[4]["amount"] is None and rows[4]["basis"] == "Absolute"
    assert rows[5]["amount"] is None and rows[5]["reason"] == "missing_probability"
    assert rows[6]["amount"] == 0 and rows[6]["basis"] == "Conditional"
    for row in rows[8:10]:
        assert row["reason"] == "qualitative" and row["amount"] is None
    for row in rows[10:]:
        assert row["coverage"] == "unknown" and row["amount"] is None


def test_index_mandate_and_credit_scope_are_bound_to_the_security():
    issuer_only = {"credit_rating": rating("BB", scope="issuer")}
    japanese_grade = {"credit_rating": rating("A", scale="national")}
    unknown_sov = {"parameters": {"instrument_kind": "sovereign_bond", "sovereign_currency_basis": "local_currency"},
                   "sovereign_rating": rating("AAA", scope="sovereign", currency_basis="foreign_currency")}
    tests = [
        ("inc_nasdaq_repricing", position("COMPOSITE", "Nasdaq Composite Tracker", "ETF"), True),
        ("inc_nasdaq_repricing", position("QQQ", "Nasdaq-100 Tracker", "ETF"), False),
        (US_INDEX, position("OPTIONS", "S&P 500 covered-call fund", "ETF"), False),
        (US_INDEX, position("SECTOR", "S&P 500 Utilities Sector", "ETF"), False),
        (HY, position("ISSUER", "Corporate bond", "BOND", stress_risk=issuer_only), False),
        (IG, position("LOCAL", "Corporate bond", "BOND", stress_risk=japanese_grade), False),
        ("gcr_gold", position("WRONG-BASIS", "Government bond", "BOND", stress_risk=unknown_sov), False),
        ("gcr_gold", position("AAA", "Government bond", "BOND",
                             stress_risk={"credit_rating": rating("AAA")}), True),
        (GOLD, position("STRATEGY", "Gold Strategy ETF", "ETF", exposure_profile={"asset_focus": "commodity"}), False),
        ("chn_oil", position("OIL", "Oil Commodity Tracker ETF", "ETF", exposure_profile={"asset_focus": "commodity"}), False),
        (LONG_US, position("WINE", "Treasury Wine Estates long-term fixed rate", "BOND"), False),
        (IL_BOND, position("UNVERIFIED", "Bond 2032", "BOND", "ILS", "IL", stress_risk={
            "parameters_verification": "user_entered", "parameters": {"instrument_kind": "sovereign_bond",
                "plain_nominal_noncallable": True, "assumptions_enabled": True}}), False),
    ]
    for (node, holding, expected), row in zip(tests, evaluate([{"id": node, "positions": [holding]} for node, holding, _ in tests]), strict=True):
        assert bool(row["matched"]) == expected, (node, holding, row)


def test_benchmark_name_inside_another_product_cannot_supply_a_price_exposure():
    # SH and VIXY are different products from a plain S&P 500 tracker even
    # when their official benchmark/product names contain "S&P 500".
    rejected = {
        US_INDEX: ["ProShares Short S&P 500", "S&P 500 VIX Short-Term Futures", "ProShares Ultra S&P500",
                   "Daily S&P 500 Bear 1X Shares", "S&P 500 2× UCITS ETF", "S&P 500 BuyWrite ETF",
                   "SPDR S&P 500 ESG Screened UCITS ETF", "S&P 500 Equal Weight ETF", "S&P 500 Index Buffer ETF",
                   "S&P 500 Real Estate ETF", "iShares S&P 500 Financials Sector", "קרן סל בחסר S&P 500",
                   "קרן מחקה מדד הפחד על S&P 500", "S&P 500 פי 2", "S&P 500 מנוטרלת מטבע"],
        LONG_US: ["ProShares Short 20+ Year US Treasury Bond", "Long-Term Treasury Bond Futures ETF",
                  "Long-Term US Treasury Bond Collar ETF", "שורט Long-Term US Treasury Bond"],
        MONEY: ["ProShares Short Shekel Money Market Fund", "Shekel Money Market Options Strategy",
                "קרן כספית שקלית ממונפת", "USD Money Market Fund ILS Share Class", "Non-money market shekel fund",
                "Shekel Money Market Alternatives Fund"],
        BOND_FUND: ["Inverse Shekel Bond Fund", "USD denominated bond fund ILS hedged"],
        GOLD: ["Short Physical Gold Bullion Fund", "S&P Gold Futures Tracker", "Gold Covered Call ETF",
               "Physical Gold and Silver Fund", "Physical Gold Silver Fund", "קרן זהב פיזי בחסר"],
    }
    accepted = {
        US_INDEX: ["SPDR S&P 500 ETF Trust", "iShares Core S&P500 UCITS ETF USD Acc", "US Broad Equity Index"],
        "inc_nasdaq_repricing": ["Fidelity Nasdaq Composite Index ETF"],
        "dec_ta125": ["קסם קרן סל תא125"],
        MONEY: ["Shekel Short-Term Money Market Fund"],
    }
    cases = []
    for expected, group in ((False, rejected), (True, accepted)):
        for node, names in group.items():
            for name in names:
                cases.append((expected, name, {"id": node, "positions": [position("TEST", name, "ETF", "ILS" if node in (MONEY, BOND_FUND) else "USD")],
                    "inputs": {"absolute": .5, "probabilityBasis": "Absolute", "impactMagnitude": .1, "priceShockProvided": True}}))
    for (expected, name, case), row in zip(cases, evaluate([case for _, _, case in cases]), strict=True):
        assert bool(row["matched"]) == expected, (name, case["id"], row)
        if not expected:
            assert row["amount"] is None


def test_negated_credit_grades_domestic_issuance_and_explicit_cashflow_currency():
    grades = [
        ("Investment Grade Corporate Bond", {}, True, False),
        ("Non-Investment Grade Corporate Bond", {}, False, True),
        ("Noninvestment-Grade Corporate Bond", {}, False, True),
        ("Below Investment Grade Corporate Bond", {}, False, True),
        ("אגח קונצרני מתחת לדירוג השקעה", {}, False, True),
        ("אגח קונצרני שאינה בדירוג השקעה", {}, False, True),
        ("High Yield and Investment Grade Corporate Bond", {}, False, False),
        ("Unrated Corporate Bond", {}, False, False),
        ("Previously Investment Grade Corporate Bond", {}, False, False),
        ("High Yield Corporate Bond", {"credit_rating": rating("BBB")}, False, False),
        ("Non-Investment Grade Corporate Bond", {"credit_rating": rating("A")}, False, False),
    ]
    cases = [(position("TEST", name, "CORPORATE_BOND", "ILS", "IL", stress_risk=risk), node, matched)
             for name, risk, ig, hy in grades for node, matched in [(IG, ig), ("flat_hy_bond", hy), (HY, hy)]]
    contractual_usd = {"source_evidence": [{"field": "currency_exposures", "verification_status": "verified",
                                           "basis": "contractual_cashflow_currency", "value": {"USD": 1}}]}
    for holding in [
        position("US", "High Yield Corporate Bond", "BOND", "USD", "US"),
        position("US-ILS", "High Yield Corporate Bond", "BOND", "ILS", "US"),
        position("DOLLARS", "High Yield Corporate Bond", "BOND", "USD", "IL"),
        position("CASHFLOW", "High Yield Corporate Bond", "BOND", "ILS", "IL", stress_risk=contractual_usd),
        position("NAMED", "USD-denominated High Yield Corporate Bond", "BOND", "ILS", "IL"),
    ]:
        cases.extend([(holding, "flat_hy_bond", False), (holding, "inc_corp_spread", False), (holding, HY, True)])
    for (holding, node, expected), row in zip(cases, evaluate([{"id": node, "positions": [holding]} for holding, node, _ in cases]), strict=True):
        assert bool(row["matched"]) == expected, (holding, node, row)


def test_rate_driven_rows_distinguish_unknown_duration_from_an_explicit_price_stress():
    bond = position("IL", "Israeli fixed rate government bond", "GOVERNMENT_BOND", "ILS", "IL")
    verified = position("ZERO", "Nominal shekel zero coupon", "GOVERNMENT_BOND", "ILS", "IL", value=-25_000,
                        stress_risk={"parameters": {"instrument_kind": "sovereign_bond", "plain_nominal_noncallable": True,
                            "pricing_model": "zero_coupon_continuous", "zero_coupon_confirmed": True,
                            "maturity_date": (date.today() + timedelta(days=365)).isoformat()}})
    unrelated = position("SHARE", "Ordinary share", "EQUITY", "ILS", "IL")
    inputs = {"absolute": 1, "probabilityBasis": "Absolute", "impactMagnitude": .07}
    def case(positions, **overrides):
        return {"id": "gulf_bonds", "positions": positions, "inputs": {**inputs, **overrides}}
    missing, known, mixed, stressed, short, stock = evaluate([
        case([bond]), case([verified]), case([bond, verified]), case([bond, verified], priceShockProvided=True),
        case([verified], priceShockProvided=True), case([unrelated], priceShockProvided=True)])
    assert (missing["matched"], missing["unknownDuration"], missing["duration"]) == (["IL"], ["IL"], "unknown")
    assert missing["amount"] is None and missing["reason"] == "missing_duration"
    assert known["duration"] == "complete" and known["amount"] is None and known["reason"] == "missing_magnitude"
    assert mixed["duration"] == "partial" and mixed["amount"] is None
    assert stressed["duration"] == "partial" and stressed["amount"] == pytest.approx(-5_250)
    assert (stressed["gross"], stressed["net"]) == (125_000, 75_000)
    assert short["amount"] == pytest.approx(1_750)
    assert stock["coverage"] == "none" and stock["amount"] is None


def test_treasury_issuer_and_collateral_across_signed_stresses():
    treasury = position("UST", "Long-term fixed rate US Treasury Bond", "GOVERNMENT_BOND", value=75_000)
    cases, expected = [], []
    for (label, asset), prior, shock, collateral_value in product((
        ("Long-Term Fixed Rate Corporate Bond Secured by US Treasury Bonds", "CORPORATE_BOND"),
        ("Long-Term Fixed Rate Note Collateralized by U.S. Treasury Bonds", "CORPORATE_BOND"),
        ("Long-Term Fixed Rate Corporate Note Linked to US Treasury Bonds", "BOND"),
        ("Long-Term Fixed Rate Corporate Bond Benchmarked to US Treasury Bonds", "BOND"),
        ("Long-Term Fixed Rate Corporate Note Backed by US Treasury Bonds", "BOND"),
    ), (0, .24, .7, 1), (0, .035, .08), (-95_000, 95_000)):
        collateral = position("CORP", label, asset, value=collateral_value)
        cases.append({"id": LONG_US, "positions": [treasury, collateral], "inputs": {
            "absolute": prior, "probabilityBasis": "Absolute", "priceShockProvided": True,
            "impactMagnitude": shock}})
        expected.append(-75_000 * shock * prior)
    assert len(cases) == 120
    for row, amount in zip(evaluate(cases), expected, strict=True):
        assert row["matched"] == ["UST"] and row["unknown"] == []
        assert row["coverage"] == "complete" and row["gross"] == row["net"] == 75_000
        assert row["amount"] == pytest.approx(amount)

    checks = [
        (position("CA", "Long-term Canadian fixed rate bond benchmarked to US Treasury bonds",
                  "SOVEREIGN_BOND", country="Canada"), [], []),
        (position("AMB", "Long-term fixed rate note secured by US Treasury bonds", "BOND"), [], ["AMB"]),
        (position("SOV", "Long-term fixed rate obligation", "SOVEREIGN_BOND"), ["SOV"], []),
        (position("MUNI", "Long-term fixed rate municipal bond", "GOVERNMENT_BOND"), [], ["MUNI"]),
        (position("FUND", "Long-term US Treasury Bond ETF", "ETF"), ["FUND"], []),
        (position("MIX", "Long-Term US Treasury Bonds and Corporate Bonds ETF", "ETF"), [], ["MIX"]),
        (position("MIX", "Long-Term U.S. Treasury Bond and State Municipal Bond Fund", "FUND"), [], ["MIX"]),
        (position("MIX", "Long-Term US Treasury Bond and Corporate Note Fund", "FUND"), [], ["MIX"]),
        (position("FUND", "Long-Term US Treasury Bond ETF", "ETF", stress_risk={
            "issuer_identity_verified": True, "issuer_name": "Example Fund Management"}), ["FUND"], []),
        (position("SOV", "Long-term fixed rate obligation", "BOND", stress_risk={
            "issuer_identity_verified": True, "issuer_name": "United States Department of the Treasury"}), ["SOV"], []),
    ]
    for issuer in ("City of New York", "Acme Bank Corp.", "US Treasury Secured Lending Trust"):
        checks.append((position("OTHER", "Long-Term U.S. Treasury Bond", "BOND", stress_risk={
            "issuer_identity_verified": True, "issuer_name": issuer}), [], []))
    for (_, matched, unknown), row in zip(checks, evaluate([
            {"id": LONG_US, "positions": [item]} for item, _, _ in checks]), strict=True):
        assert (row["matched"], row["unknown"]) == (matched, unknown)


def test_single_metal_exclusions_preserve_mixed_and_unknown_commodity_coverage():
    names_and_unknowns = [
        ("Physical Platinum Shares ETF", False), ("קרן פלטינה פיזית", False),
        ("Physical Palladium Shares ETF", False), ("Physical Silver Shares ETF", False),
        ("Sprott Physical Gold and Silver Trust", True), ("Gold and Platinum Bullion Fund", True),
        ("Diversified Precious Metals Index Fund", True), ("Physical Bullion Fund", True),
        ("Physical Platinum and Other Precious Metals Fund", True),
        ("Physical Gold and Other Precious Metals Trust", True), ("קרן פיזית בזהב ופלטינה", True),
        ("קרן פיזית זהב וכסף", True),
    ]
    inputs = {"absolute": .35, "probabilityBasis": "Absolute", "impactMagnitude": .06}
    gold = position("GOLD", "Physical Gold Shares ETF", "ETF")
    for (name, uncertain), row in zip(names_and_unknowns, evaluate([
            {"id": GOLD, "positions": [gold, position("OTHER", name, "ETF")], "inputs": inputs}
            for name, _ in names_and_unknowns]), strict=True):
        assert row["matched"] == ["GOLD"], name
        assert row["unknown"] == (["OTHER"] if uncertain else []), name
        assert row["coverage"] == ("partial" if uncertain else "complete"), name
        assert row["amount"] == pytest.approx(2_100)


def test_scheduled_monitor_and_dashboard_use_identical_saved_classification():
    # portfolioExposure evaluates retrieval dates against the UTC day.
    today = datetime.now(timezone.utc).date()
    items = [
        position("CORP", "Corporate note 2032", "BOND", stress_risk={
            "parameters": {"instrument_kind": "corporate_bond"}, "credit_rating": rating("BB")}),
        position("912810AAA", "Long-duration fixed rate", "BOND", country="", market_data={
            "provider": "treasury_direct", "status": "ok", "retrieved_at": today.isoformat(),
            "source_url": "https://www.treasurydirect.gov/auctions/announcements-data-results/",
            "request": {"kind": "bond", "identifier": "912810AAA"},
            "security": {"cusip": "912810AAA", "currency": "USD", "kind": "bond",
                         "issuer": "United States Department of the Treasury"},
            "details": {"security_type": "Bond", "floating_rate": False, "inflation_protected": False}}),
        position("FUND", "Shekel Fund", "ETF", "ILS", "IL", exposure_profile={"asset_focus": "money_market"}),
        position("SHARE", "Ordinary share", "STOCK", "ILS", "IL"),
        position("ZERO", "Israeli fixed-rate government bond", "GOVERNMENT_BOND", "ILS", "IL",
                 stress_risk={"parameters": {"instrument_kind": "sovereign_bond", "plain_nominal_noncallable": True,
                     "pricing_model": "zero_coupon_continuous", "zero_coupon_confirmed": True,
                     "maturity_date": (today + timedelta(days=365)).isoformat()}}),
    ]
    raw = []
    for row in items:
        item = row["item"]
        item["holding"]["market_value"] = row["value"]
        item["price_ranges"] = {"1m": {"current": 10, "current_date": today.isoformat()}}
        raw.append(item)
    quotes = [{"pair": "USD/ILS", "quote": {"rate": 3.6, "time": today.isoformat()}}]
    expected = [{**row, "value": row["value"] * (3.6 if row["item"]["holding"]["currency"] == "USD" else 1)} for row in items]
    projected = macro_monitor.positions_for_monitor(raw, quotes, "ILS", today)
    cases = [{"id": node, "positions": positions} for node in (HY, LONG_US, MONEY, "gulf_bonds")
             for positions in (expected, projected)]
    dashboard_hy, monitor_hy, dashboard_us, monitor_us, dashboard_cash, monitor_cash, rates, monitor_rates = evaluate(cases)
    assert dashboard_hy == monitor_hy and monitor_hy["matched"] == ["CORP"]
    assert dashboard_us == monitor_us and monitor_us["matched"] == ["912810AAA"]
    assert dashboard_cash == monitor_cash and monitor_cash["matched"] == ["FUND"]
    assert rates == monitor_rates and rates["duration"] == "partial" and rates["unknownDuration"] == ["912810AAA"]
    for invalid_rate in (0, -1, None, "3.6", float("nan")):
        bad_quote = [{"pair": "ILS/USD", "quote": {"rate": invalid_rate, "time": today.isoformat()}}]
        assert macro_monitor.positions_for_monitor(raw, bad_quote, "ILS", today) is None
    quotes[0]["quote"]["time"] = (today + timedelta(days=1)).isoformat()
    assert macro_monitor.positions_for_monitor(raw, quotes, "ILS", today) is None


def test_scheduled_monitor_emits_only_fully_classified_leaves_and_respects_income_units():
    today = date.today()
    def run(scope, holdings, assumptions=None):
        rule = macro_monitor.validate_rule({"scope": scope, "enabled": True, "threshold": .01,
                                            "sides": ["upside", "downside"], "assumptions": assumptions}, "tester")
        published = {scope: {"scope": scope, "status": "estimated", "probabilities": {scope: .5},
                             "observed_on": today.isoformat(), "calculated_on": today.isoformat(),
                             "horizon": (today + timedelta(days=7)).isoformat()}}
        result, = macro_monitor.evaluate(rule, published, holdings, "ILS")
        return result

    credit = [position("HY", "High Yield Corporate Bond", "BOND"),
              position("NO-GRADE", "Corporate note 2035", "CORPORATE_BOND"),
              position("GOLD", "Physical Gold Bullion Fund", "ETF")]
    partial = run("global_credit", credit)
    gold, = partial["matches"]
    assert partial["status"] == "partial" and gold["side"] == "upside"
    assert gold["holdings"] == ["GOLD"]
    assert gold["amount"] == pytest.approx(100_000 * .5 * .85 * .62 * .06)

    bullion = position("GOLD", "Physical Gold Shares ETF", "ETF")
    platinum = position("PPLT", "Physical Platinum Shares ETF", "ETF")
    result = run("russia_ukraine", [bullion, platinum])
    gold_alert, = result["matches"]
    assert gold_alert["holdings"] == ["GOLD"] and gold_alert["amount"] == pytest.approx(2_100)
    mixed = position("CEF", "Sprott Physical Gold and Silver Trust", "CLOSED_END_FUND")
    assert run("russia_ukraine", [bullion, mixed]) == {"id": "russia_ukraine", "status": "partial", "matches": []}

    funds = [position("LONG", "Shekel Money Market Fund", "MUTUALFUND", "ILS", "IL"),
             position("SHORT", "קרן כספית שקלית", "MUTUALFUND", "ILS", "IL", value=-150_000)]
    missing = run("israel_fiscal", funds, {"impactOverrides": {"isf_money_fund": .1}})
    assert missing == {"id": "israel_fiscal", "status": "partial", "matches": []}
    contrary = run("israel_fiscal", funds, {"incomeAssumptions": {"isf_money_fund": {"annualYieldChange": -.024, "months": 3}}})
    assert contrary == {"id": "israel_fiscal", "status": "partial", "matches": []}
    supplied = {"incomeAssumptions": {"isf_money_fund": {"annualYieldChange": .02, "months": 6}}}
    income, = run("israel_fiscal", funds, supplied)["matches"]
    assert (income["impact_kind"], income["side"], income["magnitude"]) == ("income", "downside", None)
    assert income["income_assumption"] == supplied["incomeAssumptions"]["isf_money_fund"]
    assert income["amount"] == pytest.approx(-50_000 * .5 * .8 * .70 * .75 * .85 * .02 * 6 / 12)


def test_monitor_assembles_current_saved_portfolio_without_losing_instrument_evidence(monkeypatch):
    from app import main

    today = date.today()
    item = {"holding": {"symbol": "CORP", "currency": "ILS", "asset_class": "BOND", "market_value": 35_000},
            "price_ranges": {"1m": {"current": 102, "current_date": today.isoformat()}}}
    monkeypatch.setattr(main, "_macro_monitor_today", lambda: today)
    monkeypatch.setattr(main, "portfolio_cache_signature", lambda: "current")
    monkeypatch.setattr(main, "_risk_history_saved_fx", lambda *_: {"quotes": []})
    monkeypatch.setattr(main, "_portfolio_cache", {"signature": "current", "payload": {"items": [item]}})
    monkeypatch.setattr(main.stress_risk_inputs, "revision", lambda: "current-ratings")
    def enrich(items):
        assert items == [item]
        return [{**item, "stress_risk": {"parameters": {"instrument_kind": "corporate_bond"}, "credit_rating": rating("BB")}}]
    monkeypatch.setattr(main.stress_risk_inputs, "enrich", enrich)
    pos, currency = main._macro_monitor_portfolio()
    assert currency == "ILS"
    row, = evaluate([{"id": HY, "positions": pos}])
    assert row["matched"] == ["CORP"]

    stale = {"signature": "old", "payload": {"items": []}}
    monkeypatch.setattr(main, "_portfolio_cache", stale)
    monkeypatch.setattr(main, "enriched_local_holdings", lambda *, cached_only: [item] if cached_only else [])
    monkeypatch.setattr(main, "_serialized_portfolio_payload", lambda analyses, _: {"items": analyses})
    assert main._macro_monitor_portfolio() == (pos, "ILS")
    changes = iter(["previous-ratings", "new-ratings"])
    monkeypatch.setattr(main.stress_risk_inputs, "revision", lambda: next(changes))
    assert main._macro_monitor_portfolio() == (None, "ILS")
