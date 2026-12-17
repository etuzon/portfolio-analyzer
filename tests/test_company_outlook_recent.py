from datetime import date
from types import SimpleNamespace

from fastapi.testclient import TestClient
import pytest

from isolated_runtime import require_pytest_runtime

require_pytest_runtime()

from app import main
from app.company_outlook_recent import holdings_recent_snapshot, recent_outlook, refresh_holdings_recent_input
from test_portfolio_ai_research_integration import login
from test_scheduling import schedule_environment


CUTOFF = date(2026, 12, 12)
QUARTER = ("10-Q", "2026-11-06", "2026-09-30", "")


class FilingSource:
    issuers = {"AAA": 1, "BBB": 2, "CCC": 3, "DDD": 4, "AAAA": 1}

    def __init__(self, news=None, *, sic=None):
        self.news = news or {}
        self.sic = sic or {}

    def recent_company_filings(self, symbol):
        cik = self.issuers.get(symbol)
        if cik is None:
            return {}, {}
        rows = [QUARTER, *self.news.get(symbol, [])]
        columns = dict(zip(("form", "filingDate", "reportDate", "items"), map(list, zip(*rows))))
        columns["accessionNumber"] = [f"{cik:010}-26-{i:06}" for i in range(len(rows))]
        ticker = {"cik": f"{cik:010}", "title": symbol}
        return ticker, {"cik": ticker["cik"], "sic": self.sic.get(symbol, "6021"), "name": symbol,
                        "filings": {"recent": columns, "files": []}}

    def recent_company_facts(self, cik):
        issuer = int(cik)
        common = {"form": "10-Q", "filed": "2026-11-06", "accn": f"{issuer:010}-26-000000"}

        def facts(current, prior):
            return {"units": {"USD": [
                {**common, "start": "2026-01-01", "end": "2026-09-30", "val": 999},  # nine months
                {**common, "start": "2026-07-01", "end": "2026-09-30", "val": current},
                {**common, "start": "2025-07-01", "end": "2025-09-30", "val": prior},
            ]}}

        return {"cik": issuer, "facts": {"us-gaap": {
            "InterestIncomeExpenseNet": facts(88, 80),
            "NoninterestIncome": facts(22, 20),
            "NetIncomeLoss": facts(11, 10),
        }}}

    def market_screener(self, criteria):
        assert criteria == {"sic": "6021", "exclude_symbol": "AAA", "limit": 6}
        return [{"symbol": symbol} for symbol in ("AAA", "BBB", "CCC")]


@pytest.mark.parametrize(("news", "news_adjustment", "rank"), [
    ([("8-K", "2026-11-20", "2026-11-20", "2.03,8.01")], 0, 1),
    ([("8-K", "2026-11-13", "2026-11-13", "2.04"), ("8-K", "2026-12-12", "", "2.04,4.02")], -10, 3),
    ([("8-K", "2026-11-12", "", "1.03"), ("8-K", "2026-12-13", "", "1.03")], 0, 1),
    ([("8-K/A", "2026-11-20", "", "1.03")], 0, 1),
])
def test_recent_quarter_and_news_share_a_cohort_and_use_one_disclosure_deduction(news, news_adjustment, rank):
    result = recent_outlook(FilingSource({"AAA": news}), "AAA", [], CUTOFF, discover_peers=True)
    assert result["ranked_count"] == 3
    target, *peers = result["companies"]
    assert target["rank"] == rank
    assert target["score"] == 50 + news_adjustment
    assert all(peer["rank"] == 1 and peer["score"] == 50 for peer in peers)
    assert target["quarter"]["revenue"] == 110
    assert target["quarter"]["prior_revenue"] == 100
    assert target["quarter"]["revenue_growth_percent"] == pytest.approx(10)
    assert target["quarter"]["net_margin_change_pp"] == pytest.approx(0)
    assert target["quarter"]["source_url"].startswith("https://www.sec.gov/Archives/")
    assert target["news_adjustment"] == news_adjustment


def test_distinct_eligible_peers_are_required_and_missing_news_is_not_zero():
    provider = FilingSource({"BBB": [("8-K", "2026-11-13", "", "")]}, sic={"CCC": "6022"})
    result = recent_outlook(provider, "AAA", ["AAAA", "BBB", "CCC", "DDD", "MISSING"], CUTOFF, discover_peers=False)
    assert result["ranked_count"] == 0
    assert len(result["companies"]) == 6
    assert result["companies"][2]["news_adjustment"] is None
    assert result["companies"][2]["quarter"]["revenue"] == 110
    assert result["companies"][-1]["status"] == "unsupported"
    assert all(company["rank"] is None for company in result["companies"])


def test_holdings_report_and_news_runs_refresh_separate_inputs(monkeypatch):
    source = FilingSource()
    cache = {}
    source.cache = SimpleNamespace(get=cache.get, set=cache.__setitem__)
    report_calls = []
    read_facts = source.recent_company_facts

    def track_facts(cik):
        report_calls.append(cik)
        return read_facts(cik)

    monkeypatch.setattr(source, "recent_company_facts", track_facts)
    assert refresh_holdings_recent_input(source, "AAA", CUTOFF, reports=True)["status"] == "scored"
    assert len(report_calls) == 3
    assert holdings_recent_snapshot(source.cache, "AAA", CUTOFF) is None
    assert refresh_holdings_recent_input(source, "AAA", CUTOFF, reports=False)["status"] == "scored"
    assert len(report_calls) == 3, "The news schedule must not retrieve quarterly financial facts"
    snapshot = holdings_recent_snapshot(source.cache, "AAA", CUTOFF)
    assert snapshot["companies"][0]["score"] == 50
    source.news["AAA"] = [("8-K", "2026-12-12", "", "2.04")]
    assert refresh_holdings_recent_input(source, "AAA", CUTOFF, reports=False)["status"] == "scored"
    assert holdings_recent_snapshot(source.cache, "AAA", CUTOFF)["companies"][0]["score"] == 40
    assert len(report_calls) == 3

    quarter = cache["holding-outlook:quarter:AAA"]["quarter"]
    cache["holding-outlook:quarter:AAA"].update(
        quarter={**quarter, "filed": "2026-12-13", "revenue_growth_percent": 20},
        previous=quarter,
    )
    next_day = date(2026, 12, 13)
    result = holdings_recent_snapshot(source.cache, "AAA", next_day)
    assert result["as_of"] == CUTOFF.isoformat()
    assert result["companies"][0]["score"] == 40
    monkeypatch.setattr(source, "market_screener", lambda query: [
        {"symbol": symbol} for symbol in (("DDD",) if query["exclude_symbol"] == "AAA" else ("BBB", "CCC"))
    ])
    assert refresh_holdings_recent_input(source, "AAA", next_day, reports=True)["status"] == "scored"
    assert refresh_holdings_recent_input(source, "DDD", next_day, reports=False)["status"] == "scored"
    result = holdings_recent_snapshot(source.cache, "AAA", next_day)
    assert result["as_of"] == CUTOFF.isoformat()
    assert [item["symbol"] for item in result["companies"]] == ["AAA", "BBB", "CCC"]
    assert result["companies"][0]["score"] == 40


@pytest.mark.parametrize("changed", ["AAA", "BBB"])
def test_holdings_read_withholds_reassigned_issuer_without_rewriting_evidence(changed):
    source = FilingSource()
    cache = {}
    source.cache = SimpleNamespace(get=cache.get, set=cache.__setitem__)
    for reports in (True, False):
        refresh_holdings_recent_input(source, "AAA", CUTOFF, reports=reports)
    directory = [{"ticker": k, "cik_str": v} for k, v in source.issuers.items()]
    cache["sec:company-tickers"] = directory
    original = holdings_recent_snapshot(source.cache, "AAA", CUTOFF)
    assert original["ranked_count"] == 3
    cache["sec:company-tickers"] = [dict(r, cik_str=9) if r["ticker"] == changed else r for r in directory]
    result = holdings_recent_snapshot(source.cache, "AAA", CUTOFF)
    assert result["ranked_count"] == 0
    row = next(c for c in result["companies"] if c["symbol"] == changed)
    assert row["quarter"] is None and row["news_adjustment"] is None
    cache["sec:company-tickers"] = directory
    assert holdings_recent_snapshot(source.cache, "AAA", CUTOFF) == original


def test_holdings_annual_forecast_only_adds_new_fiscal_period(schedule_environment):
    payload = {"symbol": "AAA", "score": 56, "baseline": {"target": {"fiscal_date": "2025-12-31"}}}
    first = main.local_store.save_company_report_prediction(payload, new_period_only=True)
    assert first is not None
    assert main.local_store.save_company_report_prediction({**payload, "score": 66}, new_period_only=True) is None
    assert main.local_store.has_company_report_forecast_for_period("AAA", "2025-12-31")
    later = {**payload, "baseline": {"target": {"fiscal_date": "2026-12-31"}}}
    assert main.local_store.save_company_report_prediction(later, new_period_only=True) is not None
    saved = {row["id"]: row for row in main.local_store.list_company_report_predictions("AAA")}
    assert len(saved) == 2
    assert saved[first["id"]]["score"] == 56


def test_saved_holdings_recent_scores_never_call_providers(schedule_environment, monkeypatch):
    client, _, _, _ = schedule_environment
    cache = object()
    monkeypatch.setattr(main, "hub", lambda: SimpleNamespace(cache=cache))
    monkeypatch.setattr(main, "_holdings_outlook_candidates", lambda: [
        {"symbol": "AAA", "market": "NYSE"}, {"symbol": "AAA", "market": "TASE"},
    ])
    reads = []

    def read_snapshot(market_cache, symbol, today):
        assert market_cache is cache
        reads.append(symbol)
        return {"companies": [{"score": 40}], "as_of": today.isoformat()}

    monkeypatch.setattr(main, "holdings_recent_snapshot", read_snapshot)
    response = client.get("/api/company-outlook/holdings/recent-scores")
    assert response.status_code == 200
    assert reads == ["AAA"]
    assert [{k: v for k, v in row.items() if k != "date"} for row in response.json()] == [
        {"symbol": "AAA", "market": "NYSE", "score": 40, "label": "Mixed"},
    ]


def test_recent_endpoint_allows_viewers_and_keeps_known_foreign_listings_out_of_sec_lookup(
    schedule_environment, monkeypatch,
):
    _, auth, _, _ = schedule_environment
    viewer, _ = login(auth, "Viewer", "recent-viewer")
    assert TestClient(main.app).get("/api/company-outlook/recent", params={"symbol": "AAA"}).status_code == 401
    monkeypatch.setattr(main, "hub", lambda: SimpleNamespace(cache=object()))
    monkeypatch.setattr(main, "SecCompanyFactsProvider", lambda *_: FilingSource())
    response = viewer.get("/api/company-outlook/recent", params={"symbol": "AAA", "market": "TASE"})
    assert response.status_code == 200
    assert response.json()["companies"][0]["status"] == "unsupported"
    response = viewer.get("/api/company-outlook/recent", params={"symbol": "AAA", "market": "NASDAQ"})
    assert response.status_code == 200
    assert [row["symbol"] for row in response.json()["companies"]] == ["AAA", "BBB", "CCC"]


def test_annual_rank_summary_returns_latest_valid_saved_rank_and_preserves_legacy_rank(
    schedule_environment, monkeypatch,
):
    _, auth, _, _ = schedule_environment
    viewer, _ = login(auth, "Viewer", "annual-ranks")
    route = "/api/company-outlook/annual-ranks"
    assert TestClient(main.app).get(route).status_code == 401
    rows = [
        {"symbol": "AAA", "created_at": "2026-12-12", "baseline": {"rank": 9, "ranked_company_count": 3}},
        {"symbol": "AAA", "created_at": "2026-12-11", "baseline": {"rank": 2, "ranked_company_count": 3, "rank_tied": True}},
        {"symbol": "AAA", "created_at": "2026-12-10", "baseline": {"rank": 1, "ranked_company_count": 3}},
        {"symbol": "BBB", "created_at": "2026-12-09", "thesis": "BBB ranks 7 of 7 on available report growth signals."},
        {"symbol": "CCC", "created_at": "2026-12-08", "baseline": {"rank": 1, "ranked_company_count": 1}},
    ]
    monkeypatch.setattr(main.local_store, "list_company_report_predictions", lambda: rows)
    response = viewer.get(route)
    assert response.status_code == 200
    assert "no-store" in response.headers["Cache-Control"].split(", ")
    assert response.json() == {
        "AAA": {"rank": 2, "count": 3, "tied": True, "date": "2026-12-11"},
        "BBB": {"rank": 7, "count": 7, "tied": False, "date": "2026-12-09"},
    }


def test_holding_scores_use_saved_numeric_score_and_legacy_band_and_classify_recent_score(
    schedule_environment, monkeypatch,
):
    _, auth, _, _ = schedule_environment
    viewer, _ = login(auth, "Viewer", "holding-outlook-scores")
    annual_route = "/api/company-outlook/annual-scores"
    assert TestClient(main.app).get(annual_route).status_code == 401
    rows = [
        {"symbol": "AAA", "created_at": "2026-12-12", "score": 90, "baseline": {"score_status": "insufficient"}},
        {"symbol": "AAA", "created_at": "2026-12-11", "score": 42.7, "label": "Weak"},
        {"symbol": "ZERO", "created_at": "2026-12-11", "score": 0, "label": "Weak"},
        {"symbol": "CCC", "created_at": "2026-12-09", "score": 101, "label": "Strong"},
        {"symbol": "DDD", "created_at": "2026-12-08", "score": None, "baseline": {"rank": 7, "ranked_company_count": 7}},
    ]
    monkeypatch.setattr(main.local_store, "list_company_report_predictions", lambda: rows)
    assert viewer.get(annual_route).json() == {
        "AAA": {"score": 42.7, "label": "Weak", "date": "2026-12-11"},
        "ZERO": {"score": 0, "label": "Weak", "date": "2026-12-11"},
    }
    numerical_scores = [0, 34.9, 35, 65, 80, 100, None]
    monkeypatch.setattr(main, "recent_outlook", lambda *args, **kw: {
        "companies": [{"score": score} for score in numerical_scores],
    })
    response = viewer.get("/api/company-outlook/recent", params={"symbol": "AAA", "market": "TASE"})
    assert response.status_code == 200
    assert [row["score"] for row in response.json()["companies"]] == numerical_scores
    assert [row["score_band"] for row in response.json()["companies"]] == ["Weak", "Weak", "Mixed", "Good", "Strong", "Strong", None]
