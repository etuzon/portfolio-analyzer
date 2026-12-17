"""Only isolated fixtures, packaged public historical outcomes and synthetic filings."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
from threading import Event

import pytest
from fastapi.testclient import TestClient

from isolated_runtime import require_pytest_runtime

require_pytest_runtime()

from app import local_portfolio, main, outlook_monitor
from app.company_outlook_report_checks import CompanyOutlookReportChecks, RUN_KEY
from app.outlook_statistics import wilson
from test_outlook_validation import baseline, save_forecast, evaluate, cohort, store_and_clock
from test_scheduling import schedule_environment
from test_portfolio_ai_research_integration import login


URL = "/api/company-outlook/monitor"
NOW = datetime(2026, 12, 17, tzinfo=timezone.utc)


def snap(store):
    return outlook_monitor.snapshot(store, NOW)


def test_read_only_authenticated_monitor_and_research_stop(schedule_environment):
    client, auth, _, _ = schedule_environment
    assert TestClient(main.app).get(URL).status_code == 401
    viewer, _ = login(auth, role="Viewer", suffix="monitor")
    response = viewer.get(URL)
    assert response.status_code == 200 and "no-store" in response.headers["cache-control"]
    data = response.json()
    assert data["gate"]["eligible_count"] == 0
    assert data["director"]["accuracy"] is data["director"]["lower"] is None
    assert data["director"]["campaign"] == "review_stop" and data["director"]["stagnation"] == 8
    assert not data["director"]["promotion"] and not data["last_review"]
    assert sum(w["count"] for w in data["windows"] if not w["supplement"]) == 2111
    assert [h["cycle"] for h in data["history"]] == list(range(1, 31))
    assert [h["qa"] for h in data["history"][-8:]] == ["rejected"]*5 + ["passed"]*3
    assert {a["objective"] for a in data["assessments"]} == set("ABCDE")
    assert all(h["en"] and h["he"] for h in data["assessments"]+data["history"])
    assert viewer.post(URL).status_code in (403, 405)
    assert client.get(URL, headers={"Accept-Encoding":"identity"}).json() == data


def test_exposed_comparisons_match_published_denominators():
    panels = {p["key"]:p for p in json.loads(outlook_monitor.history_bytes())}
    assert all(p["kind"] == "historical" for p in panels.values())
    for key, n, hits in [
        ("warning",665,dict(combined=295,pressure=286)), ("quality",506,dict(annual=387,both=392)),
        ("q1",744,dict(q3=458,v7=442,v6=304,nine=410)), ("annual",500,dict(q3=275,v7=255,prior=208)),
        ("underway",723,dict(nine=600,v7=601)), ("long",296,dict(q3=137,v7=127)),
        ("profit",332,dict(gross=178,overhead=184,shared=93,flat=0)),
        ("sales",682,dict(q3=460,nine=448)), ("net",663,dict(prior=347,q3=331)),
    ]:
        panel = panels[key]
        assert len([r for r in panel["rows"] if not r["reason"]]) == n
        for m, k in hits.items():
            item = panel["stats"][m]
            assert (item["n"], item["correct"], item["incorrect"]) == (n,k,n-k)
            assert item["coverage"] == pytest.approx(100*n/len(panel["rows"]))
        for pair in panel["comparisons"].values():
            assert pair["n"] == n
            assert set(pair["omissions"]) == {"issuer","sector","industry","group","year"}
            assert pair["low"] <= pair["high"]
            assert 0 <= pair["adjusted_p"] <= 1
    pressure = panels["warning"]["stats"]["pressure"]
    assert (pressure["tp"],pressure["tn"],pressure["fp"],pressure["fn"]) == (215,71,332,47)
    assert (pressure["serious_hits"], pressure["serious"], pressure["reviews"], pressure["lead_days"]) == (51,53,618,441)
    assert pressure["balanced"] == pytest.approx(50*(215/262+71/403))
    assert pressure["precision"] == pytest.approx(100*215/547)
    assert panels["q1"]["stats"]["q3"]["opposite"] == 29
    assert panels["quality"]["stats"]["both"]["lower"] == pytest.approx(73.63, abs=.005)
    gross = panels["profit"]["stats"]["gross"]
    assert [gross[k] for k in ("mae","median_ae","bias")] == pytest.approx([23.97,5.92,-8.88], abs=.005)
    assert panels["profit"]["comparisons"]["gross"]["losses"] == 210
    assert panels["profit"]["comparisons"]["gross"]["delta"] == pytest.approx(3.69, abs=.005)
    assert panels["annual"]["comparisons"]["v7"]["delta"] == -4
    assert all(r["published"] for r in panels["q1"]["rows"] if not r["reason"])


@pytest.mark.parametrize("n,hits,passes", [(29,29,False),(30,27,False),(30,28,True)])
def test_review_uses_native_gate_not_rounded_rates(store_and_clock,n,hits,passes):
    store, clock = store_and_clock
    cohort(store,clock,count=n,hits=hits)
    data = snap(store)
    assert data["gate"]["passed"] is passes
    assert data["director"]["lower"] == pytest.approx(wilson(hits,n)[0])
    assert not data["director"]["promotion"]
    assert not data["studies"][1]["rows"]  # No retroactive prior-year direction.
    assert data["studies"][0]["comparisons"]["v6"]["low"] is None  # one origin
    assert data["studies"][0]["stats"]["v6"]["groups"] == 1  # shared peers


def test_terminal_grade_and_deleted_first_record_survive_retries_and_restart(store_and_clock):
    store, clock = store_and_clock
    original = save_forecast(store)
    retry = save_forecast(store)
    evaluate(store, clock, original, correct=False)
    store.delete_company_report_prediction(original["id"])
    evaluate(store, clock, retry)
    loaded = local_portfolio.LocalPortfolioStore(store.path)
    data = snap(loaded)
    assert (data["gate"]["eligible_count"],data["gate"]["matched_count"]) == (1,0)
    assert data["studies"][0]["rows"][0]["removed"]
    assert data["studies"][0]["rows"][1]["reason"] == "duplicate_economic_outcome"
    assert data["director"]["accuracy"] == 0


def test_concurrent_grading_and_reviews_are_idempotent(store_and_clock):
    store, clock = store_and_clock
    original = save_forecast(store)
    with ThreadPoolExecutor(6) as pool:
        grades = list(pool.map(lambda i: evaluate(store, clock, original, correct=bool(i%2)),range(10)))
        list(pool.map(lambda _:outlook_monitor.periodic(store, NOW),range(4)))
    assert len({r["accuracy_score"] for r in grades}) == 1
    data = snap(store)
    assert data["gate"]["eligible_count"] == len(data["reviews"]) == 1
    assert data["last_review"]


def reports(symbol, limit, cutoff):
    is_target = symbol == "ACME"
    revised = is_target and cutoff > "2026-02-15"
    row = dict(fiscal_date="2025-12-31", comparison_fiscal_date="2024-12-31",
               first_filing_date="2026-02-15", filing_date="2026-02-20" if revised else "2026-02-15",
               revenue_growth_percent=(2 if revised else 13) if is_target else 10,
               net_margin_percent=(2 if revised else 12) if is_target else 10)
    return {"reports":[row], "provider_status":{"sec":"ok"}}


@pytest.mark.parametrize("missing", [True, False])
def test_original_only_shadow_and_revision_history(store_and_clock, monkeypatch, missing):
    store,clock = store_and_clock
    base = baseline()
    for member in [base["target"],*base["peers"]]:
        member.update(revenue_growth_percent=10, net_margin_percent=10)
    original = save_forecast(store,baseline=base)
    clock["now"] = "2026-03-01T00:00:00Z"
    monkeypatch.setattr(main,"local_store",store)
    def provider(symbol,limit,cutoff):
        if missing and cutoff == "2026-02-15":
            return {"reports":[]}
        return reports(symbol,limit,cutoff)
    monkeypatch.setattr(main,"_finance_report_payload",provider)
    result = main._evaluate_prediction(original)
    data = snap(store)
    live, shadow = data["studies"]
    assert result["accuracy_score"] == (None if missing else 100)
    assert live["stats"]["v6"]["n"] == shadow["stats"]["prior"]["n"] == int(not missing)
    assert shadow["rows"][0]["models"]["prior"] == 0
    assert any(x["type"] == "revision" and x["growth"] == 2 for x in live["rows"][0]["sources"])
    if not missing:
        assert live["rows"][0]["gaps"] == {"growth":3,"margin":2}
        assert live["rows"][0]["published"] == "2026-02-15"
        assert shadow["comparisons"]["prior"]["losses"] == 1
        assert result["baseline"] == base


def test_no_credit_for_target_or_peer_known_before_issue(store_and_clock,monkeypatch):
    store,clock = store_and_clock
    row = save_forecast(store)
    clock["now"] = "2026-03-01T00:00:00Z"
    monkeypatch.setattr(main,"local_store",store)
    def provider(symbol,*args):
        payload = reports(symbol,*args)
        if symbol == "P2":
            payload["reports"][0]["first_filing_date"] = "2025-06-01"
        return payload
    monkeypatch.setattr(main,"_finance_report_payload",provider)
    assert main._evaluate_prediction(row)["accuracy_score"] is None
    assert snap(store)["gate"]["eligible_count"] == 0


def test_recovery_requires_authorized_initiator_and_skips_completed(store_and_clock):
    store,clock = store_and_clock
    a = save_forecast(store)
    pending = save_forecast(store,"B")
    evaluate(store,clock,a)
    completed, calls = Event(), []
    def check(row, *_args, **_kwargs):
        calls.append(row["id"])
        completed.set()
        return row
    store.set_preference(RUN_KEY,dict(trigger="manual",status="running",owner_id="u"))
    checker = CompanyOutlookReportChecks(lambda:store,lambda:None,lambda _:False,check)
    checker.recover()
    assert not calls
    checker = CompanyOutlookReportChecks(lambda:store,lambda:None,lambda user:user=="u",check)
    checker.recover()
    assert completed.wait(5) and calls == [pending["id"]]
    assert "owner_id" not in checker.status()["run"]


def test_unverified_import_cannot_displace_first_or_join_clusters(store_and_clock):
    store, clock = store_and_clock
    original = save_forecast(store)
    evaluate(store, clock, original)
    trusted = store.outlook_audit()[0][0]
    restored = {**trusted, "id":"unverified", "audit_origin":"import", "actual":{"peers": 1}}
    gate, panels = outlook_monitor.live_studies([restored,trusted],NOW)
    assert gate["matched_count"] == 1 and gate["excluded_counts"] == {"unverified":1}
    assert panels[0]["rows"][1]["reason"] is None


def test_warning_period_and_original_notes_are_separate():
    studies = json.loads(outlook_monitor.history_bytes())
    rows = next(p["rows"] for p in studies if p["key"] == "warning")
    for row in rows:
        if not row["reason"]:
            event = row["warning_period"]
            assert event["current"]-event["prior"] == pytest.approx(event["delta"])
            assert (event["delta"] < -.5) == bool(row["actual"])
    assert sum(bool(r.get("notes")) for s in studies for r in s["rows"]) == 9


@pytest.mark.parametrize("historical", [False, True])
def test_restoring_another_card_cannot_grade_original(store_and_clock, historical):
    store, clock = store_and_clock
    original = save_forecast(store, "OLD")
    backup = store.export_data()
    card = backup["data"]["company_report_predictions"][0]
    card["symbol"] = "ACME"
    if historical:
        data = json.loads(card["baseline"])
        data["validation_evidence"]["mode"] = "historical"
        card["baseline"] = json.dumps(data)
    store.import_data(backup)
    with pytest.raises(ValueError, match="registration mismatch"):
        evaluate(store, clock, store.list_company_report_predictions()[0])
    assert snap(store)["gate"]["eligible_count"] == 0
    store.delete_company_report_prediction(original["id"])
    with pytest.raises(ValueError, match="already registered"):
        save_forecast(store, id=original["id"])


def test_miss_survives_restoration_and_alternate_listing(store_and_clock):
    store, clock = store_and_clock
    a, b = save_forecast(store,"CLASSA"), save_forecast(store,"CLASSB")
    evaluate(store, clock, a, correct=False, actual_overrides={"cik":"0000000123"})
    evaluate(store, clock, b, actual_overrides={"cik":"0000000123"})
    backup = store.export_data()
    for card in backup["data"]["company_report_predictions"]:
        card["thesis"] = "Revised rationale"
    store.import_data(backup)
    for gate in (snap(store)["gate"], store.company_report_scorecard()["quality_gate"]):
        assert (gate["eligible_count"], gate["matched_count"]) == (1,0)


def test_identical_evidence_retry_does_not_duplicate_history(store_and_clock):
    store, _ = store_and_clock
    forecast = save_forecast(store)
    for _ in range(2):
        assert store.record_outlook_observation(forecast["id"], {"type":"outcome","symbol":"ACME","currency":"USD"})
    assert len(store.outlook_audit()[0][0]["observations"]) == 1


@pytest.mark.parametrize("change", ["prior_sales", "same_day", "missing_original", "comparative"])
def test_sec_first_publication_controls_both_growth_operands(store_and_clock, monkeypatch, change):
    from datetime import date
    from test_sec_financial_periods import fact, facts, parse
    store, clock = store_and_clock
    prediction = save_forecast(store)
    clock["now"] = "2026-03-15T00:00:00Z"
    monkeypatch.setattr(main, "local_store", store)

    def provider(symbol, limit, cutoff):
        first = "2026-02-15"
        later = "2026-02-24"
        def annual(value, amended=False):
            return dict(fact(value, start="2025-01-01", end="2025-12-31",
                             filed=later if amended and change=="comparative" else first,
                             accn="z-amend" if amended else "original"),
                        form="10-K/A" if amended else "10-K")
        sales, income = [fact(100)], [fact(10)]
        target = symbol == "ACME"
        if not target or change != "missing_original":
            sales.append(annual(120 if target else 110))
            income.append(annual(24 if target else 11))
        if change == "comparative":
            sales.append(fact(100, filed=first, accn="original"))
            income.append(fact(10, filed=first, accn="original"))
        if target and change == "prior_sales":
            sales.append(dict(fact(140, filed=later, accn="z-amend"), form="10-K/A"))
        elif target:
            sales.append(annual(80, True))
            income.append(annual(2, True))
        day = date.fromisoformat(cutoff)
        rows = parse(facts(Revenues=sales, NetIncomeLoss=income),day)
        return {"reports":main._annual_report_rows({"income_statement":rows},6,day),
                "provider_status":{"sec_company_facts":"ok"}}

    monkeypatch.setattr(main, "_finance_report_payload", provider)
    result = main._evaluate_prediction(prediction)
    if change in ("same_day", "missing_original"):
        assert result["accuracy_score"] is None
        assert snap(store)["gate"]["eligible_count"] == 0
    else:
        assert result["actual_direction"] == "positive"
        assert snap(store)["gate"]["matched_count"] == 1


@pytest.mark.parametrize("who", ["target", "peer"])
@pytest.mark.parametrize("evidence", [
    {"comparison_filing_date":"2026-03-01"}, {"filing_identity":{"original":False}},
])
def test_previous_grade_with_revision_is_preserved_but_excluded(store_and_clock, who, evidence):
    store, clock = store_and_clock
    row = save_forecast(store)
    if who == "peer":
        peers = [dict(symbol=name, fiscal_date="2025-12-31", comparison_fiscal_date="2024-12-31",
                      first_filing_date="2026-02-14", filing_date="2026-02-14",
                      revenue_growth_percent=10, net_margin_percent=10) for name in ("P1","P2")]
        peers[1].update(evidence)
        evidence = {"peers":peers}
    evaluate(store, clock, row, actual_overrides=evidence)
    assert store.list_company_report_predictions()[0]["accuracy_score"] == 100
    for gate in (snap(store)["gate"], store.company_report_scorecard()["quality_gate"]):
        assert gate["eligible_count"] == 0 and gate["excluded_counts"] == {"revision":1}


def test_future_grade_does_not_count_in_either_view(store_and_clock):
    store, clock = store_and_clock
    row = save_forecast(store)
    clock["now"] = "2025-06-01T12:10:00Z"
    evaluate(store, clock, save_forecast(store))
    clock["now"] = "2099-01-01T00:00:00Z"
    evaluate(store, clock, row, advance=False, correct=False)
    for gate in (snap(store)["gate"], store.company_report_scorecard()["quality_gate"]):
        assert gate["eligible_count"] == 0
        assert gate["excluded_counts"] == {"unverified":1, "duplicate_economic_outcome":1}


def test_unscored_import_cannot_merge_independent_groups(store_and_clock):
    store, clock = store_and_clock
    other = baseline()
    other["peers"][0]["symbol"], other["peers"][1]["symbol"] = "P3", "P4"
    rows = [save_forecast(store), save_forecast(store, "SECOND", baseline=other)]
    for row in rows:
        evaluate(store, clock, row)
    records, _ = store.outlook_audit()
    bridge = baseline()
    bridge["peers"][0]["symbol"] = "SECOND"
    records.append({**records[0], "audit_origin":"import", "score":None, "id":"copy", "baseline":bridge})
    gate, panels = outlook_monitor.live_studies(records, NOW)
    assert gate["eligible_count"] == panels[0]["stats"]["v6"]["groups"] == 2
