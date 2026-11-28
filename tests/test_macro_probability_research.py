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


def test_forecast_query_identifies_region_and_forward_window():
    query = macro._forecast_query("israel_war", TODAY, None)
    assert "Israel" in query and "Middle East" in query
    assert "November 27, 2026 through February 25, 2027" in query
    query = macro._forecast_query("local", TODAY, FED_DAY)
    assert "December 09, 2026" in query and "Fed" in query


def test_original_market_quote_precedes_external_discovery(monkeypatch):
    tomorrow = datetime.now(macro.ZoneInfo("Asia/Jerusalem")).date() + macro.timedelta(days=1)
    calls = []
    def read(url):
        calls.append(url)
        return {"url": url, "text": f"Next decision date: {tomorrow:%d/%m/%Y}"}
    monkeypatch.setattr(macro, "_read_document", read)
    monkeypatch.setattr(macro, "_boi_market_estimate", lambda *_: {"status": "estimated"})
    monkeypatch.setattr(macro, "_discover", lambda *args: pytest.fail("Unnecessary web search"))
    result = macro.research_probability(macro.BOI_SCOPE, "he", {"max_web_calls": 8, "timeout_seconds": 30})
    assert result == {"status": "estimated"}
    assert calls == [macro.BOI_CALENDAR]


@pytest.mark.parametrize("unit", ["per cent", "percent", "%"])
def test_original_forecast_can_have_a_separately_published_date(unit):
    quote = f"We estimate a 14 {unit} probability of euro area recession by Dec. 9, 2026."
    header = "Published on November 26, 2026"
    docs = [{"url": "https://example.org", "text": f"{header}\n" + "Context. " * 500 + quote}]
    answer = {"method": "published_probability", "quote": quote, "observed_on": "2026-11-26",
              "horizon": "2026-12-09", "source_index": 0, "percentages": {"europe_recession": 14}}
    assert macro._validate_answer("europe_recession", answer, docs, TODAY, None) is None
    result = macro._validate_answer("europe_recession", {**answer, "observation_quote": header}, docs, TODAY, None)
    assert result["probabilities"] == {"europe_recession": .14}
    assert result["evidence"] == [{"url": docs[0]["url"], "quote": quote, "observation_quote": header}]


@pytest.mark.parametrize(("header", "forecast"), [
    ("Retrieved on November 26, 2026", "A 14 percent chance of euro area recession by December 9, 2026."),
    ("Published elsewhere; retrieved November 26, 2026", "A 14 percent chance of euro area recession by December 9, 2026."),
    ("Published on November 26, 2026", "On April 13, 2026 there was a 14 percent chance of euro area recession by December 9, 2026."),
])
def test_recent_page_byline_cannot_replace_missing_or_superseded_forecast_date(header, forecast):
    answer = {"method": "published_probability", "quote": forecast, "observed_on": "2026-11-26",
              "horizon": "2026-12-09", "source_index": 0, "percentages": {"europe_recession": 14}, "observation_quote": header}
    assert macro._validate_answer("europe_recession", answer, [{"url": "https://example.org", "text": f"{header}\n{forecast}"}], TODAY, None) is None


def test_later_search_result_can_supply_verified_probability(monkeypatch):
    urls = [f"https://example{i}.org/report" for i in range(8)]
    monkeypatch.setattr(macro, "_discover", lambda *args: ([{"url": u} for u in urls], None))
    quote = "As of November 26, 2026, a 14 percent chance of euro area recession by December 9, 2026."
    reads = []
    def read(url, reader=None):
        reads.append(url)
        return {"url": url, "text": quote if url == urls[5] else "No probability."}
    monkeypatch.setattr(macro, "_read_document", read)
    class Extractor:
        def __init__(self, *args):
            pass

        def status(self):
            return {"enabled": True}

        def _completion(self, messages, final_turn):
            docs = json.loads(messages[1]["content"])["sources"]
            index = next(doc["index"] for doc in docs if quote in doc["text"])
            return {"content": json.dumps({"source_index": index, "quote": quote, "observed_on": "2026-11-26",
                    "horizon": "2026-12-09", "method": "published_probability", "percentages": {"europe_recession": 14}})}
    monkeypatch.setattr(macro, "PortfolioAssistant", Extractor)
    class FixedTime(datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(TODAY.year, TODAY.month, TODAY.day, tzinfo=tz)
    monkeypatch.setattr(macro, "datetime", FixedTime)
    result = macro.research_probability("europe_recession", "en", {"max_web_calls": 6, "timeout_seconds": 30})
    assert result["probabilities"] == {"europe_recession": .14}
    assert result["evidence"][0]["url"] == urls[5]
    assert set(reads) == set(urls[:6])


@pytest.mark.parametrize("url", [
    "https://example.org/Report.PDF?lang=en",
    "https://economy-finance.ec.europa.eu/document/download/id_en?filename=ip348_en.pdf&prefLang=hr",
])
def test_pdf_uses_renderer_on_first_and_only_attempt(monkeypatch, url):
    readers = []
    monkeypatch.setattr(macro, "public_source_url", lambda u: u)
    def fetch(url, settings):
        readers.append(settings["reader"])
        raise ValueError("Public document unavailable")
    monkeypatch.setattr(macro, "fetch_research_document", fetch)
    documents, tried = macro._read_sources([url], macro.WebRequestBudget(8), 0)
    assert readers == ["auto"] and tried == [url] and not documents


@pytest.mark.parametrize("body", [
    "As of November 26, 2026, there is a 14 percent chance of euro area recession by December 31, 2027. Our next briefing is December 9, 2026.",
    "Our withdrawn forecast put a 14 percent chance of euro area recession by December 9, 2026.",
    "Our old forecast, which has since been withdrawn, estimated a 14 percent probability of euro area recession by December 9, 2026.",
])
def test_unrelated_horizon_and_withdrawn_forecast_cannot_supply_estimate(body):
    header = "Published on November 26, 2026"
    answer = {"method": "published_probability", "quote": body, "observed_on": "2026-11-26",
              "horizon": "2026-12-09", "source_index": 0, "percentages": {"europe_recession": 14}, "observation_quote": header}
    doc = {"url": "https://example.org", "text": header + ". " + body}
    assert macro._validate_answer("europe_recession", answer, [doc], TODAY, None) is None


def test_regional_forecast_ranked_ahead_of_unrelated_news():
    titles = ["A NATO row", "The return of El Niño", "New pharmaceutical rules", "Mideast news",
              "Iran war tracker", "MENA Regional Security Assessment", "Our forecasts"]
    rows = [{"url": f"https://example{i}.org", "title": title} for i, title in enumerate(titles)]
    urls = macro._source_urls(rows, [], "israel_war")
    assert urls[:2] == ["https://example4.org/", "https://example5.org/"]


def test_language_preferences_of_one_commission_download_share_one_read():
    base = "https://economy-finance.ec.europa.eu/document/download/id_en?filename=ip348_en.pdf"
    assert macro._source_urls([{"url": base + "&prefLang=" + lang} for lang in ["hr", "en", "de"]], []) == [base + "&prefLang=hr"]


def _what_if_case():
    anchor = {"url": "https://prices.example/market", "quote": "A qualifying blockade denies foreign commercial access.",
              "probability": .0245, "relation": "subset", "observed_on": "2026-11-26", "horizon": "2026-12-31",
              "definition": "Enforced commercial blockade by December 31, 2026"}
    driver = "Taiwan's latest release describes elevated regional tensions affecting its trade outlook."
    docs = [{"url": anchor["url"], "text": "Market data", "verified_anchor": anchor},
            {"url": "https://ministry.example/statement", "text": "Ministry release\n2026.11.25\n" + driver}]
    answer = {"scope": "taiwan_conflict", "method": "ai_assumption", "horizon": "2026-12-31",
              "low": 3, "base": 5, "high": 8, "rationale": "The broader scenario also includes disruptions beyond a blockade.",
              "limitation": "A binary contract for an enforced blockade prices only one branch of this scenario.",
              "driver": {"source_index": 1, "quote": driver, "date_quote": "Ministry release\n2026.11.25", "observed_on": "2026-11-25"}}
    return docs, answer


def test_what_if_retains_original_anchor_and_oldest_source_date():
    docs, answer = _what_if_case()
    result = macro._validate_assumption("taiwan_conflict", answer, docs, TODAY, "en")
    assert result["probabilities"] == {"taiwan_conflict": .05}
    assert result["range"] == {"low": .03, "high": .08}
    assert result["method_version"] == 1 and result["observed_on"] == "2026-11-25"
    assert result["anchor"]["probability"] == .0245 and result["anchor"]["relation"] == "subset"
    assert [e["observed_on"] for e in result["evidence"]] == ["2026-11-26", "2026-11-25"]


@pytest.mark.parametrize("low,base,high", [(0,5,8), (3,95,100), (3,5,100), (3,4.9,8), (3,3,8)])
def test_what_if_rejects_wrong_bound_unsupported_or_overprecise_numbers(low, base, high):
    docs, answer = _what_if_case()
    answer.update(low=low, base=base, high=high)
    assert macro._validate_assumption("taiwan_conflict", answer, docs, TODAY, "en") is None


def test_assumptions_need_explicit_permission_independent_dated_driver_and_supported_language(monkeypatch):
    docs, answer = _what_if_case()
    class Planner:
        def __init__(self, *args):
            pass
        def status(self):
            return {"enabled": True}
        def _completion(self, *args, **kwargs):
            return {"content": json.dumps(answer)}
    monkeypatch.setattr(macro, "PortfolioAssistant", Planner)
    assert macro._model_estimate("taiwan_conflict", docs, TODAY, None, "en", {}) is None
    assert macro._model_estimate("taiwan_conflict", docs, TODAY, None, "en", {"allow_ai_assumptions": True})["method"] == "ai_assumption"
    assert macro._validate_assumption("taiwan_conflict", answer, docs, TODAY, "he") is None
    assert macro._validate_assumption("local", {**answer, "scope": "local"}, docs, TODAY, "en") is None
    docs[1]["url"] = "https://www.prices.example/press"
    assert macro._validate_assumption("taiwan_conflict", answer, docs, TODAY, "en") is None
    docs[1]["url"] = "https://ministry.example/release"
    answer["driver"]["quote"] += " This unseen sentence was invented."
    assert macro._validate_assumption("taiwan_conflict", answer, docs, TODAY, "en") is None


def test_historical_frequency_reproduces_same_event_per_nonoverlapping_window():
    event = "Material euro area demand contraction"
    quote = f"From January 1, 2024 to August 22, 2025, {event} occurred in 3 of 20 consecutive 30-day windows."
    docs = [{"url": "https://study.example/report", "text": f"Published on November 25, 2026\n{quote}"}]
    item = {"kind": "historical_frequency", "source_index": 0, "quote": quote, "observed_on": "2026-11-25",
            "date_quote": "Published on November 25, 2026", "sample_start": "2024-01-01", "sample_end": "2025-08-22",
            "event_definition": event}
    result = macro._frequency_anchor("europe_recession", item, docs, TODAY)
    assert result["probability"] == .15 and result["events"] == 3 and result["periods"] == 20
    assert result["window_days"] == 30 and result["horizon"] == "2026-12-27"
    for original, replacement in [("30-day", "90-day"), ("consecutive", "overlapping"), ("3 of 20", "0 of 20"),
                                  ("3 of 20", "3 of 5"), ("windows", "articles"), ("euro area", "US"), ("Material ", "Possible ")]:
        changed = quote.replace(original, replacement)
        assert macro._frequency_anchor("europe_recession", {**item, "quote": changed, "event_definition": event.replace(original, replacement)},
                                       [{**docs[0], "text": docs[0]["text"].replace(quote, changed)}], TODAY) is None


def test_live_market_adapter_checks_local_cutoff_and_uses_requested_bucket():
    url = macro._market_anchor_url("taiwan_conflict", TODAY)
    rules = "Aerial or naval blockade: foreign commercial traffic denied by threat or use of force for ≥ 24 hours through December 31, 2026, 11:59 PM ET."
    market = {"active": True, "closed": False, "question": "Will China blockade Taiwan by December 31, 2026?",
              "groupItemTitle": "December 31, 2026", "id": "1234", "outcomes": '["Yes","No"]',
              "outcomePrices": '["0.0245","0.9755"]', "description": rules.replace("Aerial", "aerial"),
              "endDate": "2027-01-01T04:59:00Z", "updatedAt": "2026-11-26T12:00:00Z"}
    event = {"slug": url.rsplit("/", 1)[1], "active": True, "closed": False,
             "markets": [market, {**market, "groupItemTitle": "June 30, 2027", "outcomePrices": '["0.2","0.8"]'}]}
    now = datetime(2026, 11, 27, 12, tzinfo=timezone.utc)
    def parse():
        return macro._market_anchor("taiwan_conflict", {"url": url, "text": json.dumps(event)}, TODAY, now)
    assert parse()["probability"] == .0245
    market["endDate"] = "2026-12-31T03:59:00Z"
    assert parse() is None
    market["endDate"] = "2027-01-01T04:59:00Z"
    market["updatedAt"] = "2026-11-20T12:00:00Z"
    assert parse() is None


def test_extreme_tail_can_use_tenths_without_implying_zero_or_certainty():
    docs, answer = _what_if_case()
    docs[0]["verified_anchor"].update(relation="comparable", probability=.0045)
    answer.update(low=.3, base=.8, high=2)
    assert macro._validate_assumption("taiwan_conflict", answer, docs, TODAY, "en")["range"] == {"low": .003, "high": .02}
    for low, base, high in [(0, 1, 2), (.32, .8, 2), (.3, 3, 5), (.3, .8, 100)]:
        assert macro._validate_assumption("taiwan_conflict", {**answer, "low": low, "base": base, "high": high},
                                          docs, TODAY, "en") is None


def test_israel_forecast_card_binds_probability_age_window_and_resolution_rules():
    text = ("Israel–Iran war\n27\n%\nDown 6 points from 33% on 6 Nov\nRange 16–40%, made 2026-11-11\n"
            "Will Israel and Iran exchange direct strikes in the next 90 days? Paragraph. Exactly what counts\n"
            "Yes if, within 90 days of the assessment date, within any 14-day period Israel carries out a strike and "
            "Iranian state forces also carry out a strike. Not counted: proxies.")
    def parse(body):
        return macro._israel_forecast_anchor({"url": macro.ISRAEL_TRACKER, "text": body}, TODAY)
    assert parse(text)["probability"] == .27
    assert parse(text)["horizon"] == "2027-02-09"
    assert parse(text)["relation"] == "comparable"
    assert parse(text.replace("2026-11-11", "2025-11-11")) is None
    assert parse(text.replace("14-day", "3-day")) is None
    assert parse(text.replace("next 90 days", "next year")) is None


def test_frequency_anchor_can_support_full_gated_result_but_not_a_wrong_horizon():
    _, answer = _what_if_case()
    event = "Material euro area demand contraction"
    quote = f"From January 1, 2024 through August 22, 2025, {event} occurred in 3 of 20 consecutive 30-day windows."
    driver = "The euro area growth outlook weakened in the latest survey."
    docs = [{"url": "https://study.example/report", "text": f"Published on November 25, 2026\n{quote}"},
            {"url": "https://driver.example/forecast", "text": f"Published on November 26, 2026\n{driver}"}]
    answer.update(scope="europe_recession", low=10, base=15, high=20, horizon="2026-12-27",
                  anchor={"kind": "historical_frequency", "source_index": 0, "quote": quote, "observed_on": "2026-11-25",
                          "date_quote": "Published on November 25, 2026", "sample_start": "2024-01-01",
                          "sample_end": "2025-08-22", "event_definition": event},
                  driver={"source_index": 1, "quote": driver, "date_quote": "Published on November 26, 2026",
                          "observed_on": "2026-11-26"})
    assert macro._validate_assumption("europe_recession", answer, docs, TODAY, "en")["anchor"]["events"] == 3
    assert macro._validate_assumption("europe_recession", {**answer, "horizon": "2026-12-31"}, docs, TODAY, "en") is None


def test_taiwan_issuer_driver_accepts_only_actual_dated_report_and_bound_pointer():
    docs, answer = _what_if_case()
    url = "https://www.mnd.gov.tw/en/news/plaact/88366"
    text = ("PLA activities in the waters and airspace around Taiwan\nPLA Activities\n2026.11.25\n"
            "Issuing Authority：Political Warfare Bureau\n"
            "33 sorties of PLA aircraft and 8 PLAN ships operating around Taiwan were detected as of 6 a.m. Further details.")
    article = {"url": url, "text": text}
    verified = macro._taiwan_official_observation(article, TODAY)
    assert verified["quote"].endswith("around Taiwan were detected")
    assert verified["observation_quote"] == "2026.11.25"
    docs[1] = {**article, "verified_driver": verified}
    full_byline = "PLA Activities\n2026.11.25\nIssuing Authority：Political Warfare Bureau"
    literal = {"source_index": 1, "observed_on": "2026-11-25", "quote": verified["quote"], "date_quote": full_byline}
    assert macro._dated_fact(literal, docs, TODAY)["observed_on"] == "2026-11-25"
    pointer = {"source_index": 1, "use_verified_driver": True}
    result = macro._validate_assumption("taiwan_conflict", {**answer, "driver": pointer}, docs, TODAY, "en")
    assert result["evidence"][1] == verified
    for broken in [{**pointer, "source_index": 0}, {**pointer, "quote": "An invented detail."}, {**pointer, "use_verified_driver": False}]:
        assert macro._validate_assumption("taiwan_conflict", {**answer, "driver": broken}, docs, TODAY, "en") is None
    for doc in [{**article, "url": "https://other.example/en/news/plaact/88366"}, {**article, "text": text.replace("2026.11.25", "2026.10.25")},
                {**article, "text": text.replace("Issuing Authority", "Retrieved by")}, {**article, "text": text.replace("were detected", "were forecast")}]:
        assert macro._taiwan_official_observation(doc, TODAY) is None
