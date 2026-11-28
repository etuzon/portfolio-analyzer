from datetime import date, datetime, timezone
import json
import subprocess
from pathlib import Path

import pytest

from app import macro_probability_research as macro


TODAY = date(2026, 11, 27)
FED_DAY = date(2026, 12, 9)
ROOT = Path(__file__).resolve().parents[1]


def test_fed_distribution_uses_verified_decision_and_groups_futures_bins():
    calendar = "2026 FOMC Meetings\nOctober\n27-28\nDecember\n8-9*\n2027 FOMC Meetings\nJanuary\n26-27"
    assert macro.next_fed_decision(calendar, TODAY) == FED_DAY
    page = {
        "text": """What will the Fed do on Dec 9, 2026?
Futures: CME FedWatch method on 30-Day Fed Funds futures (closes to Nov 27, 2026, delayed quotes).
Chance of each decision at each meeting, from fed funds futures
| Meeting | Cut ≥50 | Cut 25 | Hold | Hike 25 | Hike ≥50 |
| --- | --- | --- | --- | --- | --- |
| Dec 2026 |  | 5% | 15% | 60% | 20% |
| Jan 2027 | 10% | 20% | 40% | 20% | 10% |"""
    }

    result = macro._fed_futures_estimate(page, FED_DAY, TODAY)

    assert result["probabilities"] == {"increase": .8, "decrease": .05, "unchanged": .15}
    assert result["horizon"] == "2026-12-09"
    assert result["observed_on"] == "2026-11-27"
    assert macro._fed_futures_estimate(page, date(2027, 1, 27), TODAY) is None
    assert macro._fed_futures_estimate({"text": page["text"].replace("60%", "61%")}, FED_DAY, TODAY) is None


def test_cpi_trade_needs_matching_release_contract_and_dated_trade(monkeypatch):
    horizon, period = macro.next_cpi_release(
        "| October 2026 | Nov. 24, 2026 | 08:30 AM |\n| November 2026 | Dec. 10, 2026 | 08:30 AM |",
        TODAY,
    )
    ticker = "KXCPIYOY-26NOV-T3.9"
    market = {"market": {
        "ticker": ticker, "status": "active", "close_time": "2026-12-10T13:29:00Z",
        "rules_primary": ("The Consumer Price Index (CPI) increases by more than 3.9% in the twelve months "
                          "ending November 2026 (one-decimal place value reported by the Bureau of Labor Statistics)."),
    }}
    trades = {"trades": [{"ticker": ticker, "created_time": "2026-11-27T01:00:00Z", "is_block_trade": False,
                          "yes_price_dollars": "0.02", "no_price_dollars": "0.98"}]}
    monkeypatch.setattr(macro, "_read_document", lambda url: {"text": json.dumps(trades if "trades?" in url else market)})
    now = datetime(2026, 11, 27, 14, tzinfo=timezone.utc)

    result = macro._cpi_market_estimate(horizon, period, macro.WebRequestBudget(2), now=now)

    assert result["probabilities"] == {macro.CPI_SCOPE: .02}
    assert result["observed_on"] == "2026-11-27"
    assert result["horizon"] == "2026-12-10"
    assert macro._cpi_market_estimate(horizon, period, macro.WebRequestBudget(1), now=now) is None
    trades["trades"][0]["created_time"] = "2026-11-22T12:00:00Z"
    assert macro._cpi_market_estimate(horizon, period, macro.WebRequestBudget(2), now=now) is None


def test_boi_estimate_uses_exact_meeting_and_only_cut_contracts(monkeypatch):
    horizon = macro.next_boi_decision("Next decision date: 04/01/2027", TODAY)
    end = "2027-01-04T23:59:00Z"
    event = {
        "slug": "bank-of-israel-decision-in-january-2027", "active": True, "closed": False, "endDate": end,
        "resolutionSource": "https://www.boi.org.il/example",
        "description": "The January 4, 2027 decision, relative to the level it was prior to this meeting",
        "markets": [
            {"groupItemTitle": label, "closed": False, "active": True, "endDate": end,
             "outcomes": '["Yes", "No"]', "outcomePrices": f'["{yes}", "{no}"]', "updatedAt": "2026-11-27T12:00:00Z"}
            for label, yes, no in [
                ("50+ bps decrease", .04, .96), ("25 bps decrease", .22, .78), ("No Change", .58, .42),
                ("25 bps increase", .07, .93), ("50+ bps increase", .06, .94),
            ]
        ],
    }
    monkeypatch.setattr(macro, "_read_document", lambda url: {"text": json.dumps(event)})
    now = datetime(2026, 11, 27, 14, tzinfo=timezone.utc)

    result = macro._boi_market_estimate(horizon, macro.WebRequestBudget(1), now=now)

    assert result["probabilities"] == {macro.BOI_SCOPE: .26}
    assert result["horizon"] == "2027-01-04"
    assert macro._boi_market_estimate(date(2027, 2, 22), macro.WebRequestBudget(1), now=now) is None
    event["markets"].pop(0)
    assert macro._boi_market_estimate(horizon, macro.WebRequestBudget(1), now=now) is None


@pytest.mark.parametrize(("scope", "horizon", "quote", "percentages", "accepted"), [
    ("fed", FED_DAY, "Futures on November 26, 2026 for December 9, 2026: cut odds 70%, hold odds 25%, hike odds 5%.",
     {"increase": 70, "decrease": 5, "unchanged": 25}, False),
    ("fed", FED_DAY, "Futures on November 26, 2026 for December 9, 2026: Market A hike odds 70%, Market B hold odds 25%, Market C cut odds 5%.",
     {"increase": 70, "decrease": 5, "unchanged": 25}, False),
    ("local", FED_DAY, "November 26, 2026 for December 9, 2026: the probability is 70% that unemployment rises. Israel faces war risk if the Fed holds rates unchanged.",
     {"local": 70}, False),
    ("local", FED_DAY, "November 26, 2026 through December 9, 2026: the probability of an Israeli geopolitical shock if the Fed holds rates is 20%.",
     {"local": 20}, True),
    ("local", FED_DAY, "November 26, 2026 through December 9, 2026: the probability of a Fed hold if an Israeli geopolitical shock occurs is 20%.",
     {"local": 20}, False),
    ("local", FED_DAY, "November 26, 2026 through December 9, 2026: the probability of an Israeli geopolitical shock if the Fed does not hold rates is 20%.",
     {"local": 20}, False),
    (macro.BOI_SCOPE, date(2027, 1, 4), "November 26, 2026 for December 9, 2026: a 70% chance of a Bank of Israel rate cut.",
     {macro.BOI_SCOPE: 70}, False),
])
def test_model_proposals_bind_probability_to_the_right_event(scope, horizon, quote, percentages, accepted):
    answer = {"method": "published_probability", "quote": quote, "source_index": 0,
              "observed_on": "2026-11-26", "horizon": "2026-12-09", "percentages": percentages}
    documents = [{"url": "https://example.com/research", "text": quote}]
    assert bool(macro._validate_answer(scope, answer, documents, TODAY, horizon)) is accepted


def test_all_frontend_trigger_ids_are_available_in_research():
    output = subprocess.check_output(
        ["node", "-p", 'JSON.stringify(require("./web/scenario-model.js").TRIGGER_MODULES.map(({id}) => id))'],
        cwd=ROOT, text=True,
    )
    assert set(macro.EVENTS) == {"fed", "local", *json.loads(output)}


def test_source_selection_diversifies_publishers_and_recovers_rendered_evidence(monkeypatch):
    urls = [f"https://one.example/forecast?lang={i}" for i in range(4)]
    second = "https://two.example/outlook"
    third = "https://three.example/poll"
    fixed = [macro.FED_CALENDAR]
    ordered = macro._source_urls([{"url": u} for u in [*urls, second, third]], fixed)
    assert ordered[:4] == [*fixed, urls[0], second, third]
    calls = []

    def read(url, reader=None):
        calls.append((url, reader))
        if url in fixed or (url, reader) == (urls[0], "auto"):
            return {"url": url, "text": "readable"}
        return None

    monkeypatch.setattr(macro, "_read_document", read)
    budget = macro.WebRequestBudget(8)
    budget.consume()  # discovery
    docs, selected = macro._read_sources(ordered, budget, reserve=2)
    assert {d["url"] for d in docs} == {*fixed, urls[0]}
    assert set(selected) == {*fixed, urls[0], second, third}
    assert len(calls) == 5 and budget.remaining == 2


@pytest.mark.parametrize(("sources", "search_error", "readable", "status", "reason"), [
    ([], "discovery_failed", False, "search_unavailable", "discovery_failed"),
    ([], None, False, "insufficient_evidence", "no_search_results"),
    ([{"url": "https://example.org/outlook"}], None, False, "search_unavailable", "source_read_failed"),
    ([{"url": "https://example.org/outlook"}], None, True, "insufficient_evidence", "no_matching_probability"),
])
def test_search_outcome_follows_actual_research_stage(monkeypatch, sources, search_error, readable, status, reason):
    monkeypatch.setattr(macro, "_discover", lambda *args: (sources, search_error))
    monkeypatch.setattr(macro, "_read_document", lambda url, reader=None: {"url": url, "text": "No odds"} if readable else None)
    monkeypatch.setattr(macro, "_model_estimate", lambda *args: None)
    result = macro.research_probability("europe_recession", "en", {"max_web_calls": 8, "timeout_seconds": 20})
    assert result == {"status": status, "reason": reason}


def test_small_fed_budget_reserved_for_the_two_required_sources(monkeypatch):
    called = []
    monkeypatch.setattr(macro, "_discover", lambda *args: pytest.fail("irrelevant search"))
    def read(url):
        called.append(url)
        return {"url": url, "text": "no scheduled meeting"}
    monkeypatch.setattr(macro, "_read_document", read)
    result = macro.research_probability("fed", "en", {"max_web_calls": 2, "timeout_seconds": 20})
    assert set(called) == {macro.FED_CALENDAR, macro.FED_FUTURES}
    assert result == {"status": "insufficient_evidence", "reason": "missing_schedule"}


def test_planner_receives_actual_probability_deep_in_a_long_report():
    sentence = "November 26, 2026 through January 10, 2027: a 14% chance of euro area recession."
    page = "Autumn outlook. " + "Section introduction. " * 1500 + sentence
    window = macro._planner_source_text("europe_recession", page)
    assert window.startswith("Autumn outlook.")
    assert sentence in window
    assert len(window) <= 18_000


def test_validator_binds_labeled_probability_to_its_own_value():
    quote = "As of November 26, 2026, probability of euro area recession by December 9, 2026: 14%."
    answer = {"method": "published_probability", "observed_on": "2026-11-26", "horizon": "2026-12-09",
              "percentages": {"europe_recession": 14}, "source_index": 0, "quote": quote}
    assert macro._validate_answer("europe_recession", answer, [{"url": "https://example.org", "text": quote}],
                                  TODAY, None)["probabilities"] == {"europe_recession": .14}


def test_usable_but_unmatched_source_and_failed_read_still_offer_retry(monkeypatch):
    sources = [{"url": "https://readable.example/report"}, {"url": "https://unavailable.example/report"}]
    monkeypatch.setattr(macro, "_discover", lambda *args: (sources, None))
    monkeypatch.setattr(macro, "_read_document", lambda url, reader=None: {"url": url, "text": "Commentary"}
                        if "readable.example" in url else None)
    monkeypatch.setattr(macro, "_model_estimate", lambda *args: None)
    assert macro.research_probability("china_trade", "en", {"max_web_calls": 8, "timeout_seconds": 30}) == {
        "status": "search_unavailable", "reason": "partial_source_read"}


def test_exhausting_web_budget_after_finding_leads_is_not_evidence_absence(monkeypatch):
    monkeypatch.setattr(macro, "search_web", lambda *args: [{"url": "https://example.org/poll"}])
    assert macro.research_probability("china_trade", "en", {"provider": "local_codex", "max_web_calls": 1,
                                     "timeout_seconds": 30, "max_model_calls": 1}) == {
        "status": "search_unavailable", "reason": "request_limit"}
