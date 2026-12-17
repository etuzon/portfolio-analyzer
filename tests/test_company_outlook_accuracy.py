"""F-013 presents the frozen annual comparison, separate from all-grade averages."""
from datetime import datetime
import json
from pathlib import Path

import pytest

from isolated_runtime import require_pytest_runtime

require_pytest_runtime()

from app import main
from app.outlook_scoring import OUTLOOK_MODEL_VERSION
from test_company_outlook_evaluation_frontend import run_js
from test_outlook_scoring_v5 import research
from test_outlook_validation import baseline, cohort, evaluate, save_forecast, store_and_clock

ROOT = Path(__file__).resolve().parents[1]


def mixed_history(store, clock):
    a = save_forecast(store, "A", horizon_date="2026-05-27")  # 360 days
    b = save_forecast(store, "B")
    c = save_forecast(store, "C", direction="neutral")
    save_forecast(store, "WAIT")
    withheld = save_forecast(store, "GAP")
    repeated = save_forecast(store, "B", horizon_date="2027-06-01")
    other = save_forecast(store, "OTHER", horizon_date="2027-06-01")
    bad = save_forecast(store, "BAD")
    past = save_forecast(store, "PAST", baseline={**baseline(), "batch": {"id": "historical"}})
    old = save_forecast(store, "OLD", model_version="report-outlook-v5")
    evaluate(store, clock, a)
    evaluate(store, clock, b, correct=False)
    # Equality at +1pp / +0.5pp is neutral. This is the sole neutral outcome.
    clock["now"] = "2026-03-06T00:41:00+02:00"
    evaluate(store, clock, c, advance=False, actual_overrides={"revenue_growth_percent": 11, "net_margin_percent": 10.5})
    store.evaluate_company_report_prediction(withheld["id"], {"retryable": True}, "inconclusive", None, "")
    evaluate(store, clock, repeated)
    evaluate(store, clock, other, correct=False)
    evaluate(store, clock, bad, grade=0)  # Contradicts the observed direction.
    evaluate(store, clock, past)
    evaluate(store, clock, old)
    return store.company_report_history()


def test_accuracy_follows_saved_horizon_and_utc_outcomes_across_company_filters(store_and_clock, monkeypatch):
    store, clock = store_and_clock
    all_data = mixed_history(store, clock)
    before = store.list_company_report_predictions()
    monkeypatch.setattr(main, "local_store", store)
    data = main.company_outlook_predictions("a")
    assert [row["symbol"] for row in data["items"]] == ["A"]
    assert data["items"][0]["horizon_months"] == 12
    assert data["items"][0]["comparison_verified"] is True
    assert data["scorecard"] == all_data["scorecard"]
    gate = data["scorecard"]["quality_gate"]
    assert gate["eligible_count"] == 4 and gate["matched_count"] == 2
    assert gate["legacy_count"] == 1
    assert set(gate["by_horizon"]) == {"12", "24"}
    twelve = gate["by_horizon"]["12"]
    assert (twelve["eligible_count"], twelve["matched_count"], twelve["always_neutral_matches"]) == (3, 2, 1)
    assert (twelve["pending_count"], twelve["withheld_count"], twelve["excluded_count"]) == (1, 1, 2)
    assert twelve["evaluated_from"] == "2026-03-01"
    assert twelve["evaluated_to"] == "2026-03-05"
    assert twelve["validation_accuracy_percent"] == 66.67
    assert twelve["accuracy_lower_bound_percent"] == 20.77
    assert twelve["passed"] is False
    other = gate["by_horizon"]["24"]
    assert other["eligible_count"] == other["excluded_count"] == 1
    assert other["matched_count"] == other["validation_accuracy_percent"] == 0
    assert store.list_company_report_predictions() == before


@pytest.mark.parametrize("count,hits,passed", [(29, 29, False), (30, 27, False), (30, 28, True)])
def test_window_decisions_use_original_gate(store_and_clock, count, hits, passed):
    store, clock = store_and_clock
    cohort(store, clock, count=count, hits=hits)
    gate = store.company_report_scorecard()["quality_gate"]
    group = gate["by_horizon"]["12"]
    assert gate["passed"] is group["passed"] is passed
    assert group["eligible_count"] == count
    assert group["matched_count"] == hits
    assert group["validation_accuracy_percent"] == gate["validation_accuracy_percent"]
    assert group["accuracy_lower_bound_percent"] == gate["accuracy_lower_bound_percent"]


def test_unverified_comparison_or_window_cannot_borrow_verified_annual_results(store_and_clock):
    store, clock = store_and_clock
    altered = baseline()
    altered["evaluation_contract"]["report_selection"] = "next_quarter"
    quarter = save_forecast(store, "Q", baseline=altered)
    assert quarter["comparison_verified"] is False
    for i, cutoff in enumerate(["2026-05-28", "2025-06-01", "2030-06-01"]):
        assert save_forecast(store, f"X{i}", horizon_date=cutoff)["horizon_months"] is None
    waiting = save_forecast(store, "WAIT")
    duplicate = save_forecast(store, "WAIT", horizon_date="2027-06-01")
    evaluate(store, clock, duplicate)
    gate = store.company_report_history()["scorecard"]["quality_gate"]
    assert set(gate["by_horizon"]) == {"12", "24"}
    assert waiting["horizon_months"] == 12
    assert gate["by_horizon"]["12"]["pending_count"] == 1
    assert gate["by_horizon"]["12"]["excluded_count"] == 1
    assert gate["by_horizon"]["24"]["excluded_count"] == 1
    for group in gate["by_horizon"].values():
        assert not group["passed"] and group["eligible_count"] == 0
        assert group["validation_accuracy_percent"] is group["accuracy_lower_bound_percent"] is None
        assert group["evaluated_from"] is group["evaluated_to"] is None


def test_analysis_and_saved_record_share_the_same_comparison_and_cutoff(research, monkeypatch):
    class FixedDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2026, 7, 1, tzinfo=tz)

    monkeypatch.setattr(main, "datetime", FixedDateTime)
    analyze, _, store = research
    for as_of, mode in [("", "prospective"), ("2026-04-01", "historical")]:
        result = analyze(save_prediction=True, horizon_months=18, as_of_date=as_of)
        record = result["prediction_record"]
        item = next(row for row in store.company_report_history()["items"] if row["id"] == record["id"])
        assert record["horizon_months"] == item["horizon_months"] == 18
        assert record["mode"] == item["baseline"]["validation_evidence"]["mode"] == mode
        assert record["comparison_verified"] is item["comparison_verified"] is True
        assert result["model_version"] == item["model_version"] == OUTLOOK_MODEL_VERSION


def test_accuracy_render_uses_same_verified_cases_in_both_languages(store_and_clock):
    rows = mixed_history(*store_and_clock)
    run_js("const historyData=" + json.dumps(rows) + r""";
const get = symbol => historyData.items.find(it => it.symbol===symbol);
const panel = (row, data=historyData) => companyOutlookAccuracyHTML(row,data).replace(/<[^>]*>/g,' ');
const row = get("A");
const group = historyData.scorecard.quality_gate.by_horizon['12'];
const current = {score: row.score, direction:row.direction, model_version:row.model_version,
 evaluation_contract:row.baseline.evaluation_contract, prediction_record:{...row,mode:"prospective"}};
nodes.companyOutlookAccuracy = {dataset:{},querySelector:()=>null};
state.companyOutlook = current;
for(const language of ['en','he','en']){
 state.language = language;
 renderCompanyOutlookHistory(historyData);
 const visible = panel(row);
 assert.equal(visible,panel(current));
 assert.match(nodes.companyOutlookAccuracy.innerHTML,/2\/3 · 66.67%/);
 assert.match(visible,/1\/3 · 33.33/);
 assert.match(visible,/20.77%/);
 assert.match(visible,/01\/03\/2026 – 05\/03\/2026/);
 assert.ok(visible.includes(t('Not validated')) && visible.includes(t('Too few results to assess reliability.')));
 for(const [key,n] of [['Eligible results',3],['Pending reports',1],['Grades withheld',1],['Excluded forecasts',2]]){
   assert.ok(visible.replace(/\s+/g,' ').includes(t(key)+' '+n));
 }
 assert.match(panel(get('OTHER')),/0\/1 · 0%/);
 assert.doesNotMatch(visible,language==='he'?/[a-z]/i:/[א-ת]/);
 assert.ok(nodes.companyOutlookHistory.innerHTML.includes(t('Actual')+' · '+t('Negative')));
 assert.ok(nodes.companyOutlookScorecard.innerHTML.includes(t('All models and backtests')));
}
for(const invalid of [get('OLD'),get('PAST'),{...row,horizon_months:null},{...row,comparison_verified:false},
 {...row,backtest:true},{...row,peerResearch:true},{...row,score:null}]){
 assert.doesNotMatch(panel(invalid),/%/);
}
for(const changes of [{matched_count:4},{passed:true},{validation_method:"historical"},
 {evaluated_from:"2026-02-30"},{validation_accuracy_percent:88},{accuracy_lower_bound_percent:null}]){
 const copy=structuredClone(historyData);
 Object.assign(copy.scorecard.quality_gate.by_horizon['12'],changes);
 assert.doesNotMatch(panel(row,copy),/%/);
}
assert.doesNotMatch(panel(row,{scorecard:{accuracy_percent:100}}),/%/);
""")


def test_zero_eligible_refresh_failure_retry_and_signout(store_and_clock):
    store, _ = store_and_clock
    save_forecast(store)
    rows = store.company_report_history()
    run_js("const initial=" + json.dumps(rows) + r""";
(async()=>{
 const row=initial.items[0];
 const host=nodes.companyOutlookAccuracy={dataset:{},querySelector:()=>null};
 state.companyOutlook={...row,prediction_record:{...row,mode:"prospective"}};
 for(const language of ['he','en']){
   state.language=language;
   renderCompanyOutlookHistory(initial);
   assert.ok(host.innerHTML.includes(t('Awaiting results')));
   assert.ok(!host.innerHTML.includes('0/0')&&!host.innerHTML.includes('· 0%'));
   assert.ok(!host.innerHTML.includes('Wilson'));
   assert.ok(host.innerHTML.includes(t('No eligible annual outcomes have been graded yet.')));
 }
 const loading=loadCompanyOutlookHistory('ACME');
 requests[0].reject(new Error("hidden details"));
 await assert.rejects(loading);
 assert.ok(!host.innerHTML.includes('Awaiting results')&&!host.innerHTML.includes('hidden details'));
 assert.ok(nodes.companyOutlookScorecard.innerHTML.includes('data-reload-outlook-history'));
 const retry=loadCompanyOutlookHistory('ACME');
 assert.equal(requests[1].path,'/api/company-outlook/predictions?symbol=ACME');
 requests[1].resolve(initial);await retry;
 assert.ok(host.innerHTML.includes('Awaiting results'));
 assert.ok(!nodes.companyOutlookScorecard.innerHTML.includes('data-reload-outlook-history'));
 resetCompanyOutlookHistoryUi();
 assert.ok(host.hidden);
 assert.equal(host.innerHTML,"");
 assert.equal(state.companyOutlook,null);
})().catch(e=>{console.error(e);process.exitCode=1});
""")


def test_forecast_accuracy_help_and_script_order_are_localized():
    html = (ROOT / "web/index.html").read_text()
    paragraphs = [line.strip()[3:-4] for line in html.splitlines() if line.strip().startswith((
        "<p>After Analyze and save,", "<p>Accuracy shows correct", "<p>The outcome is positive when",
        "<p>Awaiting results means"))]
    assert len(paragraphs) == 4
    assert html.index('/company-outlook-accuracy.js?') < html.index('/app.js?')
    run_js("for (const text of " + json.dumps(paragraphs) + r"""){
      assert.match(t(text),/[א-ת]/);
      assert.doesNotMatch(t(text),/[a-z]/i);
      assert.equal(window.PortfolioI18n.translate(text,'en'),text);
    }""")


@pytest.mark.parametrize("change", ["model", "numeric", "boolean", "cutoff"])
def test_malformed_comparison_cannot_earn_a_hit(store_and_clock, change):
    store, clock = store_and_clock
    original = baseline()
    if change == "model":
        original["model_version"] = "report-outlook-v5"
    elif change == "numeric":
        original["evaluation_contract"]["revenue_tolerance_pp"] = True
    elif change == "boolean":
        original["evaluation_contract"]["require_full_cohort"] = 1
    record = save_forecast(store, baseline=original)
    evaluate(store, clock, record)
    if change == "cutoff":
        # Simulate a damaged saved record. The normal writer canonicalizes dates.
        with store._connect() as conn:
            conn.execute("UPDATE company_report_predictions SET horizon_date = ? WHERE id = ?",
                         ("2026-05-27suffix", record["id"]))
    data = store.company_report_history()
    item = data["items"][0]
    assert item["accuracy_score"] == 100  # This read never rewrites the stored grade.
    assert item["horizon_months"] is None or item["comparison_verified"] is False
    gate = data["scorecard"]["quality_gate"]
    assert gate["eligible_count"] == 0
    assert all(v["eligible_count"] == 0 for v in gate["by_horizon"].values())


def test_rounding_cannot_create_an_advantage_or_hide_a_failed_bound(store_and_clock):
    store, clock = store_and_clock
    records = [save_forecast(store, f"N{i}", direction="neutral") for i in range(32)]
    for i, row in enumerate(records):
        if i < 25:
            evaluate(store, clock, row, actual_overrides={"revenue_growth_percent": 10, "net_margin_percent": 10})
        else:
            evaluate(store, clock, row, correct=False)
    tied = store.company_report_history()
    group = tied["scorecard"]["quality_gate"]["by_horizon"]["12"]
    assert group["validation_accuracy_percent"] == group["always_neutral_accuracy_percent"] == 78.12
    cohort(store, clock, count=42, hits=37, payload_changes={"horizon_date": "2027-06-01"})
    near = store.company_report_history()
    gate = near["scorecard"]["quality_gate"]["by_horizon"]["24"]
    assert gate["accuracy_lower_bound_percent"] == 75 and not gate["passed"]
    run_js("const tied=" + json.dumps(tied) + ";const near=" + json.dumps(near) + r""";
const others=near.items.filter(row=>row.horizon_months===24);
for (const language of ['en','he']){
 state.language=language;
 const large={eligible_count:5003,matched_count:3752,always_neutral_matches:3752,target_accuracy_percent:75,
   validation_accuracy_percent:75,always_neutral_accuracy_percent:75};
 for(const field of ["validation_accuracy_percent","always_neutral_accuracy_percent"]){
   assert.equal(companyOutlookRateText(large,field),"<75");
 }
 const rendered=companyOutlookAccuracyHTML(tied.items[0],tied);
 assert.equal(rendered.split("25/32 · 78.12%").length-1,2);
 const threshold=companyOutlookAccuracyHTML(others[0],near);
 assert.ok(threshold.includes('&lt;75%') && threshold.includes(t('Not validated')));
 renderCompanyOutlookHistory({items:others.slice(0,1),scorecard:{quality_gate:near.scorecard.quality_gate.by_horizon['24']}});
 assert.ok(nodes.companyOutlookScorecard.innerHTML.includes('&lt;75%'));
}""")


def test_missing_group_retry_and_language_change_between_check_and_failed_refresh(store_and_clock):
    store, _ = store_and_clock
    save_forecast(store, id="p1")
    data = store.company_report_history()
    run_js("const fixture=" + json.dumps(data) + r""";
(async()=>{
 const row = fixture.items[0];
 const stale = structuredClone(fixture);
 stale.scorecard.quality_gate.by_horizon={};
 assert.ok(companyOutlookAccuracyHTML(row,stale).includes("data-reload-outlook-history"));
 renderCompanyOutlookHistory(fixture);
 const checking=evaluateCompanyOutlookPrediction("p1");
 requests[0].resolve({...row,actual_direction:"negative",accuracy_score:0});
 await flush();
 assert.equal(state.companyOutlookHistoryData.items[0].accuracy_score,0);
 state.language="en";
 renderCompanyOutlookHistory(state.companyOutlookHistoryData);
 assert.ok(nodes.companyOutlookHistory.innerHTML.includes("Updating forecast accuracy"));
 assert.ok(!nodes.companyOutlookHistory.innerHTML.includes("Awaiting results"));
 requests[1].reject(new Error("read failed"));
 await checking;
 assert.equal(state.companyOutlookHistory[0].actual_direction,"negative");
 assert.ok(nodes.companyOutlookHistory.innerHTML.includes("Actual · Negative"));
 assert.ok(nodes.companyOutlookScorecard.innerHTML.includes("data-reload-outlook-history"));
 assert.ok(!nodes.companyOutlookHistory.innerHTML.includes("Awaiting results"));
})().catch(e=>{console.error(e);process.exitCode=1});
""")
