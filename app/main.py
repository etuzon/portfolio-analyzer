from __future__ import annotations

import hashlib
import gzip
import asyncio
import hmac
import io
import json
import logging
import math
import re
import traceback
import os
import sqlite3
import stat
import tempfile
import zipfile
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager, closing
from copy import deepcopy
from datetime import date, datetime, time as clock_time, timedelta, timezone
from functools import lru_cache, partial
from pathlib import Path, PurePosixPath
from threading import Condition, RLock, Thread
import time
from typing import Annotated, Any, Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from uuid import UUID, uuid4

from apscheduler.triggers.cron import CronTrigger
from .scheduling import normalize_schedule, schedule_cron, schedule_from_cron, schedule_trigger
import anyio
from fastapi import FastAPI, HTTPException, Query, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool
from mcp.server.transport_security import TransportSecuritySettings
import yaml

from . import __version__
from .technical_analysis import analyze as analyze_technical, chart_session_breaks
from .technical_study import archive_technical_study
from . import macro_calibration, macro_monitor, outlook_monitor, outlook_journal
from .alerts import ALERT_JOB_ID, AlertStore, alert_rule_options, start_scheduler
from .assistant_chats import AssistantChats, ChatError
from .assistant_progress import AssistantProgress
from .assistant_rest import AssistantRestGateway
from .auth import API_ACCESS_MODES, AUTH_ROLES, PASSWORD_MIN_LENGTH, REMEMBER_SESSION_DAYS, SESSION_COOKIE_NAME, AuthStore
from .portfolio_notifications import PortfolioNotifications
from .config import data_dir, load_config
from .diagnostics import Diagnostics, TRACE_ID
from .company_logos import CompanyLogoService
from .credit_card_expenses import expense_router
from .correlation import portfolio_correlation
from .heatmap import stock_heatmap
from .investment_scope import investments
from .benchmark import BenchmarkError
from .trading_journal import JournalError, journal_payload, save_reason, add_review
from .optimization import OptimizationError
from .optimization_data import optimization_universe, optimize_portfolio
from .value_at_risk import VarError, build_var
from .var_fx import VarFxError, load_fx_histories, save_fx_history, refresh_fx_history, maintain_fx_histories, record_current_fx_quote
from .benchmark_data import benchmark_comparison, benchmark_inputs, save_portfolio_inputs, save_index_inputs, refresh_index
from .xray import XrayError, build_xray, read_snapshot, require_fund, save_manual_report, snapshot_key
from .dividend_calendar import build_dividend_calendar
from .external_import import ExternalImportClient
from .local_portfolio import ACCOUNT_TYPES, ASSET_CLASSES, FUND_KINDS, INSTRUMENT_TYPES, ISSUER_LISTING_STATUSES, OPTION_TYPES, SUPPORTED_MANAGEMENT_CURRENCIES, CashBalanceError, LocalPortfolioStore, validate_portfolio_ownership, normalize_price
from .llm_assistant import AssistantError, PortfolioAssistant, assistant_settings
from .macro_probability_research import MacroResearchError, research_probability
from .security_prices import price_router
from .security_market_data import SecurityMarketData, security_market_router, normalize_identifier, SNAPSHOT_VERSION
from .instrument_lookup import lookup_instrument
from .security_research_tools import ResearchFailure
from .security_web_research import research_sources, validate_proposals
from .security_enrichment import EnrichmentJobs, security_key as enrichment_security_key
from .credit_rating_service import CreditRatingService
from .security_countries import SecurityCountries
from .sovereign_ratings import COUNTRIES, normalize_country, country_descriptor
from .sovereign_rating_service import SovereignRatingService
from .country_rating_schedules import CountryRatingResearch, CountryRatingSchedules
from .company_outlook_report_checks import CompanyOutlookReportChecks
from .company_outlook_recent import holdings_recent_snapshot, recent_outlook, refresh_holdings_recent_input
from .company_outlook_holdings import HoldingsOutlookRuns
from .portfolio_ai_research import PortfolioAIResearch
from .enrichment_preflight import ApiPreflight
from .metrics import PERIODS, analyze_holding, chart_period_start, moving_averages, screen, support_resistance, technical_signals, to_dict, volume_metrics
from .mcp_server import create_portfolio_mcp_server
from .models import Ohlcv
from .outlook_scoring import (
    FROZEN_PEER_MODELS, OUTLOOK_MODEL_VERSION, OUTLOOK_EVALUATION_VERSION, OUTLOOK_FISCAL_ALIGNMENT_DAYS,
    OUTLOOK_MINIMUM_PEERS, OUTLOOK_MINIMUM_RANK_WEIGHT, OUTLOOK_METRICS, OUTLOOK_TOTAL_WEIGHT,
    evaluation_contract, issuer_cik, issuer_key, observed_direction,
)
from .providers import MarketDataHub, ProviderError, SecCompanyFactsProvider, chart_price_score, price_dates_cover, stock_market_key as _stock_market_key
from .portfolio_refresh import PRICE_ANALYSIS_FIELDS, attach_market_analysis, prefer_recorded_prices, refresh_positions, revalue_holding, security_key
from .report_pdf import build_portfolio_report_pdf
from . import risk_history, risk_scenarios
from .stress_risk_inputs import StressRiskInputs
from .financial_risk import FinancialRiskInputs, MODEL as FINANCIAL_RISK_MODEL
from .risk_input_retrieval import RiskEvidenceResearch, RiskInputRetrieval, RiskInputRetrievalSchedules
from .research_schedules import ResearchSchedules
from .dividend_summary_pdf import build_dividend_summary_pdf
from .trade_planner import planner_security


logger = logging.getLogger(__name__)


@asynccontextmanager
async def application_lifespan(_app: FastAPI):
    global scheduler, _mcp_session_context
    auth_store.initialize()
    _diagnostics().install()
    _diagnostics().event("application", "application_started")
    local_store.delete_history_before(HISTORY_START_DATE, preserve_statements=True)
    run_account_loan_payments()
    local_store.capture_daily_snapshots()
    if scheduler is None:
        scheduler = start_scheduler(alert_store, _run_portfolio_alerts, config.alerts, local_store.capture_daily_snapshots)
    macro_trigger = CronTrigger.from_crontab(str(config.alerts.get("schedule") or "0 7 * * *"),
                                             timezone=config.alerts.get("timezone") or "UTC")
    scheduler.add_job(macro_monitor_service.run, macro_trigger, id=macro_monitor.JOB_ID,
                      replace_existing=True, max_instances=1, coalesce=True)
    configure_account_loan_job()
    configure_backup_job()
    configure_dividend_job()
    configure_portfolio_refresh_job()
    configure_ai_enrichment_job()
    country_rating_schedules.configure()
    risk_input_retrieval_schedules.configure()
    research_schedules.configure()
    company_outlook_report_checks.configure()
    company_outlook_report_checks.recover()
    scheduler.add_job(_review_outlook, "interval", hours=24, next_run_time=datetime.now(timezone.utc),
                      id="company-outlook-monitor", replace_existing=True, max_instances=1, coalesce=True,
                      misfire_grace_time=3600)
    holdings_outlook_runs.configure()
    Thread(target=_refresh_portfolio_fx_history, name="portfolio-fx-history", daemon=True).start()
    if _mcp_session_context is None:
        _mcp_session_context = portfolio_mcp.session_manager.run()
        await _mcp_session_context.__aenter__()
    try:
        yield
    finally:
        if scheduler:
            scheduler.shutdown(wait=False)
        if _mcp_session_context is not None:
            await _mcp_session_context.__aexit__(None, None, None)
            _mcp_session_context = None


app = FastAPI(title="Accounts Manager", lifespan=application_lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_web_cache_headers(request, call_next):
    response = await call_next(request)
    path = request.url.path
    if path == "/api/company-logo" and response.status_code == 200:
        response.headers["Cache-Control"] = "private, max-age=86400"
        response.headers.pop("Pragma", None)
    elif path.startswith("/api/") or path == "/" or path.endswith((".html", ".js", ".css")):
        response.headers["Cache-Control"] = "no-store, max-age=0"
        response.headers["Pragma"] = "no-cache"
    return response

config = load_config()
alert_store = AlertStore()
local_store = LocalPortfolioStore()
auth_store = AuthStore(local_store.path)
app.include_router(expense_router(lambda: local_store._connect()))
assistant_chats = AssistantChats(lambda key, default: local_store.get_preference(key, default), lambda key, value: local_store.set_preference(key, value))
assistant_progress = AssistantProgress()
_diagnostics_lock = RLock()
_diagnostics_instance = None


def _diagnostics() -> Diagnostics:
    global _diagnostics_instance
    directory = local_store.path.parent / "logs"
    with _diagnostics_lock:
        if _diagnostics_instance is None or _diagnostics_instance.directory != directory:
            if _diagnostics_instance is not None:
                _diagnostics_instance.close()
            saved = local_store.get_preference("logging_settings", {})
            saved = saved if isinstance(saved, dict) else {}
            _diagnostics_instance = Diagnostics(directory, max_files=saved.get("max_files", 10), max_size_mb=saved.get("max_size_mb", 10), config=config.raw)
        return _diagnostics_instance


def _record_log(component: str, event: str, **fields) -> None:
    try:
        _diagnostics().event(component, event, **fields)
    except Exception as exc:
        # Keep correlation available even when a volume is full or unavailable.
        print(json.dumps({"component": component, "event": "diagnostics_unavailable", "request_id": TRACE_ID.get(), "error_type": type(exc).__name__}), flush=True)


scheduler = None
_mcp_session_context = None
BACKUP_JOB_ID = "local-data-backup"
DIVIDEND_JOB_ID = "local-dividend-scan"
PORTFOLIO_REFRESH_JOB_ID = "daily-portfolio-analytics-refresh"
DIVIDEND_DEFAULT_START_DATE = date(2026, 8, 1)
WEEKDAY_CRON = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
PORTFOLIO_CACHE_FILE = "portfolio-analysis-cache.json"
# Persisted archive discriminator: keep accepting existing full backups.
FULL_BACKUP_KIND = "portfolio-analyzer-full-backup"
FULL_BACKUP_VERSION = 1
MAX_FULL_BACKUP_COMPRESSED_BYTES = 256 * 1024 * 1024
MAX_FULL_BACKUP_UNCOMPRESSED_BYTES = 512 * 1024 * 1024
MAX_FULL_BACKUP_FILES = 10_000
FULL_RESTORE_CONFIRMATION = "replace-current-application-state"
HISTORY_START_DATE = date(2026, 4, 14)
US_STOCK_MARKETS = {"NASDAQ", "NYSE", "AMEX", "NYSEARCA", "OTC"}
SUPPORTED_STOCK_MARKETS = {*US_STOCK_MARKETS, "TASE"}
INDUSTRY_CATALOG = (
    "Aerospace & Defense",
    "Agriculture",
    "Apparel",
    "Banks",
    "Basic Materials",
    "Biotechnology",
    "Biotechnology: Laboratory Analytical Instruments",
    "Chemicals",
    "Communication Equipment",
    "Construction",
    "Consumer Cyclical",
    "Consumer Defensive",
    "Consumer Products",
    "Diversified Financial Services",
    "EDP Services",
    "Electronic Components",
    "Energy",
    "Finance/Investors Services",
    "Finance: Consumer Services",
    "Financial Services",
    "Food & Beverages",
    "Hardware",
    "Healthcare",
    "Healthcare Services",
    "Industrials",
    "Information Technology Services",
    "Insurance",
    "Investment Managers",
    "Life Insurance",
    "Logistics",
    "Machinery",
    "Marine Transportation",
    "Media & Entertainment",
    "Medical Devices",
    "Mining",
    "Oil & Gas Production",
    "Pharmaceuticals",
    "Real Estate",
    "Real Estate Investment Trusts",
    "Regional Banks",
    "Renewable Energy",
    "Retail",
    "Semiconductors",
    "Software",
    "Technology",
    "Telecommunications",
    "Transportation",
    "Utilities",
)
INDUSTRY_ALIASES = {"Major Banks": "Banks"}
CLIENT_STATE_PREF_KEY = "client_state"
BACKUP_SETTINGS_PREF_KEY = "backup_settings"
_portfolio_cache_lock = RLock()
_portfolio_cache: dict[str, Any] | None = None
_portfolio_refresh_in_progress = False
_portfolio_cache_generation = 0
_portfolio_refresh_failure: dict[str, Any] | None = None
_portfolio_refresh_progress: dict[str, Any] | None = None
_portfolio_notifications = PortfolioNotifications()
_alert_run_lock = RLock()
_alert_runs_in_progress: set[str] = set()
_full_restore_lock = RLock()
_login_attempt_lock = RLock()
_login_failures: dict[str, list[float]] = {}
AUTH_LOGIN_MAX_FAILURES = 5
AUTH_LOGIN_WINDOW_SECONDS = 300
VIEWER_READ_ONLY_POST_PATHS = {
    "/api/credit-card-expenses/search",
    "/api/portfolio/dividend-calendar.pdf",
    "/api/portfolio/optimization",
    "/api/assistant/questions",
    "/api/assistant/context/clear",
    "/api/assistant/chats",
    "/api/screener",
    "/api/banner/resolve",
    "/api/local/backups/inspect",
    "/api/local/pension-simulate",
    "/api/trade-simulator/context",
    "/api/market/screener",
}
ADMIN_ONLY_API_PREFIXES = ("/api/auth/users", "/api/local/backups")
ADMIN_ONLY_API_PATHS = {
    "/api/settings/logging",
    "/api/settings/backup",
    "/api/settings/api-access",
    "/api/settings/mcp-access",
    "/api/settings/integration-access",
}


def _auth_error(status_code: int, code: str, message: str, headers: dict[str, str] | None = None) -> JSONResponse:
    response = JSONResponse(status_code=status_code, content={"detail": {"code": code, "message": message}}, headers=headers)
    response.headers["Cache-Control"] = "no-store, max-age=0"
    response.headers["Pragma"] = "no-cache"
    return response


def _viewer_request_is_read_only(request: Request) -> bool:
    if request.method in {"GET", "HEAD", "OPTIONS"}:
        return True
    if request.method == "PUT" and request.url.path == "/api/settings/assistant":
        return True  # Per-user chat retention, never portfolio or integration settings.
    if request.method == "DELETE" and request.url.path.startswith("/api/assistant/chats/"):
        return bool(request.url.path.removeprefix("/api/assistant/chats/")) and "/" not in request.url.path.removeprefix("/api/assistant/chats/")
    return request.method == "POST" and (
        request.url.path in VIEWER_READ_ONLY_POST_PATHS
    )


ASSISTANT_READ_TOOLS: dict[str, dict[str, Any]] = {
    "get_event_impact_events": {
        "path": "/api/assistant/workflows/world-event-impact/events",
        "description": "List curated historical event groups, their dates, affected instruments and observed changes. Use this index to find relevant event IDs, then page through get_event_impact_cases for sources and exposure maps. Distinct events are not necessarily independent trials.",
        "parameters": {"type": "object", "properties": {}},
    },
    "get_event_impact_cases": {
        "path": "/api/assistant/workflows/world-event-impact/cases",
        "description": "Read a page of sourced historical world-event cases and exposure patterns. Filter by ticker and/or event ID from get_event_impact_events. Follow next_offset until null; a partial page is not the whole event. Shared events and event families are correlated, not independent trials or calibrated forecasts.",
        "parameters": {"type": "object", "properties": {"symbol": {"type": "string"}, "event_id": {"type": "string"}, "limit": {"type": "integer", "minimum": 1, "maximum": 5}, "offset": {"type": "integer", "minimum": 0}}},
    },
    "get_event_impact_workflow": {
        "path": "/api/assistant/workflows/world-event-impact",
        "description": "Get the evidence-only world-event research workflow and blank historical-case, regional-impact, probability, forecast and evaluation templates. Use before explaining event-driven stock moves or estimating event, exposure, severity, timing, recovery, spillover, scenario or joint-loss probabilities. This does not calculate probabilities or store cases.",
        "parameters": {"type": "object", "properties": {}},
    },
    "get_portfolio_summary": {
        "path": "/api/assistant/portfolio-summary", "description": "Preferred complete inventory for which stocks or quantities an account currently holds, including positions with missing market data. Filter by symbol, listing or account_id and follow next_offset. Values are in each holding's currency; do not add different currencies.",
        "parameters": {"type": "object", "properties": {"symbol": {"type": "string"}, "stock_market": {"type": "string"}, "account_id": {"type": "string"}, "limit": {"type": "integer", "minimum": 1, "maximum": 50}, "offset": {"type": "integer", "minimum": 0}}},
    },
    "list_accounts": {
        "path": "/api/local/accounts", "description": "List local portfolio accounts and their status.",
        "parameters": {"type": "object", "properties": {}},
    },
    "get_portfolio_report": {
        "path": "/api/local/reports", "description": "Get a report for Investment accounts, optionally filtered by account, person or location. Use account_details with their currencies. Report-wide totals add native amounts and are NOT FX-converted; never present mixed-currency totals as one monetary value.",
        "parameters": {"type": "object", "properties": {key: {"type": "string"} for key in ("account_id", "location", "person_id", "person_name")}},
    },
    "get_account_trends": {
        "path": "/api/local/account-trends", "description": "Get historical account value and profit trends. Dates use dd/mm/yyyy.",
        "parameters": {"type": "object", "properties": {key: {"type": "string"} for key in ("account_id", "account_type", "location", "person_id", "person_name", "date_from", "date_to")}},
    },
    "get_finance_report": {
        "path": "/api/finance-reports/{symbol}", "description": "Get a public fundamentals report for one ticker symbol.",
        "parameters": {"type": "object", "properties": {"symbol": {"type": "string"}, "limit": {"type": "integer", "minimum": 1, "maximum": 20}}, "required": ["symbol"]},
    },
    "get_securities": {"path": "/api/local/securities", "description": "Read the actual transaction ledger: BUY, SELL, DIVIDEND and other recorded actions, quantities, amounts and trade dates. Use this or get_trade_history to establish whether a transaction or cash income was recorded. This is distinct from scheduled/discovered events.", "parameters": {"type": "object", "properties": {}}},
    "get_manual_securities": {"path": "/api/local/manual-securities", "description": "List manually defined securities, including private holdings.", "parameters": {"type": "object", "properties": {}}},
    "get_financial_risk_context": {"path": "/api/portfolio/financial-risk/context", "description": "Read saved financial-risk context, dated holdings, cash, economic exposures and historical inputs. Missing or stale evidence stays unknown; these raw inputs are not a calibrated probability.", "parameters": {"type": "object", "properties": {"base_currency": {"type": "string"}}}},
    "get_financial_risk_inputs": {"path": "/api/financial-risk/inputs", "description": "Read dated company and exact-security contract evidence and account-bound position facts. User-entered local assumptions are not independently verified.", "parameters": {"type": "object", "properties": {"security_key": {"type": "string"}, "include_history": {"type": "boolean"}}, "required": ["security_key"]}},
    "get_financial_risk_funding": {"path": "/api/financial-risk/funding", "description": "Read funding evidence for one exact account, with its currency, dates, sources and revision. Do not transfer collateral between accounts or infer maximum loss from margin.", "parameters": {"type": "object", "properties": {"account_id": {"type": "string"}}, "required": ["account_id"]}},
    "get_security_risk_profiles": {"path": "/api/local/security-exposure-profiles", "description": "Get saved economic exposure, industry, geography, and currency profiles used in risk analysis.", "parameters": {"type": "object", "properties": {}}},
    "get_security_history": {
        "path": "/api/security/history", "description": "Get a security price chart, high/low levels, moving averages, volume, and support/resistance.",
        "parameters": {"type": "object", "properties": {"symbol": {"type": "string"}, "stock_market": {"type": "string"}, "period": {"type": "string", "enum": ["1m", "6m", "1y", "3y", "5y"]}, "date_from": {"type": "string"}, "level_periods": {"type": "string"}}, "required": ["symbol"]},
    },
    "get_prices": {"path": "/api/local/prices", "description": "List locally stored historical prices.", "parameters": {"type": "object", "properties": {}}},
    "get_events": {"path": "/api/local/events", "description": "Read scheduled/discovered portfolio event records and processing status. This is NOT the transaction ledger: an empty event list does not establish that a dividend, trade or other cash transaction was not recorded. Check get_securities/get_trade_history for transaction questions.", "parameters": {"type": "object", "properties": {}}},
    "get_funds": {"path": "/api/local/funds", "description": "List pension, provident, and savings fund records.", "parameters": {"type": "object", "properties": {}}},
    "get_fund_history": {"path": "/api/local/funds/{fund_id}/amount-history", "description": "Get amount history for one pension, provident, or savings fund.", "parameters": {"type": "object", "properties": {"fund_id": {"type": "string"}}, "required": ["fund_id"]}},
    "get_account_snapshots": {
        "path": "/api/local/account-snapshots", "description": "Get saved daily account-value snapshots with optional account, person, location, and date filters.",
        "parameters": {"type": "object", "properties": {key: {"type": "string"} for key in ("account_id", "account_type", "location", "person_id", "person_name", "date_from", "date_to")}},
    },
    "get_employee_options": {"path": "/api/local/employee-option-grants", "description": "List employee stock-option grants.", "parameters": {"type": "object", "properties": {}}},
    "get_equity_transitions": {"path": "/api/local/equity-transitions", "description": "List equity compensation transitions, listings, and exercises.", "parameters": {"type": "object", "properties": {}}},
    "get_fx_rates": {"path": "/api/fx", "description": "Get configured foreign-exchange rates used by the dashboard.", "parameters": {"type": "object", "properties": {}}},
    "get_market_banner": {"path": "/api/banner", "description": "Get configured market, index, commodity, and foreign-exchange banner quotes.", "parameters": {"type": "object", "properties": {}}},
    "get_alerts": {"path": "/api/alerts", "description": "Get read-only alert rules, recent runs, and active portfolio signals.", "parameters": {"type": "object", "properties": {}}},
    "get_company_outlook_scorecard": {"path": "/api/company-outlook/scorecard", "description": "Get the company-outlook prediction scorecard.", "parameters": {"type": "object", "properties": {}}},
    "get_company_outlook_predictions": {"path": "/api/company-outlook/predictions", "description": "List saved company-outlook predictions, optionally for a symbol.", "parameters": {"type": "object", "properties": {"symbol": {"type": "string"}}}},
    "run_portfolio_screener": {
        "path": "/api/assistant/portfolio-screen", "description": "Read a filtered stock screen, not complete account inventory. Use get_portfolio_summary for holdings questions. account accepts an exact account ID or label substring; account_id is exact. Missing market data is included unless includeMissing=false explicitly excludes it. No screen matches does not establish no holdings.",
        "parameters": {"type": "object", "properties": {"query": {"type": "string"}, "account": {"type": "string"}, "account_id": {"type": "string"}, "assetClass": {"type": "string"}, "currency": {"type": "string"}, "sector": {"type": "string"}, "includeMissing": {"type": "boolean"}}},
    },
    "run_market_screener": {
        "path": "/api/assistant/market-screen", "description": "Read market stock candidates with optional valuation, income and growth filters. Coverage depends on configured providers; missing values are unknown, not zero.",
        "parameters": {"type": "object", "properties": {"query": {"type": "string"}, "sector": {"type": "string"}, "industry": {"type": "string"}, "country": {"type": "string"}, "limit": {"type": "integer", "minimum": 1, "maximum": 50}, "sortBy": {"type": "string"}, "includeMissing": {"type": "boolean"}}},
    },
    "simulate_pension": {
        "path": "/api/assistant/pension-projection", "description": "Read a hypothetical pension projection from supplied inputs; this does not save a scenario or change records.",
        "parameters": {"type": "object", "properties": {"person_id": {"type": "string"}, "retire_age": {"type": "number"}, "monthly_salary": {"type": "number"}, "current_savings": {"type": "number"}, "monthly_deposit": {"type": "number"}, "annual_return": {"type": "number"}}},
    },
    "get_trade_history": {
        "path": "/api/local/trade-history", "description": "Read actual ledger buy/sell episodes, dividend and other cash income, realized/unrealized profit and available holding durations. Use query to filter a stock; status is all, open or closed. For position sizing at a cutoff, request status=open, view=positions and as_of_date for compact quantities, market values, valuation dates and issues. Use the full view for transactions and income. Missing purchase history is unknown.",
        "parameters": {"type": "object", "properties": {
            **{key: {"type": "string"} for key in ("account_id", "account_type", "location", "person_id", "person_name", "status", "query", "as_of_date")},
            "view": {"type": "string", "enum": ["full", "positions"]},
        }},
    },
    "get_market_quote": {
        "path": "/api/assistant/market-quote", "description": "Read a quote for an explicit provider ticker (including exchange suffix where needed), with provider status and timestamps. Request time is not proof of quote freshness.",
        "parameters": {"type": "object", "properties": {"symbol": {"type": "string"}}, "required": ["symbol"]},
    },
    "get_security_market_data": {
        "path": "/api/security/market-data",
        "description": "Automatically retrieve and cache US bond, mutual-fund or ETF reference data and dated prices without manual price entry. Bonds accept exact CUSIP/ISIN; funds and ETFs accept supported identifiers/tickers. Provider coverage and subscriptions vary. Preserve percent-of-par versus currency-per-share units, coupon versus yield, NAV versus market close, source dates and partial coverage. Historical price queries may include a current provider profile, not historical holdings. This does not revalue positions or record local price overrides.",
        "parameters": {"type": "object", "properties": {
            "identifier": {"type": "string"}, "kind": {"type": "string", "enum": ["bond", "fund", "etf"]},
            "identifier_type": {"type": "string", "enum": ["auto", "cusip", "isin", "ticker"]},
            "provider": {"type": "string", "enum": ["auto", "finnhub", "eodhd", "treasury_direct"]},
            "date_from": {"type": "string"}, "date_to": {"type": "string"}, "cache_only": {"type": "boolean"}, "refresh": {"type": "boolean"},
        }, "required": ["identifier", "kind"]},
    },
    "get_credit_ratings": {
        "path": "/api/securities/credit-ratings",
        "description": "Read saved Moody's, S&P Global Ratings and Fitch credit ratings and history for an exact registered stock/bond. Match symbol, stock_market and currency from get_securities. Preserve issuer versus issue, legal entity, scale, term, outlook/watch and original dates. Manual user-entered overrides remain distinct from verified public evidence. Unknown is not Stable or Not Rated; these are credit opinions, not stock buy/sell recommendations. This GET does not start research. Permitted editors use Refresh ratings or Find missing data with AI for bounded public-source research; no licensed rating feed or token is required.",
        "parameters": {"type": "object", "properties": {key: {"type": "string"} for key in ("symbol", "stock_market", "currency")},
                       "required": ["symbol", "stock_market", "currency"]},
    },
    "get_country_credit_ratings": {
        "path": "/api/countries/credit-ratings",
        "description": "Read saved sovereign Moody's, S&P and Fitch opinions and durable history for one ISO country code. Preserve local-currency, foreign-currency and unspecified opinions separately. Keep manual entries distinct, action dates separate from detected dates, and Unknown separate from Unrated. Country credit is not a company rating or a numeric portfolio risk score. Cache-only; does not start research or change the risk formula.",
        "parameters": {"type": "object", "properties": {"country_code": {"type": "string"}}, "required": ["country_code"]},
    },
    "get_country_rating_countries": {
        "path": "/api/countries/credit-ratings/countries",
        "description": "List countries recorded on accounts by default, or all supported ISO jurisdictions when explicitly requested. Account country is independent from issuer domicile, listing and trading currency. Unknown account locations are reported; no country rating is inferred.",
        "parameters": {"type": "object", "properties": {"country_scope": {"type": "string", "enum": ["accounts", "all"]}}},
    },
    "get_stock_dividends": {
        "path": "/api/assistant/stock-dividends", "description": "Read provider dividend history for an explicit listed ticker. Amounts and payment/ex dates are per record; missing history is unknown.",
        "parameters": {"type": "object", "properties": {"symbol": {"type": "string"}}, "required": ["symbol"]},
    },
    "list_people": {
        "path": "/api/local/family-members", "description": "Read account owners and their IDs when a person-filtered question needs them.",
        "parameters": {"type": "object", "properties": {}},
    },
    "list_brokers": {
        "path": "/api/local/brokers", "description": "Read configured brokers and management companies.",
        "parameters": {"type": "object", "properties": {}},
    },
}

# The catalog is code-owned. Neither users nor model arguments can add routes.
ASSISTANT_READ_TOOLS["run_market_screener"]["parameters"]["properties"].update({
    key: {"type": "number"} for key in (
        "marketCapMoreThan", "marketCapLowerThan", "dividendYieldMoreThan", "dividendYieldLowerThan",
        "annualNetIncomeMoreThan", "profitMarketCapMoreThan", "profitMarketCapLowerThan",
        "priceEarningsLowerThan", "revenueGrowthMoreThan", "netIncomeGrowthMoreThan",
        "netMarginMoreThan", "freeCashFlowMoreThan", "freeCashFlowYieldMoreThan",
        "debtRevenueLowerThan", "currentRatioMoreThan", "priceMoreThan", "priceLowerThan",
    )
})


@app.middleware("http")
async def enforce_authentication_and_roles(request: Request, call_next):
    path = request.url.path
    mcp_request = path == "/mcp" or path.startswith("/mcp/")
    public_token_request = path == "/api/auth/token" and request.method == "POST"
    if (not path.startswith("/api/") and not mcp_request) or path in {"/api/auth/login", "/api/health"} or public_token_request or request.method == "OPTIONS":
        return await call_next(request)

    authorization = str(request.headers.get("Authorization") or "").strip()
    if mcp_request:
        if not authorization:
            return _auth_error(
                401,
                "authentication_required",
                "Authenticate with an MCP bearer token",
                {"WWW-Authenticate": "Bearer"},
            )
        scheme, separator, raw_token = authorization.partition(" ")
        if scheme.casefold() != "bearer" or not separator or not raw_token.strip():
            return _auth_error(
                401,
                "invalid_token",
                "Use an Authorization header with a valid MCP bearer token",
                {"WWW-Authenticate": "Bearer"},
            )
        mcp_access = auth_store.mcp_access()
        if mcp_access["mode"] == "disabled":
            return _auth_error(403, "mcp_disabled", "MCP access is disabled by an administrator")
        token_session = auth_store.api_token(raw_token.strip(), service="mcp")
        if not token_session:
            return _auth_error(
                401,
                "invalid_token",
                "The MCP token is invalid or expired",
                {"WWW-Authenticate": "Bearer"},
            )
        if token_session["user"]["must_change_password"]:
            return _auth_error(403, "password_change_required", "Change the temporary password to continue")
        request.state.auth_session = token_session
        request.state.auth_user = token_session["user"]
        request.state.auth_kind = "mcp_token"
        request.state.mcp_mode = mcp_access["mode"]
        return await call_next(request)

    auth_kind = "browser_session"
    api_mode = ""
    if authorization:
        scheme, separator, raw_token = authorization.partition(" ")
        if scheme.casefold() != "bearer" or not separator or not raw_token.strip():
            return _auth_error(
                401,
                "invalid_token",
                "Use an Authorization header with a valid Bearer token",
                {"WWW-Authenticate": "Bearer"},
            )
        token_self_revoke_request = path == "/api/auth/token" and request.method == "DELETE"
        api_access = auth_store.api_access()
        api_mode = str(api_access["mode"])
        if api_mode == "disabled" and not token_self_revoke_request:
            return _auth_error(403, "api_disabled", "REST API access is disabled by an administrator")
        token_session = auth_store.api_token(raw_token.strip(), service=None if token_self_revoke_request else "rest")
        if not token_session:
            return _auth_error(
                401,
                "invalid_token",
                "The API token is invalid or expired",
                {"WWW-Authenticate": "Bearer"},
            )
        session = {**token_session, "csrf_token": ""}
        auth_kind = f"{token_session['service']}_token"
    else:
        session = auth_store.session(request.cookies.get(SESSION_COOKIE_NAME))
        if not session:
            return _auth_error(401, "authentication_required", "Sign in to continue")
    request.state.auth_session = session
    request.state.auth_user = session["user"]
    request.state.auth_kind = auth_kind
    request.state.api_mode = api_mode
    user = session["user"]

    password_change_paths = {"/api/auth/session", "/api/auth/change-password", "/api/auth/logout"}
    if user["must_change_password"] and path not in password_change_paths:
        return _auth_error(403, "password_change_required", "Change the temporary password to continue")

    admin_only = path in ADMIN_ONLY_API_PATHS or any(path.startswith(prefix) for prefix in ADMIN_ONLY_API_PREFIXES)
    if admin_only and user["role"] != "Admin":
        return _auth_error(403, "admin_required", "Admin access is required")
    token_self_revoke = auth_kind.endswith("_token") and path == "/api/auth/token" and request.method == "DELETE"
    if auth_kind == "rest_token" and not token_self_revoke and api_mode != "read_write" and not _viewer_request_is_read_only(request):
        return _auth_error(403, "api_read_only", "REST API write access is disabled by an administrator")
    viewer_self_service_paths = {"/api/auth/change-password", "/api/auth/logout"}
    if user["role"] == "Viewer" and not token_self_revoke and path not in viewer_self_service_paths and not _viewer_request_is_read_only(request):
        return _auth_error(403, "read_only", "Viewer access is read-only")

    if auth_kind == "browser_session" and request.method not in {"GET", "HEAD", "OPTIONS"}:
        csrf_token = request.headers.get("X-CSRF-Token", "")
        if not csrf_token or not hmac.compare_digest(csrf_token, session["csrf_token"]):
            return _auth_error(403, "csrf_failed", "The request security token is missing or expired")
    return await call_next(request)


@app.middleware("http")
async def request_diagnostics(request: Request, call_next):
    if not request.url.path.startswith(("/api/", "/mcp")):
        return await call_next(request)
    request_id = TRACE_ID.get() or str(uuid4())
    token = TRACE_ID.set(request_id)
    request.state.request_id = request_id
    started = time.monotonic()
    path, method = request.url.path, request.method
    _record_log("http", "request_started", method=method, path=path)
    status = 500
    try:
        response = await call_next(request)
        status = response.status_code
        response.headers["X-Request-ID"] = request_id
        return response
    except Exception as exc:
        _record_log("application", "request_failed", level=logging.ERROR, method=method, path=path, error_type=type(exc).__name__, exception=traceback.format_exc())
        return JSONResponse(status_code=500, content={"detail": {"code": "application_failed", "message": "The request failed.", "request_id": request_id}}, headers={"X-Request-ID": request_id})
    finally:
        fields = {"method": method, "path": path, "status": status, "elapsed_ms": round((time.monotonic() - started) * 1000, 1)}
        _record_log("http", "request_finished", **fields)
        if path.startswith("/api/auth/") or status in {401, 403}:
            _record_log("auth", "request_finished", **fields)
        elif path.startswith(("/api/local/", "/api/portfolio", "/api/alerts", "/api/screener", "/api/company-outlook")):
            _record_log("portfolio", "request_finished", **fields)
        elif path.startswith(("/api/market/", "/api/banner", "/api/fx", "/api/finance-reports", "/api/security/", "/api/assistant/market-", "/api/assistant/stock-dividends")):
            _record_log("market-data", "request_finished", **fields)
        TRACE_ID.reset(token)


def _parse_query_date(value: str) -> date | None:
    if not value:
        return None
    text = str(value).strip()
    if "/" in text:
        parts = text.split("/")
        if len(parts) == 3:
            try:
                day, month, year = (int(part) for part in parts)
                return date(year, month, day)
            except ValueError:
                return None
    try:
        return date.fromisoformat(text[:10])
    except ValueError:
        return None


def _clamped_history_start(value: str, fallback: date | None = None) -> date:
    requested = _parse_query_date(value) or fallback or HISTORY_START_DATE
    return max(requested, HISTORY_START_DATE)


def _local_price_ohlcv(row: dict[str, Any]) -> Ohlcv:
    price = float(row.get("price") or 0)
    return Ohlcv(
        date=date.fromisoformat(str(row["price_date"])),
        open=price,
        high=price,
        low=price,
        close=price,
        adjusted_close=price,
        volume=0,
    )


def _security_history_point(row: Ohlcv) -> dict[str, Any]:
    return {
        "date": row.date.isoformat(),
        "price": row.adjusted_close,
        "open": row.open,
        "high": row.high,
        "low": row.low,
        "close": row.close,
        "adjusted_close": row.adjusted_close,
        "volume": row.volume,
    }


def _security_history_response(
    symbol: str,
    stock_market: str,
    period: str,
    source: str,
    prices: list[Ohlcv],
    level_prices: list[Ohlcv] | None = None,
    status: dict[str, str] | None = None,
    *,
    overlay_prices: list[Ohlcv] | None = None,
) -> dict[str, Any]:
    level_source = level_prices if level_prices is not None else prices
    overlay_source = overlay_prices if overlay_prices is not None else level_source
    # Reuse loaded daily bars for MA200 and the prior high/low range without extending the viewport.
    prior = [row for row in overlay_source if row.date < prices[0].date][-199:] if prices else []
    history = prior + prices
    breaks = chart_session_breaks(stock_market, [row.date for row in history])
    points = [_security_history_point(row) for row in prices]
    overlay_history = [_security_history_point(row) for row in prior]
    for row, point in zip(history, overlay_history + points):
        if row.date in breaks:
            point["break_before"] = True
    ma_metrics = moving_averages(prices)
    level_metrics = support_resistance(level_source)
    volume = volume_metrics(prices)
    signal_ma_metrics = moving_averages(level_source)
    signal_volume = volume_metrics(level_source)
    status_values = [str(value).lower() for value in (status or {}).values()]
    failed = any(value.startswith("error:") or (value.startswith("stale (") and ";" in value) for value in status_values)
    return {
        "symbol": symbol,
        "stock_market": stock_market,
        "period": period,
        "source": source,
        "status": status or {},
        "state": "ok" if prices else "error" if failed else "missing",
        "points": points,
        "overlay_history": overlay_history,
        "moving_averages": ma_metrics,
        "support_resistance": level_metrics,
        "line_support_resistance": support_resistance(level_source, chart=True),
        "candle_support_resistance": support_resistance(level_source, adjusted=False, chart=True),
        "volume": volume,
        "technical_signals": technical_signals(signal_ma_metrics, level_metrics, signal_volume),
        "has_candles": any(
            row.open != row.close or row.high != row.low or row.high != row.close or row.low != row.close
            for row in prices
        ),
        "has_volume": any(row.volume > 0 for row in prices),
    }


def _safe_symbol(value: Any) -> str:
    symbol = str(value or "").upper().strip()
    if not symbol or len(symbol) > 24 or any(char for char in symbol if not (char.isalnum() or char in ".-")):
        raise HTTPException(status_code=400, detail="Symbol must contain only letters, numbers, dots, or dashes")
    return symbol


def _number_or_none(value: Any) -> float | None:
    try:
        if isinstance(value, bool) or value in (None, "", "None"):
            return None
        number = float(value)
        return number if math.isfinite(number) else None
    except (TypeError, ValueError, OverflowError):
        return None


def _percent_change(current: float | None, previous: float | None) -> float | None:
    if current is None or previous in (None, 0):
        return None
    return _number_or_none((current - previous) / abs(previous) * 100)


def _report_date(value: Any) -> str:
    text = str(value or "").strip()
    if not text:
        return ""
    if "/" in text or len(text) == 10:
        parsed = _parse_query_date(text)
        if parsed and ("/" in text or parsed.isoformat() == text):
            return parsed.isoformat()
    elif len(text) > 10 and text[10] in ("T", " "):
        try:
            return datetime.fromisoformat(text).date().isoformat()
        except ValueError:
            pass
    # Do not silently trim invalid suffixes, or turn a malformed start
    # into an absent (optional) period start.
    return "invalid"


def _report_value(row: dict[str, Any], keys: list[str]) -> float | None:
    for key in keys:
        value = _number_or_none(row.get(key))
        if value is not None:
            return value
    return None


def _annual_evidence_conflict(row: dict[str, Any]) -> bool:
    """An annual feed can contain interim amounts, even at the year end."""
    for key, allowed in (
        ("form", {"10-K", "20-F", "40-F"}),
        ("period", {"FY", "ANNUAL", "YEARLY", "12M"}),
        ("fp", {"FY"}),
    ):
        marker = row.get(key)
        if marker is not None and marker != "" and str(marker).strip().upper() not in allowed:
            return True
    return False


def _annual_report_rows(fundamentals: dict[str, Any], limit: int, as_of: date | None = None) -> list[dict[str, Any]]:
    income = fundamentals.get("income_statement", {})
    raw_rows = income.get("annualReports") if isinstance(income, dict) else income if isinstance(income, list) else []
    rows: list[dict[str, Any]] = []
    for row in raw_rows or []:
        if not isinstance(row, dict):
            continue
        fiscal_date = _report_date(row.get("fiscalDateEnding") or row.get("date"))
        filing_date = _report_date(row.get("filingDate") or row.get("fillingDate") or row.get("acceptedDate"))
        revenue = _report_value(row, ["totalRevenue", "revenue", "Revenue", "sales"])
        net_income = _report_value(row, ["netIncome", "net_income", "NetIncomeLoss", "income"])
        gross_profit = _report_value(row, ["grossProfit", "gross_profit"])
        operating_income = _report_value(row, ["operatingIncome", "operating_income", "operatingIncomeLoss"])
        operating_cash_flow = _report_value(row, ["operatingCashFlow", "netCashProvidedByOperatingActivities", "cashFlowFromOperations"])
        capital_expenditures = _report_value(row, ["capitalExpenditures", "capitalExpenditure", "capex"])
        cash = _report_value(row, ["cashAndCashEquivalents", "cash", "cashAndShortTermInvestments"])
        current_assets = _report_value(row, ["totalCurrentAssets", "currentAssets"])
        current_liabilities = _report_value(row, ["totalCurrentLiabilities", "currentLiabilities"])
        accounts_receivable = _report_value(row, ["netReceivables", "accountsReceivable"])
        inventory = _report_value(row, ["inventory"])
        # Net debt and total debt are not interchangeable with long-term debt.
        long_term_debt = _report_value(row, ["longTermDebt"])
        interest_expense = _report_value(row, ["interestExpense", "interest_expense"])
        fiscal_day = _parse_query_date(fiscal_date)
        filed_day = _parse_query_date(filing_date)
        period_start = _report_date(row.get("periodStart") or row.get("startDate") or row.get("start"))
        start_day = _parse_query_date(period_start)
        if not fiscal_day or (revenue is None and net_income is None):
            continue
        if period_start and (not start_day or not 335 <= (fiscal_day - start_day).days + 1 <= 395):
            continue
        # A fiscal year end cannot establish when a report became public.
        today = datetime.now(timezone.utc).date()
        known_cutoff = min(as_of, today) if as_of else today
        if fiscal_day > known_cutoff or (filed_day and not fiscal_day <= filed_day <= known_cutoff) or (as_of and not filed_day):
            continue
        first_filed = _parse_query_date(_report_date(row["firstFilingDate"])) if row.get("firstFilingDate") else filed_day
        if filed_day and (not first_filed or not fiscal_day <= first_filed <= filed_day):
            continue
        free_cash_flow = operating_cash_flow - abs(capital_expenditures) if operating_cash_flow is not None and capital_expenditures is not None else None
        rows.append(
            {
                "fiscal_date": fiscal_date,
                "filing_date": filing_date if filed_day else None,
                "first_filing_date": first_filed.isoformat() if first_filed and filed_day else None,
                "period_start": period_start or None,
                **({"filing_identity": row["filingIdentity"]} if "filingIdentity" in row else {}),
                **({"accounting_standard": row["accountingStandard"]} if row.get("accountingStandard") else {}),
                **({"original_conflict": True} if _annual_evidence_conflict(row) else {}),
                "currency": row.get("reportedCurrency") or row.get("currency"),
                "fiscal_year": int(fiscal_date[:4]) if fiscal_date[:4].isdigit() else None,
                "revenue": revenue,
                "net_income": net_income,
                "gross_profit": gross_profit,
                "gross_margin_percent": (gross_profit / revenue * 100) if revenue is not None and revenue > 0 and gross_profit is not None else None,
                "operating_income": operating_income,
                "operating_margin_percent": (operating_income / revenue * 100) if revenue is not None and revenue > 0 and operating_income is not None else None,
                "net_margin_percent": (net_income / revenue * 100) if revenue is not None and revenue > 0 and net_income is not None else None,
                "operating_cash_flow": operating_cash_flow,
                "capital_expenditures": capital_expenditures,
                "free_cash_flow": free_cash_flow,
                "free_cash_flow_margin_percent": (free_cash_flow / revenue * 100) if free_cash_flow is not None and revenue is not None and revenue > 0 else None,
                "cash_conversion_percent": (free_cash_flow / net_income * 100) if free_cash_flow is not None and net_income is not None and net_income > 0 else None,
                "cash": cash,
                "current_assets": current_assets,
                "current_liabilities": current_liabilities,
                "current_ratio": (current_assets / current_liabilities) if current_assets is not None and current_assets >= 0 and current_liabilities is not None and current_liabilities > 0 else None,
                "accounts_receivable": accounts_receivable,
                "inventory": inventory,
                "long_term_debt": long_term_debt,
                "debt_to_revenue_percent": (long_term_debt / revenue * 100) if long_term_debt is not None and long_term_debt >= 0 and revenue is not None and revenue > 0 else None,
                "interest_expense": interest_expense,
            }
        )
    # Select the last eligible revision once per fiscal period before growth.
    by_period: dict[str, dict[str, Any]] = {}
    for row in rows:
        old = by_period.get(row["fiscal_date"])
        # Preserve the original v6 selection. Flag incompatible co-dated
        # reports so that arbitrary input ordering cannot decide an outcome.
        if old and old.get("filing_date") == row.get("filing_date") and (
                old.get("original_conflict") or row.get("original_conflict") or
                any(old.get(k) != row.get(k) for k in ("revenue", "net_income", "currency",
                                                        "period_start", "filing_identity", "accounting_standard"))):
            old["original_conflict"] = row["original_conflict"] = True
        # The first disclosure of this fiscal end cannot move forward when
        # a later filing revises the start of an otherwise annual period.
        if old and row["first_filing_date"] and old["first_filing_date"]:
            first = min(row["first_filing_date"], old["first_filing_date"])
            old["first_filing_date"] = row["first_filing_date"] = first
        if old is None or str(row.get("filing_date") or "") > str(old.get("filing_date") or ""):
            by_period[row["fiscal_date"]] = row
    rows = sorted(by_period.values(), key=lambda item: item["fiscal_date"])
    previous: dict[str, Any] | None = None
    for row in rows:
        row["comparison_fiscal_date"] = previous.get("fiscal_date") if previous else None
        if previous:
            row["comparison_filing_date"] = previous.get("filing_date")
            if previous.get("original_conflict") or (previous.get("accounting_standard") and
                    previous["accounting_standard"] != row.get("accounting_standard")):
                row["comparison_conflict"] = True
            if "filing_identity" in previous:
                row["comparison_identity"] = previous["filing_identity"]
        row["previous_revenue"] = previous.get("revenue") if previous else None
        row["previous_net_income"] = previous.get("net_income") if previous else None
        gap = (_parse_query_date(row["fiscal_date"]) - _parse_query_date(previous["fiscal_date"])).days if previous else None
        comparable = bool(gap and 335 <= gap <= 395 and (not row.get("currency") or not previous.get("currency") or row["currency"] == previous["currency"]))
        row["growth_period_days"] = gap
        row["growth_comparable"] = comparable
        row["revenue_growth_percent"] = _percent_change(row.get("revenue"), previous.get("revenue")) if comparable and previous.get("revenue") is not None and previous["revenue"] > 0 else None
        row["net_income_growth_percent"] = _percent_change(row.get("net_income"), previous.get("net_income")) if comparable and previous.get("net_income") is not None and previous["net_income"] > 0 else None
        # Finite raw facts can still overflow during arithmetic.
        for key, value in row.items():
            if isinstance(value, float) and not math.isfinite(value):
                row[key] = None
        previous = row
    rows.reverse()
    return rows[:limit]


def _finance_report_payload(symbol: str, limit: int = 6, as_of_date: str = "") -> dict[str, Any]:
    normalized_symbol = _safe_symbol(symbol)
    row_limit = min(max(int(limit or 6), 1), 10)
    as_of = _parse_query_date(as_of_date)
    if as_of_date and not as_of:
        raise ValueError("As-of date must use dd/mm/yyyy or yyyy-mm-dd")
    if as_of:
        as_of = min(as_of, datetime.now(timezone.utc).date())
    provider_hub = hub()
    if as_of and callable(getattr(provider_hub, "fundamentals_as_of", None)):
        fundamentals, status = provider_hub.fundamentals_as_of(normalized_symbol, as_of)
    else:
        fundamentals, status = provider_hub.fundamentals(normalized_symbol)
    raw_profile = fundamentals.get("profile") if isinstance(fundamentals.get("profile"), dict) else fundamentals.get("overview") if isinstance(fundamentals.get("overview"), dict) else {}
    profile = {
        **raw_profile,
        "name": raw_profile.get("name") or raw_profile.get("Name") or raw_profile.get("companyName"),
        "sector": raw_profile.get("sector") or raw_profile.get("Sector"),
        "industry": raw_profile.get("industry") or raw_profile.get("Industry"),
        "exchange": raw_profile.get("exchange") or raw_profile.get("Exchange") or raw_profile.get("exchangeShortName"),
        "currency": raw_profile.get("currency") or raw_profile.get("Currency"),
        "country": raw_profile.get("country") or raw_profile.get("Country"),
        "market_cap": _number_or_none(raw_profile.get("market_cap") or raw_profile.get("MarketCapitalization") or raw_profile.get("marketCap") or raw_profile.get("mktCap")),
        "shares_outstanding": _number_or_none(raw_profile.get("shares_outstanding") or raw_profile.get("SharesOutstanding") or raw_profile.get("sharesOutstanding")),
        "beta": _number_or_none(raw_profile.get("beta") or raw_profile.get("Beta")),
    } if raw_profile else {}
    reports = _annual_report_rows(fundamentals, row_limit, as_of)
    latest = reports[0] if reports else {}
    missing = []
    if not reports:
        missing.append("annual financial reports")
    if not profile:
        missing.append("company profile")
    if reports:
        latest = reports[0]
        if latest.get("free_cash_flow") is None:
            missing.append("free cash flow")
        if latest.get("long_term_debt") is None:
            missing.append("long-term debt")
    if as_of and not reports:
        missing.append("historically available filing dates required")
    return {
        "symbol": normalized_symbol,
        "profile": profile,
        "provider_status": status,
        "reports": reports,
        "latest": latest,
        "summary": {
            "latest_revenue": latest.get("revenue"),
            "latest_net_income": latest.get("net_income"),
            "latest_gross_margin_percent": latest.get("gross_margin_percent"),
            "latest_operating_margin_percent": latest.get("operating_margin_percent"),
            "latest_net_margin_percent": latest.get("net_margin_percent"),
            "latest_revenue_growth_percent": latest.get("revenue_growth_percent"),
            "latest_net_income_growth_percent": latest.get("net_income_growth_percent"),
            "latest_free_cash_flow": latest.get("free_cash_flow"),
            "latest_free_cash_flow_margin_percent": latest.get("free_cash_flow_margin_percent"),
            "latest_cash_conversion_percent": latest.get("cash_conversion_percent"),
            "latest_current_ratio": latest.get("current_ratio"),
            "latest_long_term_debt": latest.get("long_term_debt"),
            "years": len(reports),
        },
        "statement_coverage": {
            "income_statement": bool(latest.get("revenue") is not None and latest.get("net_income") is not None),
            "cash_flow_statement": bool(latest.get("operating_cash_flow") is not None and latest.get("capital_expenditures") is not None),
            "balance_sheet": bool(latest.get("cash") is not None or latest.get("long_term_debt") is not None or latest.get("current_ratio") is not None),
        },
        "missing": missing,
        "as_of_date": as_of.isoformat() if as_of else None,
    }


OUTLOOK_BATCH_MAX_COMPANIES = 10


def _clamp(value: float, lower: float, upper: float) -> float:
    return max(lower, min(upper, value))


def _median(values: list[float | None]) -> float | None:
    numbers = sorted(number for value in values if (number := _number_or_none(value)) is not None)
    if not numbers:
        return None
    middle = len(numbers) // 2
    return numbers[middle] if len(numbers) % 2 else numbers[middle - 1] / 2 + numbers[middle] / 2


def _symbol_list(value: Any, maximum: int = 6) -> list[str]:
    values = value if isinstance(value, list) else str(value or "").replace(";", ",").split(",")
    result: list[str] = []
    for item in values:
        candidate = item.get("symbol") if isinstance(item, dict) else item
        try:
            symbol = _safe_symbol(candidate)
        except HTTPException:
            continue
        if symbol not in result:
            result.append(symbol)
        if len(result) >= maximum:
            break
    return result


def _same_industry(left: Any, right: Any) -> bool:
    left_text = str(left or "").strip().casefold()
    right_text = str(right or "").strip().casefold()
    return bool(left_text and right_text and (left_text == right_text or left_text in right_text or right_text in left_text))


def _outlook_company(symbol: str, payload: dict[str, Any], target_industry: str = "", peer_source: str = "") -> dict[str, Any]:
    profile = payload.get("profile") if isinstance(payload.get("profile"), dict) else {}
    latest = payload.get("latest") if isinstance(payload.get("latest"), dict) else {}
    reports = payload.get("reports") if isinstance(payload.get("reports"), list) else []
    previous = reports[1] if len(reports) > 1 and isinstance(reports[1], dict) else {}
    industry = str(profile.get("industry") or profile.get("sector") or "").strip()
    return {
        "symbol": symbol,
        "name": str(profile.get("name") or symbol),
        "industry": industry,
        "sector": str(profile.get("sector") or "").strip(),
        "cik": issuer_cik(profile),
        "sic": str(profile.get("sic") or "").strip(),
        "currency": latest.get("currency"),
        "fiscal_date": latest.get("fiscal_date"),
        "filing_date": latest.get("filing_date"),
        "first_filing_date": latest.get("first_filing_date"),
        **({"accounting_standard": latest["accounting_standard"]} if latest.get("accounting_standard") else {}),
        # Keep the issued score and the admissibility of the supporting
        # statements separate. A clean outcome cannot repair a tainted input.
        **{key: True for key in ("original_conflict", "comparison_conflict") if latest.get(key)},
        "comparison_filing_date": previous.get("filing_date"),
        "revenue": latest.get("revenue"),
        "revenue_growth_percent": latest.get("revenue_growth_percent"),
        "net_income": latest.get("net_income"),
        "net_income_growth_percent": latest.get("net_income_growth_percent"),
        "gross_margin_percent": latest.get("gross_margin_percent"),
        "operating_margin_percent": latest.get("operating_margin_percent"),
        "net_margin_percent": latest.get("net_margin_percent"),
        "profit_margin_percent": latest.get("net_margin_percent"),
        "profit_margin_source": "net margin",
        "net_margin_change_percent": (
            latest["net_margin_percent"] - previous["net_margin_percent"]
            if latest.get("growth_comparable") and latest.get("net_margin_percent") is not None and previous.get("net_margin_percent") is not None
            else None
        ),
        "free_cash_flow": latest.get("free_cash_flow"),
        "free_cash_flow_margin_percent": latest.get("free_cash_flow_margin_percent"),
        "cash_conversion_percent": latest.get("cash_conversion_percent"),
        "current_ratio": latest.get("current_ratio"),
        "receivables_to_revenue_percent": (latest["accounts_receivable"] / latest["revenue"] * 100)
        if latest.get("accounts_receivable") is not None and latest.get("revenue") not in (None, 0) else None,
        "inventory_to_revenue_percent": (latest["inventory"] / latest["revenue"] * 100)
        if latest.get("inventory") is not None and latest.get("revenue") not in (None, 0) else None,
        "capital_expenditures": latest.get("capital_expenditures"),
        "long_term_debt": latest.get("long_term_debt"),
        "debt_to_revenue_percent": latest.get("debt_to_revenue_percent"),
        "report_years": payload.get("summary", {}).get("years", 0),
        "same_industry": _same_industry(industry, target_industry) if target_industry else False,
        "peer_source": peer_source,
        "missing": payload.get("missing") or [],
        "provider_status": payload.get("provider_status") or {},
        "statement_coverage": payload.get("statement_coverage") or {},
    }


def _relative_points(value: float | None, median: float | None, maximum: float, spread: float) -> float:
    value, median = _number_or_none(value), _number_or_none(median)
    if value is None or median is None:
        return 0.0
    return round(_clamp(maximum / 2 + (value - median) / max(spread, 0.1) * (maximum / 2), 0, maximum), 1)


def _fundamental_score(
    company: dict[str, Any],
    median_revenue_growth: float | None,
    median_income_growth: float | None,
    median_margin: float | None,
    median_free_cash_flow_margin: float | None,
    median_cash_conversion: float | None,
    median_debt_to_revenue: float | None,
    median_current_ratio: float | None,
    median_margin_change: float | None = 0,
    metric_mask: set[str] | None = None,
) -> float:
    medians = dict(zip((metric[0] for metric in OUTLOOK_METRICS), (
        median_revenue_growth, median_income_growth, median_margin,
        median_free_cash_flow_margin, median_debt_to_revenue,
        median_current_ratio, median_margin_change,
    )))
    score = 0.0
    for key, maximum, spread, reverse in OUTLOOK_METRICS:
        if metric_mask is not None and key not in metric_mask:
            continue
        value, median = company.get(key), medians[key]
        score += _relative_points(median, value, maximum, spread) if reverse else _relative_points(value, median, maximum, spread)
    # Missing weights are never redistributed. Cash conversion is descriptive;
    # FCF margin supplies the consistent cash-quality measure, including losses.
    return round(score, 1)


def _score_band(score: float) -> tuple[str, str]:
    if score >= 80:
        return "Strong", "positive"
    if score >= 65:
        return "Good", "positive"
    if score >= 35:
        return "Mixed", "neutral"
    return "Weak", "negative"


def _mermaid_label(value: Any) -> str:
    return str(value or "").replace('"', "'").replace("[", "(").replace("]", ")").replace("|", "/")[:80]


def _pct_label(value: float | None) -> str:
    return "n/a" if value is None else f"{value:.1f}%"


def _outlook_mermaid(target: dict[str, Any], industry: dict[str, Any], peers: list[dict[str, Any]], related: list[dict[str, Any]], score: float | None) -> tuple[dict[str, Any], str]:
    score_text = f"{score:.1f}/100" if score is not None else "Insufficient data"
    nodes = [
        {"id": "target", "label": target["symbol"], "type": "target"},
        {"id": "industry", "label": industry["name"], "type": "industry"},
    ]
    edges = [{"from": "target", "to": "industry", "label": "competes in"}]
    lines = [
        "flowchart LR",
        f'  T["{_mermaid_label(target["symbol"])}<br/>Revenue growth: {_pct_label(target.get("revenue_growth_percent"))}<br/>Net margin: {_pct_label(target.get("net_margin_percent"))}<br/>Final score: {score_text}"]:::target',
        f'  I["{_mermaid_label(industry["name"])}<br/>Median revenue growth: {_pct_label(industry.get("median_revenue_growth_percent"))}<br/>Health: {_mermaid_label(industry["health"])}"]:::industry',
        '  T -->|"competes in"| I',
    ]
    for index, peer in enumerate(peers[:6], 1):
        node_id = f"peer{index}"
        nodes.append({"id": node_id, "label": peer["symbol"], "type": "peer"})
        edges.append({"from": node_id, "to": "industry", "label": "same industry"})
        peer_score = f"{peer['score']:.1f}/100" if peer.get("score") is not None else "Insufficient data"
        lines.append(f'  P{index}["{_mermaid_label(peer["symbol"])}<br/>Company signals: {peer_score}<br/>Revenue growth: {_pct_label(peer.get("revenue_growth_percent"))}"]:::peer')
        lines.append(f'  P{index} -->|"same industry"| I')
    for index, item in enumerate(related[:4], 1):
        node_id = f"related{index}"
        nodes.append({"id": node_id, "label": item["symbol"], "type": "related"})
        edges.append({"from": node_id, "to": "target", "label": item["relation"]})
        lines.append(f'  R{index}["{_mermaid_label(item["symbol"])}<br/>{_mermaid_label(item["relation"])}<br/>Revenue growth: {_pct_label(item.get("revenue_growth_percent"))}"]:::related')
        lines.append(f'  R{index} -->|"{_mermaid_label(item["relation"])}"| T')
    lines.extend(
        [
            "  classDef target fill:#183b56,stroke:#64d2ff,color:#ffffff",
            "  classDef industry fill:#232946,stroke:#f4d35e,color:#ffffff",
            "  classDef peer fill:#123524,stroke:#8bd17c,color:#ffffff",
            "  classDef related fill:#3a233f,stroke:#f38ba8,color:#ffffff",
        ]
    )
    return {"nodes": nodes[:14], "edges": edges[:22], "feedback_loops": 0}, "\n".join(lines)


def _related_company_specs(payload: dict[str, Any]) -> list[dict[str, str]]:
    raw = payload.get("related_companies") or []
    if not isinstance(raw, list):
        raw = str(raw).replace(";", ",").split(",")
    relation = str(payload.get("related_effect") or "related industry").strip()[:40] or "related industry"
    result = []
    for item in raw:
        source = item if isinstance(item, dict) else {"symbol": item}
        try:
            symbol = _safe_symbol(source.get("symbol"))
        except HTTPException:
            continue
        if any(row["symbol"] == symbol for row in result):
            continue
        result.append({"symbol": symbol, "relation": str(source.get("relation") or relation).strip()[:40] or "related industry"})
        if len(result) >= 4:
            break
    return result


def _outlook_periods_align(left: dict[str, Any], right: dict[str, Any], tolerance: int = OUTLOOK_FISCAL_ALIGNMENT_DAYS) -> bool:
    left_day = _parse_query_date(str(left.get("fiscal_date") or ""))
    right_day = _parse_query_date(str(right.get("fiscal_date") or ""))
    return bool(left_day and right_day and abs((left_day - right_day).days) <= tolerance)


def _outlook_report_is_current(company: dict[str, Any], analysis_day: date) -> bool:
    fiscal_day = _parse_query_date(str(company.get("fiscal_date") or ""))
    return bool(fiscal_day and 0 <= (analysis_day - fiscal_day).days <= 550)


def _outlook_industry_supported(industry: str) -> bool:
    # These businesses need capital/credit/funding or property-specific models.
    # Missing domain measures cannot be replaced by industrial-company ratios.
    text = industry.casefold()
    return not any(term in text for term in (
        "bank", "insurance", "insurer", "reit", "real estate investment",
        "financial", "mortgage", "credit", "capital markets", "asset management",
        "investment management", "broker", "financing",
    ))


def _eligible_annual_peers(target, peers, peer_source, analysis_day):
    """Check issuer identity before computing medians, coverage or ranks."""
    seen = {issuer_key(target)}
    for peer in peers:
        identity = issuer_key(peer)
        if target["sic"] and peer["sic"]:
            peer["same_industry"] = peer["sic"] == target["sic"]
            comparable = peer["same_industry"]
        else:
            comparable = peer["same_industry"] or peer_source in {"provider industry screener", "explicit industry cohort"}
        if identity in seen:
            peer["exclusion_reason"] = "duplicate_issuer"
        elif not comparable:
            peer["exclusion_reason"] = "different_industry"
        elif not _outlook_periods_align(target, peer) or not _outlook_report_is_current(peer, analysis_day):
            peer["exclusion_reason"] = "incompatible_period"
        elif not _outlook_industry_supported(peer["industry"]) or not _outlook_industry_supported(peer["sector"]):
            peer["exclusion_reason"] = "industry_model_required"
        elif any(_number_or_none(peer.get(key)) is None for key in ("revenue_growth_percent", "profit_margin_percent")):
            peer["exclusion_reason"] = "missing_metrics"
        else:
            seen.add(identity)
            yield peer


def _outlook_peer_ranking(ranked: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        {
            "symbol": company["symbol"],
            "name": company.get("name"),
            "fiscal_date": company.get("fiscal_date"),
            "score": company["comparison_score"],
            "rank": 1 + sum(row["comparison_score"] > company["comparison_score"] for row in ranked),
        }
        for company in ranked
    ]


def _company_outlook_payload(symbol: str, request: dict[str, Any] | None = None, *,
                            initial_report: dict[str, Any] | None = None, new_period_only: bool = False) -> dict[str, Any]:
    request = request or {}
    target_symbol = _safe_symbol(symbol)
    as_of_date = str(request.get("as_of_date") or "").strip()
    today = datetime.now(timezone.utc).date()
    analysis_day = min(_parse_query_date(as_of_date) or today, today)
    manual_industry = str(request.get("industry") or "").strip()[:80]
    target_report = initial_report if initial_report is not None else _finance_report_payload(target_symbol, 6, as_of_date)
    target = _outlook_company(target_symbol, target_report)
    industry_name = manual_industry or target["industry"] or "Unclassified industry"
    industry_source = "manual comparable cohort" if manual_industry else "company profile" if target["industry"] else "unclassified"
    explicit_peers = [item for item in _symbol_list(request.get("peers")) if item != target_symbol]
    peer_symbols = explicit_peers[:]
    screener_status: dict[str, str] = {}
    peer_source = "explicit industry cohort" if peer_symbols and manual_industry else "explicit" if peer_symbols else ""
    if not peer_symbols and target["industry"]:
        criteria = {"industry": target["industry"], "limit": 8}
        if target_report.get("profile", {}).get("sic"):
            criteria.update({"sic": target_report["profile"]["sic"], "exclude_symbol": target_symbol})
        candidates, screener_status = hub().market_screener(criteria)
        peer_symbols = [
            item_symbol for item_symbol in _symbol_list([item.get("symbol") for item in candidates], 6)
            if item_symbol != target_symbol
        ]
        peer_source = "provider industry screener" if peer_symbols else ""
    peer_reports = [_outlook_company(peer_symbol, _finance_report_payload(peer_symbol, 4, as_of_date), target["industry"], peer_source) for peer_symbol in peer_symbols[:6]]
    score_peers = list(_eligible_annual_peers(target, peer_reports, peer_source, analysis_day))
    median_revenue_growth = _median([peer.get("revenue_growth_percent") for peer in score_peers])
    median_income_growth = _median([peer.get("net_income_growth_percent") for peer in score_peers])
    median_margin = _median([peer.get("profit_margin_percent") for peer in score_peers])
    median_free_cash_flow_margin = _median([peer.get("free_cash_flow_margin_percent") for peer in score_peers])
    median_cash_conversion = _median([peer.get("cash_conversion_percent") for peer in score_peers])
    median_debt_to_revenue = _median([peer.get("debt_to_revenue_percent") for peer in score_peers])
    median_current_ratio = _median([peer.get("current_ratio") for peer in score_peers])
    median_margin_change = _median([peer.get("net_margin_change_percent") for peer in score_peers])
    industry_raw = (
        _relative_points(median_revenue_growth, 0, 8, 20)
        + _relative_points(median_income_growth, 0, 6, 25)
        + _relative_points(median_margin, 0, 5, 20)
    )
    industry_score = round(industry_raw / 19 * 100, 1)
    has_peer_metrics = all(value is not None for value in (median_revenue_growth, median_income_growth, median_margin))
    industry_health = ("Pressure" if industry_score < 40 else "Stable" if industry_score < 65 else "Supportive") if has_peer_metrics and len(score_peers) >= OUTLOOK_MINIMUM_PEERS else "Not available"
    industry = {
        "name": industry_name,
        "source": industry_source,
        "median_revenue_growth_percent": median_revenue_growth,
        "median_net_income_growth_percent": median_income_growth,
        "median_net_margin_percent": median_margin,
        "score": industry_score if industry_health != "Not available" else None,
        "included_in_final_score": False,
        "health": industry_health,
        "issues": ([] if score_peers else ["No comparable peer reports were available"]),
        "peer_count": len(score_peers),
    }
    cohort = [target, *score_peers]
    metric_mask = {
        key for key, *_ in OUTLOOK_METRICS
        if all(_number_or_none(company.get(key)) is not None for company in cohort)
    } if len(score_peers) >= OUTLOOK_MINIMUM_PEERS else set()
    available_weight = sum(weight for key, weight, *_ in OUTLOOK_METRICS if key in metric_mask)

    def company_points(company: dict[str, Any]) -> float:
        return _fundamental_score(company, median_revenue_growth, median_income_growth,
            median_margin, median_free_cash_flow_margin, median_cash_conversion,
            median_debt_to_revenue, median_current_ratio, median_margin_change, metric_mask)

    company_score = company_points(target)
    complete = available_weight == OUTLOOK_TOTAL_WEIGHT
    for company in [target, *peer_reports]:
        company["missing_metrics"] = [key for key, *_ in OUTLOOK_METRICS if _number_or_none(company.get(key)) is None]
        comparison = round(company_points(company) / OUTLOOK_TOTAL_WEIGHT * 100, 1)
        company["comparison_score"] = comparison if company in cohort and available_weight >= OUTLOOK_MINIMUM_RANK_WEIGHT else None
        company["score"] = comparison if complete and company in cohort else None
    related = []
    for spec in _related_company_specs(request):
        relation_report = _finance_report_payload(spec["symbol"], 4, as_of_date)
        company = _outlook_company(spec["symbol"], relation_report)
        item = {**company, "relation": spec["relation"], "included_in_final_score": False}
        related.append(item)
    target["same_industry"] = True
    rankable = available_weight >= OUTLOOK_MINIMUM_RANK_WEIGHT and len(score_peers) >= OUTLOOK_MINIMUM_PEERS
    ranked = sorted(cohort, key=lambda item: item.get("comparison_score") or 0, reverse=True) if rankable else []
    rank = 1 + sum(item["comparison_score"] > target["comparison_score"] for item in ranked) if rankable else None
    rank_tied = rankable and sum(item["comparison_score"] == target["comparison_score"] for item in ranked) > 1
    missing = list(target_report.get("missing") or [])
    if not score_peers:
        missing.append("same-industry peer reports")
    if not related:
        missing.append("related-industry reports")
    missing_metrics = [key for key, *_ in OUTLOOK_METRICS if key not in metric_mask]
    fresh = _outlook_report_is_current(target, analysis_day)
    supported = all(_outlook_industry_supported(value) for value in (industry_name, target["industry"], target["sector"]))
    dated = all(_parse_query_date(company["filing_date"]) and _parse_query_date(company["comparison_filing_date"])
                for company in cohort)
    reason = ("industry_model_required" if not supported else
              "insufficient_peers" if len(score_peers) < OUTLOOK_MINIMUM_PEERS else
              "stale_reports" if not fresh else "unverified_filings" if not dated else
              "missing_metrics" if not complete else "complete")
    score_status = "scored" if reason == "complete" else "insufficient"
    coverage = {"available_weight": available_weight, "total_weight": OUTLOOK_TOTAL_WEIGHT,
        "percent": round(available_weight / OUTLOOK_TOTAL_WEIGHT * 100, 1),
        "usable_peer_count": len(score_peers), "missing_metrics": missing_metrics, "reason": reason}
    comparable = fresh and supported and dated and len(score_peers) >= OUTLOOK_MINIMUM_PEERS
    confidence = ("High" if comparable and complete and target["report_years"] >= 3 and len(score_peers) >= 4
                  else "Medium" if comparable and available_weight >= OUTLOOK_MINIMUM_RANK_WEIGHT else "Low")
    final_score = round(company_score / OUTLOOK_TOTAL_WEIGHT * 100, 1) if score_status == "scored" else None
    score_range = {"lower": round(company_score / OUTLOOK_TOTAL_WEIGHT * 100, 1), "upper": round((company_score + OUTLOOK_TOTAL_WEIGHT - available_weight) / OUTLOOK_TOTAL_WEIGHT * 100, 1)} if comparable else None
    label, direction = _score_band(final_score) if final_score is not None else ("Insufficient data", "inconclusive")
    if not comparable:
        rank, rank_tied = None, False
        ranked = []
        for company in cohort:
            company["score"] = None
            company["comparison_score"] = None
    contract = evaluation_contract()
    contract["baseline_comparable"] = final_score is not None
    graph, mermaid = _outlook_mermaid(target, industry, score_peers, related, final_score)
    thesis = (
        (f"{target_symbol} ranks {'joint ' if rank_tied else ''}{rank} of {len(ranked)} on shared financial measures. " if rank else f"{target_symbol} has insufficient comparable financial evidence. ") +
        f"Industry conditions appear {industry_health.casefold()}. "
        "The forecast tests next-annual revenue growth and net margin against the saved peer group. "
        "Industry and related-company context do not add score points."
    )
    simple_words = (
        (f"{target_symbol} scores {final_score:.1f}/100. " if final_score is not None else f"{target_symbol}: insufficient data for a financial score. ") + thesis
    )
    payload = {
        "symbol": target_symbol,
        "companies": [target, *peer_reports],
        "industry": industry,
        "related_industries": related,
        "graph": graph,
        "mermaid": mermaid,
        "score": final_score,
        "label": label,
        "direction": direction,
        "rank": rank,
        "rank_tied": bool(rank_tied),
        "ranked_company_count": len(ranked),
        "peer_ranking": _outlook_peer_ranking(ranked),
        "model_version": OUTLOOK_MODEL_VERSION,
        "score_status": score_status,
        "score_range": score_range,
        "coverage": coverage,
        "evaluation_contract": contract,
        "score_component_limits": {"company_fundamentals": 100},
        "score_components": {
            "company_fundamentals": final_score,
            "industry_outlook": 0,
            "related_industry_effect": 0,
            "relative_rank": 0,
            "source_and_confidence": 0,
        },
        "confidence": confidence,
        "conclusion": thesis,
        "simple_words": simple_words,
        "missing": missing,
        "as_of_date": target_report.get("as_of_date"),
        "provider_status": {"target": target_report.get("provider_status") or {}, "peer_screener": screener_status},
        "peer_source": peer_source or "No peer source available",
    }
    payload["prediction_record"] = None
    if request.get("save_prediction", True) and final_score is None:
        payload["prediction_not_saved_reason"] = "insufficient_data"
    if request.get("save_prediction", True) and final_score is not None:
        horizon_months = int(request.get("horizon_months") or 12)
        horizon_months = max(3, min(horizon_months, 48))
        prediction_date = analysis_day
        prediction = {
            "symbol": target_symbol,
            "company_name": target["name"],
            "industry": industry_name,
            "created_at": prediction_date.isoformat() + "T00:00:00Z" if as_of_date else datetime.now(timezone.utc).isoformat(),
            "horizon_date": (prediction_date + timedelta(days=horizon_months * 30)).isoformat(),
            "model_version": OUTLOOK_MODEL_VERSION,
            "score": final_score,
            "label": label,
            "direction": direction,
            "confidence": confidence,
            "baseline": {
                "target": target,
                "peers": [{key: peer.get(key) for key in ("symbol", "cik", "sic", "currency", "accounting_standard", "fiscal_date", "filing_date",
                    "first_filing_date", "comparison_filing_date", "original_conflict", "comparison_conflict",
                    "revenue_growth_percent", "net_margin_percent")} for peer in score_peers],
                "industry": industry,
                "related_industries": related,
                "score_components": payload["score_components"],
                "model_version": OUTLOOK_MODEL_VERSION,
                "score_status": score_status,
                "score_range": score_range,
                "coverage": coverage,
                "rank": rank,
                "rank_tied": bool(rank_tied),
                "ranked_company_count": len(ranked),
                "peer_ranking": payload["peer_ranking"],
                "evaluation_contract": contract,
                "validation_evidence": {"mode": "prospective" if not as_of_date and not request.get("batch") else "historical", "as_of_date": prediction_date.isoformat()},
                "batch": request.get("batch") if isinstance(request.get("batch"), dict) else {},
            },
            "thesis": thesis,
            "mermaid": mermaid,
        }
        record = (local_store.save_company_report_prediction(prediction, new_period_only=True) if new_period_only
                  else local_store.save_company_report_prediction(prediction))
        if record is None:
            payload["prediction_not_saved_reason"] = "annual_period_already_saved"
            return payload
        payload["prediction_record"] = {
            "id": record["id"], "horizon_date": record["horizon_date"], "horizon_months": horizon_months,
            "baseline_fiscal_date": target.get("fiscal_date"), "status": record["actual_direction"],
            "mode": prediction["baseline"]["validation_evidence"]["mode"],
            "comparison_verified": contract == evaluation_contract(),
        }
    return payload


def _saved_outlook_cohort(prediction_id: str) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    prediction = next((row for row in local_store.list_company_report_predictions() if row["id"] == prediction_id), None)
    if prediction is None:
        raise HTTPException(404, "Prediction not found")
    baseline = prediction.get("baseline") or {}
    target = baseline.get("target") or {}
    peers = [row for row in (baseline.get("peers") or []) if isinstance(row, dict)]
    members = [{
        "symbol": prediction["symbol"],
        "name": target.get("name") or prediction.get("company_name"),
        "fiscal_date": target.get("fiscal_date"),
    }]
    peer_fields = {str(row.get("symbol") or "").strip().upper(): row for row in peers}
    for symbol in _symbol_list(peers):
        if symbol == prediction["symbol"]:
            continue
        peer = peer_fields[symbol]
        members.append({"symbol": symbol, "name": peer.get("name"), "fiscal_date": peer.get("fiscal_date")})
    return prediction, members


def _research_saved_outlook_peer(prediction: dict[str, Any], members: list[dict[str, Any]], symbol: str) -> dict[str, Any]:
    return _company_outlook_payload(symbol, {
        "save_prediction": False,
        "industry": prediction.get("industry"),
        "peers": [member["symbol"] for member in members if member["symbol"] != symbol],
    })


def _saved_outlook_rank_summary(forecast: dict[str, Any]) -> dict[str, Any] | None:
    baseline = forecast.get("baseline")
    baseline = baseline if isinstance(baseline, dict) else {}
    rank = _number_or_none(baseline.get("rank"))
    count = _number_or_none(baseline.get("ranked_company_count"))
    coverage = baseline.get("coverage")
    if count is None and isinstance(coverage, dict):
        peers = _number_or_none(coverage.get("usable_peer_count"))
        count = peers + 1 if peers is not None else None
    if rank is None and forecast.get("model_version") not in FROZEN_PEER_MODELS:
        legacy = re.match(r"^(.+) ranks (\d+) of (\d+) on available report growth signals\.", forecast.get("thesis") or "")
        if legacy and legacy[1] == forecast["symbol"]:
            rank, count = map(int, legacy.groups()[1:])
    if rank is None or count is None or not (1 <= rank <= count and count >= 2 and rank % 1 == count % 1 == 0):
        return None
    return {"rank": int(rank), "count": int(count), "tied": bool(baseline.get("rank_tied")),
            "date": forecast["created_at"]}


@app.get("/api/company-outlook/predictions/{prediction_id}/peer-ranking")
def company_outlook_saved_peer_ranking(prediction_id: str, view: Literal["saved", "current", "auto"] = "auto"):
    prediction, members = _saved_outlook_cohort(prediction_id)
    baseline = prediction.get("baseline") or {}
    saved_rank = _saved_outlook_rank_summary(prediction)
    context = {"symbol": prediction["symbol"], "saved_rank": saved_rank, "comparison_count": len(members)}
    saved = baseline.get("peer_ranking")
    if view != "current" and isinstance(saved, list) and saved:
        return {**context, "basis": "saved", "items": saved}
    if view == "saved":
        # Older forecasts kept a headline rank without a full comparison table.
        # Only show the rank we can reproduce from that saved record.
        items = members
        if saved_rank is not None:
            items = [{**member, "rank": saved_rank["rank"]} if member["symbol"] == prediction["symbol"] else member
                     for member in members]
        return {**context, "basis": "saved-summary", "items": items}
    if len(members) > 1:
        try:
            analysis = _research_saved_outlook_peer(prediction, members, prediction["symbol"])
        except Exception:
            logger.warning("Company outlook peer ranking could not be refreshed")
        else:
            ranked = analysis["peer_ranking"]
            if ranked:
                ranked_symbols = {row["symbol"] for row in ranked}
                reports = {row["symbol"]: row for row in analysis["companies"]}
                unranked = []
                for member in members:
                    symbol = member["symbol"]
                    if symbol not in ranked_symbols:
                        report = reports.get(symbol, {})
                        unranked.append({"symbol": symbol, "name": report.get("name"), "fiscal_date": report.get("fiscal_date")})
                return {**context, "basis": "current", "ranked_count": len(ranked), "items": [*ranked, *unranked]}
    return {**context, "basis": "unavailable", "ranked_count": 0, "items": members}


@app.get("/api/company-outlook/predictions/{prediction_id}/peer-research")
def company_outlook_saved_peer_research(prediction_id: str, symbol: str):
    prediction, members = _saved_outlook_cohort(prediction_id)
    normalized = _safe_symbol(symbol)
    if normalized not in {member["symbol"] for member in members}:
        raise HTTPException(404, "Company is not in this forecast's comparison group")
    return _research_saved_outlook_peer(prediction, members, normalized)


@app.get("/api/company-outlook/annual-ranks")
def company_outlook_annual_ranks(response: Response):
    response.headers["Cache-Control"] = "no-store"
    ranks = {}
    for forecast in local_store.list_company_report_predictions():
        symbol = forecast["symbol"]
        if symbol in ranks:
            continue
        rank = _saved_outlook_rank_summary(forecast)
        if rank is not None:
            ranks[symbol] = rank
    return ranks


@app.get("/api/company-outlook/annual-scores")
def company_outlook_annual_scores(response: Response):
    response.headers["Cache-Control"] = "no-store"
    scores = {}
    for forecast in local_store.list_company_report_predictions():
        symbol = forecast["symbol"]
        if symbol in scores:
            continue
        baseline = forecast.get("baseline")
        status = forecast.get("score_status") or (baseline.get("score_status") if isinstance(baseline, dict) else None)
        score = _number_or_none(forecast.get("score"))
        if status == "insufficient" or score is None or not 0 <= score <= 100:
            continue
        label = str(forecast.get("label") or "").capitalize()
        scores[symbol] = {"score": score, "label": label if label in {"Weak", "Mixed", "Good", "Strong"} else None,
                          "date": forecast["created_at"]}
    return scores


@app.get("/api/company-outlook/recent")
def company_outlook_recent(
    response: Response,
    symbol: Annotated[str, Query(max_length=24)] = "",
    peers: Annotated[str, Query(max_length=150)] = "",
    market: Annotated[str, Query(max_length=32)] = "",
    prediction_id: Annotated[str, Query(max_length=100)] = "",
    prefer_saved: bool = False,
):
    if prediction_id:
        prediction, members = _saved_outlook_cohort(prediction_id)
        target = prediction["symbol"]
        peer_symbols = [member["symbol"] for member in members[1:]]
    else:
        target = _safe_symbol(symbol)
        peer_symbols = [peer for peer in _symbol_list(peers, 7) if peer != target][:6]
    provider = _holdings_outlook_sec_provider(market)
    response.headers["Cache-Control"] = "no-store"
    today = datetime.now(timezone.utc).date()
    automatic = not prediction_id and not peer_symbols
    saved = holdings_recent_snapshot(provider.cache, target, today) if provider and prefer_saved and automatic else None
    result = saved if saved is not None else recent_outlook(provider, target, peer_symbols, today,
                                                            discover_peers=automatic)
    for company in result["companies"]:
        score = company["score"]
        company["score_band"] = _score_band(score)[0] if score is not None else None
    return result


def _evaluate_prediction(prediction: dict[str, Any], report_cache: dict | None = None, *, found_report=None) -> dict[str, Any]:
    baseline = prediction.get("baseline") if isinstance(prediction.get("baseline"), dict) else {}
    baseline_target = baseline.get("target") if isinstance(baseline.get("target"), dict) else {}
    contract = baseline.get("evaluation_contract") if isinstance(baseline.get("evaluation_contract"), dict) else {}
    current_method = prediction.get("model_version") in FROZEN_PEER_MODELS
    strict = prediction.get("model_version") == OUTLOOK_MODEL_VERSION
    if (strict and contract != evaluation_contract()) or current_method and (contract.get("version") != OUTLOOK_EVALUATION_VERSION or not contract.get("baseline_comparable")):
        raise HTTPException(status_code=422, detail="This prediction has no supported, comparable evaluation contract.")
    baseline_date = str(baseline_target.get("fiscal_date") or "")
    if not baseline_date:
        raise HTTPException(status_code=422, detail="This prediction has no baseline report to compare.")
    horizon_date = _parse_query_date(str(prediction.get("horizon_date") or ""))
    cutoff = (min(horizon_date, datetime.now(timezone.utc).date()).isoformat() if horizon_date else datetime.now(timezone.utc).date().isoformat()) if current_method else horizon_date.isoformat() if horizon_date else ""
    report_cache = report_cache if report_cache is not None else {}

    monitored = outlook_journal.prospective(prediction)
    if monitored:
        local_store.require_outlook_registration(prediction)
        if prediction.get("actual_direction") not in ("pending", "inconclusive"):
            return prediction

    def report_for(symbol: str, as_of=cutoff) -> dict[str, Any]:
        key = (symbol, as_of)
        if key not in report_cache:
            try:
                report_cache[key] = _finance_report_payload(symbol, 6, as_of)
            except Exception as exc:
                report_cache[key] = exc
        if isinstance(report_cache[key], Exception):
            if monitored:
                local_store.record_outlook_observation(prediction["id"], {"type":"provider_error", "symbol":symbol})
            raise report_cache[key]
        return report_cache[key]

    report = report_for(prediction["symbol"])

    def newer_report(rows: list[dict[str, Any]], since_date: str) -> dict[str, Any] | None:
        eligible = []
        for row in rows:
            fiscal_date = str(row.get("fiscal_date") or "")
            available_date = str(row.get("filing_date") or fiscal_date)
            if fiscal_date <= since_date:
                continue
            if current_method:
                since_day = _parse_query_date(since_date)
                fiscal_day = _parse_query_date(fiscal_date)
                if not since_day or not fiscal_day or not 335 <= (fiscal_day - since_day).days <= 395 or not _parse_query_date(str(row.get("filing_date") or "")):
                    continue
            if strict and not fiscal_date <= available_date <= cutoff:
                continue
            if horizon_date and available_date > horizon_date.isoformat():
                continue
            eligible.append(row)
        return min(eligible, key=lambda row: row["fiscal_date"]) if current_method and eligible else eligible[0] if eligible else None

    def matches_baseline(saved, outcome, payload):
        if not strict:
            return True
        # Never splice another issuer, a changed currency, or an intervening
        # period into growth against the saved annual comparison.
        if saved.get("cik") and issuer_cik(payload.get("profile") or {}) != issuer_cik(saved):
            return False
        if monitored and saved.get("accounting_standard") and saved["accounting_standard"] != outcome.get("accounting_standard"):
            return False
        if saved.get("currency") and saved["currency"] != outcome.get("currency"):
            return False
        return ("comparison_fiscal_date" not in outcome or outcome["comparison_fiscal_date"] == saved["fiscal_date"])

    def original(saved, symbol, row, payload):
        if not monitored or not row:
            return row
        first, filed = row.get("first_filing_date"), row.get("filing_date")
        recorded = str(prediction.get("recorded_at") or "")[:10]
        if not recorded or not filed or filed <= recorded or not matches_baseline(saved, row, payload):
            return None
        if first and (first != filed or (row.get("comparison_filing_date") or "") > first):
            local_store.record_outlook_observation(prediction["id"], outlook_monitor.report_evidence(
                "revision", symbol, row, payload))
            if not _parse_query_date(first) or not recorded < first <= filed:
                return None
            # Reconstruct only from the authorized provider at the first date.
            # A revised statement cannot stand in for an unavailable original.
            original_payload = report_for(symbol, first)
            candidate = newer_report(original_payload.get("reports") or [], saved["fiscal_date"])
            if (not candidate or candidate["fiscal_date"] != row["fiscal_date"]
                    or candidate.get("filing_date") != first or candidate.get("first_filing_date") != first
                    or not matches_baseline(saved, candidate, original_payload)):
                return None
            row, payload, filed = candidate, original_payload, candidate["filing_date"]
        sec = "sec_company_facts" in (payload.get("provider_status") or {})
        if not outlook_journal.original_evidence(row, require_identity=sec):
            local_store.record_outlook_observation(prediction["id"], outlook_monitor.report_evidence(
                "revision", symbol, row, payload))
            return None
        if baseline.get("score_status") == "scored" and (
                not first or row.get("comparison_fiscal_date") != saved["fiscal_date"]):
            return None
        kind = "outcome" if saved is baseline_target else "peer"
        observation = outlook_monitor.report_evidence(kind, symbol, row, payload)
        if not local_store.record_outlook_observation(prediction["id"], observation):
            return None
        return row

    reports = report.get("reports") or []
    actual = original(baseline_target, prediction["symbol"], newer_report(reports, baseline_date), report)
    if not actual:
        if current_method and any(str(row.get("fiscal_date") or "") > baseline_date for row in reports):
            return local_store.evaluate_company_report_prediction(prediction["id"],
                {"retryable": True, "evaluation_contract_version": OUTLOOK_EVALUATION_VERSION}, "inconclusive", None,
                "The next annual report is missing a comparable period or verified filing date. Check again when the missing report data is available.")
        # Saved reports remain useful evidence, but an unavailable provider
        # cannot establish that no newer annual report has been published.
        statuses = (report.get("provider_status") or {}).values()
        if not reports or not any(status == "ok" for status in statuses):
            raise HTTPException(status_code=503, detail="Could not verify whether a newer annual report is available. Try again.")
        return local_store.evaluate_company_report_prediction(prediction["id"], {}, "pending", None, "No newer annual report is available yet.")

    if not matches_baseline(baseline_target, actual, report):
        return local_store.evaluate_company_report_prediction(prediction["id"],
            {"retryable": True, "evaluation_contract_version": OUTLOOK_EVALUATION_VERSION}, "inconclusive", None,
            "The newer annual report is available, but comparable revenue growth, net margin or peer reports are incomplete. Check again when the missing data is available.")
    if found_report:
        found_report(prediction, actual)
    peer_rows = baseline.get("peers") if isinstance(baseline.get("peers"), list) else []
    peer_actuals = []
    for peer in peer_rows[:6]:
        if not isinstance(peer, dict) or not peer.get("symbol"):
            continue
        try:
            peer_report = report_for(str(peer["symbol"]))
        except Exception:
            if current_method:
                continue
            raise
        row = newer_report(peer_report.get("reports") or [], str(peer.get("fiscal_date") or ""))
        row = original(peer, peer["symbol"], row, peer_report)
        if (not row or not matches_baseline(peer, row, peer_report)
                or _number_or_none(row.get("revenue_growth_percent")) is None
                or _number_or_none(row.get("net_margin_percent")) is None):
            continue
        if current_method and not _outlook_periods_align(actual, row, int(contract.get("fiscal_alignment_days", OUTLOOK_FISCAL_ALIGNMENT_DAYS))):
            continue
        peer_actuals.append({**row, "symbol": peer["symbol"], "cik": issuer_cik(peer_report.get("profile") or {})})

    revenue_growth = actual.get("revenue_growth_percent")
    margin_change = None
    if actual.get("net_margin_percent") is not None and baseline_target.get("net_margin_percent") is not None:
        margin_change = actual["net_margin_percent"] - baseline_target["net_margin_percent"]
    peer_median_revenue_growth = _median([row.get("revenue_growth_percent") for row in peer_actuals])
    peer_median_margin = _median([row.get("net_margin_percent") for row in peer_actuals])
    actual = {
        **actual,
        "peer_count": len(peer_actuals),
        "peer_median_revenue_growth_percent": peer_median_revenue_growth,
        "peer_median_net_margin_percent": peer_median_margin,
    }

    if current_method:
        actual["evaluation_contract_version"] = OUTLOOK_EVALUATION_VERSION
        full_cohort_available = len(peer_actuals) == len(peer_rows) and len({str(row.get("symbol")) for row in peer_rows if isinstance(row, dict)}) == len(peer_rows)
        if strict:
            actual["cik"] = issuer_cik(report.get("profile") or {})
            actual["peers"] = [{key: row.get(key) for key in (
                "symbol", "cik", "currency", "accounting_standard", "fiscal_date", "comparison_fiscal_date", "filing_date", "first_filing_date",
                "filing_identity", "comparison_identity", "comparison_filing_date", "revenue_growth_percent", "net_margin_percent")} for row in peer_actuals]
            issuers = {issuer_key(actual, prediction["symbol"]), *(issuer_key(peer) for peer in peer_actuals)}
            full_cohort_available = full_cohort_available and len(issuers) == len(peer_rows) + 1
        if not full_cohort_available or len(peer_actuals) < int(contract.get("minimum_peers", OUTLOOK_MINIMUM_PEERS)) or _number_or_none(revenue_growth) is None or _number_or_none(actual.get("net_margin_percent")) is None:
            actual["retryable"] = True
            return local_store.evaluate_company_report_prediction(prediction["id"], actual, "inconclusive", None,
                "The newer annual report is available, but comparable revenue growth, net margin or peer reports are incomplete. Check again when the missing data is available.")
        if strict:
            direction = observed_direction(actual, peer_actuals, contract)
            if direction is None:
                actual["retryable"] = True
                return local_store.evaluate_company_report_prediction(prediction["id"], actual, "inconclusive", None,
                    "The newer annual report is available, but comparable revenue growth, net margin or peer reports are incomplete. Check again when the missing data is available.")
        else:
            # Preserve the original strict float comparisons of saved v5 forecasts.
            revenue_relative = revenue_growth - peer_median_revenue_growth
            margin_relative = actual["net_margin_percent"] - peer_median_margin
            revenue_tolerance = float(contract["revenue_tolerance_pp"])
            margin_tolerance = float(contract["margin_tolerance_pp"])
            if revenue_relative > revenue_tolerance and margin_relative > margin_tolerance:
                direction = "positive"
            elif revenue_relative < -revenue_tolerance and margin_relative < -margin_tolerance:
                direction = "negative"
            else:
                direction = "neutral"
        evaluation = {
            "positive": "Next-annual revenue growth and net margin both exceeded peer medians beyond the saved tolerances.",
            "negative": "Next-annual revenue growth and net margin both fell below peer medians beyond the saved tolerances.",
            "neutral": "Next-annual revenue growth and net margin were mixed or within the saved peer tolerances.",
        }[direction]
        actual["retryable"] = False
        return local_store.evaluate_company_report_prediction(prediction["id"], actual, direction,
            100 if prediction["direction"] == direction else 0, evaluation)

    if len(peer_actuals) >= 2 and revenue_growth is not None and actual.get("net_margin_percent") is not None:
        revenue_relative = revenue_growth - peer_median_revenue_growth
        margin_relative = actual["net_margin_percent"] - peer_median_margin
        if revenue_relative >= 0 and margin_relative >= 0:
            direction = "positive"
            evaluation = "Revenue growth and net margin were at or above the later peer medians."
        elif revenue_relative < 0 and margin_relative < 0:
            direction = "negative"
            evaluation = "Revenue growth and net margin were both below the later peer medians."
        else:
            direction = "neutral"
            evaluation = "Later report signals were mixed versus peer medians."
    elif revenue_growth is None or margin_change is None:
        direction = "inconclusive"
        evaluation = "The newer report is missing comparable revenue growth or net margin."
    elif revenue_growth > 0 and margin_change >= 0:
        direction = "positive"
        evaluation = "Revenue growth and net margin both improved or held."
    elif revenue_growth < 0 and margin_change < 0:
        direction = "negative"
        evaluation = "Revenue growth and net margin both weakened."
    else:
        direction = "neutral"
        evaluation = "The newer report shows mixed revenue-growth and margin signals."

    if direction == "inconclusive":
        accuracy = None
    elif prediction["direction"] == direction:
        accuracy = 100
    elif direction == "neutral":
        accuracy = 50
    else:
        accuracy = 0
    return local_store.evaluate_company_report_prediction(prediction["id"], actual, direction, accuracy, evaluation)


def _company_outlook_backtest(symbol: str, request: dict[str, Any] | None = None) -> dict[str, Any]:
    request = request or {}
    as_of = _parse_query_date(str(request.get("as_of_date") or ""))
    if not as_of:
        raise ValueError("A historical as-of date is required for a backtest")
    if as_of >= date.today():
        raise ValueError("The historical as-of date must be before today")
    analysis = _company_outlook_payload(symbol, {**request, "as_of_date": as_of.isoformat(), "save_prediction": True})
    prediction_id = (analysis.get("prediction_record") or {}).get("id")
    if not prediction_id:
        return {"as_of_date": as_of.isoformat(), "analysis": analysis,
            "evaluation": {"symbol": _safe_symbol(symbol), "actual_direction": "inconclusive", "accuracy_score": None,
                "evaluation": "No forecast was issued because comparable baseline evidence is incomplete."},
            "scorecard": local_store.company_report_scorecard()}
    prediction = next((item for item in local_store.list_company_report_predictions() if item["id"] == prediction_id), None)
    if not prediction:
        raise ValueError("Backtest prediction was not saved")
    evaluation = _evaluate_prediction(prediction)
    return {"as_of_date": as_of.isoformat(), "analysis": analysis, "evaluation": evaluation, "scorecard": local_store.company_report_scorecard()}


def _batch_prediction_review(predictions: list[dict[str, Any]], phase: str) -> dict[str, Any]:
    evaluated = [item for item in predictions if item.get("accuracy_score") is not None]
    actual_directions = {"positive": 0, "neutral": 0, "negative": 0, "pending": 0, "inconclusive": 0}
    direction_pairs: dict[str, int] = {}
    for item in predictions:
        actual = str(item.get("actual_direction") or "pending")
        actual_directions[actual] = actual_directions.get(actual, 0) + 1
        if item.get("accuracy_score") is not None:
            key = f"predicted_{item.get('direction')}__actual_{actual}"
            direction_pairs[key] = direction_pairs.get(key, 0) + 1
    accuracy = round(sum(float(item["accuracy_score"]) for item in evaluated) / len(evaluated), 1) if evaluated else None
    return {
        "phase": phase,
        "attempted": len(predictions),
        "evaluated": len(evaluated),
        "pending": actual_directions.get("pending", 0),
        "inconclusive": actual_directions.get("inconclusive", 0),
        "accuracy_percent": accuracy,
        "actual_directions": actual_directions,
        "direction_confusion": direction_pairs,
        "calibration_notice": (
            "This batch may be used to assess a pre-declared candidate rule, but it cannot validate a rule tuned on this batch."
            if phase == "calibration"
            else "This is an untouched holdout batch. Do not tune the model using its results."
        ),
    }


def _company_outlook_backtest_batch(request: dict[str, Any] | None = None) -> dict[str, Any]:
    request = request or {}
    as_of = _parse_query_date(str(request.get("as_of_date") or ""))
    if not as_of:
        raise ValueError("A historical as-of date is required for a batch backtest")
    if as_of >= date.today():
        raise ValueError("The historical as-of date must be before today")
    raw_companies = request.get("companies")
    if not isinstance(raw_companies, list) or not raw_companies:
        raise ValueError("Batch backtests require a non-empty companies list")
    if len(raw_companies) > OUTLOOK_BATCH_MAX_COMPANIES:
        raise ValueError(f"A batch can contain at most {OUTLOOK_BATCH_MAX_COMPANIES} companies")
    phase = str(request.get("phase") or "calibration").strip().lower()
    if phase not in {"calibration", "holdout"}:
        raise ValueError("Batch phase must be calibration or holdout")
    batch_number = max(1, int(request.get("batch_number") or 1))
    horizon_months = max(3, min(int(request.get("horizon_months") or 12), 48))
    batch_id = str(request.get("batch_id") or f"{phase}-{as_of.isoformat()}-{horizon_months}m-{batch_number:03d}").strip()[:120]
    results = []
    failures = []
    for item in raw_companies:
        spec = item if isinstance(item, dict) else {"symbol": item}
        try:
            symbol = _safe_symbol(spec.get("symbol"))
            existing = local_store.company_report_prediction_for_batch(batch_id, symbol)
            if existing:
                results.append(
                    {
                        "as_of_date": as_of.isoformat(),
                        "analysis": {"symbol": symbol, "prediction_record": {"id": existing["id"], "status": existing.get("actual_direction")}},
                        "evaluation": existing,
                        "reused": True,
                    }
                )
                continue
            peers = _symbol_list(spec.get("peers"))
            if len(peers) < 2:
                raise ValueError("Each company requires at least two same-industry peers")
            result = _company_outlook_backtest(
                symbol,
                {
                    "as_of_date": as_of.isoformat(),
                    "horizon_months": horizon_months,
                    "peers": peers,
                    "industry": str(spec.get("industry") or "").strip()[:80],
                    "related_companies": spec.get("related_companies") or [],
                    "related_effect": str(spec.get("related_effect") or "").strip()[:40],
                    "batch": {"id": batch_id, "number": batch_number, "phase": phase},
                },
            )
            results.append(result)
        except (HTTPException, ValueError) as exc:
            failures.append({"symbol": str(spec.get("symbol") or "").upper().strip(), "error": str(getattr(exc, "detail", exc))})
    predictions = [item["evaluation"] for item in results if isinstance(item.get("evaluation"), dict)]
    prediction_ids = {
        str((item.get("analysis", {}).get("prediction_record") or {}).get("id") or "")
        for item in results
    }
    prediction_ids.discard("")
    return {
        "batch_id": batch_id,
        "batch_number": batch_number,
        "phase": phase,
        "as_of_date": as_of.isoformat(),
        "horizon_months": horizon_months,
        "model_version": OUTLOOK_MODEL_VERSION,
        "results": results,
        "failures": failures,
        "review": _batch_prediction_review(predictions, phase),
        "scorecard": local_store.company_report_scorecard(prediction_ids),
    }


def _quote_market(quote: dict[str, Any]) -> str:
    exchange = _stock_market_key(quote.get("exchange") or quote.get("stock_exchange") or "")
    return exchange if exchange in SUPPORTED_STOCK_MARKETS else ""


def _exact_screener_match(symbol: str, rows: list[dict[str, Any]]) -> dict[str, Any]:
    symbol_key = str(symbol or "").upper().strip()
    for row in rows:
        if str(row.get("symbol") or "").upper().strip() == symbol_key:
            return row
    return {}


def _resolve_supported_stock_market(symbol: str, stock_market: str, allow_manual: bool, known_manual: bool) -> tuple[str, dict[str, str]]:
    selected = _stock_market_key(stock_market)
    if allow_manual or known_manual:
        return selected or "MANUAL", {"manual": "accepted"}
    if selected not in SUPPORTED_STOCK_MARKETS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported stock market '{stock_market}'. Supported markets are: {', '.join(sorted(SUPPORTED_STOCK_MARKETS))}",
        )
    if selected == "TASE":
        raise HTTPException(
            status_code=422,
            detail={
                "message": "TASE symbols currently need a defined manual instrument or 'Manual if not found'.",
                "manual_allowed": True,
                "provider_status": {"tase": "manual validation required"},
            },
        )

    market_hub = hub()
    quote, status = market_hub.quote(symbol)
    detected = _quote_market(quote)
    if quote and (quote.get("price") is not None or detected):
        return detected or selected, status

    rows, screener_status = market_hub.market_screener({"query": symbol, "limit": 10})
    status = {**status, **{f"screener_{key}": value for key, value in screener_status.items()}}
    match = _exact_screener_match(symbol, rows)
    if match:
        detected = _stock_market_key(match.get("exchange"))
        if detected in US_STOCK_MARKETS:
            return detected, status
        return selected, status

    raise HTTPException(
        status_code=422,
        detail={
            "message": "Symbol was not found in supported US market data. Enable manual add to save it anyway.",
            "manual_allowed": True,
            "provider_status": status,
        },
    )


@lru_cache(maxsize=1)
def hub() -> MarketDataHub:
    return MarketDataHub(config.market_data, config.db)


@lru_cache(maxsize=1)
def company_logo_service() -> CompanyLogoService:
    return CompanyLogoService(hub())


def runtime_settings_path() -> Path:
    return data_dir() / "settings.json"


def portfolio_cache_path() -> Path:
    return data_dir() / PORTFOLIO_CACHE_FILE


def portfolio_cache_ttl_seconds() -> int:
    return max(int(config.market_data.get("analysis_cache_ttl_seconds", 900) or 900), 30)


def default_backup_settings() -> dict[str, Any]:
    backup = config.raw.get("backup", {}) if isinstance(config.raw.get("backup"), dict) else {}
    schedule = str(backup.get("schedule") or "45 23 * * *")
    timezone_name = str(backup.get("timezone") or config.alerts.get("timezone") or "UTC")
    return {
        "enabled": bool(backup.get("enabled", True)),
        "schedule": schedule,
        "schedule_config": backup_schedule_config(backup.get("schedule_config"), schedule),
        "missed_policy": str(backup.get("missed_policy") or "wait"),
        "timezone": timezone_name,
        "keep": int(backup.get("keep", 100) or 100),
    }


def backup_schedule_config(raw: Any = None, schedule: str = "45 23 * * *") -> dict[str, Any]:
    if isinstance(raw, dict):
        return normalize_schedule({"frequency": "weekly", **raw})
    return backup_schedule_config_from_cron(schedule)


def backup_schedule_config_from_cron(schedule: str) -> dict[str, Any]:
    try:
        return schedule_from_cron(schedule)
    except (ValueError, TypeError):
        return {"frequency": "weekly", "weekdays": [0, 2, 4], "hour": 23, "minute": 45}


def backup_cron_from_config(schedule_config: dict[str, Any]) -> str:
    return schedule_cron(schedule_config)


def _bounded_int(value: Any, default: int, minimum: int, maximum: int) -> int:
    try:
        number = int(value)
    except (TypeError, ValueError):
        number = default
    return min(max(number, minimum), maximum)


def _bounded_float(value: Any, default: float, minimum: float, maximum: float) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        number = default
    return min(max(number, minimum), maximum)


def _float(value: Any, default: float = 0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _int_list(value: Any, minimum: int, maximum: int) -> list[int]:
    items = value if isinstance(value, list) else str(value or "").split(",")
    numbers = []
    for item in items:
        try:
            number = int(item)
        except (TypeError, ValueError):
            continue
        if minimum <= number <= maximum and number not in numbers:
            numbers.append(number)
    return sorted(numbers)


def _weekday_list(value: Any) -> list[int]:
    names = {name: index for index, name in enumerate(WEEKDAY_CRON)}
    names.update({"0": 0, "1": 1, "2": 2, "3": 3, "4": 4, "5": 5, "6": 6})
    items = value if isinstance(value, list) else str(value or "").lower().split(",")
    return sorted({names[str(item).strip()] for item in items if str(item).strip() in names})


def load_runtime_settings() -> dict[str, Any]:
    settings = {"backup": default_backup_settings()}
    try:
        backup_preference = local_store.get_preference(BACKUP_SETTINGS_PREF_KEY)
        if isinstance(backup_preference, dict):
            settings["backup"].update(backup_preference)
    except Exception:
        pass
    path = runtime_settings_path()
    if path.exists():
        try:
            saved = json.loads(path.read_text())
            if isinstance(saved.get("ai_enrichment_schedule"), dict):
                settings["ai_enrichment_schedule"] = saved["ai_enrichment_schedule"]
            if isinstance(saved.get("ai_enrichment_schedules"), dict):
                settings["ai_enrichment_schedules"] = saved["ai_enrichment_schedules"]
            if isinstance(saved.get("backup"), dict):
                settings["backup"].update(saved["backup"])
        except json.JSONDecodeError:
            pass
    return settings


def save_runtime_settings(settings: dict[str, Any]) -> None:
    path = runtime_settings_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(settings, indent=2, default=str))


def _full_backup_restore_instructions() -> str:
    return """# Accounts Manager full-backup restore

This archive contains sensitive portfolio data, configuration credentials, and TLS private keys.
Keep it encrypted at rest and restrict access to trusted administrators.

To restore the complete Docker installation:

1. Stop the application with `docker compose down`.
2. Preserve the current `config.yaml`, `data/`, and `certs/` as a rollback copy.
3. Extract this archive into the project directory. Copy `config.yaml`, `data/`, and `certs/`
   from the archive over the corresponding project paths.
4. Start the application with `docker compose up --build -d`.
5. Verify `https://localhost:6443`, the registered credit cards and expenses, and the account,
   pension-simulation, alert, and backup settings.

`portfolio-data.json` is also included as a portable fallback for the dashboard's data-only import.
"""


def _sqlite_backup_bytes(path: Path) -> bytes:
    """Capture committed pages, including WAL, without changing the live database."""
    with tempfile.TemporaryDirectory(prefix="portfolio-cache-snapshot-") as directory:
        snapshot = Path(directory) / "snapshot.sqlite3"
        with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as source:
            with closing(sqlite3.connect(snapshot)) as target:
                source.backup(target)
                # The archive contains one portable file, with no WAL sidecar.
                target.execute("pragma journal_mode=delete")
        return snapshot.read_bytes()


def _full_backup_payloads() -> dict[str, tuple[bytes, bool]]:
    exported = local_store.export_data()
    payloads: dict[str, tuple[bytes, bool]] = {
        "portfolio-data.json": (json.dumps(exported, indent=2, default=str).encode("utf-8"), True),
        "data/local-portfolio.sqlite3": (local_store.sqlite_snapshot_bytes(), True),
        "RESTORE.md": (_full_backup_restore_instructions().encode("utf-8"), False),
    }

    config_path = Path(config.path)
    if config_path.exists() and config_path.is_file() and not config_path.is_symlink():
        payloads["config.yaml"] = (config_path.read_bytes(), True)

    persistent_root = data_dir()
    excluded_data_files = {
        "local-portfolio.sqlite3",
        "local-portfolio.sqlite3-shm",
        "local-portfolio.sqlite3-wal",
    }
    if persistent_root.exists():
        for source in sorted(persistent_root.rglob("*")):
            if not source.is_file() or source.is_symlink():
                continue
            relative = source.relative_to(persistent_root)
            if relative.parts[0] == "backups" or relative.name in excluded_data_files:
                continue
            if relative.name.endswith(("-shm", "-wal")):
                continue
            payload = _sqlite_backup_bytes(source) if source.suffix.lower() in {".sqlite3", ".sqlite", ".db"} else source.read_bytes()
            payloads[f"data/{relative.as_posix()}"] = (payload, True)

    cert_root = config_path.parent / "certs"
    if cert_root.exists():
        for source in sorted(cert_root.rglob("*")):
            if not source.is_file() or source.is_symlink():
                continue
            relative = source.relative_to(cert_root)
            payloads[f"certs/{relative.as_posix()}"] = (source.read_bytes(), True)
    return payloads


def _write_backup_member(archive: zipfile.ZipFile, name: str, payload: bytes, sensitive: bool) -> None:
    timestamp = datetime.now().timetuple()[:6]
    info = zipfile.ZipInfo(name, date_time=timestamp)
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = (0o600 if sensitive else 0o644) << 16
    archive.writestr(info, payload)


def write_full_backup(keep: int = 100) -> dict[str, Any]:
    payloads = _full_backup_payloads()
    created_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    manifest = {
        "kind": FULL_BACKUP_KIND,
        "version": FULL_BACKUP_VERSION,
        "app_version": __version__,
        "created_at": created_at,
        "sensitive": True,
        "contains": {
            "portfolio_database": "data/local-portfolio.sqlite3" in payloads,
            # The portfolio snapshot includes the card tables initialized by LocalPortfolioStore.
            "credit_cards": True,
            "credit_card_expenses": True,
            "portable_data_export": "portfolio-data.json" in payloads,
            "client_preferences_and_pension_simulations": True,
            "application_config": "config.yaml" in payloads,
            "runtime_data_and_caches": any(name.startswith("data/") for name in payloads),
            "tls_certificates": any(name.startswith("certs/") for name in payloads),
        },
        "files": [
            {
                "path": name,
                "size_bytes": len(payload),
                "sha256": hashlib.sha256(payload).hexdigest(),
            }
            for name, (payload, _sensitive) in sorted(payloads.items())
        ],
    }
    manifest_payload = json.dumps(manifest, indent=2).encode("utf-8")
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    path = local_store.backup_dir() / f"portfolio-full-{timestamp}.zip"
    suffix = 1
    while path.exists():
        path = local_store.backup_dir() / f"portfolio-full-{timestamp}-{suffix}.zip"
        suffix += 1
    temporary_path = path.with_suffix(".zip.tmp")
    try:
        with zipfile.ZipFile(temporary_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            _write_backup_member(archive, "manifest.json", manifest_payload, False)
            for name, (payload, sensitive) in sorted(payloads.items()):
                _write_backup_member(archive, name, payload, sensitive)
        temporary_path.replace(path)
    finally:
        try:
            temporary_path.unlink()
        except OSError:
            pass

    backups = local_store.list_backups()
    keep_count = max(int(keep or 0), 1)
    for backup in backups[keep_count:]:
        try:
            Path(str(backup.get("path") or "")).unlink()
        except OSError:
            pass
    return {
        "path": str(path),
        "filename": path.name,
        "type": "full",
        "sensitive": True,
        "created_at": created_at,
        "files": len(payloads) + 1,
        "counts": local_store.export_data()["counts"],
        "contains": manifest["contains"],
    }


def _valid_full_backup_member(name: str) -> bool:
    if not name or "\\" in name:
        return False
    path = PurePosixPath(name)
    if path.is_absolute() or any(part in {"", ".", ".."} for part in path.parts):
        return False
    if path.as_posix() != name:
        return False
    return (
        name in {"RESTORE.md", "portfolio-data.json", "config.yaml"}
        or (name.startswith("data/") and not name.startswith("data/backups/"))
        or name.startswith("certs/")
    )


def _validated_full_backup_archive(payload: bytes) -> tuple[dict[str, Any], dict[str, bytes]]:
    if not payload:
        raise ValueError("Select a full backup ZIP file.")
    if len(payload) > MAX_FULL_BACKUP_COMPRESSED_BYTES:
        raise ValueError("The backup ZIP is larger than the supported restore limit.")
    buffer = io.BytesIO(payload)
    if not zipfile.is_zipfile(buffer):
        raise ValueError("The selected file is not a valid ZIP archive.")
    buffer.seek(0)
    try:
        with zipfile.ZipFile(buffer) as archive:
            all_infos = archive.infolist()
            all_names = [info.filename for info in all_infos]
            if len(all_names) != len(set(all_names)):
                raise ValueError("The backup ZIP contains duplicate file names.")
            infos = [info for info in all_infos if not info.is_dir()]
            if len(infos) > MAX_FULL_BACKUP_FILES:
                raise ValueError("The backup ZIP contains too many files.")
            info_by_name = {info.filename: info for info in infos}
            manifest_info = info_by_name.get("manifest.json")
            if manifest_info is None or manifest_info.file_size > 1024 * 1024:
                raise ValueError("The full-backup manifest is missing or invalid.")
            for info in infos:
                if info.flag_bits & 0x1:
                    raise ValueError("Encrypted ZIP members are not supported.")
                file_type = (info.external_attr >> 16) & 0o170000
                if file_type == stat.S_IFLNK:
                    raise ValueError("Backup ZIP symbolic links are not allowed.")
            total_size = sum(info.file_size for info in infos)
            if total_size > MAX_FULL_BACKUP_UNCOMPRESSED_BYTES:
                raise ValueError("The expanded backup is larger than the supported restore limit.")
            try:
                manifest = json.loads(archive.read(manifest_info))
            except (json.JSONDecodeError, UnicodeDecodeError) as exc:
                raise ValueError("The full-backup manifest is not valid JSON.") from exc
            if not isinstance(manifest, dict) or manifest.get("kind") != FULL_BACKUP_KIND:
                raise ValueError("This ZIP is not an Accounts Manager full backup.")
            if manifest.get("version") != FULL_BACKUP_VERSION:
                raise ValueError("This full-backup version is not supported.")
            manifest_items = manifest.get("files")
            if not isinstance(manifest_items, list):
                raise ValueError("The full-backup file list is missing.")
            declared: dict[str, dict[str, Any]] = {}
            for item in manifest_items:
                if not isinstance(item, dict):
                    raise ValueError("The full-backup file list is invalid.")
                name = str(item.get("path") or "")
                if name in declared or not _valid_full_backup_member(name):
                    raise ValueError("The full-backup file list contains an unsafe path.")
                declared[name] = item
            actual_names = set(info_by_name) - {"manifest.json"}
            if set(declared) != actual_names:
                raise ValueError("The full-backup contents do not match its manifest.")
            restored_files: dict[str, bytes] = {}
            for name, item in declared.items():
                info = info_by_name[name]
                expected_size = item.get("size_bytes")
                expected_sha = str(item.get("sha256") or "")
                if not isinstance(expected_size, int) or expected_size != info.file_size or len(expected_sha) != 64:
                    raise ValueError("The full-backup manifest metadata is invalid.")
                value = archive.read(info)
                if hashlib.sha256(value).hexdigest() != expected_sha:
                    raise ValueError(f"Backup integrity validation failed for {name}.")
                restored_files[name] = value
    except zipfile.BadZipFile as exc:
        raise ValueError("The selected ZIP archive is damaged.") from exc

    database = restored_files.get("data/local-portfolio.sqlite3")
    if not database or not database.startswith(b"SQLite format 3\x00"):
        raise ValueError("The full backup does not contain a valid portfolio database.")
    descriptor, database_path = tempfile.mkstemp(prefix="portfolio-restore-validation-", suffix=".sqlite3")
    os.close(descriptor)
    validation_path = Path(database_path)
    validation_path.write_bytes(database)
    connection = sqlite3.connect(validation_path)
    connection.row_factory = sqlite3.Row
    try:
        integrity = connection.execute("pragma quick_check").fetchone()
        if not integrity or integrity[0] != "ok":
            raise ValueError("The portfolio database in the backup failed its integrity check.")
        card_tables = {row[0] for row in connection.execute("""
            select name from sqlite_master where type = 'table'
            and name in ('registered_credit_cards', 'credit_card_reports')
        """)}
        account_rows = [dict(row) for row in connection.execute("select id, type, persons from accounts").fetchall()]
        fund_rows = [dict(row) for row in connection.execute("select id, account_id, persons, birth_date from funds").fetchall()]
        try:
            validate_portfolio_ownership(account_rows, fund_rows)
        except ValueError as exc:
            raise ValueError(f"The full backup has invalid account ownership: {exc}") from exc
    except sqlite3.DatabaseError as exc:
        raise ValueError("The portfolio database in the backup is damaged.") from exc
    finally:
        connection.close()
        try:
            validation_path.unlink()
        except OSError:
            pass

    portable_data = restored_files.get("portfolio-data.json")
    try:
        if not portable_data or not isinstance(json.loads(portable_data), dict):
            raise ValueError
    except (ValueError, json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise ValueError("The portable data copy in the full backup is invalid.") from exc

    if "config.yaml" in restored_files:
        try:
            parsed_config = yaml.safe_load(restored_files["config.yaml"].decode("utf-8"))
        except (UnicodeDecodeError, yaml.YAMLError) as exc:
            raise ValueError("config.yaml in the full backup is invalid.") from exc
        if not isinstance(parsed_config, dict):
            raise ValueError("config.yaml in the full backup must contain a configuration object.")

    contains = {
        "portfolio_database": "data/local-portfolio.sqlite3" in restored_files,
        "credit_cards": "registered_credit_cards" in card_tables,
        "credit_card_expenses": "credit_card_reports" in card_tables,
        "portable_data_export": "portfolio-data.json" in restored_files,
        "client_preferences_and_pension_simulations": True,
        "application_config": "config.yaml" in restored_files,
        "runtime_data_and_caches": any(name.startswith("data/") for name in restored_files),
        "tls_certificates": any(name.startswith("certs/") for name in restored_files),
    }
    inspection = {
        "kind": FULL_BACKUP_KIND,
        "version": FULL_BACKUP_VERSION,
        "app_version": str(manifest.get("app_version") or ""),
        "created_at": str(manifest.get("created_at") or ""),
        "sensitive": True,
        "files": len(restored_files) + 1,
        "total_size_bytes": sum(len(value) for value in restored_files.values()),
        "contains": contains,
    }
    return inspection, restored_files


def inspect_full_backup(payload: bytes) -> dict[str, Any]:
    inspection, _files = _validated_full_backup_archive(payload)
    return inspection


def _full_restore_target(name: str) -> Path | None:
    if name == "config.yaml":
        return Path(config.path)
    if name.startswith("data/"):
        return data_dir().joinpath(*PurePosixPath(name).parts[1:])
    if name.startswith("certs/"):
        cert_root = Path(config.path).parent / "certs"
        return cert_root.joinpath(*PurePosixPath(name).parts[1:])
    return None


def _write_restored_file(target: Path, value: bytes, allowed_root: Path | None = None) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    if allowed_root is not None and not target.parent.resolve().is_relative_to(allowed_root.resolve()):
        raise ValueError("A restore target resolves outside its allowed directory.")
    if target.is_symlink():
        target.unlink()
    descriptor, temporary_name = tempfile.mkstemp(prefix=f".{target.name}.restore-", dir=str(target.parent))
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(value)
            handle.flush()
            os.fsync(handle.fileno())
        temporary.chmod(0o600)
        try:
            temporary.replace(target)
        except OSError:
            if target != Path(config.path):
                raise
            with target.open("wb") as handle:
                handle.write(value)
                handle.flush()
                os.fsync(handle.fileno())
    finally:
        try:
            temporary.unlink()
        except OSError:
            pass


def _remove_unrestored_files(root: Path, expected: set[Path], preserve_top_level: set[str] | None = None) -> None:
    if not root.exists():
        return
    preserve = preserve_top_level or set()
    for path in sorted(root.rglob("*"), key=lambda item: len(item.parts), reverse=True):
        relative = path.relative_to(root)
        if relative.parts and relative.parts[0] in preserve:
            continue
        if path.is_symlink() or path.is_file():
            if path not in expected:
                path.unlink()
            continue
        if path.is_dir():
            try:
                path.rmdir()
            except OSError:
                pass


def _apply_full_backup_files(files: dict[str, bytes]) -> None:
    data_root = data_dir()
    cert_root = Path(config.path).parent / "certs"
    expected_data: set[Path] = set()
    expected_certs: set[Path] = set()
    targets: list[tuple[Path, bytes, Path | None]] = []
    for name, value in files.items():
        target = _full_restore_target(name)
        if target is None:
            continue
        allowed_root: Path | None = None
        if name.startswith("data/"):
            if PurePosixPath(name).parts[1] == "backups":
                raise ValueError("Full backups cannot replace the backup history directory.")
            allowed_root = data_root
            expected_data.add(target)
        elif name.startswith("certs/"):
            allowed_root = cert_root
            expected_certs.add(target)
        targets.append((target, value, allowed_root))
    for target, value, allowed_root in targets:
        _write_restored_file(target, value, allowed_root)
    _remove_unrestored_files(data_root, expected_data, {"backups"})
    if expected_certs:
        _remove_unrestored_files(cert_root, expected_certs)


def restore_full_backup(payload: bytes) -> dict[str, Any]:
    global config, _portfolio_cache
    with _full_restore_lock:
        inspection, files = _validated_full_backup_archive(payload)
        backup_settings = load_runtime_settings()["backup"]
        safety = write_full_backup(int(backup_settings.get("keep") or 100))
        paused_scheduler = False
        if scheduler is not None:
            try:
                scheduler.pause()
                paused_scheduler = True
            except Exception:
                paused_scheduler = False
        try:
            _apply_full_backup_files(files)
        except Exception as exc:
            try:
                safety_payload = Path(safety["path"]).read_bytes()
                _inspection, safety_files = _validated_full_backup_archive(safety_payload)
                _apply_full_backup_files(safety_files)
            except Exception as rollback_exc:
                raise RuntimeError(
                    f"Restore failed and automatic rollback could not complete. Preserve safety backup {safety['filename']}."
                ) from rollback_exc
            raise RuntimeError("Restore failed; the previous application state was recovered from the safety backup.") from exc
        finally:
            if paused_scheduler:
                try:
                    scheduler.resume()
                except Exception:
                    pass

        config = load_config()
        hub.cache_clear()
        with _portfolio_cache_lock:
            _portfolio_cache = None
        local_store._init_db()
        auth_store.initialize()
        auth_store.clear_sessions()
        restore_backup_settings_from_preferences()
        configure_dividend_job()
        configure_ai_enrichment_job()
        country_rating_schedules.configure()
        risk_input_retrieval_schedules.configure()
        research_schedules.configure()
        company_outlook_report_checks.configure()
        holdings_outlook_runs.configure()
        return {
            "status": "restored",
            "restored_from": inspection,
            "safety_backup": safety["filename"],
            "restart_required": True,
        }


def backup_download_path(filename: str) -> Path:
    clean = Path(str(filename or "")).name
    allowed = {str(item.get("filename") or "") for item in local_store.list_backups()}
    if clean != filename or clean not in allowed:
        raise HTTPException(status_code=400, detail="Invalid backup filename")
    path = local_store.backup_dir() / clean
    if not path.exists() or not path.is_file():
        raise HTTPException(status_code=404, detail="Backup file not found")
    return path


def backup_archive_response() -> Response:
    buffer = io.BytesIO()
    backups = local_store.list_backups()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for backup in backups:
            path = backup_download_path(str(backup.get("filename") or ""))
            archive.write(path, arcname=path.name)
    filename = f"portfolio-backups-{datetime.utcnow().strftime('%Y%m%d-%H%M%S')}.zip"
    return Response(
        content=buffer.getvalue(),
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


def restore_backup_settings_from_preferences() -> None:
    backup_preference = local_store.get_preference(BACKUP_SETTINGS_PREF_KEY)
    if not isinstance(backup_preference, dict):
        return
    settings = load_runtime_settings()
    settings["backup"] = {**default_backup_settings(), **backup_preference}
    save_runtime_settings(settings)
    configure_backup_job()


def write_runtime_backup(keep: int | None = None) -> dict[str, Any]:
    backup = load_runtime_settings()["backup"]
    local_store.set_preference(BACKUP_SETTINGS_PREF_KEY, backup)
    return write_full_backup(int(keep or backup.get("keep") or 100))


def configure_backup_job() -> None:
    if scheduler is None:
        return
    try:
        scheduler.remove_job(BACKUP_JOB_ID)
    except Exception:
        pass
    backup = load_runtime_settings()["backup"]
    if not backup.get("enabled", True):
        return
    try:
        trigger = CronTrigger.from_crontab(str(backup.get("schedule") or "45 23 * * *"), timezone=backup.get("timezone") or "UTC")
    except ValueError as exc:
        raise ValueError("Backup schedule must be a 5-field cron expression") from exc
    scheduler.add_job(
        lambda: write_runtime_backup(int(backup.get("keep") or 100)),
        trigger,
        id=BACKUP_JOB_ID,
        replace_existing=True,
        coalesce=True,
        misfire_grace_time=60 * 60 * 24 if backup.get("missed_policy") == "run" else 60,
    )
    maybe_run_missed_backup(backup)


def maybe_run_missed_backup(backup: dict[str, Any]) -> dict[str, Any] | None:
    if not backup.get("enabled", True) or backup.get("missed_policy") != "run":
        return None
    due_at = latest_due_backup_time(backup)
    if not due_at:
        return None
    backups = local_store.list_backups()
    latest = backups[0] if backups else None
    if latest and _parse_backup_modified_at(latest.get("modified_at"), backup.get("timezone") or "UTC") >= due_at:
        return None
    return write_runtime_backup(int(backup.get("keep") or 100))


def latest_due_backup_time(backup: dict[str, Any]) -> datetime | None:
    try:
        tz = ZoneInfo(str(backup.get("timezone") or "UTC"))
    except ZoneInfoNotFoundError:
        tz = ZoneInfo("UTC")
    now = datetime.now(tz)
    config_out = backup_schedule_config(backup.get("schedule_config"), backup.get("schedule") or "")
    if config_out["frequency"] == "minutely":
        interval = config_out["interval"]
        return now.replace(minute=(now.minute // interval) * interval, second=0, microsecond=0)
    if config_out["frequency"] == "hourly":
        interval = config_out["interval"]
        scheduled = now.replace(hour=(now.hour // interval) * interval, minute=config_out["minute"], second=0, microsecond=0)
        if scheduled > now:
            scheduled -= timedelta(hours=interval)
        return scheduled if scheduled.date() == now.date() else None
    scheduled = datetime.combine(now.date(), clock_time(config_out["hour"], config_out["minute"]), tzinfo=tz)
    if scheduled > now:
        return None
    frequency = config_out["frequency"]
    if frequency == "daily":
        return scheduled
    if frequency == "weekly" and now.weekday() in config_out["weekdays"]:
        return scheduled
    if frequency == "monthly" and now.day in config_out["month_days"]:
        return scheduled
    return None


def _parse_backup_modified_at(value: Any, timezone_name: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(str(value or "").replace("Z", "+00:00"))
    except ValueError:
        parsed = datetime.min.replace(tzinfo=timezone.utc)
    try:
        return parsed.astimezone(ZoneInfo(timezone_name))
    except ZoneInfoNotFoundError:
        return parsed.astimezone(timezone.utc)


def backup_status() -> dict[str, Any]:
    backup = load_runtime_settings()["backup"]
    job = scheduler.get_job(BACKUP_JOB_ID) if scheduler else None
    backups = local_store.list_backups()
    return {
        **backup,
        "schedule_summary": backup_schedule_summary(backup),
        "directory": str(local_store.backup_dir()),
        "next_run": job.next_run_time.isoformat() if job and job.next_run_time else None,
        "latest": backups[0] if backups else None,
        "backup_count": len(backups),
        "backup_type": "full",
        "contains_sensitive_configuration": True,
        "backups": backups[:10],
    }


def dividend_settings() -> dict[str, Any]:
    raw = config.raw.get("dividends", {}) if isinstance(config.raw.get("dividends"), dict) else {}
    tax_rate = _bounded_float(raw.get("tax_rate"), 0.25, 0, 1)
    start_date = _parse_query_date(str(raw.get("start_date") or "")) or DIVIDEND_DEFAULT_START_DATE
    schedule = str(raw.get("schedule") or "15 8 * * *")
    if len(schedule.split()) != 5:
        schedule = "15 8 * * *"
    return {
        "enabled": bool(raw.get("enabled", True)),
        "tax_rate": tax_rate,
        "start_date": start_date.isoformat(),
        "lookahead_days": max(int(raw.get("lookahead_days") or 180), 1),
        "schedule": schedule,
        "timezone": str(raw.get("timezone") or config.alerts.get("timezone") or "UTC"),
    }


def configure_dividend_job() -> None:
    if scheduler is None:
        return
    try:
        scheduler.remove_job(DIVIDEND_JOB_ID)
    except Exception:
        pass
    settings = dividend_settings()
    if not settings.get("enabled", True):
        return
    trigger = CronTrigger.from_crontab(str(settings["schedule"]), timezone=settings["timezone"])
    scheduler.add_job(
        lambda: process_portfolio_dividends(force_refresh=True),
        trigger,
        id=DIVIDEND_JOB_ID,
        replace_existing=True,
        coalesce=True,
        max_instances=1,
        misfire_grace_time=60 * 60 * 24,
    )


def dividend_status() -> dict[str, Any]:
    settings = dividend_settings()
    job = scheduler.get_job(DIVIDEND_JOB_ID) if scheduler else None
    return {**settings, "next_run": job.next_run_time.isoformat() if job and job.next_run_time else None}


def process_portfolio_dividends(force_refresh: bool = True) -> dict[str, Any]:
    settings = dividend_settings()
    start_date = _parse_query_date(settings["start_date"]) or DIVIDEND_DEFAULT_START_DATE
    today = date.today()
    to_date = today + timedelta(days=int(settings["lookahead_days"]))
    tax_rate = float(settings["tax_rate"])
    checked = 0
    discovered = 0
    processed = 0
    pending = 0
    skipped = 0
    statuses: dict[str, dict[str, str]] = {}

    holdings = [
        item.holding
        for item in local_store.holdings()
        if item.holding.quantity > 0 and item.holding.account_id and item.holding.asset_class in {"EQUITY", "ETF", "MUTUALFUND"}
    ]
    for holding in holdings:
        checked += 1
        dividends, status = hub().dividends(
            holding.symbol,
            force_refresh=force_refresh,
            to_date=to_date,
            secondary_symbol=holding.secondary_symbol,
            stock_market=holding.stock_market,
        )
        statuses[f"{holding.account_id}:{holding.symbol}"] = status
        for row in dividends:
            event_date = _parse_query_date(str(row.get("date") or ""))
            gross_per_share = _float(row.get("amount"), 0)
            if not event_date or event_date < start_date or event_date > to_date or gross_per_share <= 0:
                continue
            gross = gross_per_share * float(holding.quantity or 0)
            tax = gross * tax_rate
            net = gross - tax
            source_key = ":".join(
                [
                    "dividend",
                    holding.account_id,
                    holding.symbol.upper(),
                    str(holding.stock_market or "").upper(),
                    event_date.isoformat(),
                    f"{gross_per_share:.10f}",
                ]
            )
            event = local_store.record_dividend_event(
                {
                    "event_date": event_date.isoformat(),
                    "symbol": holding.symbol,
                    "stock_market": holding.stock_market,
                    "account_db_id": holding.account_id,
                    "gross_amount": gross,
                    "tax_amount": tax,
                    "net_amount": net,
                    "currency": holding.currency,
                    "source": "dividend_scan",
                    "source_key": source_key,
                    "details": {
                        "gross_per_share": gross_per_share,
                        "shares": holding.quantity,
                        "tax_rate": tax_rate,
                        "asset_class": holding.asset_class,
                        "location": holding.location,
                        "provider_status": status,
                    },
                },
                due=event_date <= today,
            )
            if event.get("skipped"):
                skipped += 1
                continue
            discovered += int(bool(event.get("created")))
            if event.get("status") == "processed":
                processed += 1
            else:
                pending += 1
    if processed:
        clear_portfolio_cache()
    return {
        "settings": settings,
        "checked": checked,
        "discovered": discovered,
        "processed": processed,
        "pending": pending,
        "skipped": skipped,
        "status": statuses,
    }


def backup_schedule_summary(backup: dict[str, Any]) -> str:
    config_out = backup_schedule_config(backup.get("schedule_config"), backup.get("schedule") or "")
    time_label = f"{config_out['hour']:02d}:{config_out['minute']:02d}"
    if config_out["frequency"] == "minutely":
        return f"Every {config_out['interval']} minute(s)"
    if config_out["frequency"] == "hourly":
        return f"Every {config_out['interval']} hour(s) at minute {config_out['minute']:02d}"
    if config_out["frequency"] == "daily":
        return f"Daily at {time_label}"
    if config_out["frequency"] == "monthly":
        days = ", ".join(str(day) for day in config_out["month_days"])
        return f"Monthly on day {days} at {time_label}"
    names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    days = ", ".join(names[day] for day in config_out["weekdays"])
    return f"{days} at {time_label}"


def external_holdings_synced():
    client = ExternalImportClient(config.db)
    holdings, source_status = client.load_holdings()
    if not source_status.get("external_import", "").startswith("ok"):
        return holdings, source_status, {"accounts": 0, "positions": 0, "updated_positions": 0, "attached_positions": 0, "skipped_accounts": []}
    account_cash, account_status = client.load_account_cash()
    source_status = {**source_status, **account_status}
    source_transactions, order_status = client.load_order_transactions() if hasattr(client, "load_order_transactions") else ([], {"source_orders": "not supported"})
    source_status = {**source_status, **order_status}
    price_history, price_status = client.load_market_history(holdings, HISTORY_START_DATE) if hasattr(client, "load_market_history") else ([], {"source_price_history": "not supported"})
    source_status = {**source_status, **price_status}
    sync = local_store.import_external(holdings, account_cash, source_transactions)
    accepted_symbols = set(sync.pop("accepted_symbols", []))
    accepted_price_history = [
        item for item in price_history
        if str(item.get("symbol") or "").upper().removeprefix("GF_") in accepted_symbols
    ]
    sync["price_history"] = local_store.import_price_history(accepted_price_history)["prices"] if hasattr(local_store, "import_price_history") else 0
    sync["skipped_price_history"] = len(price_history) - len(accepted_price_history)
    sync["history_pruned"] = (
        local_store.delete_history_before(HISTORY_START_DATE, preserve_statements=True)
        if hasattr(local_store, "delete_history_before") else {"prices": 0, "account_snapshots": 0}
    )
    local_store.capture_daily_snapshots()
    return holdings, source_status, sync


def analyze_all():
    return enriched_local_holdings()


def enriched_local_holdings(*, cached_only: bool = False, on_progress=None, timeout_seconds: float = 120, cancelled=lambda: False, include_closed: bool = False):
    analyses = local_store.holdings(include_closed=True) if include_closed else local_store.holdings()
    enriched = []
    market_hub = hub().cached_view() if cached_only else hub()
    # These instruments have dedicated identifier-based feeds. Their normalized
    # API marks are refreshed before analytics; never query a CUSIP as a stock.
    native_keys = {security_key(item.holding) for item in analyses
                   if _us_bond_identifier(to_dict(item.holding)) or _israeli_fund_identifier(to_dict(item.holding))
                   or (_us_fund_lookup(to_dict(item.holding)) and item.holding.data_source in {"LOCAL", "MANUAL"})}
    if on_progress is not None:
        refreshed = refresh_positions([item for item in analyses if security_key(item.holding) not in native_keys], market_hub,
                                      analyze_holding, on_progress, timeout_seconds,
                                      lambda local: _attach_ordinary_analysis(local, analyze_holding(local.holding, hub().cached_view())),
                                      cancelled, include_manual=_normal_manual_api,
                                      manual_price_compatible=_manual_api_currency_compatible)
        by_key = {security_key(item.holding): [] for item in refreshed}
        for item in refreshed:
            by_key[security_key(item.holding)].append(item)
        return [item if security_key(item.holding) in native_keys else by_key[security_key(item.holding)].pop(0) for item in analyses]
    for local_analysis in analyses:
        if security_key(local_analysis.holding) in native_keys:
            enriched.append(local_analysis)
            continue
        if local_analysis.holding.data_source == "MANUAL" and not local_analysis.holding.secondary_symbol and not _normal_manual_api(local_analysis.holding):
            enriched.append(local_analysis)
            continue
        provider_analysis = analyze_holding(deepcopy(local_analysis.holding), market_hub)
        enriched.append(_attach_ordinary_analysis(local_analysis, provider_analysis))
    return enriched


def _serialized_portfolio_payload(analyses, cache_status: str) -> dict[str, Any]:
    """Serialize analyses without performing provider I/O."""
    local_status = f"ok ({len(analyses)} local positions)"
    # The initial dashboard response deliberately avoids provider I/O.  It can
    # still use a previously fetched company profile, though; otherwise local
    # holdings briefly render as "Not classified" even when their sector and
    # industry are already available in the market-data cache.
    market_hub = hub()
    overrides = {
        (str(row.get("symbol") or "").upper(), str(row.get("stock_market") or "").upper()): row
        for row in (local_store.list_security_industry_overrides() if hasattr(local_store, "list_security_industry_overrides") else [])
    }
    exposure_profiles = {
        (str(row.get("symbol") or "").upper(), str(row.get("stock_market") or "").upper()): row["profile"]
        for row in (local_store.list_security_exposure_profiles() if hasattr(local_store, "list_security_exposure_profiles") else [])
    }
    api_marks = {}
    for row in local_store.list_prices() if hasattr(local_store, "list_prices") else []:
        if row.get("source") != "api_evidence":
            continue
        mark_key = (row.get("symbol"), row.get("stock_market"), row.get("currency"), row.get("asset_class"), row.get("location"))
        if mark_key not in api_marks or str(row.get("price_date")) > str(api_marks[mark_key].get("price_date")):
            api_marks[mark_key] = row
    serialized_items = []
    for analysis in analyses:
        item = to_dict(analysis)
        holding = item.get("holding") or {}
        symbol = str(holding.get("symbol") or "").strip().upper()
        stock_market = str(holding.get("stock_market") or "").strip().upper()
        asset_class = str(holding.get("asset_class") or "").strip().upper()
        asset_sub_class = str(holding.get("asset_sub_class") or "").strip().upper()
        cached_profile = market_hub.cached_profile(
            symbol,
            secondary_symbol=str(holding.get("secondary_symbol") or ""),
            stock_market=stock_market,
        ) if symbol else {}
        if not item.get("exchange"):
            item["exchange"] = str(cached_profile.get("exchange") or "").strip()
        if cached_profile.get("name") and _enrichment_name_missing(holding):
            holding["name"] = str(cached_profile["name"])
        if cached_profile.get("sector") and not holding.get("sector"):
            holding["sector"] = str(cached_profile["sector"])
        provider_industry = str(
            item.get("industry")
            or holding.get("industry")
            or cached_profile.get("industry")
            or holding.get("sector")
            or cached_profile.get("sector")
            or ""
        ).strip()
        override = overrides.get((symbol, stock_market)) or overrides.get((symbol, ""))
        if asset_class == "BOND" or asset_sub_class == "BOND":
            industry = "Bonds"
            source = "asset_class"
        elif override:
            industry = str(override.get("industry") or "").strip()
            source = "manual"
        else:
            industry = INDUSTRY_ALIASES.get(provider_industry, provider_industry)
            source = "provider" if industry else "unclassified"
        item["provider_industry"] = provider_industry
        item["industry"] = industry
        item["industry_source"] = source
        holding["industry"] = industry
        item["exposure_profile"] = exposure_profiles.get((symbol, stock_market)) or exposure_profiles.get((symbol, ""))
        item["api_data_route"] = _security_api_route(holding)
        if (item.get("provider_status") or {}).get("prices.currency") == "error: source_currency_mismatch":
            item["valuation_price_provider"] = "manual"
        mark = api_marks.get((symbol, stock_market, holding.get("currency"), holding.get("asset_class"), holding.get("location")))
        if mark and any(values.get("current_date") == mark.get("price_date")
                        and _number_or_none(values.get("current")) == _number_or_none(mark.get("price"))
                        for values in (item.get("price_ranges") or {}).values() if isinstance(values, dict)):
            try:
                evidence = json.loads(mark.get("comments") or "{}")
                if evidence.get("provider") in {"maya", "treasury_direct", "finnhub", "eodhd"}:
                    item["valuation_price_provider"] = evidence["provider"]
            except (ValueError, TypeError, AttributeError):
                pass
        reference = _bond_market_data(holding, cache_only=True)
        if reference:
            item["market_data"] = reference
            reference_name = str((reference.get("security") or {}).get("name") or "").strip()
            if reference_name and _enrichment_name_missing(holding):
                holding["name"] = reference_name
        fund_id = _israeli_fund_identifier(holding)
        if fund_id:
            fund = _israeli_fund_data(fund_id, cache_only=True)
            fund_name = str(((fund or {}).get("security") or {}).get("name") or "").strip()
            if fund_name and _enrichment_name_missing(holding):
                holding["name"] = fund_name
        if _us_fund_lookup(holding):
            fund = _us_fund_market_data(holding, cache_only=True)
            fund_name = str(((fund or {}).get("security") or {}).get("name") or "").strip()
            if fund_name and _enrichment_name_missing(holding):
                holding["name"] = fund_name
        serialized_items.append(item)
    return {
        "status": {"local_portfolio": local_status, "portfolio_cache": cache_status},
        "count": len(analyses),
        "display_currencies": config.dashboard.get("display_currencies", []),
        "items": serialized_items,
    }


def _portfolio_loading_state(payload: dict[str, Any], state: str) -> dict[str, Any]:
    """Keep available evidence; pending/failure must never masquerade as absence."""
    with _portfolio_cache_lock:
        progress = _portfolio_refresh_progress
        progress_states = dict((progress or {}).get("states", {}))
        progress_results = dict((progress or {}).get("results", {}))
    if state == "refreshing" and progress:
        payload["refresh_progress"] = {key: progress.get(key, 0) for key in ("total", "completed", "failed")}
    for item in payload.get("items", []):
        holding = item.get("holding") or {}
        if holding.get("data_source") == "MANUAL" and not holding.get("secondary_symbol") and not _normal_manual_api(holding):
            continue
        key = security_key(holding)
        row_state = progress_states.get(key, "queued") if state == "refreshing" else state
        completed = progress_results.get(key) if state == "refreshing" else None
        if completed:
            completed = json.loads(json.dumps(completed))
            keep_prices = prefer_recorded_prices(item.get("price_ranges"), completed.get("price_ranges"))
            for field in ("price_ranges", "moving_averages", "support_resistance", "volume", "technical_signals",
                          "income_trend", "profit_trend", "dividend_trend", "profit_market_cap_trend", "market_cap", "industry", "exchange", "missing", "provider_status"):
                if field in completed and not (keep_prices and field in PRICE_ANALYSIS_FIELDS):
                    item[field] = completed[field]
            row_state = "failed" if completed.get("analytics_state") == "failed" else "ready"
            revalue_holding(holding, item.get("price_ranges"), allow_manual=_normal_manual_api(holding) and _manual_api_currency_compatible(holding))
        item["analytics_state"] = row_state
        metric_state = "refreshing" if row_state in {"queued", "updating"} else row_state
        for key in ("income_trend", "profit_trend", "dividend_trend", "profit_market_cap_trend"):
            trend = item.get(key)
            if trend and trend.get("state") in {"missing", "pending", "error"}:
                trend["state"] = "pending" if metric_state == "refreshing" else "error" if metric_state == "failed" else "missing"
                trend["message"] = "Loading financial data" if metric_state == "refreshing" else "Financial data could not be updated" if metric_state == "failed" else trend.get("message", "")
        for values in (item.get("price_ranges") or {}).values():
            if values.get("state") in {"missing", "pending", "error"}:
                values["state"] = "pending" if metric_state == "refreshing" else "error" if metric_state == "failed" else "missing"
                values["message"] = "Loading price history" if metric_state == "refreshing" else "Price history could not be updated" if metric_state == "failed" else values.get("message", "")
        for values in (item.get("support_resistance") or {}).values():
            if values.get("state") in {"missing", "pending", "error"}:
                values["state"] = "pending" if metric_state == "refreshing" else "error" if metric_state == "failed" else "missing"
    payload["refresh_state"] = state
    payload["refresh_pending"] = state == "refreshing"
    return payload


def _portfolio_provider_failures(payload: dict[str, Any]) -> None:
    failed = False
    for item in payload.get("items", []):
        statuses = item.get("provider_status") or {}
        for group, fields in {"fundamentals": ("income_trend", "profit_trend", "profit_market_cap_trend"),
                              "dividends": ("dividend_trend",), "profile": ("profit_market_cap_trend",), "prices": ()}.items():
            values = [str(value) for key, value in statuses.items() if key.startswith(group + ".")]
            unavailable = any(value.startswith("error:") or (value.startswith("stale (") and ";" in value) for value in values)
            if unavailable and not any(value == "ok" for value in values):
                failed = True
                item["analytics_state"] = "failed"
                for key in fields:
                    trend = item.get(key)
                    if trend and trend.get("state") == "missing":
                        trend.update(state="error", message="Financial data could not be updated")
                if group == "prices":
                    for key in ("price_ranges", "support_resistance", "moving_averages"):
                        for metric in (item.get(key) or {}).values():
                            if metric.get("state") == "missing":
                                metric.update(state="error", message="Price history could not be updated")
    payload["refresh_state"] = "failed" if failed else "ready"
    payload["refresh_pending"] = False


def _refresh_portfolio_fx_history() -> None:
    try:
        maintain_fx_histories(local_store, hub())
    except Exception as exc:
        logger.warning("Background FX history maintenance failed: %s", type(exc).__name__)


def _refresh_portfolio_cache() -> None:
    """Refresh provider analytics off the request path."""
    global _portfolio_cache, _portfolio_refresh_in_progress, _portfolio_refresh_failure, _portfolio_refresh_progress
    with _portfolio_cache_lock:
        generation = _portfolio_cache_generation
        progress = {"total": 0, "completed": 0, "failed": 0, "states": {}, "results": {}}
        _portfolio_refresh_progress = progress
    _portfolio_notifications.notify()

    def record(key, state, analysis, total):
        serialized = to_dict(analysis) if analysis is not None else None
        if serialized:
            _portfolio_provider_failures({"items": [serialized]})
            if serialized.get("analytics_state") == "failed":
                state = "failed"
        with _portfolio_cache_lock:
            if generation != _portfolio_cache_generation or _portfolio_refresh_progress is not progress:
                return
            if progress["states"].get(key) in {"ready", "failed"} and state in {"queued", "updating"}:
                return
            progress["total"] = total
            progress["states"][key] = state
            if serialized:
                progress["results"][key] = serialized
            progress["completed"] = sum(value in {"ready", "failed"} for value in progress["states"].values())
            progress["failed"] = sum(value == "failed" for value in progress["states"].values())
        _portfolio_notifications.notify()
    signature = None
    try:
        _refresh_automatic_security_prices(cancelled=lambda: generation != _portfolio_cache_generation or _portfolio_refresh_progress is not progress)
        if generation != _portfolio_cache_generation or _portfolio_refresh_progress is not progress:
            return
        _refresh_portfolio_fx_history()
        signature = portfolio_cache_signature()
        timeout_seconds = min(300, max(0.01, float(config.market_data.get("analysis_refresh_timeout_seconds", 120))))
        payload = _serialized_portfolio_payload(enriched_local_holdings(on_progress=record, timeout_seconds=timeout_seconds,
            cancelled=lambda: generation != _portfolio_cache_generation or _portfolio_refresh_progress is not progress), "refreshed")
        _portfolio_provider_failures(payload)
        for item in payload.get("items", []):
            if progress["states"].get(security_key(item.get("holding") or {})) == "failed":
                _portfolio_loading_state({"items": [item]}, "failed")
                payload["refresh_state"] = "failed"
        payload["refresh_progress"] = {key: progress[key] for key in ("total", "completed", "failed")}
        if signature != portfolio_cache_signature():
            return
        if signature:
            cache_record = {
                "signature": signature,
                "expires_at": time.time() + portfolio_cache_ttl_seconds(),
                "payload": payload,
            }
            with _portfolio_cache_lock:
                if generation != _portfolio_cache_generation:
                    return
                _portfolio_cache = cache_record
                write_portfolio_cache(cache_record)
                _portfolio_refresh_failure = None
    except Exception as exc:
        logger.warning("Background portfolio analytics refresh failed: %s", exc.__class__.__name__)
        with _portfolio_cache_lock:
            if generation == _portfolio_cache_generation:
                _portfolio_refresh_failure = {"signature": signature, "retry_at": time.time() + 30}
    finally:
        with _portfolio_cache_lock:
            _portfolio_refresh_in_progress = False
        _portfolio_notifications.notify()


def schedule_portfolio_refresh() -> bool:
    global _portfolio_refresh_in_progress, _portfolio_refresh_failure
    signature = portfolio_cache_signature()
    with _portfolio_cache_lock:
        if _portfolio_refresh_in_progress:
            return False
        if (_portfolio_refresh_failure and _portfolio_refresh_failure.get("signature") == signature
                and _portfolio_refresh_failure.get("retry_at", 0) > time.time()):
            return False
        _portfolio_refresh_failure = None
        _portfolio_refresh_in_progress = True
    _portfolio_notifications.notify()
    Thread(target=_refresh_portfolio_cache, name="portfolio-analytics-refresh", daemon=True).start()
    return True


def configure_portfolio_refresh_job() -> None:
    if scheduler is None:
        return
    try:
        scheduler.remove_job(PORTFOLIO_REFRESH_JOB_ID)
    except Exception:
        pass
    scheduler.add_job(
        schedule_portfolio_refresh,
        CronTrigger(hour=23, minute=20, timezone="Asia/Jerusalem"),
        id=PORTFOLIO_REFRESH_JOB_ID,
        replace_existing=True,
        coalesce=True,
        max_instances=1,
        misfire_grace_time=60 * 60,
    )


def portfolio_payload(force_refresh: bool = False, defer_enrichment: bool = False) -> dict[str, Any]:
    global _portfolio_cache, _portfolio_refresh_failure
    signature = portfolio_cache_signature()
    now = time.time()
    with _portfolio_cache_lock:
        generation = _portfolio_cache_generation
        cached = _portfolio_cache or read_portfolio_cache()
        if (
            not force_refresh
            and cached
            and signature
            and cached.get("signature") == signature
            and float(cached.get("expires_at") or 0) > now
        ):
            _portfolio_cache = cached
            payload = json.loads(json.dumps(cached.get("payload") or {}))
            payload["status"] = {**payload.get("status", {}), "portfolio_cache": "hit"}
            if _portfolio_refresh_in_progress:
                return _portfolio_loading_state(payload, "refreshing")
            if _portfolio_refresh_failure and _portfolio_refresh_failure.get("signature") == signature:
                return _portfolio_loading_state(payload, "failed")
            payload.setdefault("refresh_state", "ready")
            payload["refresh_pending"] = False
            return payload

    if defer_enrichment:
        if cached and signature and cached.get("signature") == signature:
            payload = json.loads(json.dumps(cached.get("payload") or {}))
            payload["status"] = {**payload.get("status", {}), "portfolio_cache": "stale (refreshing in background)"}
        else:
            payload = _serialized_portfolio_payload(enriched_local_holdings(cached_only=True), "local (refreshing in background)")
        # Report the actual state rather than whether this particular request
        # started the worker.  A second client request can arrive while the
        # worker is already running and must still know to await its result.
        if force_refresh:
            with _portfolio_cache_lock:
                _portfolio_refresh_failure = None
        refresh_started = schedule_portfolio_refresh()
        with _portfolio_cache_lock:
            pending = refresh_started or _portfolio_refresh_in_progress
            failed = bool(_portfolio_refresh_failure and _portfolio_refresh_failure.get("signature") == signature)
            # The existing worker may finish between scheduling and this lock.
            # A terminal response must use its published result, not the older
            # preview that was assembled while the worker was still running.
            if not pending and not failed and _portfolio_cache and _portfolio_cache.get("signature") == signature:
                completed = json.loads(json.dumps(_portfolio_cache.get("payload") or {}))
                completed.setdefault("refresh_state", "ready")
                completed["refresh_pending"] = False
                return completed
        return _portfolio_loading_state(payload, "refreshing" if pending else "failed" if failed else "ready")

    payload = _serialized_portfolio_payload(enriched_local_holdings(), "refreshed")
    _portfolio_provider_failures(payload)
    if signature and signature == portfolio_cache_signature():
        cache_record = {
            "signature": signature,
            "expires_at": now + portfolio_cache_ttl_seconds(),
            "payload": payload,
        }
        with _portfolio_cache_lock:
            if generation == _portfolio_cache_generation:
                _portfolio_cache = cache_record
                write_portfolio_cache(cache_record)
    return payload


def portfolio_cache_signature() -> str | None:
    if not hasattr(local_store, "change_token"):
        return None
    # Rebuild aggregate levels and prior breakout thresholds. Keep raw provider history.
    market = config.market_data
    settings = market.get("security_lookup") or {}
    names = {"alpha_vantage", "financial_modeling_prep", "yahoo_finance", "stooq", "nasdaq_quote", "sec_company_facts"}
    routing = {key: market.get(key) for key in ("primary", "fallback", "experimental_fallback")}
    for name, section in [(name, market.get(name) or {}) for name in sorted(names)] + [(name, settings.get(name) or {}) for name in ("finnhub", "treasury_direct", "eodhd")]:
        if isinstance(section, dict):
            routing[name] = {"enabled": section.get("enabled"), "key_present": bool(section.get("api_key")),
                             "quote_unit": section.get("quote_unit"), "quote_currency": section.get("quote_currency")}
    digest = hashlib.sha256(json.dumps(routing, sort_keys=True, default=str).encode()).hexdigest()[:16]
    return f"v14:{local_store.change_token()}:{digest}"


def read_portfolio_cache() -> dict[str, Any] | None:
    path = portfolio_cache_path()
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text())
        return data if isinstance(data, dict) else None
    except (OSError, json.JSONDecodeError):
        return None


def write_portfolio_cache(cache_record: dict[str, Any]) -> None:
    path = portfolio_cache_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, prefix=path.name + ".", suffix=".tmp", delete=False) as stream:
            temporary = Path(stream.name)
            json.dump(cache_record, stream, default=str)
        temporary.replace(path)
    finally:
        if temporary:
            temporary.unlink(missing_ok=True)


def clear_portfolio_cache() -> None:
    global _portfolio_cache, _portfolio_cache_generation, _portfolio_refresh_failure, _portfolio_refresh_progress
    with _portfolio_cache_lock:
        _portfolio_cache = None
        _portfolio_cache_generation += 1
        _portfolio_refresh_failure = None
        _portfolio_refresh_progress = None
        try:
            portfolio_cache_path().unlink()
        except OSError:
            pass
    _portfolio_notifications.notify()


def _login_attempt_key(request: Request, username: Any) -> str:
    client_host = request.client.host if request.client else "unknown"
    return f"{client_host}|{str(username or '').strip().casefold()[:64]}"


def _login_retry_after(key: str) -> int:
    now = time.monotonic()
    with _login_attempt_lock:
        recent = [attempt for attempt in _login_failures.get(key, []) if now - attempt < AUTH_LOGIN_WINDOW_SECONDS]
        if recent:
            _login_failures[key] = recent
        else:
            _login_failures.pop(key, None)
        if len(recent) < AUTH_LOGIN_MAX_FAILURES:
            return 0
        return max(1, int(AUTH_LOGIN_WINDOW_SECONDS - (now - recent[0])))


def _record_login_failure(key: str) -> None:
    now = time.monotonic()
    with _login_attempt_lock:
        recent = [attempt for attempt in _login_failures.get(key, []) if now - attempt < AUTH_LOGIN_WINDOW_SECONDS]
        _login_failures[key] = [*recent, now]


def _clear_login_failures(key: str) -> None:
    with _login_attempt_lock:
        _login_failures.pop(key, None)


def _set_session_cookie(response: Response, token: str, remember_me: bool = False) -> None:
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        max_age=REMEMBER_SESSION_DAYS * 86400 if remember_me else None,
        secure=True,
        httponly=True,
        samesite="strict",
        path="/",
    )
    response.headers["Cache-Control"] = "no-store, max-age=0"


def _clear_session_cookie(response: Response) -> None:
    response.delete_cookie(
        key=SESSION_COOKIE_NAME,
        secure=True,
        httponly=True,
        samesite="strict",
        path="/",
    )
    response.headers["Cache-Control"] = "no-store, max-age=0"


@app.post("/api/auth/login")
def login(request: Request, response: Response, payload: dict[str, Any]):
    payload = payload or {}
    if not isinstance(payload.get("remember_me", False), bool):
        raise HTTPException(status_code=400, detail="Remember me must be true or false")
    remember_me = payload.get("remember_me", False)
    key = _login_attempt_key(request, payload.get("username"))
    retry_after = _login_retry_after(key)
    if retry_after:
        raise HTTPException(
            status_code=429,
            detail={"code": "login_rate_limited", "message": "Too many sign-in attempts. Try again later."},
            headers={"Retry-After": str(retry_after)},
        )
    try:
        user, token, csrf_token = auth_store.authenticate(payload.get("username"), payload.get("password"), remember_me=remember_me)
    except ValueError as exc:
        _record_login_failure(key)
        raise HTTPException(
            status_code=401,
            detail={"code": "invalid_credentials", "message": "Invalid username or password"},
        ) from exc
    _clear_login_failures(key)
    _set_session_cookie(response, token, remember_me=remember_me)
    return {"user": user, "csrf_token": csrf_token}


@app.post("/api/auth/token")
def create_api_token(request: Request, payload: dict[str, Any]):
    payload = payload or {}
    service = str(payload.get("service") or "rest").strip().lower()
    if service not in {"rest", "mcp"}:
        raise HTTPException(status_code=400, detail={"code": "invalid_service", "message": "Token service must be rest or mcp"})
    access = auth_store.api_access() if service == "rest" else auth_store.mcp_access()
    if access["mode"] == "disabled":
        code = "api_disabled" if service == "rest" else "mcp_disabled"
        label = "REST API" if service == "rest" else "MCP"
        raise HTTPException(
            status_code=403,
            detail={"code": code, "message": f"{label} access is disabled by an administrator"},
        )
    key = _login_attempt_key(request, payload.get("username"))
    retry_after = _login_retry_after(key)
    if retry_after:
        raise HTTPException(
            status_code=429,
            detail={"code": "login_rate_limited", "message": "Too many sign-in attempts. Try again later."},
            headers={"Retry-After": str(retry_after)},
        )
    try:
        user, token, expires_at = auth_store.create_api_token(
            payload.get("username"), payload.get("password"), service=service
        )
    except PermissionError as exc:
        _clear_login_failures(key)
        raise HTTPException(
            status_code=403,
            detail={"code": "password_change_required", "message": str(exc)},
        ) from exc
    except ValueError as exc:
        _record_login_failure(key)
        raise HTTPException(
            status_code=401,
            detail={"code": "invalid_credentials", "message": "Invalid username or password"},
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc
    _clear_login_failures(key)
    write_allowed = access["mode"] == "read_write" and user["role"] in {"Admin", "Operator"}
    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_in": access["token_ttl_seconds"],
        "expires_at": expires_at.isoformat().replace("+00:00", "Z"),
        "scope": "read write" if write_allowed else "read",
        "service": service,
        "endpoint": access["endpoint"],
        "user": user,
    }


@app.delete("/api/auth/token")
def revoke_api_token(request: Request):
    if not str(getattr(request.state, "auth_kind", "")).endswith("_token"):
        raise HTTPException(status_code=400, detail="Authenticate with the Bearer token you want to revoke")
    authorization = str(request.headers.get("Authorization") or "")
    auth_store.revoke_api_token(authorization.partition(" ")[2].strip())
    return {"revoked": True}


@app.get("/api/auth/session")
def auth_session(request: Request):
    session = request.state.auth_session
    return {"user": session["user"], "csrf_token": session["csrf_token"]}


@app.post("/api/auth/logout")
def logout(request: Request, response: Response):
    auth_store.logout(request.cookies.get(SESSION_COOKIE_NAME))
    _clear_session_cookie(response)
    return {"logged_out": True}


@app.post("/api/auth/change-password")
def change_password(request: Request, response: Response, payload: dict[str, Any]):
    payload = payload or {}
    new_password = payload.get("new_password")
    if new_password != payload.get("confirm_password"):
        raise HTTPException(status_code=400, detail="New password and confirmation do not match")
    remember_me = bool(request.state.auth_session.get("remember_me"))
    try:
        user, token, csrf_token = auth_store.change_password(
            request.state.auth_user["id"],
            payload.get("current_password"),
            new_password,
            remember_me=remember_me,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    _set_session_cookie(response, token, remember_me=remember_me)
    return {"user": user, "csrf_token": csrf_token}


@app.get("/api/auth/users")
def list_users():
    return {"items": auth_store.list_users(), "roles": list(AUTH_ROLES), "password_min_length": PASSWORD_MIN_LENGTH}


@app.post("/api/auth/users")
def create_user(payload: dict[str, Any]):
    try:
        return auth_store.create_user(payload or {})
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.put("/api/auth/users/{user_id}/status")
def set_user_status(user_id: str, request: Request, payload: dict[str, Any]):
    if not isinstance((payload or {}).get("enabled"), bool):
        raise HTTPException(status_code=400, detail="Enabled status must be true or false")
    try:
        return auth_store.set_user_enabled(user_id, bool(payload["enabled"]), request.state.auth_user["id"])
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@app.delete("/api/auth/users/{user_id}")
def delete_user(user_id: str, request: Request):
    try:
        auth_store.delete_user(user_id, request.state.auth_user["id"])
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return {"deleted": True}


@app.get("/version.txt", response_class=PlainTextResponse, include_in_schema=False)
def version_text():
    return PlainTextResponse(__version__ + "\n", headers={"Cache-Control": "no-store"})


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "version": __version__,
    }


@app.get("/api/about")
def about():
    return {
        "name": "Accounts Manager",
        "version": __version__,
    }


@app.get("/api/assistant/status")
def assistant_status():
    """Safe configuration status; deliberately never returns provider credentials."""
    return PortfolioAssistant(assistant_settings(config.raw), ASSISTANT_READ_TOOLS).status()


@app.get("/api/assistant/read-tools")
def assistant_read_tools():
    """Catalog exposed to an LLM. Every entry is an application-owned GET-only capability."""
    return {"items": PortfolioAssistant(assistant_settings(config.raw), ASSISTANT_READ_TOOLS).status()["tools"]}


@app.get("/api/assistant/progress")
async def assistant_question_progress(request: Request, request_id: str):
    receipt = assistant_progress.get(request.state.auth_user["id"], request_id)
    if receipt is None:
        raise HTTPException(status_code=404, detail="assistant_progress_not_found")
    return receipt


@app.get("/api/assistant/workflows/world-event-impact")
def event_impact_workflow():
    """Read the versioned research contract; no provider calls or local writes."""
    path = Path(__file__).parent / "workflows" / "world-event-impact.yaml"
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _event_impact_records():
    root = Path(__file__).parent / "workflows"
    return [yaml.safe_load(path.read_text(encoding="utf-8")) for path in sorted((root / "cases").glob("*.yaml"))]


@app.get("/api/assistant/workflows/world-event-impact/events")
def event_impact_events():
    """Compact discovery index; observations are never promoted to forecasts."""
    groups = {}
    for record in _event_impact_records():
        case = record["case"]
        event_id = case["event_id"]
        group = groups.setdefault(event_id, {
            "event_id": event_id, "event_category": case["event_category"],
            "event_summary": case["event_summary"], "origin_regions": case["origin_regions"],
            "event_occurred_at": case["event_occurred_at"], "case_ids": [],
            "symbols": [], "event_family_id": record.get("learning_status", {}).get("event_family_id", event_id),
            "observations": [],
        })
        group["case_ids"].append(case["id"])
        if case["symbol"] not in group["symbols"]:
            group["symbols"].append(case["symbol"])
        for outcome in case["verified_outcomes"]:
            group["observations"].append({
                "symbol": case["symbol"], "metric": outcome["metric"],
                "change_pct": outcome.get("change_pct"), "currency": outcome.get("currency"),
                "window_end": outcome.get("window_end") or outcome.get("end_period"),
                "measurement_basis": outcome.get("measurement_basis") or outcome.get("method"),
                "source_case_id": case["id"],
            })
    items = sorted(groups.values(), key=lambda item: (item["event_occurred_at"] or "", item["event_id"]), reverse=True)
    return {"items": items, "count": len(items), "case_count": sum(len(item["case_ids"]) for item in items), "calibrated_probability_model": False, "note": "Selected historical examples. Event counts and related event families are not independent-trial counts; request case details for evidence and limitations."}


@app.get("/api/assistant/workflows/world-event-impact/cases")
def event_impact_cases(symbol: str = "", event_id: str = "", limit: Annotated[int, Query(ge=1, le=5)] = 5, offset: Annotated[int, Query(ge=0)] = 0):
    """Read bundled research records without touching portfolio runtime data."""
    symbol = symbol.strip().upper()
    event_id = event_id.strip()
    limit, offset = min(max(limit, 1), 5), max(offset, 0)
    root = Path(__file__).parent / "workflows" / "cases"
    items = []
    for record in _event_impact_records():
        if (not symbol or record["case"]["symbol"].upper() == symbol) and (not event_id or record["case"]["event_id"] == event_id):
            items.append(record)
    matched_event_ids = {item["case"]["event_id"] for item in items}
    total_count = len(items)
    items = items[offset:offset + limit]
    event_ids = {item["case"]["event_id"] for item in items}
    patterns = []
    for path in sorted((root.parent / "patterns").glob("*.yaml")):
        pattern = yaml.safe_load(path.read_text(encoding="utf-8"))
        if event_ids.intersection(pattern["event_ids"]):
            patterns.append(pattern)
    next_offset = offset + len(items) if offset + len(items) < total_count else None
    return {"items": items, "count": len(items), "total_count": total_count, "offset": offset, "next_offset": next_offset, "event_patterns": patterns, "distinct_event_count": len(matched_event_ids), "record_type": "curated_retrospective_cases", "calibrated_probability_model": False}


def _assistant_gateway(request: Request) -> AssistantRestGateway:
    return AssistantRestGateway(app, ASSISTANT_READ_TOOLS, dict(request.headers), max_calls=assistant_settings(config.raw)["max_rest_calls"])


@app.get("/api/assistant/read-tools/{tool_name}")
async def assistant_read_tool(tool_name: str, request: Request):
    """Proxy one approved GET through the same user's REST authorization."""
    if tool_name not in ASSISTANT_READ_TOOLS:
        raise HTTPException(status_code=404, detail="Assistant read tool not found")
    arguments = dict(request.query_params)
    properties = ASSISTANT_READ_TOOLS[tool_name].get("parameters", {}).get("properties", {})
    try:
        for key, value in arguments.items():
            kind = properties.get(key, {}).get("type")
            if kind == "integer":
                arguments[key] = int(value)
            elif kind == "number":
                arguments[key] = float(value)
            elif kind == "boolean":
                if value.lower() not in {"true", "false"}:
                    raise ValueError("Invalid boolean argument")
                arguments[key] = value.lower() == "true"
        return await _assistant_gateway(request).read(tool_name, arguments)
    except (ValueError, TypeError) as exc:
        raise HTTPException(status_code=400, detail="The approved read request is invalid or unavailable.") from exc


@app.get("/api/assistant/chats")
def list_assistant_chats(request: Request):
    return assistant_chats.list(request.state.auth_user["id"])


@app.get("/api/assistant/chats/{chat_id}")
def get_assistant_chat(chat_id: str, request: Request):
    try:
        return assistant_chats.get(request.state.auth_user["id"], chat_id)
    except ChatError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc


@app.post("/api/assistant/chats")
def create_assistant_chat(request: Request):
    try:
        return assistant_chats.create(request.state.auth_user["id"])
    except ChatError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc


@app.delete("/api/assistant/chats/{chat_id}")
def delete_assistant_chat(chat_id: str, request: Request):
    user_id = request.state.auth_user["id"]
    try:
        result = assistant_chats.delete(user_id, chat_id)
        _record_log("chat", "chat_deleted", user_id=user_id, chat_id=chat_id)
        return result
    except ChatError as exc:
        _record_log("chat", "chat_delete_failed", user_id=user_id, chat_id=chat_id, error_type=type(exc).__name__, status=exc.status_code)
        code = "assistant_busy" if exc.status_code == 409 else "assistant_chat_not_found"
        request_id = getattr(request.state, "request_id", None) or str(uuid4())
        raise HTTPException(status_code=exc.status_code, detail={"code": code, "request_id": request_id, "message": _chat_notice(code, request.headers.get("Accept-Language", "en"), request_id)}) from exc


@app.get("/api/settings/assistant")
def assistant_chat_settings(request: Request):
    return {"max_chats": assistant_chats.list(request.state.auth_user["id"])["max_chats"]}


@app.get("/api/settings/logging")
def logging_settings():
    return _diagnostics().settings()


@app.put("/api/settings/logging")
def save_logging_settings(payload: dict[str, Any]):
    if set(payload) != {"max_files", "max_size_mb"}:
        raise HTTPException(status_code=400, detail="Provide log file count and size only.")
    diagnostics = _diagnostics()
    try:
        diagnostics.configure(payload["max_files"], payload["max_size_mb"])
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    local_store.set_preference("logging_settings", payload)
    _record_log("application", "logging_settings_changed", **payload)
    return diagnostics.settings()


@app.put("/api/settings/assistant")
def save_assistant_chat_settings(payload: dict[str, Any], request: Request):
    try:
        if set(payload) != {"max_chats"}:
            raise ChatError("Only the saved chat limit can be changed here.")
        return assistant_chats.settings(request.state.auth_user["id"], payload.get("max_chats"))
    except ChatError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc


def _chat_notice(code: str, language: str, request_id: str) -> str:
    messages = {
        "assistant_unsupported": ("This request is not supported.", "הבקשה הזו אינה נתמכת."),
        "assistant_unavailable": ("The assistant is temporarily unavailable. Try again shortly.", "העוזר אינו זמין כרגע. נסו שוב בעוד זמן קצר."),
        "assistant_limit": ("The request reached its read limit. Try a narrower question.", "הבקשה הגיעה למגבלת הקריאות. נסו שאלה ממוקדת יותר."),
        "assistant_invalid_response": ("The assistant could not process the response. Try again.", "העוזר לא הצליח לעבד את התשובה. נסו שוב."),
        "assistant_invalid_request": ("The question is invalid. Enter a question of up to 8000 characters.", "השאלה אינה תקינה. הזינו שאלה באורך של עד 8000 תווים."),
        "assistant_busy": ("A question is already running. Wait for its answer.", "שאלה כבר נמצאת בעיבוד. המתינו לתשובה."),
        "assistant_chat_not_found": ("This chat is unavailable. Reload your chat history.", "השיחה אינה זמינה. טענו מחדש את היסטוריית השיחות."),
        "assistant_failed": ("The request failed. Your previous messages are unchanged. Try again.", "הבקשה נכשלה. ההודעות הקודמות נשמרו. נסו שוב."),
    }
    hebrew = str(language).lower().startswith("he")
    message = messages.get(code, messages["assistant_failed"])[int(hebrew)]
    return message + (" מזהה תקלה: " if hebrew else " Reference: ") + request_id


@app.post("/api/assistant/questions")
async def assistant_question(payload: dict[str, Any], request: Request):
    """Persist app-owned history and record redacted, correlated diagnostics."""
    request_id = getattr(request.state, "request_id", None) or str(uuid4())
    language = str(payload.get("language") or "en")[:24]
    user_id = request.state.auth_user["id"]
    prompt = payload.get("prompt")
    started = time.monotonic()
    begun = False
    progress_started = False
    progress_id = payload.get("request_id", request_id)
    def audit(event, **fields):
        if progress_started:
            assistant_progress.event(user_id, progress_id, event, **fields)
        _record_log("chat", event, request_id=request_id, user_id=user_id, **fields)
    def failure(status, code):
        return HTTPException(status_code=status, detail={"code": code, "message": _chat_notice(code, language, request_id), "request_id": request_id})
    assistant = PortfolioAssistant(assistant_settings(config.raw), ASSISTANT_READ_TOOLS)
    audit("request_received", chat_id=payload.get("chat_id"), language=language, prompt=prompt)
    try:
        try:
            if not isinstance(progress_id, str) or str(UUID(progress_id)) != progress_id:
                raise ValueError()
        except (ValueError, AttributeError):
            raise failure(400, "assistant_invalid_request") from None
        if not assistant.status()["enabled"]:
            audit("request_failed", code="assistant_unavailable", error_type="AssistantNotConfigured")
            raise failure(503, "assistant_unavailable")
        if not isinstance(prompt, str) or not 1 <= len(prompt.strip()) <= 8_000:
            audit("request_failed", code="assistant_invalid_request", error_type="PromptValidation")
            raise failure(400, "assistant_invalid_request")
        chat_id = payload.get("chat_id")
        if chat_id is not None and (not isinstance(chat_id, str) or len(chat_id) > 80):
            audit("request_failed", code="assistant_invalid_request", error_type="ChatIdentifierValidation")
            raise failure(400, "assistant_invalid_request")
        risk_context = None
        if "risk_context" in payload:
            from .risk_chat import validate_context
            try:
                risk_context = validate_context(payload["risk_context"])
            except (ValueError, TypeError, OverflowError):
                raise failure(400, "assistant_invalid_request") from None
        chat = await run_in_threadpool(assistant_chats.begin, user_id, chat_id, risk_context)
        begun = True
        if not assistant_progress.start(user_id, progress_id):
            raise failure(409, "assistant_invalid_request")
        progress_started = True
        audit("context_loaded", chat_id=chat["id"], context=chat["messages"][-assistant.settings["max_context_messages"]:] if assistant.settings["max_context_messages"] else [])
        gateway = _assistant_gateway(request)
        gateway.on_attempt = lambda: assistant_progress.event(user_id, progress_id, "rest_request")
        risk_context = chat.get("risk_context")
        evidence = {}
        preflight_reads = []
        if risk_context:
            from .risk_chat import prepare_evidence, policy
            evidence = await prepare_evidence(risk_context, gateway, reads=preflight_reads, audit=audit)
            settings = {**assistant.settings, "risk_chat": True,
                        "max_rest_calls": max(0, assistant.settings["max_rest_calls"] - gateway.calls)}
            assistant = PortfolioAssistant(settings, ASSISTANT_READ_TOOLS, system_policy=policy(risk_context, evidence, language))
        def read_tool(name, arguments):
            return anyio.from_thread.run(gateway.read, name, arguments)
        result = await run_in_threadpool(assistant.ask, prompt.strip(), language, read_tool, chat["messages"], audit=audit)
        result["request_id"] = request_id
        if risk_context:
            from .risk_chat import sanitize_fields
            result["risk_fields"] = sanitize_fields(result.get("risk_fields"), risk_context, evidence)
            result["rest_requests"] = gateway.calls
            result["tool_calls"] = preflight_reads + result.get("tool_calls", [])
        if result.get("support_status") == "unsupported":
            audit("request_unsupported", reason=result["answer"])
            result["answer"] = _chat_notice("assistant_unsupported", language, request_id)
            if risk_context:
                result["risk_fields"] = []
        audit("answer_saving")
        saved = await run_in_threadpool(assistant_chats.finish, user_id, chat["id"], prompt.strip(), result)
        audit("request_completed", chat_id=chat["id"], status=result.get("support_status", "answered"), answer=result["answer"], model_requests=result["model_requests"], tool_calls=result["tool_calls"], elapsed_ms=round((time.monotonic() - started) * 1000, 1))
        return {**result, **saved, "context_messages": min(len(saved["chat"]["messages"]), assistant.settings["max_context_messages"])}
    except ChatError as exc:
        code = "assistant_busy" if exc.status_code == 409 else "assistant_chat_not_found" if exc.status_code == 404 else "assistant_invalid_request"
        audit("request_failed", code=code, error_type=type(exc).__name__, error=str(exc))
        raise failure(exc.status_code, code) from exc
    except AssistantError as exc:
        message = str(exc)
        unavailable = exc.code in {"ai_unavailable", "ai_disabled", "ai_bridge_missing", "ai_bridge_unavailable",
                                   "ai_provider_unavailable", "ai_provider_timeout", "ai_provider_busy"}
        code = "assistant_unavailable" if unavailable or "unavailable" in message or "not configured" in message else "assistant_limit" if "read limit" in message or "REST request limit" in message else "assistant_invalid_response"
        audit("request_failed", code=code, error_type=type(exc).__name__, error=message, exception=traceback.format_exc())
        raise failure(503 if code == "assistant_unavailable" else 400 if code == "assistant_limit" else 502, code) from exc
    except HTTPException:
        raise
    except Exception as exc:
        audit("request_failed", code="assistant_failed", error_type=type(exc).__name__, exception=traceback.format_exc())
        raise failure(500, "assistant_failed") from exc
    finally:
        if progress_started:
            # Covers cancelled requests and HTTP errors as well. Terminal states
            # are immutable, so a successful receipt remains completed.
            assistant_progress.event(user_id, progress_id, "request_failed")
        if begun:
            assistant_chats.end(user_id)


@app.post("/api/assistant/context/clear")
def clear_assistant_context(request: Request):
    """Compatibility action: begin a new chat while retaining prior conversations."""
    return {**create_assistant_chat(request), "cleared": True, "context_messages": 0}


def _risk_history_guard():
    return (portfolio_cache_signature(), _portfolio_cache_generation, _risk_inputs_revision())


def _risk_inputs_revision():
    return (stress_risk_inputs.revision(), financial_risk_inputs.revision())


def _enrich_risk_inputs(items, *, include_history=False, as_of=None):
    return financial_risk_inputs.enrich(stress_risk_inputs.enrich(items), include_history=include_history, as_of=as_of)


def _risk_history_saved_fx(base_currency: str, items: list, accounts: list):
    """Read retained FX only; observation paths never fetch providers."""
    visible_accounts = [account for account in accounts if str(account.get("type") or "").upper() != "ESOP"]
    esop_ids = {str(account["id"]) for account in accounts if str(account.get("type") or "").upper() == "ESOP"}
    holdings = [item.get("holding") or {} for item in items]
    currencies = {str(holding.get("currency") or "") for holding in holdings
                  if str(holding.get("account_id") or "") not in esop_ids
                  and str(holding.get("account_type") or "").upper() != "ESOP"
                  and str(holding.get("asset_class") or holding.get("asset_sub_class") or "").upper() not in {"RSU", "STOCK_OPTION", "EMPLOYEE_STOCK_OPTION"}}
    currencies.update(str(account.get("currency") or "") for account in visible_accounts)
    pairs = sorted({pair for currency in currencies if currency and currency != base_currency
                    for pair in (f"{currency}/{base_currency}", f"{base_currency}/{currency}")})
    market_hub = hub()
    quotes = []
    for pair in pairs:
        for provider in market_hub.providers:
            saved = market_hub.cache.get_security_snapshot(provider.name, pair, "fx")
            if isinstance(saved, dict) and type(saved.get("rate")) in (int, float) and math.isfinite(saved["rate"]) and saved["rate"] > 0:
                quotes.append({"pair": pair, "quote": deepcopy(saved), "status": {provider.name: "saved_evidence"}})
                break
    return {"quotes": quotes}


def _risk_history_inputs(base_currency: str, *, saved_only: bool = False, financial_view: bool = False):
    # All three paths use the same lock order. Stored history is excluded from
    # financial change_token so recording never invalidates its own context.
    with _portfolio_cache_lock, credit_rating_service._lock, sovereign_rating_service._lock, local_store._sync_lock:
        before = _risk_history_guard()
        if financial_view:
            # Evidence editing must work before all dashboard analytics finish.
            # A matching financial signature still binds saved positions to the
            # current ledger; aggregate expiry/readiness does not establish the
            # age or completeness of individual dated financial inputs.
            cached = _portfolio_cache or read_portfolio_cache()
            if cached and cached.get("signature") == before[0]:
                payload = deepcopy(cached.get("payload") or {})
            else:
                # Never join old cached quantities to current cash/accounts.
                # The cached view reads retained provider data only, without
                # starting refresh workers or publishing a new aggregate.
                payload = _serialized_portfolio_payload(enriched_local_holdings(cached_only=True), "saved evidence")
        elif saved_only:
            # Scenario reads must not let a stale/missing cache start a provider
            # worker, which portfolio_payload normally does for dashboard reads.
            cached = _portfolio_cache or read_portfolio_cache()
            if (not cached or cached.get("signature") != before[0]
                    or float(cached.get("expires_at") or 0) <= time.time()
                    or _portfolio_refresh_in_progress
                    or (_portfolio_refresh_failure and _portfolio_refresh_failure.get("signature") == before[0])):
                raise risk_history.RiskHistoryError("risk_context_not_ready", 409)
            payload = deepcopy(cached.get("payload") or {})
        else:
            payload = portfolio_payload(defer_enrichment=True)
        if not financial_view and (payload.get("refresh_pending") or payload.get("refresh_state", "ready") != "ready"
                or any(item.get("analytics_state", "ready") != "ready" for item in payload.get("items", []))):
            raise risk_history.RiskHistoryError("risk_context_not_ready", 409)
        payload["items"] = _enrich_risk_inputs(payload.get("items", []), include_history=saved_only)
        accounts = local_store.list_accounts()
        transactions = local_store.list_transactions()
        fx_data = _risk_history_saved_fx(base_currency, payload.get("items", []), accounts)
        after = _risk_history_guard()
        if not before[0] or before != after or fx_data != _risk_history_saved_fx(base_currency, payload.get("items", []), accounts):
            raise risk_history.RiskHistoryError("risk_context_stale", 409)
        return {**risk_history.canonical_inputs(payload.get("items", []), accounts, transactions, fx_data, base_currency,
                    allow_financial_derivatives=saved_only, allow_incomplete=financial_view),
                "financial_funding": financial_risk_inputs.funding(),
                "financial_model": FINANCIAL_RISK_MODEL,
                "financial_revision": before[2][1] if len(before) > 2 and isinstance(before[2], tuple) else financial_risk_inputs.revision(),
                "financial_fx_history": financial_risk_inputs.fx_history() if saved_only else {},
                "registered_securities": [{key: row.get(key) for key in ("security_key", "symbol", "name", "stock_market", "currency", "asset_class")}
                    for row in financial_risk_inputs.inventory()] if saved_only else [],
                "unmodeled_funds": [{"id": row["id"]} for row in local_store.list_funds()], "guard": before}


def _risk_history_error(exc):
    return HTTPException(status_code=exc.status, detail={"code": str(exc), "message": str(exc)})


@app.get("/api/portfolio/risk-scenarios/context")
def risk_scenarios_context(base_currency: str = "ILS"):
    try:
        with _portfolio_cache_lock, credit_rating_service._lock, sovereign_rating_service._lock, local_store._sync_lock:
            return risk_scenarios.create_context(base_currency, lambda currency: _risk_history_inputs(currency, saved_only=True))
    except risk_history.RiskHistoryError as exc:
        raise _risk_history_error(exc) from exc


@app.get("/api/portfolio/risk-history/context")
def risk_history_context(request: Request, base_currency: str = "ILS"):
    try:
        with _portfolio_cache_lock, credit_rating_service._lock, sovereign_rating_service._lock, local_store._sync_lock:
            return risk_history.create_context(local_store, request.state.auth_user["id"], base_currency, _risk_history_inputs)
    except risk_history.RiskHistoryError as exc:
        raise _risk_history_error(exc) from exc


@app.get("/api/portfolio/financial-risk/context")
def financial_risk_context(base_currency: str = "ILS"):
    try:
        with _portfolio_cache_lock, credit_rating_service._lock, sovereign_rating_service._lock, local_store._sync_lock:
            inputs = _risk_history_inputs(base_currency, saved_only=True, financial_view=True)
            now = datetime.now(timezone.utc)
            cutoff = now.astimezone(ZoneInfo("Asia/Jerusalem")).date().isoformat()
            future_accounts = {str(row.get("account_db_id")) for row in inputs["transactions"]
                if row.get("action") in {"ADD", "REMOVE", "BUY", "SELL", "SHORT"}
                and isinstance(row.get("trade_date"), str) and row["trade_date"] > cutoff}
            if future_accounts:
                for item in inputs["items"]:
                    if str(item["holding"].get("account_id")) in future_accounts:
                        item["holding"]["market_value"] = None
                inputs["source_issues"] = ["future_transactions"]
                inputs["source_issue_accounts"] = sorted(future_accounts)
            return {key: value for key, value in {**inputs, "observed_at": now.isoformat(),
                "date": cutoff, "source": "saved_evidence"}.items() if key != "guard"}
    except risk_history.RiskHistoryError as exc:
        raise _risk_history_error(exc) from exc


@app.post("/api/portfolio/risk-history")
def record_risk_history(request: Request, payload: dict[str, Any]):
    try:
        with _portfolio_cache_lock, credit_rating_service._lock, sovereign_rating_service._lock, local_store._sync_lock:
            return risk_history.save_observation(local_store, request.state.auth_user["id"], payload, _risk_history_inputs, _risk_history_guard,
                lambda context: _risk_history_saved_fx(context["base_currency"], context["items"], context["accounts"]))
    except risk_history.RiskHistoryError as exc:
        raise _risk_history_error(exc) from exc


@app.get("/api/portfolio/risk-history")
def get_risk_history(base_currency: str = "ILS", days: int = 90):
    try:
        return risk_history.list_observations(local_store, base_currency, days)
    except risk_history.RiskHistoryError as exc:
        raise _risk_history_error(exc) from exc


@app.delete("/api/portfolio/risk-history")
def reset_risk_history(request: Request):
    actor = request.state.auth_user
    if actor.get("role") != "Admin":
        raise HTTPException(403, detail={"code": "admin_required", "message": "Admin access is required"})
    try:
        return risk_history.reset_history(local_store, user_id=actor["id"])
    except risk_history.RiskHistoryError as exc:
        raise _risk_history_error(exc) from exc


@app.get("/api/portfolio")
def portfolio(refresh: bool = False):
    # Reads return saved evidence without waiting for providers. Explicit
    # Refresh starts a worker; notifications announce its completed snapshot.
    revision = _portfolio_notifications.revision
    payload = portfolio_payload(force_refresh=refresh, defer_enrichment=True)
    # Ratings/country/parameter edits can happen independently of valuation
    # refresh. Attach only a coherent fresh cache-only risk revision.
    for attempt in range(2):
        risk_revision = _risk_inputs_revision()
        items = _enrich_risk_inputs(payload.get("items", []))
        if risk_revision == _risk_inputs_revision():
            payload["items"] = items
            payload["risk_model"] = risk_history.MODEL
            payload["risk_revision"] = risk_revision[0]
            payload["financial_revision"] = risk_revision[1]
            payload["financial_model"] = FINANCIAL_RISK_MODEL
            payload["risk_as_of"] = datetime.now(ZoneInfo("Asia/Jerusalem")).date().isoformat()
            payload["financial_funding"] = financial_risk_inputs.funding()
            break
    else:
        raise HTTPException(status_code=409, detail="portfolio_changed")
    # A change during payload assembly must remain observable on subscription.
    payload["update_revision"] = revision
    return payload


@app.get("/api/portfolio/tray")
def portfolio_tray(response: Response):
    """Read the dashboard inputs as one ledger revision, with saved FX only."""
    response.headers["Cache-Control"] = "no-store"
    before = portfolio_cache_signature()
    data = portfolio()
    accounts = local_store.list_accounts()
    transactions = local_store.list_transactions()
    funds = local_store.list_funds()
    quotes = _risk_history_saved_fx("ILS", data["items"], accounts)["quotes"]
    if before != portfolio_cache_signature() or (data["risk_revision"], data["financial_revision"]) != _risk_inputs_revision():
        raise HTTPException(status_code=409, detail="portfolio_changed")
    return {
        **data,
        "accounts": accounts,
        "transactions": transactions,
        "fund_count": len(funds),
        "fx_quotes": quotes,
    }


def portfolio_update_status() -> dict[str, Any]:
    """Read worker metadata only: no ledger scans, payload builds or providers."""
    with _portfolio_cache_lock:
        pending = _portfolio_refresh_in_progress
        failed = bool(_portfolio_refresh_failure) or (_portfolio_cache or {}).get("payload", {}).get("refresh_state") == "failed"
        progress = _portfolio_refresh_progress or {}
        return {
            "update_revision": _portfolio_notifications.revision,
            "generation": _portfolio_cache_generation,
            "refresh_state": "refreshing" if pending else "failed" if failed else "ready",
            "refresh_pending": pending,
            "refresh_progress": {key: progress.get(key, 0) for key in ("total", "completed", "failed")},
        }


@app.get("/api/portfolio/updates")
async def portfolio_updates(request: Request):
    async def notifications():
        async with _portfolio_notifications.subscribe() as changed:
            previous = None
            while True:
                # Clear before reading so a worker update between the snapshot
                # and wait cannot be lost. Bursts coalesce to the latest state.
                changed.clear()
                if await request.is_disconnected():
                    return
                status = portfolio_update_status()
                if status != previous:
                    yield f"data: {json.dumps(status)}\n\n"
                    previous = status
                try:
                    await asyncio.wait_for(changed.wait(), timeout=15)
                except TimeoutError:
                    yield ": keep-alive\n\n"

    return StreamingResponse(notifications(), media_type="text/event-stream", headers={"X-Accel-Buffering": "no"})


@app.get("/api/portfolio/benchmark")
def compare_portfolio_benchmark(account_id: str = "", benchmark_id: str = "sp500", date_from: str = "",
                                date_to: str = "", backfill: bool = False):
    try:
        return benchmark_comparison(local_store, account_id, benchmark_id, date_from, date_to,
                                    hub_factory=hub, run_backfills=_run_period_backfills if backfill else None)
    except BenchmarkError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/portfolio/benchmark-inputs")
def get_benchmark_inputs(account_id: str = "", benchmark_id: str = "sp500"):
    try:
        return benchmark_inputs(local_store, account_id, benchmark_id)
    except BenchmarkError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.put("/api/local/benchmark-portfolio")
def put_benchmark_portfolio(payload: dict[str, Any]):
    try:
        return {"dataset": save_portfolio_inputs(local_store, payload)}
    except BenchmarkError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.put("/api/local/benchmark-index")
def put_benchmark_index(payload: dict[str, Any]):
    try:
        return {"index_dataset": save_index_inputs(local_store, payload)}
    except BenchmarkError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/portfolio/benchmark/refresh")
def refresh_benchmark_index(payload: dict[str, Any]):
    try:
        return {"index_dataset": refresh_index(local_store, hub(), payload)}
    except BenchmarkError as exc:
        status = 502 if str(exc) == "benchmark_refresh_failed" else 409 if str(exc) == "benchmark_inputs_changed" else 400
        raise HTTPException(status_code=status, detail=str(exc)) from exc


def _var_http_error(exc):
    code = str(exc)
    status = 409 if code == "var_fx_conflict" else 502 if code == "var_fx_refresh_failed" else 400
    return HTTPException(status_code=status, detail=code)


@app.get("/api/portfolio/var")
def portfolio_value_at_risk(account_id: str = "", period: str = "3y"):
    try:
        histories = load_fx_histories(local_store)
        return {**build_var(local_store, hub(), histories, account_id=account_id, period=period),
                "account_id": account_id, "period": period, "fx_histories": list(histories.values())}
    except (VarError, VarFxError) as exc:
        raise _var_http_error(exc) from exc


@app.put("/api/local/var-fx-history")
def put_var_fx_history(payload: dict[str, Any]):
    try:
        return {"snapshot": save_fx_history(local_store, payload)}
    except VarFxError as exc:
        raise _var_http_error(exc) from exc


@app.post("/api/portfolio/var/fx-refresh")
def post_var_fx_refresh(payload: dict[str, Any]):
    try:
        return {"snapshot": refresh_fx_history(local_store, hub(), payload)}
    except VarFxError as exc:
        raise _var_http_error(exc) from exc


@app.get("/api/portfolio/optimization")
def get_optimization(account_id: str = "", period: str = "3y", currency: str = ""):
    try:
        return optimization_universe(local_store, hub(), account_id=account_id, period=period, currency=currency)
    except OptimizationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/portfolio/optimization")
def calculate_optimization(payload: dict[str, Any]):
    try:
        return optimize_portfolio(local_store, hub(), payload)
    except OptimizationError as exc:
        status = 422 if str(exc) == "optimization_solver_failed" else 400
        raise HTTPException(status_code=status, detail=str(exc)) from exc


@app.get("/api/portfolio/heatmap")
def portfolio_heatmap(account_id: str = ""):
    try:
        return stock_heatmap(local_store, hub(), load_fx_histories(local_store), account_id=account_id)
    except ValueError as exc:
        if str(exc) == "heatmap_unknown_account":
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        raise


@app.get("/api/portfolio/correlation")
def correlation_matrix(period: str = "1y", account_id: str = ""):
    if period not in {"3m", "1y", "3y"}:
        raise HTTPException(status_code=422, detail="invalid_correlation_period")
    try:
        return portfolio_correlation(local_store, hub(), period=period, account_id=account_id)
    except ValueError as exc:
        if str(exc) == "unknown_account":
            raise HTTPException(status_code=400, detail="unknown_account") from exc
        raise


@app.post("/api/portfolio/dividend-calendar.pdf")
def dividend_calendar_pdf(payload: dict[str, Any]):
    try:
        content = build_dividend_summary_pdf(payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return Response(content=content, media_type="application/pdf", headers={"Content-Disposition": 'attachment; filename="dividend-summary.pdf"'})


@app.get("/api/portfolio/dividend-calendar")
def dividend_calendar(year: int | None = None, account_id: str = ""):
    try:
        return build_dividend_calendar(local_store, hub(), year=year, account_id=account_id)
    except ValueError as exc:
        if str(exc) in {"invalid_dividend_year", "unknown_dividend_account"}:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        raise


@app.get("/api/portfolio/xray")
def portfolio_xray(account_id: str = ""):
    try:
        return build_xray(local_store, account_id)
    except XrayError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/local/fund-holdings")
def get_fund_holdings(symbol: str, stock_market: str):
    try:
        fund = require_fund(local_store, symbol, stock_market)
        return {"snapshot": read_snapshot(local_store, fund.symbol, fund.stock_market)}
    except XrayError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.put("/api/local/fund-holdings")
def save_fund_holdings(payload: dict[str, Any]):
    try:
        return {"snapshot": save_manual_report(local_store, payload)}
    except XrayError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/portfolio/xray/refresh")
def refresh_xray_fund(payload: dict[str, Any]):
    try:
        fund = require_fund(local_store, payload.get("symbol"), payload.get("stock_market"))
        if fund.asset_class != "ETF":
            raise XrayError("xray_issuer_unsupported")
        saved_before = read_snapshot(local_store, fund.symbol, fund.stock_market)
        snapshot = hub().fund_holdings(fund.symbol, fund.stock_market)
        # A slower issuer fetch must not overwrite a report saved meanwhile.
        with local_store._sync_lock:
            require_fund(local_store, fund.symbol, fund.stock_market)
            if read_snapshot(local_store, fund.symbol, fund.stock_market) != saved_before:
                raise HTTPException(status_code=409, detail="xray_report_changed")
            local_store.set_preference(snapshot_key(fund.symbol, fund.stock_market), snapshot)
        return {"snapshot": snapshot}
    except XrayError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except ProviderError as exc:
        code = "xray_issuer_unsupported" if str(exc) == "xray_issuer_unsupported" else "xray_issuer_failed"
        raise HTTPException(status_code=400 if code == "xray_issuer_unsupported" else 502, detail=code) from exc
    except Exception as exc:
        if isinstance(exc, HTTPException):
            raise
        raise HTTPException(status_code=502, detail="xray_issuer_failed") from exc


@app.get("/api/assistant/portfolio-summary")
def assistant_portfolio_summary(
    symbol: str = "", stock_market: str = "", account_id: str = "",
    limit: Annotated[int, Query(ge=1, le=50)] = 25,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    """Compact current holdings and saved evidence, with explicit pagination."""
    payload = portfolio_payload(force_refresh=False, defer_enrichment=True)
    items = []
    for item in payload.get("items", []):
        holding = item.get("holding") or {}
        if symbol and str(holding.get("symbol") or "").upper() != symbol.strip().upper():
            continue
        if stock_market and str(holding.get("stock_market") or "").upper() != stock_market.strip().upper():
            continue
        if account_id and holding.get("account_id") != account_id:
            continue
        summary = {key: item.get(key) for key in ("market_cap", "industry", "exchange", "missing", "provider_status", "refresh_state", "price_ranges", "moving_averages", "volume")}
        summary["holding"] = holding
        for key in ("income_trend", "profit_trend", "dividend_trend", "profit_market_cap_trend"):
            summary[key] = {k: v for k, v in (item.get(key) or {}).items() if k != "series"}
        items.append(summary)
    selected = items[offset:offset + limit]
    return {
        "items": selected, "count": len(selected), "total_count": len(items),
        "next_offset": offset + len(selected) if offset + len(selected) < len(items) else None,
        "status": payload.get("status", {}), "refresh_pending": payload.get("refresh_pending", False),
        "note": "Amounts use each holding's stated currency. Never sum different currencies. Saved market evidence may be stale or pending; missing values are unknown.",
    }


@app.get("/api/assistant/market-quote")
def assistant_market_quote(symbol: Annotated[str, Query(min_length=1, max_length=80, pattern=r"^[A-Za-z0-9_^.=-]+$")]):
    symbol = symbol.upper()
    quote, status = hub().quote(symbol)
    return {"symbol": symbol, "quote": quote, "status": status, "requested_at": datetime.now(timezone.utc).isoformat(), "note": "Request time is not quote time. Use provider timestamps and status; when absent, freshness is unknown."}


@app.get("/api/assistant/stock-dividends")
def assistant_stock_dividends(symbol: Annotated[str, Query(min_length=1, max_length=80, pattern=r"^[A-Za-z0-9_^.=-]+$")]):
    symbol = symbol.upper()
    rows, status = hub().dividends(symbol)
    return {"symbol": symbol, "items": rows, "status": status, "note": "No records means unavailable history unless the provider explicitly establishes no dividends."}


@app.get("/api/assistant/portfolio-screen")
def assistant_portfolio_screen(query: str = "", account: str = "", account_id: str = "", assetClass: str = "", currency: str = "", sector: str = "", includeMissing: bool = True):
    criteria = {"query": query, "account": account, "assetClass": assetClass, "currency": currency, "sector": sector, "includeMissing": includeMissing}
    analyses = analyze_all()
    exact_id = account_id or (account if any(item.holding.account_id == account for item in analyses) else "")
    if exact_id:
        analyses = [item for item in analyses if item.holding.account_id == exact_id]
        criteria["account"] = ""
    matches = screen(analyses, criteria)
    return {"count": len(matches), "items": [to_dict(item) for item in matches], "note": "Filtered screening results are not complete account inventory. Missing-data rows are included unless explicitly excluded. Use portfolio-summary to establish all current holdings."}


@app.get("/api/assistant/pension-projection")
def assistant_pension_projection(person_id: str = "", retire_age: float = 67, monthly_salary: float = 0, current_savings: float = 0, monthly_deposit: float = 0, annual_return: float = 0):
    return local_store.simulate_pension({"person_id": person_id, "retire_age": retire_age, "monthly_salary": monthly_salary, "current_savings": current_savings, "monthly_deposit": monthly_deposit, "annual_return": annual_return})


@app.post("/api/screener")
def screener(criteria: dict[str, Any]):
    results = screen(analyze_all(), criteria or {})
    return {"count": len(results), "items": [to_dict(item) for item in results]}


@app.get("/api/finance-reports/{symbol}")
def finance_report(symbol: str, limit: int = 6):
    return _finance_report_payload(symbol, limit)


def _company_outlook_schedule_owner_can_write(owner_id):
    return any(user["id"] == owner_id and user["enabled"] and not user["must_change_password"]
        and user["role"] in {"Admin", "Operator"} for user in auth_store.list_users())


_HOLDING_OUTLOOK_US_MARKETS = {"", "MANUAL", "US", "NASDAQ", "NYSE", "AMEX", "NYSEARCA", "OTC"}
_HOLDING_OUTLOOK_NON_EQUITY = {"BOND", "ETF", "MUTUALFUND", "FUND", "MONEY_MARKET_FUND", "BOND_FUND",
                               "OPTION", "FUTURE", "DERIVATIVE", "STOCK_OPTION", "EMPLOYEE_STOCK_OPTION"}


def _holdings_outlook_sec_provider(market):
    # A bare US ticker can collide with a security listed on another exchange.
    return SecCompanyFactsProvider({}, hub().cache) if _stock_market_key(market) in _HOLDING_OUTLOOK_US_MARKETS else None


def _holdings_outlook_candidates():
    listings = {}
    for analysis in local_store.holdings():
        holding = analysis.holding
        if (not holding.quantity or holding.asset_class.upper() not in {"STOCK", "EQUITY", "RSU"}
                or holding.asset_sub_class.upper() in _HOLDING_OUTLOOK_NON_EQUITY):
            continue
        try:
            symbol = _safe_symbol(holding.symbol.strip().upper().removeprefix("GF_"))
        except HTTPException:
            continue
        market = _stock_market_key(holding.stock_market or analysis.exchange)
        listings[symbol, market] = {"symbol": symbol, "market": market}
    return list(listings.values())


def _holdings_outlook_annual_symbol(candidate):
    symbol, market = candidate["symbol"], candidate["market"]
    if market == "TASE":
        return symbol if symbol.endswith(".TA") else f"{symbol}.TA"
    if market in _HOLDING_OUTLOOK_US_MARKETS or re.search(r"\.[A-Z]+$", symbol):
        return symbol
    return ""


def _holdings_annual_forecast(candidate):
    ticker = _holdings_outlook_annual_symbol(candidate)
    if not ticker:
        return "unavailable", "annual_listing_unavailable"
    report = _finance_report_payload(ticker, 6)
    latest = report.get("latest") or {}
    period = _parse_query_date(latest.get("fiscal_date"))
    if not period:
        return "unavailable", "annual_reports_unavailable"
    if local_store.has_company_report_forecast_for_period(ticker, period.isoformat()):
        return "reused", ""
    filed = _parse_query_date(latest.get("filing_date"))
    if not filed or not period <= filed <= datetime.now(timezone.utc).date():
        return "unavailable", "annual_filing_date_unavailable"
    result = _company_outlook_payload(ticker, initial_report=report, new_period_only=True)
    if result.get("prediction_record"):
        return "scored", ""
    if result.get("prediction_not_saved_reason") == "annual_period_already_saved":
        return "reused", ""
    return "unavailable", "annual_comparison_unavailable"


def _holdings_report_outlook(candidate):
    try:
        annual_status, annual_reason = _holdings_annual_forecast(candidate)
    except Exception:
        logger.warning("Holdings annual outlook could not be refreshed for %s", candidate["symbol"])
        annual_status, annual_reason = "failed", "annual_analysis_failed"
    try:
        provider = _holdings_outlook_sec_provider(candidate["market"])
        quarterly = (refresh_holdings_recent_input(provider, candidate["symbol"], datetime.now(timezone.utc).date(), reports=True)
                     if provider else {"status": "unavailable", "reason": "quarterly_listing_unavailable"})
    except Exception:
        logger.warning("Holdings quarterly report could not be refreshed for %s", candidate["symbol"])
        quarterly = {"status": "failed", "reason": "quarterly_analysis_failed"}
    status = annual_status if quarterly["status"] == "scored" or annual_status == "failed" else quarterly["status"]
    return {"status": status, "reason": annual_reason or quarterly["reason"],
            "annual_status": annual_status, "quarter_status": quarterly["status"],
            "annual_reason": annual_reason, "quarter_reason": quarterly["reason"]}


def _holdings_news_outlook(candidate):
    provider = _holdings_outlook_sec_provider(candidate["market"])
    if provider is None:
        return {"status": "unavailable", "reason": "news_listing_unavailable"}
    return refresh_holdings_recent_input(provider, candidate["symbol"], datetime.now(timezone.utc).date(), reports=False)


@app.get("/api/company-outlook/holdings/recent-scores")
def holding_outlook_recent_scores():
    today = datetime.now(timezone.utc).date()
    cache = hub().cache
    scores = []
    for candidate in _holdings_outlook_candidates():
        if candidate["market"] not in _HOLDING_OUTLOOK_US_MARKETS:
            continue
        saved = holdings_recent_snapshot(cache, candidate["symbol"], today)
        if saved is None:
            continue
        score = saved["companies"][0]["score"]
        flags = saved["companies"][0].get("risk_items")
        scores.append({**candidate, "score": score, "date": saved["as_of"],
                       **({"risk_items": flags} if flags else {}),
                       "label": _score_band(score)[0] if score is not None else None})
    return scores


holdings_outlook_runs = HoldingsOutlookRuns(
    lambda: local_store, lambda: scheduler, _company_outlook_schedule_owner_can_write,
    _holdings_outlook_candidates, _holdings_report_outlook, _holdings_news_outlook,
    timezone_name=str(config.alerts.get("timezone") or "UTC"),
)
app.include_router(holdings_outlook_runs.router())


company_outlook_report_checks = CompanyOutlookReportChecks(
    lambda: local_store, lambda: scheduler, _company_outlook_schedule_owner_can_write,
    lambda *args, **kwargs: _evaluate_prediction(*args, **kwargs),
    timezone_name=str(config.alerts.get("timezone") or "UTC"),
)
app.include_router(company_outlook_report_checks.router())


def _review_outlook():
    outlook_monitor.periodic(local_store)


@app.get("/api/company-outlook/monitor")
def company_outlook_monitor(request: Request):
    headers = {"Cache-Control": "private, no-store", "Vary": "Accept-Encoding"}
    try:
        data = outlook_monitor.response_body(local_store)
    except (ValueError, OSError, TypeError, KeyError):
        return JSONResponse({"detail": "monitor_unavailable"}, status_code=503, headers=headers)
    if "gzip" in request.headers.get("accept-encoding", "").split(", "):
        data = gzip.compress(data, compresslevel=1)
        headers["Content-Encoding"] = "gzip"
    return Response(data, media_type="application/json", headers=headers)


@app.get("/api/company-outlook/predictions")
def company_outlook_predictions(symbol: str = ""):
    return local_store.company_report_history(symbol)


@app.delete("/api/company-outlook/predictions/{prediction_id}")
def delete_company_outlook_prediction(prediction_id: str):
    try:
        return local_store.delete_company_report_prediction(prediction_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/api/company-outlook/predictions/{prediction_id}/evaluate")
def evaluate_company_outlook_prediction(prediction_id: str):
    with company_outlook_report_checks.company_check():
        return _evaluate_company_outlook_predictions(prediction_id)


def _evaluate_company_outlook_predictions(prediction_id: str):
    predictions = local_store.list_company_report_predictions()
    prediction = next((item for item in predictions if item["id"] == prediction_id), None)
    if not prediction:
        raise HTTPException(status_code=404, detail="Prediction not found")
    report_cache = {}
    checked = []
    failed = []
    selected_error = None
    related = [prediction, *(item for item in predictions if item["id"] != prediction_id and item.get("symbol") == prediction["symbol"] and (item.get("actual_direction") == "pending" or (item.get("actual_direction") == "inconclusive" and (item.get("actual") or {}).get("retryable"))))]
    for other in related:
        try:
            # Reuse provider-cached reports, but compare every saved forecast
            # against its own baseline, cutoff and predicted direction.
            checked.append(_evaluate_prediction(other, report_cache))
        except Exception as exc:
            failed.append(other["id"])
            if other["id"] == prediction_id:
                selected_error = exc
    if not checked and selected_error:
        raise selected_error
    selected = next((item for item in checked if item["id"] == prediction_id), prediction)
    return {**selected, "checked_predictions": checked, "failed_prediction_ids": failed}


@app.get("/api/company-outlook/scorecard")
def company_outlook_scorecard():
    return local_store.company_report_scorecard()


@app.post("/api/company-outlook/backtests/batch")
def company_outlook_backtest_batch(payload: dict[str, Any] | None = None):
    try:
        return _company_outlook_backtest_batch(payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/company-outlook/{symbol}/backtest")
def company_outlook_backtest(symbol: str, payload: dict[str, Any] | None = None):
    try:
        return _company_outlook_backtest(symbol, payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/company-outlook/{symbol}")
def company_outlook(symbol: str, payload: dict[str, Any] | None = None):
    try:
        return _company_outlook_payload(symbol, payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/local/options")
def local_options():
    return {
        "account_types": ACCOUNT_TYPES,
        "fund_kinds": FUND_KINDS,
        "asset_classes": ASSET_CLASSES,
        "instrument_types": INSTRUMENT_TYPES,
        "option_types": OPTION_TYPES,
        "issuer_listing_statuses": ISSUER_LISTING_STATUSES,
    }


@app.post("/api/local/import/source")
def import_source():
    _, source_status, sync = external_holdings_synced()
    clear_portfolio_cache()
    return {**sync, "source": source_status.get("external_import", "not imported")}


_loan_accrual_day = None


def run_account_loan_payments():
    """Backend catch-up: one atomic local ledger posting per loan/due date."""
    global _loan_accrual_day
    from .account_loans import AccountLoans
    result = AccountLoans(local_store).process_due()
    active = any(account.get("loan_summary", {}).get("loan_count", 0) for account in local_store.list_accounts())
    calendar_changed = bool(active and _loan_accrual_day != result["as_of"])
    _loan_accrual_day = result["as_of"]
    if result["payments_posted"] or calendar_changed:
        clear_portfolio_cache()
    return {**result,"accrual_date_changed":calendar_changed}


def configure_account_loan_job():
    if scheduler is not None:
        scheduler.add_job(run_account_loan_payments, "interval", seconds=60,
                          id="account-loan-payments", replace_existing=True,
                          max_instances=1, coalesce=True)


def _loan_api(operation):
    from .account_loans import LoanError
    try:
        return operation()
    except LoanError as exc:
        raise HTTPException(status_code=exc.status_code, detail={"code":exc.code}) from exc


@app.get("/api/local/loans")
def list_account_loans(account_id: str = ""):
    from .account_loans import AccountLoans
    return _loan_api(lambda: {**AccountLoans(local_store).list(account_id or None),
                             "accounts":local_store.list_accounts()})


@app.get("/api/local/loans/{loan_id}")
def get_account_loan(loan_id: str):
    from .account_loans import AccountLoans
    return _loan_api(lambda: AccountLoans(local_store).get(loan_id))


@app.post("/api/local/loans")
def create_account_loan(payload: dict[str, Any], request: Request):
    from .account_loans import AccountLoans
    result = _loan_api(lambda: AccountLoans(local_store,actor=request.state.auth_user).create(payload))
    clear_portfolio_cache()
    return result


@app.put("/api/local/loans/{loan_id}")
def update_account_loan(loan_id: str, payload: dict[str, Any], request: Request):
    from .account_loans import AccountLoans
    result = _loan_api(lambda: AccountLoans(local_store,actor=request.state.auth_user).update(loan_id,payload))
    clear_portfolio_cache()
    return result


@app.post("/api/local/loans/{loan_id}/payments")
def record_account_loan_payment(loan_id: str, payload: dict[str, Any], request: Request):
    from .account_loans import AccountLoans
    result = _loan_api(lambda: AccountLoans(local_store,actor=request.state.auth_user).pay(loan_id,payload))
    clear_portfolio_cache()
    return result


@app.post("/api/local/loans/{loan_id}/balance-corrections")
def correct_account_loan_balance(loan_id: str, payload: dict[str, Any], request: Request):
    from .account_loans import AccountLoans
    result = _loan_api(lambda: AccountLoans(local_store,actor=request.state.auth_user).correct_balance(loan_id,payload))
    clear_portfolio_cache()
    return result


@app.post("/api/local/loans/{loan_id}/archive")
def archive_account_loan(loan_id: str, payload: dict[str, Any], request: Request):
    from .account_loans import AccountLoans
    result = _loan_api(lambda: AccountLoans(local_store,actor=request.state.auth_user).archive(loan_id,payload))
    clear_portfolio_cache()
    return result


@app.get("/api/local/accounts")
def list_local_accounts():
    return {"items": local_store.list_accounts(), "status": local_store.status()}


@app.get("/api/local/accounts/{account_id}/cash-balance")
def get_account_cash_balance(account_id: str):
    try:
        return local_store.account_cash_balance(account_id)
    except CashBalanceError as exc:
        raise HTTPException(status_code=exc.status_code, detail={"reason": exc.reason, "recovery": exc.recovery}) from exc


@app.get("/api/local/accounts/{account_id}/cash-updates")
def get_account_cash_updates(account_id: str):
    try:
        return {"items": local_store.list_account_cash_updates(account_id)}
    except CashBalanceError as exc:
        raise HTTPException(status_code=exc.status_code, detail={"reason": exc.reason, "recovery": exc.recovery}) from exc


@app.put("/api/local/accounts/{account_id}/cash-updates/{transaction_id}/note")
def update_account_cash_note(account_id: str, transaction_id: str, payload: dict[str, Any]):
    try:
        return local_store.update_account_cash_note(account_id, transaction_id, payload or {})
    except CashBalanceError as exc:
        raise HTTPException(status_code=exc.status_code, detail={"reason": exc.reason, "recovery": exc.recovery}) from exc


@app.post("/api/local/accounts/{account_id}/cash-balance")
def update_account_cash_balance(account_id: str, payload: dict[str, Any]):
    try:
        result = local_store.update_account_cash(account_id, payload or {})
        if result["adjusted"]:
            clear_portfolio_cache()
        return result
    except CashBalanceError as exc:
        raise HTTPException(status_code=exc.status_code, detail={"reason": exc.reason, "recovery": exc.recovery}) from exc


@app.put("/api/local/accounts/{account_id}/cash-updates/{transaction_id}/classification")
def classify_account_cash_update(account_id: str, transaction_id: str, payload: dict[str, Any]):
    try:
        result = local_store.classify_cash_update(account_id, transaction_id, payload or {})
        clear_portfolio_cache()
        return result
    except CashBalanceError as exc:
        raise HTTPException(status_code=exc.status_code, detail={"reason": exc.reason, "recovery": exc.recovery}) from exc


@app.get("/api/local/brokers")
def list_brokers():
    return {"items": local_store.list_brokers()}


@app.post("/api/local/brokers")
def save_broker(payload: dict[str, Any]):
    try:
        result = local_store.save_broker(payload or {})
        clear_portfolio_cache()
        return result
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.delete("/api/local/brokers/{broker_id}")
def delete_broker(broker_id: str):
    try:
        deleted = local_store.delete_broker(broker_id)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if not deleted:
        raise HTTPException(status_code=404, detail="Broker not found")
    clear_portfolio_cache()
    return {"deleted": True}


@app.get("/api/local/family-members")
def list_family_members():
    return {"items": local_store.list_family_members()}


@app.post("/api/local/family-members")
def save_family_member(payload: dict[str, Any]):
    try:
        return local_store.save_family_member(payload or {})
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.delete("/api/local/family-members/{member_id}")
def delete_family_member(member_id: str):
    try:
        deleted = local_store.delete_family_member(member_id)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if not deleted:
        raise HTTPException(status_code=404, detail="Family member not found")
    return {"deleted": True}


@app.post("/api/local/accounts")
def save_local_account(payload: dict[str, Any]):
    try:
        result = local_store.save_account(payload or {})
        clear_portfolio_cache()
        return result
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.delete("/api/local/accounts/{account_id}")
def delete_local_account(account_id: str):
    try:
        deleted = local_store.delete_account(account_id)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if not deleted:
        raise HTTPException(status_code=404, detail="Account not found")
    clear_portfolio_cache()
    return {"deleted": True}


@app.get("/api/local/securities")
def list_local_securities():
    return {"items": local_store.list_transactions()}


@app.get("/api/rsu-esop-contacts/{transaction_id}")
def get_local_esop_contact(transaction_id: str):
    try:
        return local_store.get_esop_contact(transaction_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.put("/api/rsu-esop-contacts/{transaction_id}")
def save_local_esop_contact(transaction_id: str, payload: dict[str, Any]):
    try:
        return local_store.save_esop_contact(transaction_id, payload)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


def _journal_http_error(exc):
    code = str(exc)
    status = 409 if code == "journal_conflict" else 404 if code in {"journal_not_found", "journal_transaction_not_found"} else 400
    return HTTPException(status_code=status, detail=code)


@app.get("/api/local/trading-journal")
def get_trading_journal(account_id: str = "", action: str = "", review_status: str = "", query: str = ""):
    try:
        return journal_payload(local_store, account_id=account_id, action=action, review_status=review_status, query=query)
    except JournalError as exc:
        raise _journal_http_error(exc) from exc


@app.put("/api/local/trading-journal")
def put_trading_journal(payload: dict[str, Any], request: Request):
    try:
        return {"entry": save_reason(local_store, payload, actor=request.state.auth_user)}
    except JournalError as exc:
        raise _journal_http_error(exc) from exc


@app.post("/api/local/trading-journal/{entry_id}/reviews")
def post_trading_journal_review(entry_id: str, payload: dict[str, Any], request: Request):
    try:
        return {"entry": add_review(local_store, entry_id, payload, actor=request.state.auth_user)}
    except JournalError as exc:
        raise _journal_http_error(exc) from exc


@app.get("/api/local/trade-history")
def local_trade_history(
    account_id: str = "", account_type: str = "", location: str = "",
    person_id: str = "", person_name: str = "", status: str = "all",
    query: str = "", as_of_date: str = "", view: Literal["full", "positions"] = "full",
):
    as_of = _parse_query_date(as_of_date) if as_of_date else date.today()
    if as_of is None:
        raise HTTPException(status_code=400, detail="Invalid as-of date. Use dd/mm/yyyy.")
    try:
        report = local_store.trade_history({
            "account_id": account_id, "account_type": account_type, "location": location,
            "person_id": person_id, "person_name": person_name, "status": status, "query": query,
        }, as_of_date=as_of)
        search = query.strip().casefold()
        if search:
            report["items"] = [item for item in report.get("items", []) if any(
                search in str(item.get(key) or "").casefold()
                for key in ("symbol", "name", "account_label", "stock_market")
            )]
            report["unallocated_transactions"] = [item for item in report.get("unallocated_transactions", []) if any(
                search in str(item.get(key) or "").casefold() for key in ("symbol", "stock_market")
            )]
        if view == "positions":
            fields = ("account_id", "symbol", "name", "stock_market", "security_id", "asset_class", "currency",
                      "status", "side", "quantity_remaining", "market_value", "valuation_date", "valuation_age_days", "issues")
            report["items"] = [{key: row[key] for key in fields} for row in report["items"]]
        return report
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/local/securities")
def add_local_security(payload: dict[str, Any]):
    payload = payload or {}
    symbol = str(payload.get("symbol") or "").strip()
    stock_market = str(payload.get("stock_market") or "").strip()
    allow_manual = bool(payload.get("allow_manual"))
    security_id = str(payload.get("security_id") or "").strip()
    known_manual = bool(security_id and local_store.manual_security_by_id(security_id)) or local_store.manual_security_exists(symbol, stock_market)
    if symbol and stock_market and not security_id:
        payload["stock_market"], _status = _resolve_supported_stock_market(symbol, stock_market, allow_manual, known_manual)
    try:
        result = local_store.add_transaction(payload)
        clear_portfolio_cache()
        return result
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.put("/api/local/securities/{transaction_id}")
def update_local_security(transaction_id: str, payload: dict[str, Any]):
    payload = payload or {}
    symbol = str(payload.get("symbol") or "").strip()
    stock_market = str(payload.get("stock_market") or "").strip()
    allow_manual = bool(payload.get("allow_manual"))
    security_id = str(payload.get("security_id") or "").strip()
    known_manual = bool(security_id and local_store.manual_security_by_id(security_id)) or local_store.manual_security_exists(symbol, stock_market)
    if symbol and stock_market and not security_id:
        payload["stock_market"], _status = _resolve_supported_stock_market(symbol, stock_market, allow_manual, known_manual)
    try:
        result = local_store.update_transaction(transaction_id, payload)
        clear_portfolio_cache()
        return result
    except ValueError as exc:
        message = str(exc)
        if "not found" in message.lower():
            raise HTTPException(status_code=404, detail=message) from exc
        raise HTTPException(status_code=400, detail=message) from exc


@app.get("/api/local/manual-securities")
def list_manual_securities():
    return {"items": local_store.list_manual_securities()}


@app.get("/api/security/instrument-reference")
def get_instrument_reference(
    symbol: Annotated[str, Query(min_length=1, max_length=40)],
    stock_market: Annotated[str, Query(max_length=40)] = "",
    instrument_type: Annotated[str, Query(max_length=32)] = "STOCK",
):
    try:
        return {"reference": lookup_instrument(hub(), symbol, stock_market, instrument_type)}
    except (ResearchFailure, OSError):
        return {"reference": {}, "unavailable": True}


@app.get("/api/local/security-industry-overrides")
def list_security_industry_overrides():
    return {
        "items": local_store.list_security_industry_overrides(),
        "industries": list(INDUSTRY_CATALOG),
    }


@app.get("/api/local/security-exposure-profiles")
def list_security_exposure_profiles():
    return {"items": local_store.list_security_exposure_profiles()}


@app.put("/api/local/security-exposure-profiles")
def save_security_exposure_profile(payload: dict[str, Any]):
    try:
        result = local_store.save_security_exposure_profile(payload or {})
        clear_portfolio_cache()
        return result
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.delete("/api/local/security-exposure-profiles/{symbol}")
def delete_security_exposure_profile(symbol: str, stock_market: str = ""):
    try:
        deleted = local_store.delete_security_exposure_profile(symbol, stock_market)
        clear_portfolio_cache()
        return {"deleted": deleted}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.put("/api/local/security-industry-overrides")
def save_security_industry_override(payload: dict[str, Any]):
    industry = str((payload or {}).get("industry") or "").strip()
    if industry not in INDUSTRY_CATALOG:
        raise HTTPException(status_code=400, detail="Choose an industry from the supported list")
    try:
        result = local_store.save_security_industry_override({**(payload or {}), "industry": industry})
        clear_portfolio_cache()
        return result
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.delete("/api/local/security-industry-overrides/{symbol}")
def delete_security_industry_override(symbol: str, stock_market: str = ""):
    try:
        deleted = local_store.delete_security_industry_override(symbol, stock_market)
        clear_portfolio_cache()
        return {"deleted": deleted}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/local/manual-securities")
def save_manual_security(payload: dict[str, Any]):
    currency = str((payload or {}).get("currency") or "").upper().strip()
    if currency not in SUPPORTED_MANAGEMENT_CURRENCIES:
        raise HTTPException(status_code=400, detail="Security currency must be ILS, USD, or EUR")
    instrument_type = str((payload or {}).get("instrument_type") or "").upper().strip()
    if instrument_type == "RSU":
        raise HTTPException(
            status_code=400,
            detail="RSU is a grant type, not a security type. Define the security as Stock and record the account transaction as RSU.",
        )
    try:
        result = local_store.save_manual_security({**(payload or {}), "currency": currency})
        clear_portfolio_cache()
        return result
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.delete("/api/local/manual-securities/{security_id}")
def delete_manual_security(security_id: str):
    try:
        if not local_store.delete_manual_security(security_id):
            raise HTTPException(status_code=404, detail="Manual instrument not found")
        clear_portfolio_cache()
        return {"deleted": True}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/local/employee-option-grants")
def list_employee_option_grants():
    return {"items": local_store.list_employee_option_grants()}


@app.post("/api/local/employee-option-grants")
def save_employee_option_grant(payload: dict[str, Any]):
    try:
        result = local_store.save_employee_option_grant(payload or {})
        clear_portfolio_cache()
        return result
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.put("/api/local/employee-option-grants/{security_id}")
def update_employee_option_grant(security_id: str, payload: dict[str, Any]):
    try:
        result = local_store.save_employee_option_grant({**(payload or {}), "security_id": security_id})
        clear_portfolio_cache()
        return result
    except ValueError as exc:
        message = str(exc)
        if "not found" in message.lower():
            raise HTTPException(status_code=404, detail=message) from exc
        raise HTTPException(status_code=400, detail=message) from exc


@app.delete("/api/local/employee-option-grants/{security_id}")
def delete_employee_option_grant(security_id: str):
    try:
        if not local_store.delete_employee_option_grant(security_id):
            raise HTTPException(status_code=404, detail="Employee option grant not found")
        clear_portfolio_cache()
        return {"deleted": True}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/local/equity-transitions")
def list_equity_transitions():
    return {"items": local_store.list_equity_transitions()}


@app.post("/api/local/manual-securities/{security_id}/link-listing")
def link_employee_option_listing(security_id: str, payload: dict[str, Any]):
    payload = payload or {}
    symbol = str(payload.get("public_symbol") or "").strip()
    market = str(payload.get("public_market") or "").strip()
    if symbol and market:
        payload["public_market"], _status = _resolve_supported_stock_market(
            symbol,
            market,
            bool(payload.get("allow_manual")),
            False,
        )
    try:
        result = local_store.link_employee_option_listing(security_id, payload)
        clear_portfolio_cache()
        return result
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/local/manual-securities/{security_id}/exercise")
def exercise_employee_option(security_id: str, payload: dict[str, Any]):
    try:
        result = local_store.exercise_employee_option(security_id, payload or {})
        clear_portfolio_cache()
        return result
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.delete("/api/local/securities/{transaction_id}")
def delete_local_security(transaction_id: str):
    try:
        if not local_store.delete_transaction(transaction_id):
            raise HTTPException(status_code=404, detail="Security transaction not found")
        clear_portfolio_cache()
        return {"deleted": True}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/local/events")
def list_local_events():
    return {"items": local_store.list_events(), "dividends": dividend_status()}


@app.post("/api/local/events/dividends/run")
def run_dividend_events():
    try:
        result = process_portfolio_dividends(force_refresh=True)
        return {**result, "items": local_store.list_events()}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/local/prices")
def list_local_prices():
    return {"items": local_store.list_prices()}


def _us_bond_identifier(security: dict[str, Any]) -> tuple[str, str] | None:
    """Recognize registered US fixed-income identifiers without stock lookup."""
    if str(security.get("asset_class") or "").upper() != "BOND" and str(security.get("asset_sub_class") or "").upper() != "BOND":
        return None
    location = re.sub(r"[\W_]+", "", str(security.get("location") or "").casefold())
    market = str(security.get("stock_market") or "").upper()
    us_listing = location in {"us", "usa", "unitedstates", "unitedstatesofamerica", "ארהב", "ארצותהברית"} or market in {"US", "USA", "NASDAQ", "NYSE", "NYSEARCA", "AMEX", "TREASURY"}
    us_listing = us_listing or market in {"MANUAL", "BOND"} and str(security.get("currency") or "").upper() == "USD"
    for field in ("symbol", "secondary_symbol"):
        try:
            identifier, kind = normalize_identifier(str(security.get(field) or ""), "auto", "bond")
        except ValueError:
            continue
        if kind == "isin" and identifier.startswith("US") or kind == "cusip" and us_listing:
            return identifier, kind
    return None


def _bond_market_data(security: dict[str, Any], *, cache_only: bool = False, date_from: str = "", date_to: str = "", refresh: bool = False) -> dict[str, Any] | None:
    """Keep provider-native bond evidence separate from portfolio price units."""
    identified = _us_bond_identifier(security)
    if not identified:
        return None
    identifier, identifier_type = identified
    cache = getattr(hub(), "cache", None)
    if cache is None:
        return None
    lookup = SecurityMarketData(config.market_data, cache)
    if not cache_only:
        result = lookup.fetch(identifier, "bond", identifier_type, date_from=date_from, date_to=date_to, refresh=refresh)
        # Retain exact coverage/error evidence separately from successful quote
        # history. A transient failure never erases the last confirmed prices.
        cache.set_security_snapshot("security_lookup", identifier, "security-coverage-v1:bond", result)
        return result
    saved = cache.get_security_snapshot("security_lookup", identifier, SNAPSHOT_VERSION + ":latest:bond")
    if not isinstance(saved, dict) or saved.get("schema_version") != SNAPSHOT_VERSION:
        saved = lookup.fetch(identifier, "bond", identifier_type, cache_only=True)
    if not saved.get("provider") or not saved.get("security"):
        return None
    result = deepcopy(saved)
    try:
        fresh = (datetime.now(timezone.utc) - datetime.fromisoformat(result["retrieved_at"])).total_seconds() < lookup.ttl_seconds
    except (ValueError, TypeError, KeyError):
        fresh = False
    result.update(provider_requests=0, cache_status="fresh" if fresh else "stale", portfolio_updated=False)
    if not fresh:
        result["status"] = "stale"
    quote = result.get("quote")
    if quote and date.fromisoformat(quote["price_date"]) < date.today() - timedelta(days=7):
        result["quote_status"] = "stale"
    from .security_market_data import apply_maturity_guard
    return apply_maturity_guard(result)


def _us_fund_lookup(security):
    """Exact EODHD fund discovery when that provider is configured."""
    from .local_portfolio import _location_key
    asset = str(security.get("asset_class") or "").upper()
    if asset not in {"ETF", "MUTUALFUND", "FUND"} or _location_key(security.get("location", "")) != "usa":
        return None
    settings = (config.market_data.get("security_lookup") or {}).get("eodhd") or {}
    if settings.get("enabled", True) is False or not settings.get("api_key"):
        return None
    kind = "etf" if asset == "ETF" else "fund"
    matches = []
    for field in ("secondary_symbol", "symbol"):
        try:
            identifier, identifier_type = normalize_identifier(str(security.get(field) or ""), "auto", kind)
        except ValueError:
            continue
        if identifier_type == "isin" and identifier.startswith("US") or identifier_type == "ticker" and re.fullmatch(r"[A-Z][A-Z0-9.\-]{0,39}", identifier):
            matches.append((identifier, identifier_type, kind))
    return next((item for item in matches if item[1] == "isin"), matches[0] if matches else None)


def _us_fund_market_data(security, *, cache_only=False, refresh=False):
    identified = _us_fund_lookup(security)
    cache = getattr(hub(), "cache", None)
    if not identified or cache is None:
        return None
    identifier, identifier_type, kind = identified
    result = SecurityMarketData(config.market_data, cache).fetch(identifier, kind, identifier_type, cache_only=cache_only, refresh=refresh)
    if not cache_only:
        cache.set_security_snapshot("security_lookup", identifier, "security-coverage-v1:" + kind, result)
    return result


def _israeli_fund_identifier(security):
    if str(security.get("asset_class") or "").upper() not in {"MUTUALFUND", "FUND"}:
        return None
    if str(security.get("currency") or "").upper() != "ILS" or normalize_price(100, security.get("location", ""), "EQUITY") != 1:
        return None
    for field in ("symbol", "secondary_symbol"):
        value = str(security.get(field) or "").strip()
        if re.fullmatch(r"\d{5,8}", value) and int(value) > 0:
            return str(int(value))
    return None


def _israeli_fund_data(identifier, *, cache_only=False, date_from="", date_to="", refresh=False):
    from .israeli_fund_provider import MayaFundProvider
    from .us_market_providers import RequestBudget
    from .security_market_data import lookup_range
    start, end = lookup_range(date_from, date_to)
    cache = getattr(hub(), "cache", None)
    if cache is None:
        return None
    key = "maya-fund-v1:" + start.isoformat() + ":" + end.isoformat()
    saved = cache.get_security_snapshot("security_lookup", identifier, "maya-fund-v1:latest" if cache_only else key)
    if saved:
        try:
            fresh = (datetime.now(timezone.utc) - datetime.fromisoformat(saved["retrieved_at"])).total_seconds() < 86400
        except (ValueError, TypeError, KeyError):
            fresh = False
        if cache_only or fresh and not refresh:
            return {**deepcopy(saved), "cache_status": "fresh" if fresh else "stale", "provider_requests": 0,
                    **({"status": "stale"} if not fresh else {})}
    if cache_only:
        return None
    result = MayaFundProvider().fetch(identifier, start, end, RequestBudget())
    result["cache_status"] = "fetched"
    cache.set_security_snapshot("security_lookup", identifier, key, result)
    cache.set_security_snapshot("security_lookup", identifier, "maya-fund-v1:latest", result)
    return result


@app.get("/api/security/israeli-fund")
def israeli_fund_data(fund_id: str, date_from: str = "", date_to: str = "", refresh: bool = False):
    from .us_market_providers import ProviderFailure
    if not re.fullmatch(r"\d{5,8}", fund_id) or int(fund_id) <= 0:
        raise HTTPException(422, "Use an exact Israeli fund number")
    try:
        return _israeli_fund_data(str(int(fund_id)), date_from=date_from, date_to=date_to, refresh=refresh) or {"status": "unavailable"}
    except ProviderFailure as exc:
        return {"status": "unavailable", "code": exc.code, "items": [], "portfolio_updated": False}
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from None


@app.get("/api/security/technical")
def security_technical(symbol: str, stock_market: str = "US", side: Literal["above", "below"] = "above",
                       summary: bool = False):
    result = analyze_technical(hub(), _safe_symbol(symbol), stock_market, side, summary=summary)
    for horizon in result.get("study", {}).get("horizons", []):
        horizon["prediction_count"] = len(horizon.pop("predictions"))
    return result


@app.post("/api/security/technical/archive")
def save_technical_replay(symbol: str, snapshot: str, stock_market: str = "US",
                          side: Literal["above", "below"] = "above"):
    result = analyze_technical(hub(), _safe_symbol(symbol), stock_market, side)
    if not result.get("snapshot") or snapshot != result["snapshot"]:
        raise HTTPException(409, "Technical history changed. Reload the study.")
    provenance = {k: result[k] for k in ("symbol", "stock_market", "currency", "source", "as_of", "side")}
    provenance.update(basis="provider_ohlc_price_only", calendar="XNYS", timezone="America/New_York")
    try:
        return archive_technical_study(result["study"], provenance)
    except (OSError, ValueError):
        raise HTTPException(503, "Replay could not be saved") from None


def _chart_coverage(rows: list[Ohlcv], start: date, end: date) -> dict[str, Any]:
    days = sorted(row.date for row in rows if start <= row.date <= end)
    return {
        "first": days[0].isoformat() if days else None,
        "last": days[-1].isoformat() if days else None,
        "count": len(days),
        "limited": not price_dates_cover(days, start, end),
    }


@app.get("/api/security/history")
def security_history(symbol: str, stock_market: str = "", period: str = "1y", date_from: str = "", level_periods: str = ""):
    to_date = date.today()
    from_date = _parse_query_date(date_from) or chart_period_start(period, to_date)
    from_date = min(to_date, max(chart_period_start("max", to_date), from_date))
    periods = dict.fromkeys(item.strip().lower() for item in level_periods.split(","))
    level_starts = {item: chart_period_start(item, to_date) for item in periods if item in PERIODS}
    requested_start = min([from_date, *level_starts.values()])
    # Prior breakout thresholds start one year before the previous session.
    # Leave a week for the prior session and a week for cache edge tolerance.
    fetch_from_date = min(requested_start, to_date - timedelta(days=PERIODS["1y"] + 14))
    # Look farther back in already saved data for the prior 20 candles. Do
    # not expand the provider request, signal inputs or required coverage.
    saved_start = min(fetch_from_date, max(chart_period_start("max", to_date), from_date - timedelta(days=45)))
    local_rows = local_store.price_history(symbol, stock_market, max(HISTORY_START_DATE, saved_start), to_date)
    local_prices = [_local_price_ohlcv(row) for row in local_rows]

    def history(source, market_prices=(), status=None):
        by_date = {row.date: row for row in market_prices if saved_start <= row.date <= to_date}
        by_date.update({row.date: row for row in local_prices})
        chart_rows = [by_date[day] for day in sorted(by_date)]
        merged = [row for row in chart_rows if row.date >= fetch_from_date]
        visible = [row for row in merged if row.date >= from_date]
        result = _security_history_response(symbol, stock_market, period, source, visible, merged, status,
                                            overlay_prices=chart_rows)
        result["coverage"] = _chart_coverage(visible, from_date, to_date)
        result["level_coverage"] = {key: _chart_coverage(merged, start, to_date) for key, start in level_starts.items()}
        return result

    security = local_store.manual_security(symbol, stock_market) if hasattr(local_store, "manual_security") else None
    known_manual = bool(security) or (
        local_store.manual_security_exists(symbol, stock_market)
        if hasattr(local_store, "manual_security_exists")
        else False
    )
    primary_symbol = str((security or {}).get("symbol") or symbol).strip()
    secondary_symbol = str((security or {}).get("secondary_symbol") or "").strip()
    if security and _us_bond_identifier(security):
        reference = _bond_market_data(security, date_from=max(HISTORY_START_DATE, from_date).isoformat(), date_to=to_date.isoformat())
        if reference and reference.get("provider") and reference.get("security") and reference.get("status") in {"ok", "partial"}:
            clear_portfolio_cache()
        response = history("manual" if known_manual else "local")
        if reference:
            response["market_data"] = reference
        return response
    if known_manual and not secondary_symbol:
        return history("manual")
    market_hub = hub()
    price_context = {
        "secondary_symbol": secondary_symbol,
        "stock_market": (security or {}).get("stock_market") or stock_market,
    }
    if isinstance(market_hub, MarketDataHub):
        price_context["chart_start"] = from_date
        if saved_start < fetch_from_date:
            price_context["overlay_start"] = saved_start
    cached_reader = getattr(market_hub, "cached_prices", None)
    saved_prices, saved_status = (
        cached_reader(primary_symbol, fetch_from_date, to_date, **price_context) if cached_reader else ([], {})
    )
    # When a full year is requested, make sure a cache beginning exactly
    # at the visible edge cannot exclude the previous session's lookback.
    coverage_start = fetch_from_date if requested_start <= chart_period_start("1y", to_date) else requested_start
    if (not _chart_coverage(saved_prices, coverage_start, to_date)["limited"]
            and any(row.date >= from_date for row in saved_prices)):
        return history("merged" if local_prices else "cached", saved_prices, saved_status)

    # A cached year is insufficient for a five-year chart or overlay. Ask
    # for one coherent series, keeping the saved series on a failed extension.
    prices, status = market_hub.prices(primary_symbol, fetch_from_date, to_date, **price_context)
    comparable = [row for row in saved_prices if row.date >= fetch_from_date]
    refreshed = [row for row in prices if row.date >= fetch_from_date]
    if comparable and chart_price_score(comparable, from_date, to_date) > chart_price_score(refreshed, from_date, to_date):
        return history("merged" if local_prices else "cached", saved_prices, status)
    return history("merged" if prices else "local", prices, status)


@app.post("/api/local/prices")
def save_local_price(payload: dict[str, Any]):
    try:
        result = local_store.save_price(payload or {})
        clear_portfolio_cache()
        return result
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.delete("/api/local/prices/{price_id}")
def delete_local_price(price_id: str):
    if not local_store.delete_price(price_id):
        raise HTTPException(status_code=404, detail="Price not found")
    clear_portfolio_cache()
    return {"deleted": True}


app.include_router(price_router(lambda: local_store, lambda: hub(), lambda: clear_portfolio_cache(), HISTORY_START_DATE))
app.include_router(security_market_router(lambda: SecurityMarketData(config.market_data, hub().cache), lambda: clear_portfolio_cache()))


def _enrichment_name_missing(holding: dict[str, Any]) -> bool:
    """Identifier-only registration labels do not establish a sourced name."""
    from .security_identifiers import valid_cusip, valid_isin
    name = str(holding.get("name") or "").strip().upper()
    symbol = str(holding.get("symbol") or "").strip().upper()
    if not name or name == symbol:
        return True
    if not any(str(holding.get(field) or "").upper() == "BOND" for field in ("asset_class", "asset_sub_class")):
        return False
    secondary = str(holding.get("secondary_symbol") or "").strip().upper()
    return ((valid_cusip(symbol) and name == "US_" + symbol)
            or (name == secondary and (valid_cusip(secondary) or valid_isin(secondary))))


def _enrichment_missing_fields(item: dict[str, Any]) -> list[str]:
    holding = item.get("holding") or {}
    missing = set(item.get("missing") or [])
    asset = "BOND" if str(holding.get("asset_sub_class") or "").upper() == "BOND" else str(holding.get("asset_class") or "").upper()
    asset = "FUND" if asset == "MUTUALFUND" else asset
    fields = []
    if "price history" in missing or not any(
        isinstance(values, dict) and values.get("current") is not None
        and (observed_day := _parse_query_date(values.get("current_date"))) is not None
        and date.today() - timedelta(days=7) <= observed_day <= date.today()
        for values in (item.get("price_ranges") or {}).values()
    ):
        fields.append("prices")
    if not holding.get("industry") or _enrichment_name_missing(holding):
        fields.append("profile")
    if asset == "EQUITY" and missing & {"income", "profit", "profit/market cap"}:
        fields.append("fundamentals")
    if asset in {"EQUITY", "ETF", "FUND"} and "dividend" in missing:
        fields.append("dividends")
    if asset in {"BOND", "ETF", "FUND"} and fields:
        fields.append("reference")
    return fields


def _credit_rating_inventory():
    """Current public stock/bond identities, including registered unheld items."""
    from urllib.parse import urlsplit
    records = {}
    # Stock/bond registration and recorded holdings are the source of identity.
    # Cached profiles can fill a ticker-only name; this path never calls APIs.
    candidates = list(local_store.list_manual_securities())
    recorded = [to_dict(item.holding) for item in local_store.holdings(include_closed=True)]
    open_keys = {enrichment_security_key(holding) for holding in recorded
                 if (quantity := _number_or_none(holding.get("quantity"))) is not None and quantity != 0}
    candidates.extend(recorded)
    for holding in candidates:
        asset = str(holding.get("asset_class") or "").upper()
        instrument = str(holding.get("asset_sub_class") or holding.get("instrument_type") or "").upper()
        market = str(holding.get("stock_market") or "").upper()
        kinds = {str(holding.get(field) or "").upper() for field in ("asset_sub_class", "instrument_type")}
        if market == "PRIVATE" or asset not in {"EQUITY", "STOCK", "RSU", "BOND", "FIXED_INCOME"} or kinds & {"OPTION", "FUTURE", "STOCK_OPTION", "EMPLOYEE_STOCK_OPTION", "ETF", "FUND", "MUTUALFUND", "MUTUAL_FUND"}:
            continue
        if not holding.get("symbol") or not market or not holding.get("currency"):
            continue
        candidate = {name: deepcopy(holding.get(name)) for name in
                     ("symbol", "secondary_symbol", "stock_market", "currency", "location", "name", "asset_class", "asset_sub_class")}
        candidate["asset_sub_class"] = instrument or ("BOND" if asset == "FIXED_INCOME" else "")
        candidate["security_key"] = enrichment_security_key(candidate)
        candidate["has_open_position"] = candidate["security_key"] in open_keys
        cached = hub().cached_profile(candidate["symbol"], stock_market=market,
                    secondary_symbol=candidate.get("secondary_symbol") or "") if hasattr(hub(), "cached_profile") else {}
        if cached.get("name") and _enrichment_name_missing(candidate):
            candidate["name"] = cached["name"]
        if cached.get("website"):
            candidate["website"] = cached["website"]
            website_host = urlsplit(str(cached["website"])).hostname
            if website_host:
                candidate["verified_issuer_domains"] = [website_host.removeprefix("www.").lower()]
        candidate["issuer_country"] = cached.get("country") or ""
        if not {asset, instrument} & {"BOND", "FIXED_INCOME"}:
            # A manual display label is not the legal issuer. Use the profile
            # bound by the normal provider to this exact listing when present.
            candidate["issuer_name"] = cached.get("name") or candidate.get("name") or ""
            candidate["issuer_identity_verified"] = bool(cached.get("name") and
                str(cached["name"]).strip().upper() != str(candidate["symbol"]).strip().upper())
        else:
            reference = _bond_market_data(candidate, cache_only=True) or {}
            candidate["issuer_name"] = (reference.get("security") or {}).get("issuer") or ""
            identity = reference.get("security") or {}
            try:
                source_host = urlsplit(str(reference.get("source_url") or "")).hostname or ""
            except ValueError:
                source_host = ""
            exact_identifier = str(identity.get("identifier") or "").upper() in {
                str(candidate.get(field) or "").upper() for field in ("symbol", "secondary_symbol") if candidate.get(field)}
            treasury_issuer = (reference.get("provider") == "treasury_direct" and
                source_host in {"treasurydirect.gov", "www.treasurydirect.gov"} and
                candidate["issuer_name"] == "United States Department of the Treasury")
            explicit_profile_issuer = (reference.get("provider") in {"finnhub", "eodhd"} and
                identity.get("issuer_origin") == "provider_profile" and bool(source_host))
            candidate["issuer_identity_verified"] = bool(candidate["issuer_name"] and exact_identifier and
                                                        (treasury_issuer or explicit_profile_issuer))
            for field in ("isin", "cusip"):
                if (reference.get("security") or {}).get(field):
                    candidate[field] = reference["security"][field]
        previous = records.get(candidate["security_key"])
        if not previous or _enrichment_name_missing(previous):
            records[candidate["security_key"]] = candidate
    return sorted(records.values(), key=lambda row: row["security_key"])


def _credit_research_settings():
    from .price_agent import price_agent_settings
    return price_agent_settings(config.raw)


credit_rating_service = CreditRatingService(cache=lambda: hub().cache,
    settings=lambda: config.market_data.get("credit_ratings", {}),
    inventory=_credit_rating_inventory, research_settings=_credit_research_settings,
    manual_store=lambda: local_store)
app.include_router(credit_rating_service.router())

security_countries = SecurityCountries(store=lambda: local_store, inventory=_credit_rating_inventory,
    normalize_country=normalize_country, country_descriptor=country_descriptor)
app.include_router(security_countries.router())


def _sovereign_inventory():
    counts = {}
    for account in local_store.list_accounts():
        code = normalize_country(account.get("location"))
        if code:
            counts[code] = counts.get(code, 0) + 1
    return [{**country_descriptor(row["code"]), "has_open_position": bool(counts.get(row["code"])),
             "has_accounts": bool(counts.get(row["code"])), "account_count": counts.get(row["code"], 0)}
            for row in COUNTRIES]


def _country_research_inventory(country_scope="accounts", *, refresh_policy="refresh_existing"):
    if country_scope not in {"accounts", "all"}:
        raise HTTPException(422, "invalid_country_scope")
    if refresh_policy not in {"missing", "stale", "refresh_existing"}:
        raise HTTPException(422, "invalid_research_mode")
    rows = [row for row in _sovereign_inventory() if country_scope == "all" or row["has_accounts"]]
    if refresh_policy == "refresh_existing":
        return rows
    def needed(candidate):
        response = sovereign_rating_service.read(candidate)
        if refresh_policy == "stale":
            return bool(sovereign_rating_service.missing(response))
        return any(not any(row.get("agency") == agency and row.get("status") in {"rated", "unrated", "withdrawn"}
            for row in response.get("retrieved_ratings", [])) for agency in ("moodys", "sp", "fitch"))
    return [row for row in rows if needed(row)]


@app.get("/api/countries/credit-ratings/countries")
def sovereign_countries(request: Request, country_scope: str = "accounts"):
    if not isinstance(getattr(request.state, "auth_user", None), dict):
        raise HTTPException(401, "authentication_required")
    return {"country_scope": country_scope, "items": _country_research_inventory(country_scope),
            "unknown_account_countries": sum(not normalize_country(row.get("location")) for row in local_store.list_accounts())}


sovereign_rating_service = SovereignRatingService(cache=lambda: hub().cache,
    settings=lambda: config.market_data.get("credit_ratings", {}), inventory=_sovereign_inventory,
    research_settings=_credit_research_settings, manual_store=lambda: local_store)
app.include_router(sovereign_rating_service.router())


def _stress_risk_inventory():
    """Exact registered/held identities; profiles and bond references stay cache-only."""
    if not all(hasattr(local_store, key) for key in ("list_manual_securities", "holdings")):
        return []
    records = {row["security_key"]: row for row in _credit_rating_inventory()}
    holdings = [to_dict(row.holding) for row in local_store.holdings(include_closed=True)]
    open_keys = {enrichment_security_key(row) for row in holdings if (_number_or_none(row.get("quantity")) or 0) != 0}
    for holding in [*local_store.list_manual_securities(), *holdings]:
        key = enrichment_security_key(holding)
        if key in records or not all(holding.get(field) for field in ("symbol", "stock_market", "currency")):
            continue
        profile = hub().cached_profile(holding["symbol"], stock_market=holding["stock_market"],
            secondary_symbol=holding.get("secondary_symbol") or "") if hasattr(hub(), "cached_profile") else {}
        records[key] = {**deepcopy(holding), "security_key": key, "issuer_name": profile.get("name") or "",
            "issuer_country": profile.get("country") or "", "issuer_identity_verified": False,
            "has_open_position": key in open_keys}
    return sorted(records.values(), key=lambda row: row["security_key"])


def _stress_credit_read(candidate):
    if str(candidate.get("asset_class") or "").upper() in {"ETF", "MUTUALFUND", "FUND"}:
        return {}
    return credit_rating_service.read(candidate)


def _stress_sovereign_read(code):
    candidate = sovereign_rating_service.candidate(code) if code else None
    return sovereign_rating_service.read(candidate) if candidate else {}


stress_risk_inputs = StressRiskInputs(store=lambda: local_store, inventory=_stress_risk_inventory,
    credit=_stress_credit_read, sovereign=_stress_sovereign_read, countries=lambda candidate: security_countries.read(candidate))
app.include_router(stress_risk_inputs.router())

financial_risk_inputs = FinancialRiskInputs(store=lambda: local_store, inventory=_stress_risk_inventory,
    cached_hub=lambda: hub().cached_view(), annual_rows=_annual_report_rows,
    changed=lambda: _portfolio_notifications.notify())
app.include_router(financial_risk_inputs.router())


@app.get("/api/countries/credit-ratings/risk-context")
def sovereign_risk_context(request: Request, country_scope: str = "accounts"):
    catalog = sovereign_countries(request, country_scope)
    return {"country_scope": country_scope, "country_basis": "account_location",
            "risk_formula_applied": False, "rating_aware_scoring_enabled": True, "risk_model": risk_history.MODEL,
            "risk_calculation": "browser", "risk_country_basis": "issuer_or_underlying_exposure",
            "unknown_account_countries": catalog["unknown_account_countries"],
            "items": [{**row, "credit_ratings": sovereign_rating_service.read(row)} for row in catalog["items"]],
            "security_countries": [security_countries.read(row) for row in _credit_rating_inventory()]}


_enrichment_api_preflight = ApiPreflight()
_automatic_api_refresher = None


def _security_api_route(candidate):
    """Read cached identity/coverage, never fetch a provider during inventory."""
    from .security_data_routing import route_security
    reference = None
    cache = getattr(hub(), "cache", None)
    identified = _us_bond_identifier(candidate)
    fund_id = _israeli_fund_identifier(candidate)
    us_fund = _us_fund_lookup(candidate)
    if cache is not None and identified:
        reference = cache.get_security_snapshot("security_lookup", identified[0], "security-coverage-v1:bond")
        if reference and not reference.get("security"):
            try:
                if (datetime.now(timezone.utc) - datetime.fromisoformat(reference["retrieved_at"])).total_seconds() >= 86400:
                    reference = None
            except (ValueError, TypeError, KeyError):
                reference = None
        if not reference:
            reference = _bond_market_data(candidate, cache_only=True)
    elif cache is not None and fund_id:
        reference = _israeli_fund_data(fund_id, cache_only=True)
    elif cache is not None and us_fund:
        reference = cache.get_security_snapshot("security_lookup", us_fund[0], "security-coverage-v1:" + us_fund[2])
        if not reference:
            reference = _us_fund_market_data(candidate, cache_only=True)
    return route_security(candidate, config.market_data, reference)


def _normal_manual_api(holding):
    """Use existing normalized stock feeds for eligible manual registrations."""
    from .local_portfolio import _location_key
    candidate = holding if isinstance(holding, dict) else to_dict(holding)
    if candidate.get("data_source") != "MANUAL" or candidate.get("secondary_symbol"):
        return False
    if _us_bond_identifier(candidate) or _israeli_fund_identifier(candidate) or _us_fund_lookup(candidate):
        return False
    location = _location_key(candidate.get("location", ""))
    compatible = (location == "usa" and candidate.get("currency") == "USD"
                  or location == "israel" and candidate.get("currency") == "ILS"
                  and str(candidate.get("stock_market") or "").upper() in {"TASE", "TLV", "TELAVIV"})
    route = _security_api_route(candidate)
    return bool(compatible and route["owner"] == "api" and route["configured"])


def _manual_api_currency_compatible(holding):
    candidate = holding if isinstance(holding, dict) else to_dict(holding)
    market_hub = hub()
    profile = market_hub.cached_profile(candidate.get("symbol", ""),
        secondary_symbol=candidate.get("secondary_symbol", ""), stock_market=candidate.get("stock_market", "")) if hasattr(market_hub, "cached_profile") else {}
    source_currency = str(profile.get("currency") or "").upper()
    return not source_currency or source_currency == str(candidate.get("currency") or "").upper()


def _attach_ordinary_analysis(local, market):
    manual = _normal_manual_api(local.holding)
    compatible = _manual_api_currency_compatible(local.holding) if manual else True
    return attach_market_analysis(local, market, allow_manual=manual and compatible,
                                  preserve_local_prices=manual and not compatible)


def _automatic_price_inventory(*, include_denied=False):
    """All open native API listings, independent of missing fields or AI caps."""
    by_key = {}
    if not hasattr(local_store, "holdings"):
        return []
    for analysis in local_store.holdings():
        holding = to_dict(analysis).get("holding") or {}
        quantity = _number_or_none(holding.get("quantity"))
        if quantity is None or quantity == 0:
            continue
        if not (_us_bond_identifier(holding) or _israeli_fund_identifier(holding) or _us_fund_lookup(holding)):
            continue
        route = _security_api_route(holding)
        retry_denied = include_denied and route["reason"] == "api_access_denied" and any(
            provider.get("configured") for provider in route.get("providers", []))
        if not retry_denied and (route["owner"] != "api" or not route["configured"]):
            continue
        key = enrichment_security_key(holding)
        candidate = by_key.setdefault(key, {**holding, "security_key": key, "quantity": 0, "_sources": set()})
        candidate["_force_api_refresh"] = candidate.get("_force_api_refresh", False) or retry_denied
        candidate["quantity"] += quantity
        candidate["_sources"].add(holding.get("data_source", ""))
    for candidate in by_key.values():
        sources = candidate.pop("_sources")
        if len(sources) > 1:
            candidate["data_source"] = "LOCAL" if sources <= {"LOCAL", "MANUAL"} else "MIXED"
    return list(by_key.values())


def _fetch_automatic_security_prices(candidate):
    """Provider workers cache facts only; the coordinator decides publication."""
    fund_id = _israeli_fund_identifier(candidate)
    force = bool(candidate.get("_force_api_refresh"))
    return _israeli_fund_data(fund_id, refresh=force) if fund_id else _us_fund_market_data(candidate, refresh=force) if _us_fund_lookup(candidate) else _bond_market_data(candidate, refresh=force)


def _apply_automatic_security_prices(candidate, snapshot, *, cancelled=lambda: False):
    """Application-owned automatic price history, never an agent storage tool."""
    from .api_price_updates import bond_price_records, fund_price_records
    from .us_fund_price_updates import us_fund_price_records
    from .local_portfolio import _location_key
    if cancelled():
        return 0
    current = next((item for item in _automatic_price_inventory() if item["security_key"] == candidate["security_key"]), None)
    if not current:
        return 0
    metadata = local_store.manual_security(current["symbol"], current["stock_market"])
    if not metadata:
        return 0
    existing = local_store.price_history(current["symbol"], current["stock_market"], HISTORY_START_DATE, date.today())
    # Recheck after source/metadata reads; closing or privatizing a holding must
    # prevent a delayed provider response from creating an automatic price.
    current = next((item for item in _automatic_price_inventory() if item["security_key"] == candidate["security_key"]), None)
    if current is None or cancelled():
        return 0
    metadata = local_store.manual_security(current["symbol"], current["stock_market"])
    current = next((item for item in _automatic_price_inventory() if item["security_key"] == candidate["security_key"]), None)
    if current is None or not metadata or cancelled():
        return 0
    if any(str(current.get(field) or "").upper() != str(metadata.get(field) or "").upper()
           for field in ("symbol", "stock_market", "currency", "asset_class", "secondary_symbol")):
        return 0
    if _location_key(current.get("location", "")) != _location_key(metadata.get("location", "")):
        return 0
    convert = fund_price_records if _israeli_fund_identifier(current) else us_fund_price_records if _us_fund_lookup(current) else bond_price_records
    records = convert(current, metadata, snapshot, existing, HISTORY_START_DATE)
    if not records or cancelled():
        return 0
    accepted = local_store.save_prices(records, only_missing=True)
    if accepted:
        _record_log("market-data", "automatic_security_prices_updated", symbol=current["symbol"],
                    stock_market=current["stock_market"], provider=(snapshot or {}).get("provider"),
                    observations=len(accepted))
    return len(accepted)


def _refresh_automatic_security_prices(*, cancelled=lambda: False):
    global _automatic_api_refresher
    from .automatic_security_refresh import AutomaticSecurityRefresh
    if _automatic_api_refresher is None:
        _automatic_api_refresher = AutomaticSecurityRefresh()
    return _automatic_api_refresher.run(_automatic_price_inventory(include_denied=True), _fetch_automatic_security_prices,
        lambda candidate, snapshot: _apply_automatic_security_prices(candidate, snapshot, cancelled=cancelled),
        cancelled=cancelled, timeout_seconds=25)


def _enrichment_holdings(position_scope: str = "open"):
    if position_scope not in {"open", "all"}:
        raise ValueError("invalid_position_scope")
    return (enriched_local_holdings(cached_only=True, include_closed=True) if position_scope == "all"
            else enriched_local_holdings(cached_only=True))


def _enrichment_scope_keys(position_scope: str = "open") -> set[str]:
    if position_scope not in {"open", "all"}:
        raise ValueError("invalid_position_scope")
    # Eligibility depends on recorded listings/quantities, not derived market
    # analytics. A busy optional market cache must not block scope discovery.
    positions = local_store.holdings(include_closed=True) if position_scope == "all" else local_store.holdings()
    return {enrichment_security_key(holding) for analysis in positions
            if (holding := to_dict(analysis).get("holding") or {})
            and (quantity := _number_or_none(holding.get("quantity"))) is not None
            and (quantity != 0 or position_scope == "all")
            and str(holding.get("stock_market") or "").upper() != "PRIVATE"
            and str(holding.get("asset_class") or "").upper() not in {"CASH", "CURRENCY", "PRIVATE_STOCK", "EMPLOYEE_STOCK_OPTION", "STOCK_OPTION"}}


def _ai_enrichment_candidates(position_scope: str = "open", *, data_types=None, refresh_policy="missing"):
    """The selected AI inventory excludes API-owned and private securities."""
    from .price_agent import price_agent_settings, PriceAgentError
    from .security_search import search_is_configured
    if refresh_policy not in {"missing", "stale", "refresh_existing"}:
        raise HTTPException(422, "invalid_research_mode")
    requested = set(data_types or ["prices", "profile"])
    if not requested or requested - {"prices", "profile"}:
        raise HTTPException(422, "invalid_research_mode")
    inventory = _enrichment_candidates(limit=None, position_scope=position_scope,
        **({"include_complete": True} if refresh_policy == "refresh_existing" else {}))
    items = []
    excluded = 0
    for candidate in inventory["items"]:
        route = _security_api_route(candidate)
        if route["owner"] != "ai":
            excluded += 1
            continue
        # The AI validator supports these fields. Unsupported reports or
        # distributions alone must not consume calls that can never save them.
        fields = [field for field in candidate["missing_fields"] if field in requested]
        if refresh_policy == "refresh_existing":
            fields = sorted(requested)
        elif data_types is not None and refresh_policy == "missing" and candidate.get("latest_price_date"):
            # A retained old price is stale, rather than an absent field.
            fields = [field for field in fields if field != "prices"]
        if fields:
            items.append({**candidate, "missing_fields": fields, "requested_fields": fields,
                "refresh_requested": refresh_policy == "refresh_existing", "api_data_route": route})
    try:
        research_settings = price_agent_settings(config.raw)
        research_available = search_is_configured(research_settings)
        search_providers = ["yahoo", "duckduckgo"] + (["brave"] if research_settings.get("search_api_key") else [])
    except PriceAgentError:
        research_available = False
        search_providers = []
    return {"items": items[:200], "total_count": len(items), "truncated": len(items) > 200,
            "research_available": research_available, "api_managed_count": excluded,
            "configured_search_providers": search_providers}


def _enrichment_candidates(*, preflight: bool = False, limit: int | None = 200, position_scope: str = "open", include_complete=False) -> dict[str, Any]:
    """Application-owned inventory route; the AI coordinator never calls this directly."""
    from .security_prices import quote_unit
    by_key = {}
    position_inventory = {}
    overrides = None
    for analysis in _enrichment_holdings(position_scope):
        item = to_dict(analysis)
        holding = item.get("holding") or {}
        quantity = _number_or_none(holding.get("quantity"))
        if quantity is None or (quantity == 0 and position_scope != "all"):
            continue
        if str(holding.get("asset_class") or "").upper() in {"CASH", "CURRENCY"}:
            continue
        symbol = str(holding.get("symbol") or "").strip().upper()
        market = str(holding.get("stock_market") or "").strip().upper()
        if not symbol or not market:
            continue
        # Private valuations and employee grants have no public listing to
        # research. Never send their internal identifiers to an internet search.
        if market == "PRIVATE" or str(holding.get("asset_class") or "").upper() in {"PRIVATE_STOCK", "EMPLOYEE_STOCK_OPTION", "STOCK_OPTION"}:
            continue
        scope = position_inventory.setdefault(enrichment_security_key(holding), {"quantity": 0, "sources": set()})
        scope["quantity"] += quantity
        scope["sources"].add(holding.get("data_source", ""))
        if overrides is None:
            overrides = {(str(row.get("symbol") or "").upper(), str(row.get("stock_market") or "").upper()): row
                         for row in (local_store.list_security_industry_overrides() if hasattr(local_store, "list_security_industry_overrides") else [])}
        # Match the displayed portfolio's effective metadata, including manual
        # classification and cached profile fields on manual-only holdings.
        market_hub = hub()
        cached = market_hub.cached_profile(symbol, secondary_symbol=holding.get("secondary_symbol") or "", stock_market=market) if hasattr(market_hub, "cached_profile") else {}
        if cached.get("name") and _enrichment_name_missing(holding):
            holding["name"] = cached["name"]
        reference = _bond_market_data(holding, cache_only=True)
        fund_id = _israeli_fund_identifier(holding)
        if fund_id:
            reference = _israeli_fund_data(fund_id, cache_only=True)
        elif _us_fund_lookup(holding):
            reference = _us_fund_market_data(holding, cache_only=True)
        reference_name = str(((reference or {}).get("security") or {}).get("name") or "").strip()
        if reference_name and _enrichment_name_missing(holding):
            holding["name"] = reference_name
        override = overrides.get((symbol, market)) or overrides.get((symbol, ""))
        industry = ("Bonds" if str(holding.get("asset_class") or "").upper() == "BOND" or str(holding.get("asset_sub_class") or "").upper() == "BOND" else
                    str((override or {}).get("industry") or item.get("industry") or holding.get("industry") or cached.get("industry") or
                        holding.get("sector") or cached.get("sector") or "").strip())
        holding["industry"] = industry
        item["holding"] = holding
        missing = _enrichment_missing_fields(item)
        if reference and "reference" in missing:
            missing.remove("reference")
        if not missing and not include_complete:
            continue
        key = enrichment_security_key(holding)
        if not holding.get("symbol") or not holding.get("stock_market"):
            continue
        previous_candidate = by_key.get(key)
        by_key[key] = {
            "security_key": key, "symbol": holding["symbol"], "stock_market": holding["stock_market"],
            "currency": holding.get("currency", ""), "secondary_symbol": holding.get("secondary_symbol", ""),
            "data_source": holding.get("data_source", ""),
            "quantity": quantity,
            "location": holding.get("location", ""),
            "quote_unit": quote_unit({"location": holding.get("location", ""), "asset_class": holding.get("asset_class", ""), "currency": holding.get("currency", "")}),
            "asset_class": holding.get("asset_class", ""), "asset_sub_class": holding.get("asset_sub_class", ""), "name": holding.get("name", ""), "industry": industry,
            "needs_name": _enrichment_name_missing(holding),
            "needs_industry": not bool(industry),
            "missing_fields": missing, "available_fields": [],
            "latest_price_date": max((str(values.get("current_date")) for values in (item.get("price_ranges") or {}).values()
                if isinstance(values, dict) and values.get("current") is not None and _parse_query_date(values.get("current_date"))), default=None),
        }
        if previous_candidate:
            by_key[key]["missing_fields"] = sorted(set(previous_candidate["missing_fields"]) | set(missing))
            by_key[key]["needs_name"] |= previous_candidate["needs_name"]
            by_key[key]["needs_industry"] |= previous_candidate["needs_industry"]
    for key, candidate in by_key.items():
        scope = position_inventory[key]
        candidate["quantity"] = scope["quantity"]
        if len(scope["sources"]) > 1:
            candidate["data_source"] = "LOCAL" if scope["sources"] <= {"LOCAL", "MANUAL"} else "MIXED"
    previous = {item["security_key"]: item for item in _enrichment_outcomes() if isinstance(item, dict) and item.get("security_key")}
    for key, candidate in by_key.items():
        candidate["last_attempted_at"] = previous.get(key, {}).get("last_attempted_at")
    items = sorted(by_key.values(), key=lambda item: (item.get("last_attempted_at") or "", "prices" not in item["missing_fields"], item["symbol"], item["stock_market"]))
    visible = items if limit is None else items[:limit]
    result = {"items": visible, "total_count": len(items), "truncated": len(visible) < len(items)}
    if preflight:
        # Application-owned API refresh runs before any model work, only for the
        # bounded selected inventory. The original inventory remains truthful.
        from .price_agent import price_agent_settings, PriceAgentError
        from .security_search import search_is_configured
        try:
            research_available = search_is_configured(price_agent_settings(config.raw))
        except PriceAgentError:
            research_available = False
        results = _enrichment_api_preflight.run(visible, lambda candidate: _enrichment_fetch_security(candidate, "auto"))
        result.update(preflight_outcomes=results, research_available=research_available)
    return result


def _enrichment_fetch_security(candidate: dict[str, Any], field: str) -> dict[str, Any]:
    """Application-owned provider retrieval, invoked only by its authorized REST route."""
    key = candidate["security_key"]
    current = next((item for item in _enrichment_candidates(limit=None)["items"] if item["security_key"] == key), None)
    if not current:
        held = any(enrichment_security_key(to_dict(item).get("holding") or {}) == key
                   and (quantity := _number_or_none((to_dict(item).get("holding") or {}).get("quantity"))) is not None and quantity != 0
                   and str((to_dict(item).get("holding") or {}).get("stock_market") or "").upper() != "PRIVATE"
                   and str((to_dict(item).get("holding") or {}).get("asset_class") or "").upper() not in {"PRIVATE_STOCK", "EMPLOYEE_STOCK_OPTION", "STOCK_OPTION"}
                   for item in enriched_local_holdings(cached_only=True))
        return {**candidate, "status": "updated" if held else "not_attempted", "code": "data_found" if held else "not_open", "available_fields": [], "missing_fields": [] if held else candidate.get("missing_fields", [])}
    market_hub = hub()
    symbol, market = current["symbol"], current["stock_market"]
    fund_id = _israeli_fund_identifier(current)
    if fund_id:
        from .api_price_updates import fund_price_records
        result = _israeli_fund_data(fund_id)
        metadata = local_store.manual_security(symbol, market)
        existing = local_store.price_history(symbol, market, HISTORY_START_DATE, date.today())
        records = fund_price_records(current, metadata, result, existing, HISTORY_START_DATE)
        available = ["reference"] if result and result.get("security") else []
        return {**candidate, "status": "partial" if available else "unavailable",
                "code": "api_price_ready" if records else "partial_data" if available else "data_unavailable",
                "available_fields": available, "missing_fields": current["missing_fields"], "research_eligible": not bool(records)}
    if _us_bond_identifier(current):
        # A CUSIP/ISIN bond is not a stock ticker. Its provider-native reference
        # prices cannot value holdings until face-per-unit conventions are known.
        result = _bond_market_data(current)
        available = bool(result and result.get("security") and (result.get("details") or result.get("items")))
        after = next((item for item in _enrichment_candidates(limit=None)["items"] if item["security_key"] == key), None)
        remaining = (after or {}).get("missing_fields", [])
        if available:
            remaining = [item for item in remaining if item != "reference"]
        available_fields = (["reference"] if available else []) + (["profile"] if available and "profile" in current["missing_fields"] and "profile" not in remaining else [])
        reference_only = bool(available and "prices" in remaining and set(remaining) <= {"prices", "reference"}
                              and any(row.get("quote_unit") == "percent_of_par" for row in result.get("items", [])))
        from .api_price_updates import bond_price_records
        metadata = local_store.manual_security(symbol, market) if hasattr(local_store, "manual_security") else None
        existing = local_store.price_history(symbol, market, HISTORY_START_DATE, date.today()) if metadata else []
        ready = bond_price_records(current, metadata, result, existing, HISTORY_START_DATE)
        if ready:
            # Stage verified marks in the API cache. Only finalization may save
            # portfolio prices; a read route never makes that write.
            return {**candidate, "status": "partial", "code": "api_price_ready", "available_fields": available_fields,
                    "missing_fields": remaining, "research_eligible": False}
        status = "updated" if available and not remaining else "partial" if available else "unavailable"
        return {**candidate, "status": status, "code": "bond_reference_only" if reference_only else "data_found" if status == "updated" else "partial_data" if available else "data_unavailable",
                "available_fields": available_fields, "missing_fields": remaining, "research_eligible": not reference_only}
    context = {"secondary_symbol": current.get("secondary_symbol") or "", "stock_market": market}
    fields = current["missing_fields"] if field == "auto" else [field]
    found, errors, diagnostics = [], [], []
    for requested in fields:
        try:
            if requested == "prices":
                data, status = market_hub.prices(symbol, max(HISTORY_START_DATE, date.today() - timedelta(days=366)), date.today(), **context)
                available = bool(data)
            elif requested == "profile":
                data, status = market_hub.profile(symbol, **context)
                available = bool(data)
            elif requested == "fundamentals":
                data, status = market_hub.fundamentals(symbol, **context)
                available = bool(data)
            elif requested == "dividends":
                data, status = market_hub.dividends(symbol, **context)
                available = bool(data)
            elif requested == "reference":
                asset = str(current.get("asset_class") or "").upper()
                kind = {"BOND": "bond", "FUND": "fund", "ETF": "etf"}.get(asset)
                if not kind or market.upper() not in {"US", "USA", "NASDAQ", "NYSE", "NYSEARCA", "AMEX", "BOND", "TREASURY", "MANUAL"}:
                    errors.append("data_unavailable")
                    continue
                result = SecurityMarketData(config.market_data, market_hub.cache).fetch(symbol, kind)
                available = bool(result.get("security") and (result.get("details") or result.get("items")))
            else:
                available = False
            if available:
                found.append(requested)
            else:
                errors.append("data_unavailable")
        except (ProviderError, TimeoutError, ConnectionError, OSError) as exc:
            errors.append("provider_unavailable")
            diagnostics.append({"stage": "checking_apis", "code": "provider_unavailable", "error_type": type(exc).__name__, "http_status": None})
        except Exception as exc:
            errors.append("job_failed")
            diagnostics.append({"stage": "checking_apis", "code": "job_failed", "error_type": type(exc).__name__, "http_status": None})
    # Recheck through the application's cached analysis; successful provider HTTP
    # alone never establishes that a missing dashboard field was completed.
    after = next((item for item in _enrichment_candidates(limit=None)["items"] if item["security_key"] == key), None)
    remaining = after["missing_fields"] if after else []
    status = "updated" if not remaining else "partial" if found else "unavailable"
    return {**candidate, "status": status, "code": "data_found" if status == "updated" else "partial_data" if found else "job_failed" if "job_failed" in errors else "provider_unavailable" if "provider_unavailable" in errors else "data_unavailable",
            "available_fields": found, "missing_fields": remaining, **({"diagnostic": diagnostics[0]} if diagnostics else {})}


_enrichment_source_budgets: dict[str, Any] = {}
_enrichment_tool_sessions: dict[str, Any] = {}
_enrichment_source_lock = RLock()


def _enrichment_research_tool(candidate: dict[str, Any], action: str, arguments: dict[str, Any]) -> dict[str, Any]:
    """The server executes public reads; the agent uses authenticated REST only."""
    from .price_agent import price_agent_settings
    from .security_research_tools import ResearchSession, ResearchFailure, WebRequestBudget
    from .security_search import SearchFailure
    from .us_market_providers import ProviderFailure
    current = next((item for item in _enrichment_candidates(limit=None, position_scope=candidate.get("_position_scope", "open"),
        **({"include_complete": True} if candidate.get("refresh_requested") else {}))["items"] if item["security_key"] == candidate["security_key"]), None)
    if not current:
        return {"evidence": [], "source_status": "not_open"}
    if _security_api_route(current)["owner"] != "ai":
        return {"evidence": [], "source_status": "api_managed"}
    if candidate.get("requested_fields"):
        current = {**current, "missing_fields": candidate["requested_fields"], "refresh_requested": candidate.get("refresh_requested", False)}
    request_id = str(candidate.get("_request_id") or "")
    if not request_id:
        return {"evidence": [], "source_status": "job_failed"}
    with _enrichment_source_lock:
        research_settings = price_agent_settings(config.raw)
        budget = _enrichment_source_budgets.setdefault(request_id, WebRequestBudget(research_settings["max_web_calls"]))
        session = _enrichment_tool_sessions.setdefault(request_id, ResearchSession(research_settings, budget))
        for key in list(_enrichment_tool_sessions)[:-100]:
            _enrichment_tool_sessions.pop(key, None)
            _enrichment_source_budgets.pop(key, None)
    before = dict(session.diagnostics)
    try:
        if action == "discover":
            return {"sources": session.discover(current), "evidence": [], "source_status": "search_results", "web_requests": budget.used}
        if action == "search":
            result = session.search(current, arguments["query"], provider=arguments.get("provider", "auto"),native_search=arguments.get("_native_search"))
            return {**result, "evidence": [], "source_status": "search_results", "web_requests": budget.used}
        if action == "read":
            source = session.read(current, arguments["source_id"], **{name:arguments[name] for name in ("reader","query","offset") if arguments.get(name) is not None})
        elif action == "follow":
            source = session.follow(current, arguments["source_id"], arguments["link_id"], **{name:arguments[name] for name in ("reader","query","offset") if arguments.get(name) is not None})
        else:
            raise ResearchFailure("invalid_request", "Unsupported research operation.")
        from .security_source_context import context_records
        full_source = (session.validation_source(current, source["source_id"], source["document_id"])
                       if source.get("document_id") else source)
        visible = " ".join(source["text"].split())
        source["context_records"] = [record for record in context_records(full_source, current)
            if record.get("evidence_quote") and " ".join(record["evidence_quote"].split()) in visible][:30]
        # Keep source text and its bindings readable by the planner's bounded
        # tool transport instead of letting a long navigation menu hide them.
        while len(json.dumps(source, ensure_ascii=False)) > 70_000 and source.get("links"):
            source["links"].pop()
        while len(json.dumps(source, ensure_ascii=False)) > 70_000 and len(source["context_records"]) > 1:
            source["context_records"].pop()
        return {"evidence": [source], "source_status": "evidence_found", "diagnostics": dict(session.diagnostics), "web_requests": budget.used}
    except (ResearchFailure, SearchFailure, ProviderFailure, ValueError, OSError, TimeoutError) as failure:
        # Diagnostics contain counters/codes only, never raw provider errors.
        code = getattr(failure, "code", None) or "source_read_failed"
        diagnostics = {key: session.diagnostics.get(key, 0) - before.get(key, 0) for key in session.diagnostics}
        return {"evidence": [], "source_status": code, "code": code, "diagnostics": diagnostics, "web_requests": budget.used,
                "search_provider": getattr(session, "last_search_provider", None)}


def _enrichment_research_security(candidate: dict[str, Any], field: str) -> dict[str, Any]:
    """Application source route: the AI sees only this authenticated REST result."""
    from .price_agent import price_agent_settings
    from .security_research_tools import WebRequestBudget
    current = next((item for item in _enrichment_candidates(limit=None, position_scope=candidate.get("_position_scope", "open"),
        **({"include_complete": True} if candidate.get("refresh_requested") else {}))["items"] if item["security_key"] == candidate["security_key"]), None)
    if not current:
        return {"evidence": [], "status": "not_attempted", "source_status": "not_open", "code": "not_open"}
    if candidate.get("api_data_route") and _security_api_route(current)["owner"] != "ai":
        return {"evidence": [], "status": "not_attempted", "source_status": "api_managed", "code": "api_managed"}
    request_id = str(candidate.get("_request_id") or "")
    with _enrichment_source_lock:
        budget = _enrichment_source_budgets.setdefault(request_id, WebRequestBudget(price_agent_settings(config.raw)["max_web_calls"]))
        # The job manager bounds active jobs; also cap abandoned source state.
        for key in list(_enrichment_source_budgets)[:-100]:
            _enrichment_source_budgets.pop(key, None)
    return research_sources(current, price_agent_settings(config.raw), budget)


def _apply_enrichment_proposals(proposal, evidence_by_key, candidates, *, recovery_reason=None, position_scope: str = "open") -> dict[str, dict[str, Any]]:
    """Application-owned finalization; no model may access this storage directly."""
    from .security_prices import PriceObservation, quote_unit
    refreshing = any(candidate.get("refresh_requested") for candidate in (candidates or {}).values())
    current = {item["security_key"]: item for item in _enrichment_candidates(limit=None, position_scope=position_scope,
        **({"include_complete": True} if refreshing else {}))["items"]}
    prepared = {}
    for key, candidate in (candidates or {}).items():
        if key not in current:
            continue  # Outside the selected scope or already completed.
        if candidate.get("api_data_route") and _security_api_route(current[key])["owner"] != "ai":
            continue
        metadata = local_store.manual_security(candidate["symbol"], candidate["stock_market"])
        if not metadata:
            continue
        prepared[key] = {**candidate, **metadata, "security_key": key,
                         "missing_fields": candidate.get("requested_fields", current[key]["missing_fields"]) if candidate.get("refresh_requested") else current[key]["missing_fields"],
                         "quote_unit": quote_unit(metadata)}
    from .security_web_research import parse_research_proposal, recover_context_proposal
    supplied_proposal = proposal is not None
    recovered = parse_research_proposal(proposal) is None
    if recovered:
        proposal = recover_context_proposal(prepared, evidence_by_key or {})
    proposal = _visible_enrichment_proposal(proposal, prepared, evidence_by_key or {})
    verified = validate_proposals(proposal, prepared, evidence_by_key or {})
    results = {}
    def still_missing(key, field):
        # Re-read immediately before each application-owned write. Positions may
        # have left the selected scope or another update may have supplied the value.
        return next((item for item in _enrichment_candidates(limit=None, position_scope=position_scope,
                     **({"include_complete": True} if prepared[key].get("refresh_requested") else {}))["items"]
                     if item["security_key"] == key and (field in item["missing_fields"] or prepared[key].get("refresh_requested") and field in prepared[key].get("requested_fields", []))
                     and (not prepared[key].get("api_data_route") or _security_api_route(item)["owner"] == "ai")), None)

    for key, verified_fields in verified.items():
        candidate = prepared[key]
        found, rejected = [], verified_fields["rejected"]
        for raw in verified_fields["observations"]:
            try:
                if not still_missing(key, "prices"):
                    continue
                observation = PriceObservation.model_validate({key: value for key, value in raw.items() if not key.startswith("_")})
                if date.fromisoformat(observation.price_date) < HISTORY_START_DATE:
                    raise ValueError("The observation is outside retained history")
                if (date.fromisoformat(observation.price_date) > observation.retrieved_at.date()
                        or observation.observed_at is not None and (
                            observation.observed_at.date().isoformat() != observation.price_date
                            or observation.observed_at > observation.retrieved_at)):
                    raise ValueError("The observation must precede retrieval and retain its actual date")
                evidence = {"kind": "price_evidence_v1", **observation.model_dump(mode="json", exclude={"price_input", "price_date", "currency"})}
                if raw.get("_source_context"):
                    evidence["source_context"] = raw["_source_context"]
                price_metadata = {name: candidate[name] for name in ("symbol", "stock_market", "currency", "asset_class", "location")}
                accepted = local_store.save_prices([{**price_metadata, "price_input": observation.price_input,
                                          "price_date": observation.price_date, "source": "web_evidence",
                                          "comments": json.dumps(evidence, ensure_ascii=False)}], only_missing=True)
                if accepted:
                    found.append("prices")
            except ValueError:
                rejected = True
        for profile in verified_fields["profiles"]:
            try:
                latest = still_missing(key, "profile")
                if not latest:
                    continue
                provenance = local_store.get_preference("security_enrichment_sources_v1", {})
                provenance = provenance if isinstance(provenance, dict) else {}
                previous = provenance.get(f"{key}|{profile['field']}") or {}
                current_value = latest.get(profile["field"])
                refresh_owned = bool(candidate.get("refresh_requested") and previous.get("value") == current_value and current_value)
                if profile["field"] == "industry":
                    if not latest.get("needs_industry", not latest.get("industry")) and not refresh_owned:
                        continue
                    local_store.save_security_industry_override({"symbol": candidate["symbol"], "stock_market": candidate["stock_market"], "industry": profile["value"]})
                    found.append("profile")
                elif latest.get("needs_name", _enrichment_name_missing(latest)) or refresh_owned:
                    metadata = local_store.manual_security(candidate["symbol"], candidate["stock_market"])
                    if not metadata or not _enrichment_name_missing(metadata) and not refresh_owned:
                        continue
                    local_store.save_manual_security({**metadata, "name": profile["value"]})
                    found.append("profile")
                else:
                    continue
                provenance = local_store.get_preference("security_enrichment_sources_v1", {})
                if not isinstance(provenance, dict):
                    provenance = {}
                provenance[f"{key}|{profile['field']}"] = profile
                provenance = dict(sorted(provenance.items(), key=lambda pair: pair[1].get("retrieved_at", ""), reverse=True)[:1000])
                local_store.set_preference("security_enrichment_sources_v1", provenance)
            except ValueError:
                rejected = True
        after = next((item for item in _enrichment_candidates(limit=None, position_scope=position_scope)["items"] if item["security_key"] == key), None)
        remaining = after["missing_fields"] if after else []
        status = "updated" if found and not remaining else "partial" if found else "unavailable"
        results[key] = {**(after or current[key]), "status": status, "code": "data_found" if status == "updated" else "partial_data" if found else "evidence_rejected",
                        "available_fields": sorted(set(found)), "missing_fields": remaining,
                        "evidence_rejected": rejected, "recovered_from_invalid_proposal": recovered and supplied_proposal and bool(found),
                        **({"recovery_reason": recovery_reason or "proposal_invalid"} if recovered and found else {})}
    return results


def _enrichment_outcomes() -> list[dict[str, Any]]:
    saved = local_store.get_preference("security_enrichment_outcomes_v1", {})
    return list(saved.values()) if isinstance(saved, dict) else []


def _visible_enrichment_proposal(proposal, candidates, evidence_by_key):
    """Keep full-source validation while requiring a returned literal window."""
    if not any("_visible_source_text" in source for sources in evidence_by_key.values() for source in sources):
        return proposal
    from .security_source_context import context_records
    from .security_web_research import parse_research_proposal
    parsed = parse_research_proposal(proposal)
    if parsed is None:
        return proposal
    allowed = set()
    windows = {}
    for key, sources in evidence_by_key.items():
        candidate = candidates.get(key)
        if not candidate:
            continue
        for source in sources:
            text = " ".join(str(source.get("_visible_source_text", source.get("text", ""))).split())
            windows.setdefault((key, source.get("url")), []).append(text)
            for record in context_records(source, candidate):
                quote = " ".join(str(record.get("evidence_quote") or "").split())
                if quote and quote in text:
                    allowed.add((key, source.get("source_id"), record["record_id"]))
    records = parsed.get("records") or []
    result = {**parsed, "records": [choice for choice in records if isinstance(choice, dict)
        and all(isinstance(choice.get(field), str) for field in ("security_key", "source_id", "record_id"))
        and (choice["security_key"], choice["source_id"], choice["record_id"]) in allowed]} if isinstance(records, list) else {**parsed, "records": []}
    for field in ("observations", "profiles"):
        rows = parsed.get(field) or []
        result[field] = [row for row in rows if isinstance(row, dict)
            and isinstance(row.get("security_key"), str) and isinstance(row.get("source_url"), str)
            and isinstance(row.get("evidence_quote"), str) and row["evidence_quote"].strip()
            and any(" ".join(row["evidence_quote"].split()) in text
                    for text in windows.get((row["security_key"], row["source_url"]), []))] if isinstance(rows, list) else []
    return result


_enrichment_save_lock = RLock()


def _save_enrichment_outcomes(outcomes: list[dict[str, Any]], user_id: str, request_id: str, *, proposal=None, evidence_by_key=None, candidates=None, context_recovery_reason=None, position_scope: str = "open"):
    # Serialize only application-owned local finalization. Research/network I/O
    # runs outside this lock. Profile provenance and the saved outcome index
    # are read-modify-write structures shared by independent child jobs.
    with _enrichment_save_lock:
        return _save_enrichment_outcomes_locked(outcomes, user_id, request_id, proposal=proposal,
            evidence_by_key=evidence_by_key, candidates=candidates,
            context_recovery_reason=context_recovery_reason, position_scope=position_scope)


def _save_enrichment_outcomes_locked(outcomes: list[dict[str, Any]], user_id: str, request_id: str, *, proposal=None, evidence_by_key=None, candidates=None, context_recovery_reason=None, position_scope: str = "open"):
    saved = {item["security_key"]: item for item in _enrichment_outcomes() if isinstance(item, dict) and item.get("security_key")}
    scope_keys = _enrichment_scope_keys(position_scope)
    if evidence_by_key:
        from .security_research_tools import ResearchFailure
        session = _enrichment_tool_sessions.get(request_id)
        validated = {}
        for key,sources in evidence_by_key.items():
            validated[key] = []
            for source in sources:
                if not source.get("document_id"):
                    validated[key].append(source)
                    continue
                try:
                    if session is None:
                        continue
                    full = session.validation_source((candidates or {}).get(key,{"security_key":key}),
                        source["source_id"],source["document_id"])
                    full["_visible_source_text"] = source["text"]
                    validated[key].append(full)
                except (ResearchFailure,KeyError):
                    continue
        evidence_by_key = validated
    # The agent submits only proposals and request-bound fetched evidence through
    # REST. Validation and any supported local save belong to this application.
    recover_interrupted = context_recovery_reason in {"request_limit", "planner_timeout"} and bool(evidence_by_key)
    applied = _apply_enrichment_proposals(proposal, evidence_by_key or {},
                                          {key: item for key, item in (candidates or {}).items() if key in scope_keys},
                                          **({"recovery_reason": context_recovery_reason} if context_recovery_reason else {}),
                                          **({"position_scope": position_scope} if position_scope != "open" else {})) if proposal or recover_interrupted else {}
    if proposal or recover_interrupted:
        scope_keys = _enrichment_scope_keys(position_scope)
    # API-only results also reach this authenticated, authorized POST. Recheck
    # selected-scope/missing eligibility and the local quantity convention before writing.
    from .api_price_updates import bond_price_records, fund_price_records
    api_applied = {}
    current_candidates = {item["security_key"]: item for item in _enrichment_candidates(limit=None, position_scope=position_scope)["items"]}
    for outcome in outcomes:
        key = outcome["security_key"]
        candidate = current_candidates.get(key)
        if outcome.get("code") != "api_price_ready" or not candidate or "prices" not in candidate.get("missing_fields", []):
            continue
        metadata = local_store.manual_security(candidate["symbol"], candidate["stock_market"])
        existing = local_store.price_history(candidate["symbol"], candidate["stock_market"], HISTORY_START_DATE, date.today())
        fund_id = _israeli_fund_identifier(candidate)
        snapshot = _israeli_fund_data(fund_id, cache_only=True) if fund_id else _bond_market_data(candidate, cache_only=True)
        records = (fund_price_records if fund_id else bond_price_records)(candidate, metadata, snapshot, existing, HISTORY_START_DATE)
        still_in_scope_missing = next((item for item in _enrichment_candidates(limit=None, position_scope=position_scope)["items"]
                                   if item["security_key"] == key and "prices" in item.get("missing_fields", [])), None)
        if not still_in_scope_missing:
            continue
        if records:
            accepted = local_store.save_prices(records, only_missing=True)
            clear_portfolio_cache()
            if not accepted:
                api_applied[key] = {**outcome, "status": "not_attempted", "code": "already_available",
                                    "attempted": False, "available_fields": []}
                continue
            remaining = [field for field in candidate["missing_fields"] if field not in {"prices", "reference"}]
            api_applied[key] = {**outcome, "status": "partial" if remaining else "updated",
                                "code": "partial_data" if remaining else "data_found",
                                "missing_fields": remaining,
                                "available_fields": sorted(set(outcome.get("available_fields", [])) | {"prices", "reference"})}
        else:
            api_applied[key] = {**outcome, "code": "bond_reference_only", "status": "partial"}
    scope_keys = _enrichment_scope_keys(position_scope)
    finalized = []
    messages = {
        "data_found": "Missing information was retrieved.", "partial_data": "Some information was retrieved; the remaining fields are unavailable.",
        "data_unavailable": "The configured sources could not supply this information.", "provider_unavailable": "The data source could not be reached. Please try again later.",
        "source_read_failed": "Search found source pages, but the application could not read them. Saved data is retained.",
        "source_identity_unavailable": "The retrieved pages did not identify the exact security. Saved data is retained.",
        "ai_unavailable": "AI assistance is unavailable. Check its connection and try again.", "request_limit": "This request reached its limit. Some information remains unavailable.",
        "not_processed": "This security was not processed in this batch.", "authentication_expired": "The session expired. Sign in again before retrying.",
        "job_failed": "The information could not be retrieved. Please try again later.",
        "research_unavailable": "Internet research is unavailable. Configure the search service and try again.",
        "search_not_configured": "The selected search service requires configuration. Choose automatic search or configure its key.",
        "search_blocked": "The search service temporarily blocked this request. Try again later or choose another search provider.",
        "api_price_ready": "Verified API prices are ready to save.",
        "already_available": "Another update already supplied this price. Your saved price was kept.",
        "evidence_rejected": "The source did not provide enough verified information.",
        "research_incomplete": "Sources were found, but this security was not fully checked before the request ended.",
        "proposal_invalid": "The AI response could not be verified. Saved data is retained; start a new request to retry.",
        "reader_not_configured": "The page reader needs configuration. Saved data is retained.",
        "invalid_source": "The selected source is unavailable for this request. Saved data is retained.",
        "source_limit": "The source limit was reached. Start another request to continue.",
        "invalid_request": "The research request could not be completed. Saved data is retained.",
        "search_failed": "The search service could not complete this search. Try again later.",
        "provider_timeout": "The API source check took longer than allowed. Retained data is available; retry later.",
        "bond_reference_only": "API bond reference data is available. Portfolio valuation still requires a defined quantity/face-value convention.",
        "api_managed": "The security uses an API route and is excluded from AI research.",
    }
    for outcome in outcomes:
        outcome = api_applied.get(outcome["security_key"], outcome)
        if outcome["security_key"] in applied:
            verified = applied[outcome["security_key"]]
            available = sorted(set(outcome.get("available_fields") or []) | set(verified.get("available_fields") or []))
            # Candidate metadata contains the prior attempt time. Keep this
            # request's real timestamp when applying freshly verified facts.
            verified = {key: value for key, value in verified.items() if key != "last_attempted_at"}
            outcome = {**outcome, **verified, "available_fields": available}
            if available and outcome.get("status") == "unavailable":
                outcome["status"] = "partial"
        if outcome["security_key"] not in scope_keys:
            finalized.append({**outcome, "status": "not_attempted", "code": "not_open", "attempted": False, "available_fields": [], "missing_fields": []})
            continue
        finalized.append(outcome)
        saved[outcome["security_key"]] = outcome
        _record_log("market-data", "security_ai_enrichment_result", request_id=request_id, user_id=user_id,
                    symbol=outcome.get("symbol"), stock_market=outcome.get("stock_market"), code=outcome.get("code"),
                    status=outcome.get("status"), missing_fields=outcome.get("missing_fields"),
                    diagnostic=outcome.get("diagnostic"),
                    message=messages.get(outcome.get("code"), messages["job_failed"]))
    try:
        job = security_enrichment.get(request_id, user_id)
    except HTTPException:
        job = {}
    if job.get("failure") or not outcomes:
        _record_log("market-data", "security_ai_enrichment_job_result", request_id=request_id, user_id=user_id,
                    code=job.get("code"), diagnostic=job.get("failure"),
                    message=messages.get(job.get("code"), messages["job_failed"]) if job.get("failure") else "No eligible missing information remained.")
    saved = dict(sorted(saved.items(), key=lambda pair: str(pair[1].get("updated_at") or ""), reverse=True)[:1000])
    local_store.set_preference("security_enrichment_outcomes_v1", saved)
    if any(outcome.get("status") in {"updated", "partial"} for outcome in finalized):
        clear_portfolio_cache()
    return finalized


def _enrichment_assistant_settings():
    """Use one price-research provider selection for the button and host skill."""
    from .price_agent import price_agent_settings
    configured = price_agent_settings(config.raw)
    return {**assistant_settings(config.raw),
            "provider": "local_claude" if configured["provider"] == "claude" else "local_codex",
            "model": configured["model"], "reasoning_effort": configured["reasoning_effort"],
            "research_concurrency": configured["research_concurrency"],
            "max_tool_loops": configured["max_model_calls"], "max_rest_calls": configured["max_rest_calls"],
            "max_web_calls": configured["max_web_calls"], "timeout_seconds": configured["timeout_seconds"]}


def _research_macro_probability(scope: str, language: str, *, allow_ai_assumptions=False):
    from .price_agent import price_agent_settings

    price_settings = price_agent_settings(config.raw)
    settings = {**assistant_settings(config.raw), **price_settings, "macro_probability": True,
                "allow_ai_assumptions": allow_ai_assumptions,
                "provider": "local_codex" if price_settings["provider"] == "codex" else "local_claude"}
    return research_probability(scope, language, settings)


@app.post("/api/market-research/macro-probability")
def research_macro_probability(request: Request, scope: str = Query(max_length=48), language: str = Query(default="en", pattern="^(en|he)$")):
    try:
        result = _research_macro_probability(scope, language, allow_ai_assumptions=True)
        if result.get("method") == "ai_assumption" and result.get("status") == "estimated":
            return macro_monitor_service.remember_estimate(result, request.state.auth_user["id"])
        return result
    except MacroResearchError as exc:
        code = str(exc)
        status = {"unknown_scenario": 422, "research_busy": 409, "ai_unavailable": 503}[code]
        raise HTTPException(status_code=status, detail={"code": code}) from exc


def _macro_monitor_today():
    return datetime.now(ZoneInfo("Asia/Jerusalem")).date()


@app.get("/api/market-research/macro-calibration")
def macro_forecast_history(request: Request, workflow: str = Query(min_length=1, max_length=64)):
    return macro_calibration.read(local_store, request.state.auth_user["id"], workflow)


@app.post("/api/market-research/macro-calibration")
def freeze_macro_forecast(payload: dict[str, Any], request: Request):
    try:
        return macro_calibration.freeze(local_store, request.state.auth_user["id"], payload)
    except macro_calibration.CalibrationError as exc:
        raise HTTPException(exc.status, detail={"code": str(exc)}) from exc


@app.post("/api/market-research/macro-calibration/{record_id}/outcome")
def resolve_macro_forecast(record_id: str, payload: dict[str, Any], request: Request):
    try:
        return macro_calibration.resolve(local_store, request.state.auth_user["id"], record_id, payload)
    except macro_calibration.CalibrationError as exc:
        raise HTTPException(exc.status, detail={"code": str(exc)}) from exc


def _macro_monitor_authorized(user_id):
    return any(user["id"] == user_id and user["enabled"] and not user["must_change_password"]
               and user["role"] in {"Admin", "Operator"} for user in auth_store.list_users())


def _macro_monitor_portfolio():
    currency = str(config.dashboard.get("base_currency") or "ILS").upper()
    before = (portfolio_cache_signature(), _portfolio_cache_generation, stress_risk_inputs.revision())
    if not before[0]:
        return None, currency
    with _portfolio_cache_lock:
        cached = _portfolio_cache or read_portfolio_cache()
    if cached and cached.get("signature") == before[0]:
        payload = cached.get("payload") or {}
    else:
        payload = _serialized_portfolio_payload(enriched_local_holdings(cached_only=True), "saved evidence")
    items = stress_risk_inputs.enrich(payload.get("items") or [])
    today = _macro_monitor_today()
    quotes = _risk_history_saved_fx(currency, items, [])["quotes"]
    wanted = {str((item.get("holding") or {}).get("currency") or "").upper() for item in items}
    missing = wanted.difference(macro_monitor.current_fx_rates(quotes, currency, today))
    for source in sorted(missing):
        if not re.fullmatch(r"[A-Z]{3}", source):
            continue
        pair = f"{source}/{currency}"
        quote, _ = hub().fx(pair)
        if quote:
            quotes.append({"pair": pair, "quote": quote})
    if before != (portfolio_cache_signature(), _portfolio_cache_generation, stress_risk_inputs.revision()):
        return None, currency
    return macro_monitor.positions_for_monitor(items, quotes, currency, today), currency


def _scheduled_macro_research(scope):
    try:
        return _research_macro_probability(scope, "en")
    except MacroResearchError:
        return {"status": "search_unavailable"}


macro_monitor_service = macro_monitor.MacroMonitor(
    local_store, _macro_monitor_authorized, _macro_monitor_portfolio,
    _scheduled_macro_research, _macro_monitor_today,
)


def _macro_monitor_status():
    status = macro_monitor_service.public_state()
    job = scheduler.get_job(macro_monitor.JOB_ID) if scheduler else None
    status["next_run"] = job.next_run_time.isoformat() if job and job.next_run_time else None
    return status


@app.put("/api/market-research/macro-monitor")
def save_macro_monitor(payload: dict[str, Any], request: Request):
    try:
        macro_monitor_service.save(payload, request.state.auth_user["id"])
    except ValueError as exc:
        raise HTTPException(status_code=422, detail={"code": "invalid_macro_monitor"}) from exc
    return _macro_monitor_status()


@app.post("/api/market-research/macro-monitor/run", status_code=202)
def run_macro_monitor():
    if not macro_monitor_service.start():
        raise HTTPException(status_code=409, detail={"code": "macro_monitor_unavailable"})
    return _macro_monitor_status()


security_enrichment = EnrichmentJobs(app, lambda: _enrichment_assistant_settings(),
                                    candidate_reader=lambda position_scope="open", **options: _ai_enrichment_candidates(position_scope, **options),
                                    security_fetcher=lambda candidate, field: _enrichment_research_security(candidate, field),
                                    research_tool_fetcher=lambda candidate, action, arguments: _enrichment_research_tool(candidate, action, arguments),
                                    source_hint_reader=lambda candidate: _enrichment_research_tool(candidate, "discover", {}).get("sources", []),
                                    event_writer=lambda event, **fields: _record_log("market-data", event, **fields),
                                    outcome_reader=lambda: _enrichment_outcomes(),
                                    outcome_writer=lambda outcomes, user_id, request_id, **kwargs: _save_enrichment_outcomes(outcomes, user_id, request_id, **kwargs))
credit_rating_jobs = credit_rating_service.manager(app, lambda: _enrichment_assistant_settings(),
    event_writer=lambda event, **fields: _record_log("market-data", "credit_" + event, **fields))


def _portfolio_ai_inventory(position_scope="open", *, ratings_only=False, data_types=None, refresh_policy="missing"):
    """Separate market-data eligibility from public company-rating coverage."""
    selected = set(data_types or (["company_ratings"] if ratings_only else ["prices", "profile", "company_ratings"]))
    scope_keys = _enrichment_scope_keys(position_scope) if "company_ratings" in selected else set()
    credit = [item for item in _credit_rating_inventory() if item["security_key"] in scope_keys] if "company_ratings" in selected else []
    if data_types is not None and refresh_policy != "refresh_existing":
        def needs_credit(candidate):
            from .credit_ratings import completed_negative_search
            response = credit_rating_service.read(candidate)
            if refresh_policy == "stale":
                return bool(credit_rating_service.missing(response))
            return any(not completed_negative_search(row) and (row.get("status") not in {"rated", "unrated", "withdrawn"}
                or row.get("status") == "rated" and row.get("outlook") in {None,"unknown"} and row.get("watch") in {None,"unknown"})
                for row in response.get("retrieved_ratings", []))
        credit = [item for item in credit if needs_credit(item)]
    market_types = [value for value in ("prices", "profile") if value in selected]
    options = {"data_types": market_types, "refresh_policy": refresh_policy} if data_types is not None or refresh_policy != "missing" else {}
    return {"market_items": _ai_enrichment_candidates(position_scope, **options)["items"] if market_types and not ratings_only else [],
            "credit_items": credit}


portfolio_ai_research = PortfolioAIResearch(security_enrichment, credit_rating_jobs, _portfolio_ai_inventory,
    event_writer=lambda event, **fields: _record_log("market-data", event, **fields))
# The public start/status routes coordinate all bounded children. The original
# REST-only child routes remain available for their owner-bound research tools.
app.include_router(portfolio_ai_research.router())
market_research_router = security_enrichment.router()
coordinated_paths = {security_enrichment.prefix + suffix for suffix in ("/ai", "/ai/{request_id}", "/ai/{request_id}/diagnostics", "/status")}
market_research_router.routes[:] = [route for route in market_research_router.routes if route.path not in coordinated_paths]
app.include_router(market_research_router)
app.include_router(credit_rating_jobs.router())

sovereign_rating_jobs = sovereign_rating_service.manager(app, lambda: _enrichment_assistant_settings(),
    event_writer=lambda event, **fields: _record_log("market-data", "sovereign_" + event, **fields))
country_rating_research = CountryRatingResearch(sovereign_rating_jobs, _country_research_inventory,
    lambda: _enrichment_assistant_settings(),
    event_writer=lambda event, **fields: _record_log("market-data", event, **fields))
country_rating_schedules = CountryRatingSchedules(
    lambda: local_store.get_preference("country_rating_schedule", {}),
    lambda value: local_store.set_preference("country_rating_schedule", value),
    lambda: scheduler, auth_store, country_rating_research,
    timezone=str(config.alerts.get("timezone") or "UTC"),
    logger=lambda event, **fields: _record_log("market-data", event, **fields))
app.include_router(country_rating_research.router())
app.include_router(country_rating_schedules.router())
sovereign_child_router = sovereign_rating_jobs.router()
sovereign_coordinated_paths = {sovereign_rating_jobs.prefix + suffix for suffix in ("/ai", "/ai/{request_id}", "/status")}
sovereign_child_router.routes[:] = [route for route in sovereign_child_router.routes if route.path not in sovereign_coordinated_paths]
app.include_router(sovereign_child_router)

risk_evidence_research = RiskEvidenceResearch(stress_risk_inputs, _credit_research_settings,
    credit_service=credit_rating_service, sovereign_service=sovereign_rating_service,
    changed=lambda: _portfolio_notifications.notify())
risk_evidence_jobs = risk_evidence_research.manager(app, lambda: _enrichment_assistant_settings(),
    event_writer=lambda event, **fields: _record_log("market-data", event, **fields))
risk_input_retrieval = RiskInputRetrieval(risk_evidence_research, risk_evidence_jobs,
    credit_rating_jobs, country_rating_research,
    event_writer=lambda event, **fields: _record_log("market-data", event, **fields))


def _portfolio_risk_country_inventory(position_scope="open", *, security_keys=None, refresh_policy="missing"):
    """Only countries relevant to this portfolio; capture after risk evidence."""
    selected = set(security_keys or [])
    codes = set() if selected else {normalize_country(row.get("location")) for row in local_store.list_accounts()}
    def collect(risk):
        country = (risk.get("country") or {}).get("country_code")
        if country:
            codes.add(country)
        for child in risk.get("lookthrough") or []:
            if isinstance(child, dict):
                collect((child.get("item") or {}).get("stress_risk") or child.get("risk_inputs") or child.get("risk") or {})
    for candidate in stress_risk_inputs.inventory():
        if selected and candidate["security_key"] not in selected:
            continue
        if position_scope == "open" and not candidate.get("has_open_position"):
            continue
        collect(stress_risk_inputs.read(candidate))
    rows = _country_research_inventory("all", refresh_policy=refresh_policy)
    return [row for row in rows if row.get("country_code") in codes]


portfolio_ai_research.risk_jobs = risk_input_retrieval
portfolio_ai_research.country_jobs = country_rating_research
portfolio_ai_research.country_inventory_reader = _portfolio_risk_country_inventory
risk_input_retrieval_schedules = RiskInputRetrievalSchedules(
    lambda: local_store.get_preference("risk_input_retrieval_schedule", {}),
    lambda value: local_store.set_preference("risk_input_retrieval_schedule", value),
    lambda: scheduler, auth_store, risk_input_retrieval,
    timezone=str(config.alerts.get("timezone") or "UTC"))
app.include_router(risk_evidence_jobs.router())
app.include_router(risk_input_retrieval.router())
app.include_router(risk_input_retrieval_schedules.router())


def _named_schedule_legacy_sources():
    return {"runtime": load_runtime_settings(),
        "risk_inputs": local_store.get_preference("risk_input_retrieval_schedule", {}),
        "country_ratings": local_store.get_preference("country_rating_schedule", {})}


def _named_schedule_legacy_writer(reference, row):
    common = {key: deepcopy(row[key]) for key in ("enabled", "schedule_config", "timezone", "language", "owner_id")}
    if reference.startswith("ai:"):
        scope = reference.split(":", 1)[1]
        runtime = load_runtime_settings()
        collection = {key: ai_enrichment_schedule_settings(key, runtime=runtime) for key in AI_ENRICHMENT_SCOPES}
        collection[scope] = {**common, "position_scope": scope}
        runtime.update(ai_enrichment_schedules=collection, ai_enrichment_schedule=collection[scope])
        save_runtime_settings(runtime)
    else:
        key = "risk_input_retrieval_schedule" if reference == "risk_inputs" else "country_rating_schedule"
        if reference == "risk_inputs":
            common.update(mode=row["mode"], security_keys=row["security_keys"], batch_cursor=row.get("batch_cursor", 0))
        else:
            common["country_scope"] = "all" if row["country_scope"] == "selected" else row["country_scope"]
        local_store.set_preference(key, common)


def _named_schedule_inventory():
    return [row for row in _stress_risk_inventory()
        if str(row.get("stock_market") or "").upper() != "PRIVATE"
        and str(row.get("asset_class") or "").upper() not in {"CASH", "CURRENCY", "PRIVATE_STOCK", "EMPLOYEE_STOCK_OPTION", "STOCK_OPTION"}]


research_schedules = ResearchSchedules(
    lambda: local_store.get_preference("research_schedules_v1", {}),
    lambda value: local_store.set_preference("research_schedules_v1", value),
    lambda: scheduler, lambda: auth_store, portfolio_ai_research, risk_input_retrieval, country_rating_research,
    legacy_reader=_named_schedule_legacy_sources, legacy_writer=_named_schedule_legacy_writer,
    inventory_reader=_named_schedule_inventory, timezone=str(config.alerts.get("timezone") or "UTC"))
country_rating_schedules.replacement = research_schedules
risk_input_retrieval_schedules.replacement = research_schedules
app.include_router(research_schedules.router())


AI_ENRICHMENT_JOB_ID = "ai-missing-data-enrichment"  # Legacy singleton, removed on reconciliation.
AI_ENRICHMENT_SCOPES = ("open", "all")
_ai_schedule_lock = RLock()


def _ai_enrichment_scope(position_scope: Any) -> str:
    if not isinstance(position_scope, str) or position_scope not in AI_ENRICHMENT_SCOPES:
        raise HTTPException(400, "invalid_schedule")
    return position_scope


def ai_enrichment_job_id(position_scope: str) -> str:
    return f"{AI_ENRICHMENT_JOB_ID}:{position_scope}"


def ai_enrichment_schedule_settings(position_scope: str | None = None, *, runtime: dict[str, Any] | None = None) -> dict[str, Any]:
    runtime = load_runtime_settings() if runtime is None else runtime
    legacy = runtime.get("ai_enrichment_schedule", {})
    legacy = legacy if isinstance(legacy, dict) else {}
    if position_scope is None:
        position_scope = legacy.get("position_scope", "open")
        if position_scope not in AI_ENRICHMENT_SCOPES:
            position_scope = "open"
    position_scope = _ai_enrichment_scope(position_scope)
    collection = runtime.get("ai_enrichment_schedules")
    # A legacy singleton belongs only to its saved scope. Reading it must not
    # turn on a second schedule, and an authoritative collection must not revive
    # a stale singleton after restore or removal of a row.
    if isinstance(collection, dict):
        raw = collection.get(position_scope, {})
    else:
        raw = legacy if legacy.get("position_scope", "open") == position_scope else {}
    raw = raw if isinstance(raw, dict) else {}
    return {"enabled": bool(raw.get("enabled", False)),
            "schedule_config": normalize_schedule(raw.get("schedule_config") or {"frequency": "daily", "hour": 8, "minute": 0}),
            "timezone": str(raw.get("timezone") or config.alerts.get("timezone") or "UTC"),
            "position_scope": position_scope, "language": raw.get("language", "en"),
            "owner_id": raw.get("owner_id", "")}


def ai_enrichment_schedule_status(position_scope: str | None = None) -> dict[str, Any]:
    runtime = load_runtime_settings()
    selected_scope = ai_enrichment_schedule_settings(position_scope, runtime=runtime)["position_scope"]
    items = []
    for scope in AI_ENRICHMENT_SCOPES:
        settings = ai_enrichment_schedule_settings(scope, runtime=runtime)
        settings.pop("owner_id", None)
        job = scheduler.get_job(ai_enrichment_job_id(scope)) if scheduler else None
        replacement = research_schedules.legacy_status("ai:" + scope) if research_schedules.is_migrated() else None
        items.append({**settings, "next_run": replacement.get("next_run") if replacement else job.next_run_time.isoformat() if job and job.next_run_time else None})
    selected = next(item for item in items if item["position_scope"] == selected_scope)
    return {**selected, "items": items}


def run_scheduled_ai_enrichment(position_scope: str | None = None) -> None:
    settings = ai_enrichment_schedule_settings(position_scope)
    if not settings["enabled"]:
        return
    if research_schedules.is_migrated():
        replacement = research_schedules.legacy_status("ai:" + settings["position_scope"])
        if replacement:
            research_schedules.run(replacement["id"])
        return

    def credentials():
        token, csrf = auth_store.scheduled_session(settings["owner_id"])
        return ({"cookie": f"{SESSION_COOKIE_NAME}={token}", "x-csrf-token": csrf}, lambda: auth_store.logout(token))

    try:
        portfolio_ai_research.start(settings["owner_id"], {}, settings["language"], settings["position_scope"],
                                    scheduled_credentials=credentials)
    except PermissionError:
        _record_log("market-data", "security_ai_schedule_skipped", code="owner_not_authorized", position_scope=settings["position_scope"])
    except HTTPException as exc:
        _record_log("market-data", "security_ai_schedule_skipped", code="busy" if exc.status_code == 409 else "request_failed", position_scope=settings["position_scope"])


def configure_ai_enrichment_job() -> None:
    if research_schedules.is_migrated():
        research_schedules.configure()
        return
    if scheduler is None:
        return
    runtime = load_runtime_settings()
    for identifier in [AI_ENRICHMENT_JOB_ID, *(ai_enrichment_job_id(scope) for scope in AI_ENRICHMENT_SCOPES)]:
        try:
            scheduler.remove_job(identifier)
        except Exception:
            pass
    for scope in AI_ENRICHMENT_SCOPES:
        settings = ai_enrichment_schedule_settings(scope, runtime=runtime)
        if settings["enabled"]:
            scheduler.add_job(run_scheduled_ai_enrichment, schedule_trigger(settings["schedule_config"], settings["timezone"]),
                              args=[scope], id=ai_enrichment_job_id(scope), replace_existing=True, max_instances=1,
                              coalesce=True, misfire_grace_time=60)


@app.get("/api/settings/ai-enrichment-schedule")
def get_ai_enrichment_schedule(position_scope: str | None = None):
    return ai_enrichment_schedule_status(position_scope)


@app.put("/api/settings/ai-enrichment-schedule")
def update_ai_enrichment_schedule(request: Request, payload: dict[str, Any]):
    owner = getattr(request.state, "auth_user", None)
    if not owner:
        raise HTTPException(401, "authentication_required")
    if owner.get("role") not in {"Admin", "Operator"}:
        raise HTTPException(403, "read_only")
    with _ai_schedule_lock:
        runtime = load_runtime_settings()
        selected_scope = payload.get("position_scope") if "position_scope" in payload else ai_enrichment_schedule_settings(runtime=runtime)["position_scope"]
        selected_scope = _ai_enrichment_scope(selected_scope)
        settings = ai_enrichment_schedule_settings(selected_scope, runtime=runtime)
        previous_schedule, previous_timezone = settings["schedule_config"], settings["timezone"]
        for key in ("enabled", "schedule_config", "timezone", "language"):
            if key in payload:
                settings[key] = payload[key]
        try:
            if not isinstance(settings["enabled"], bool):
                raise ValueError("Invalid enabled flag")
            try:
                settings["schedule_config"] = normalize_schedule(settings["schedule_config"])
                schedule_trigger(settings["schedule_config"], settings["timezone"])
            except (ValueError, TypeError, ZoneInfoNotFoundError):
                if settings["enabled"]:
                    raise
                settings["schedule_config"], settings["timezone"] = previous_schedule, previous_timezone
            if settings["language"] not in {"he", "en"}:
                raise ValueError("Invalid schedule language")
        except (ValueError, TypeError, ZoneInfoNotFoundError) as exc:
            raise HTTPException(400, "invalid_schedule") from exc
        settings["owner_id"] = owner["id"]
        collection = {scope: ai_enrichment_schedule_settings(scope, runtime=runtime) for scope in AI_ENRICHMENT_SCOPES}
        collection[selected_scope] = settings
        runtime["ai_enrichment_schedules"] = collection
        # Retain the selected row for singleton clients without making it the
        # source of truth for another scope.
        runtime["ai_enrichment_schedule"] = settings
        save_runtime_settings(runtime)
        if research_schedules.is_migrated():
            research_schedules.import_legacy("ai:" + selected_scope)
        configure_ai_enrichment_job()
        return ai_enrichment_schedule_status(selected_scope)


def _with_local_valuation(reader):
    """One coherent dashboard valuation view for current reports and history.

    The deferred portfolio path uses retained market data only and shares the
    existing bounded background refresh. Period close backfills run outside
    these locks. Revision checks also cover mutations whose SQLite writes
    predate cache invalidation, and the PDF captures summary and history together.
    """
    for _attempt in range(2):
        with _portfolio_cache_lock, local_store._sync_lock:
            before = (portfolio_cache_signature(), _portfolio_cache_generation)
            items = portfolio_payload(defer_enrichment=True).get("items", [])
            result = reader(items)
            if before == (portfolio_cache_signature(), _portfolio_cache_generation):
                return result
    raise HTTPException(status_code=409, detail="Portfolio changed while loading; retry the request")


@app.get("/api/local/account-trends")
def local_account_trends(
    account_id: str = "",
    account_type: str = "",
    location: str = "",
    person_id: str = "",
    person_name: str = "",
    date_from: str = "",
    date_to: str = "",
    include_prior_cash: bool = False,
):
    from_date = _clamped_history_start(date_from)
    to_date = _parse_query_date(date_to) or datetime.now(ZoneInfo("Asia/Jerusalem")).date()
    if to_date < from_date:
        to_date = from_date
    return _with_local_valuation(lambda items: local_store.account_trends(
        {
            "account_id": account_id,
            "account_type": account_type,
            "location": location,
            "person_id": person_id,
            "person_name": person_name,
            "from": from_date.isoformat(),
            "to": to_date.isoformat(),
        }, valuation_items=items, include_cash_movements=True, include_prior_cash=include_prior_cash,
    ))


@app.get("/api/local/bond-redemption-schedule")
def get_bond_redemption_schedule(symbol: str, stock_market: str):
    try:
        return local_store.bond_redemption_schedule(symbol, stock_market)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.put("/api/local/bond-redemption-schedule")
def put_bond_redemption_schedule(symbol: str, stock_market: str, payload: dict[str, Any]):
    from .bond_redemptions import RedemptionConflict

    try:
        return local_store.bond_redemption_schedule(symbol, stock_market, payload)
    except RedemptionConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/api/local/account-snapshots")
def list_account_snapshots(
    account_id: str = "",
    account_type: str = "",
    location: str = "",
    person_id: str = "",
    person_name: str = "",
    date_from: str = "",
    date_to: str = "",
):
    from_date = _parse_query_date(date_from) or HISTORY_START_DATE
    to_date = _parse_query_date(date_to) or date.today()
    if to_date < from_date:
        to_date = from_date
    return {
        "items": _with_local_valuation(lambda items: local_store.list_account_snapshots(
            {
                "account_id": account_id,
                "account_type": account_type,
                "location": location,
                "person_id": person_id,
                "person_name": person_name,
                "from": from_date.isoformat(),
                "to": to_date.isoformat(),
            }, valuation_items=items,
        ))
    }


@app.post("/api/local/account-snapshots")
def save_account_snapshot(payload: dict[str, Any]):
    payload = payload or {}
    try:
        return local_store.save_account_snapshot(payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/local/account-snapshots/capture")
def capture_account_snapshots(payload: dict[str, Any] | None = None):
    payload = payload or {}
    snapshot_day = _parse_query_date(payload.get("snapshot_date") or payload.get("date") or "")
    if snapshot_day and snapshot_day < HISTORY_START_DATE:
        raise HTTPException(status_code=400, detail=f"Account history starts at {HISTORY_START_DATE.isoformat()}")
    if payload.get("investment_only") is True:
        return local_store.capture_daily_snapshots(snapshot_day, investment_only=True)
    return local_store.capture_daily_snapshots(snapshot_day)


@app.delete("/api/local/account-snapshots/{account_id}/{snapshot_date}")
def delete_account_snapshot(account_id: str, snapshot_date: str):
    if not local_store.delete_account_snapshot(account_id, snapshot_date):
        raise HTTPException(status_code=404, detail="Snapshot not found")
    return {"deleted": True}


def _report_manual_quote_allowed(holding):
    return _normal_manual_api(holding) and _manual_api_currency_compatible(holding)


@app.get("/api/local/reports")
def local_reports(
    account_id: str = "",
    location: str = "",
    person_id: str = "",
    person_name: str = "",
):
    return _with_local_valuation(lambda items: local_store.reports(
        {
            "account_id": account_id,
            "account_type": "Investment",
            "location": location,
            "person_id": person_id,
            "person_name": person_name,
        }, valuation_items=items, manual_quote_allowed=_report_manual_quote_allowed,
    ))


def _period_close_args(listing):
    alias = listing.get("secondary_symbol") or ""
    if listing["data_source"] == "MANUAL" and not alias and not _normal_manual_api(listing):
        return None
    return {"secondary_symbol": alias, "stock_market": listing["stock_market"],
            "currency": listing["currency"], "asset_class": listing["asset_class"]}


def _cached_period_closes(listing, start, end):
    args = _period_close_args(listing)
    return hub().cached_valuation_closes(listing["symbol"], start, end, **args) if args else {}


_period_close_pool = ThreadPoolExecutor(max_workers=4, thread_name_prefix="period-close")
_period_close_capacity = Condition()
_period_close_jobs = {}
_PERIOD_CLOSE_JOB_LIMIT = 12


def _release_period_close_job(key, future):
    with _period_close_capacity:
        if _period_close_jobs.get(key) is future:
            del _period_close_jobs[key]
            _period_close_capacity.notify_all()


def _run_period_backfills(actions):
    futures = set()
    for key, action in actions:
        with _period_close_capacity:
            _period_close_capacity.wait_for(lambda: key in _period_close_jobs
                                            or len(_period_close_jobs) < _PERIOD_CLOSE_JOB_LIMIT)
            future = _period_close_jobs.get(key)
            if future is None:
                future = _period_close_pool.submit(action)
                _period_close_jobs[key] = future
                future.add_done_callback(lambda done, job=key: _release_period_close_job(job, done))
            futures.add(future)
    for future in futures:
        future.result()


def _period_view_with_backfill(reader, backfill):
    from .account_performance import MAX_MARK_AGE_DAYS

    market = hub()
    closes, rates = {}, {}

    def collect_close(identity, end):
        listing = local_store._period_listing(*identity)
        args = _period_close_args(listing) if listing else None
        if args and market.can_backfill_valuation_closes(listing["symbol"], **args):
            start = date.fromordinal(max(1, end.toordinal() - MAX_MARK_AGE_DAYS))
            symbol = listing["symbol"]
            closes[(market, "close", symbol, end, tuple(args.items()))] = partial(
                market.backfill_valuation_closes, symbol, start, end, **args)

    def collect_fx(currency, start, end):
        rates[(market, "fx", currency, start, end)] = partial(market.backfill_period_fx, currency, start, end)

    def read(items):
        closes.clear()
        rates.clear()
        return reader(items, cached_closes=_cached_period_closes, missing_close=collect_close,
                      cached_fx=getattr(market, "cached_period_fx", None), missing_fx=collect_fx)

    result = _with_local_valuation(read)
    if backfill and (closes or rates):
        _run_period_backfills([*rates.items(), *closes.items()])
        result = _with_local_valuation(read)
    return {**result, "historical_prices_missing": bool(closes), "historical_fx_missing": bool(rates)}


@app.get("/api/local/portfolio-card")
def local_portfolio_card(period: str = "month", date_from: str = "", date_to: str = "", backfill: bool = False):
    from .account_performance import card_period_dates

    today = datetime.now(ZoneInfo("Asia/Jerusalem")).date()
    try:
        if period != "custom" and (date_from or date_to):
            raise ValueError("Explicit dates require a custom period")
        dates = card_period_dates(period, today, _parse_query_date(date_from), _parse_query_date(date_to))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return _period_view_with_backfill(lambda items, **market_data: local_store.portfolio_card(
        period, today, items, cached_dividends=hub().cached_view().dividend_calendar,
        period_dates=dates, **market_data,
    ), backfill)


@app.get("/api/local/report-view")
def local_report_view(
    account_id: str = "",
    location: str = "",
    person_id: str = "",
    person_name: str = "",
    date_from: str = "",
    date_to: str = "",
    backfill: bool = False,
):
    """Build the displayed report, chart and history table from one revision."""
    from_date, to_date = _portfolio_report_dates(date_from, date_to)
    filters = {
        "account_id": account_id,
        "account_type": "Investment",
        "location": location,
        "person_id": person_id,
        "person_name": person_name,
    }
    history_filters = {**filters, "from": from_date.isoformat(), "to": to_date.isoformat()}
    snapshot_filters = {**history_filters, "from": (from_date - timedelta(days=1)).isoformat()}
    return _period_view_with_backfill(lambda items, **market_data: {
        "report": local_store.reports({**filters, "performance_from": from_date, "performance_to": to_date},
                                      valuation_items=items, **market_data,
                                      manual_quote_allowed=_report_manual_quote_allowed),
        "trend": local_store.account_trends(history_filters, valuation_items=items, calculation_start=HISTORY_START_DATE,
                                            include_cash_movements=True),
        "snapshots": {"items": local_store.list_account_snapshots(snapshot_filters, valuation_items=items)},
    }, backfill)


def _portfolio_report_dates(date_from, date_to):
    today = datetime.now(ZoneInfo("Asia/Jerusalem")).date()
    end = _parse_query_date(date_to) if date_to else today
    start = _parse_query_date(date_from)
    if not date_from and end and end.toordinal() > 29:
        start = end - timedelta(days=29)
    if start is None or end is None or start == date.min or start > end or end > today:
        raise HTTPException(status_code=400, detail="Invalid report date range")
    return start, end


@app.get("/api/local/reports.pdf")
def local_reports_pdf(
    account_id: str = "",
    location: str = "",
    person_id: str = "",
    person_name: str = "",
    date_from: str = "",
    date_to: str = "",
    language: str = "en",
):
    from_date, to_date = _portfolio_report_dates(date_from, date_to)
    filters = {
        "account_id": account_id,
        "account_type": "Investment",
        "location": location,
        "person_id": person_id,
        "person_name": person_name,
    }
    report, trend = _with_local_valuation(lambda items: (
        local_store.reports({**filters, "performance_from": from_date, "performance_to": to_date},
                            valuation_items=items, cached_closes=_cached_period_closes,
                            cached_fx=getattr(hub(), "cached_period_fx", None),
                            manual_quote_allowed=_report_manual_quote_allowed),
        local_store.account_trends({**filters, "from": from_date.isoformat(), "to": to_date.isoformat()},
                                   valuation_items=items, calculation_start=HISTORY_START_DATE),
    ))
    content = build_portfolio_report_pdf(
        report,
        trend,
        date_from=from_date.isoformat(),
        date_to=to_date.isoformat(),
        language=language,
    )
    filename = f"portfolio-report-{date.today().isoformat()}.pdf"
    return Response(
        content=content,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.get("/api/local/funds")
def list_local_funds():
    return {"items": local_store.list_funds()}


@app.post("/api/local/funds")
def save_local_fund(payload: dict[str, Any]):
    try:
        result = local_store.save_fund(payload or {})
        clear_portfolio_cache()
        return result
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/local/funds/{fund_id}/amount-history")
def list_local_fund_amount_history(fund_id: str):
    try:
        items = local_store.list_fund_amount_history(fund_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    fund = next((item for item in local_store.list_funds() if item["id"] == fund_id), None)
    if not fund:
        raise HTTPException(status_code=404, detail="Fund record not found")
    return {"fund": fund, "items": items}


@app.post("/api/local/funds/{fund_id}/amount-history")
def save_local_fund_amount_history(fund_id: str, payload: dict[str, Any]):
    try:
        result = local_store.save_fund_amount_history(fund_id, payload or {})
        clear_portfolio_cache()
        return result
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.put("/api/local/funds/{fund_id}/amount-history/{history_id}")
def update_local_fund_amount_history(fund_id: str, history_id: str, payload: dict[str, Any]):
    try:
        result = local_store.save_fund_amount_history(fund_id, payload or {}, history_id)
        clear_portfolio_cache()
        return result
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.delete("/api/local/funds/{fund_id}/amount-history/{history_id}")
def delete_local_fund_amount_history(fund_id: str, history_id: str):
    if not local_store.delete_fund_amount_history(fund_id, history_id):
        raise HTTPException(status_code=404, detail="Fund history point not found")
    clear_portfolio_cache()
    return {"deleted": True}


@app.post("/api/local/pension-simulate")
def simulate_pension(payload: dict[str, Any]):
    try:
        return local_store.simulate_pension(payload or {})
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.delete("/api/local/funds/{fund_id}")
def delete_local_fund(fund_id: str):
    if not local_store.delete_fund(fund_id):
        raise HTTPException(status_code=404, detail="Fund record not found")
    clear_portfolio_cache()
    return {"deleted": True}


@app.get("/api/fx")
def fx():
    pairs = [item for item in config.dashboard.get("display_currencies", []) if "/" in item]
    quotes = []
    for pair in pairs:
        quote, status = hub().fx(pair)
        if re.fullmatch(r"[A-Z]{3}/ILS", pair) and not pair.startswith("ILS/"):
            try:
                record_current_fx_quote(local_store, pair, quote, status)
            except VarFxError as exc:
                logger.warning("Current FX quote was not recorded for %s: %s", pair, str(exc))
        quotes.append({"pair": pair, "quote": quote, "status": status})
    return {"quotes": quotes}


def _default_banner_items() -> list[dict[str, str]]:
    return [
        {"label": "USD/ILS", "type": "fx", "symbol": "USD/ILS"},
        {"label": "EUR/ILS", "type": "fx", "symbol": "EUR/ILS"},
    ]


def _configured_banner_items() -> list[dict[str, Any]]:
    items = config.dashboard.get("banner_items") or _default_banner_items()
    return [item for item in items if isinstance(item, dict) and item.get("symbol")]


def _resolve_banner_items(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    resolved = []
    for item in items[:24]:
        symbol = str(item.get("symbol") or "").strip()
        if not symbol:
            continue
        item_type = str(item.get("type") or ("fx" if "/" in symbol else "quote")).lower()
        if item_type == "fx":
            quote, status = hub().fx(symbol)
            value = quote.get("rate")
            timestamp = quote.get("time")
        else:
            quote, status = hub().quote(symbol)
            value = quote.get("price")
            timestamp = quote.get("time")
        if type(timestamp) in (int, float):
            try:
                timestamp = datetime.fromtimestamp(timestamp, timezone.utc).isoformat() if math.isfinite(timestamp) else None
            except (ValueError, OverflowError, OSError):
                timestamp = None
        from .banner_catalog import catalog_item
        catalog = catalog_item(symbol, item_type) or {}
        resolved.append(
            {
                "label": item.get("label") or symbol,
                "type": item_type,
                "symbol": symbol,
                "value": value,
                "currency": quote.get("currency"),
                "change": quote.get("change"),
                "changes_percentage": quote.get("changes_percentage"),
                "time": timestamp,
                "status": status,
                "catalog_id": catalog.get("id"),
                "unit": catalog.get("unit"),
                "unit_he": catalog.get("unit_he"),
                "instrument_type": quote.get("instrument_type"),
                "quote_unit": quote.get("quote_unit"),
                "source_name": quote.get("name"),
            }
        )
    return resolved


@app.get("/api/banner/catalog")
def get_banner_catalog():
    """Authenticated static discovery; never fetches quotes or changes settings."""
    from .banner_catalog import banner_catalog
    return banner_catalog()


@app.get("/api/banner")
def banner(resolve: bool = True):
    items = _configured_banner_items()
    # Let clients paint the configured selection before starting independent quotes.
    return {"configured": items, "items": _resolve_banner_items(items) if resolve else []}


@app.post("/api/banner/resolve")
def resolve_banner(payload: dict[str, Any]):
    items = payload.get("items") if isinstance(payload, dict) else []
    if not isinstance(items, list):
        items = []
    return {"items": _resolve_banner_items(items)}


@app.get("/api/banner/history")
def banner_history(type: str, symbol: str):
    """Read source-observed 1/3/5-year ranges on demand; no portfolio edits."""
    from .banner_history import resolve_banner_history, validate_identity
    try:
        kind, requested = validate_identity(type, symbol)
        return resolve_banner_history(hub(), kind, requested)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/cache")
def cache_status():
    return hub().cache_status()


@app.get("/api/company-logo")
def company_logo(symbol: str, stock_market: str = "", secondary_symbol: str = ""):
    safe_symbol = _safe_symbol(symbol)
    safe_secondary_symbol = str(secondary_symbol or "").strip().upper()
    if len(safe_secondary_symbol) > 24 or any(
        char for char in safe_secondary_symbol if not (char.isalnum() or char in ".-:")
    ):
        raise HTTPException(status_code=400, detail="Secondary symbol contains unsupported characters")
    safe_stock_market = str(stock_market or "").strip().upper()
    if len(safe_stock_market) > 24 or any(
        char for char in safe_stock_market if not (char.isalnum() or char in ".-")
    ):
        raise HTTPException(status_code=400, detail="Stock market must contain only letters, numbers, dots, or dashes")
    logo = company_logo_service().get_or_resolve(
        safe_symbol,
        secondary_symbol=safe_secondary_symbol,
        stock_market=safe_stock_market,
    )
    if logo.get("status") != "ready" or not logo.get("image"):
        return Response(status_code=404)
    return Response(
        content=logo["image"],
        media_type=logo["mime_type"],
        headers={"X-Content-Type-Options": "nosniff"},
    )


@app.get("/api/settings")
def settings_status():
    return {
        "cache": hub().cache_status(),
        "local_db": local_store.status(),
        "backup": backup_status(),
        "dividends": dividend_status(),
        "api_access": auth_store.api_access(),
        "mcp_access": auth_store.mcp_access(),
        "integration_access": auth_store.integration_access(),
    }


@app.get("/api/settings/api-access")
def api_access_settings():
    return {**auth_store.api_access(), "modes": list(API_ACCESS_MODES), "token_endpoint": "/api/auth/token"}


@app.put("/api/settings/api-access")
def update_api_access_settings(payload: dict[str, Any]):
    try:
        return auth_store.set_api_access_mode((payload or {}).get("mode"))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/settings/mcp-access")
def mcp_access_settings():
    return {**auth_store.mcp_access(), "modes": list(API_ACCESS_MODES), "token_endpoint": "/api/auth/token"}


@app.put("/api/settings/mcp-access")
def update_mcp_access_settings(payload: dict[str, Any]):
    try:
        return auth_store.set_mcp_access_mode((payload or {}).get("mode"))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/settings/integration-access")
def integration_access_settings():
    return {
        **auth_store.integration_access(),
        "modes": list(API_ACCESS_MODES),
        "token_endpoint": "/api/auth/token",
    }


@app.put("/api/settings/integration-access")
def update_integration_access_settings(payload: dict[str, Any]):
    payload = payload or {}
    try:
        return auth_store.set_integration_access_modes(payload.get("rest_mode"), payload.get("mcp_mode"))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.put("/api/settings/backup")
def update_backup_settings(payload: dict[str, Any]):
    payload = payload or {}
    settings = load_runtime_settings()
    backup = {**default_backup_settings(), **settings.get("backup", {})}
    previous_schedule = {key: backup[key] for key in ("schedule", "schedule_config", "timezone")}
    if "enabled" in payload:
        if not isinstance(payload["enabled"], bool):
            raise HTTPException(400, "invalid_schedule")
        backup["enabled"] = payload["enabled"]
    try:
        if "schedule_config" in payload:
            if not isinstance(payload["schedule_config"], dict):
                raise ValueError("Invalid schedule configuration")
            backup["schedule_config"] = backup_schedule_config(payload["schedule_config"])
            backup["schedule"] = backup_cron_from_config(backup["schedule_config"])
        if "schedule" in payload:
            if not isinstance(payload["schedule"], str):
                raise ValueError("Invalid cron expression")
            backup["schedule"] = payload["schedule"].strip()
            backup["schedule_config"] = backup_schedule_config_from_cron(backup["schedule"])
        if "timezone" in payload:
            backup["timezone"] = payload["timezone"]
        # Validate the final candidate even for legacy cron or timezone-only
        # requests, before either runtime settings or preferences are written.
        ZoneInfo(backup["timezone"])
        CronTrigger.from_crontab(backup["schedule"], timezone=backup["timezone"])
    except (ValueError, TypeError, ZoneInfoNotFoundError) as exc:
        if backup["enabled"]:
            raise HTTPException(400, "invalid_schedule") from exc
        # Disabling must work with an unfinished editor draft. Keep the last
        # valid recurrence and timezone rather than persisting malformed input.
        backup.update(previous_schedule)
    if "missed_policy" in payload:
        policy = str(payload.get("missed_policy") or "wait")
        backup["missed_policy"] = policy if policy in {"wait", "run"} else "wait"
    if "keep" in payload:
        backup["keep"] = max(int(payload.get("keep") or 1), 1)
    settings["backup"] = backup
    save_runtime_settings(settings)
    local_store.set_preference(BACKUP_SETTINGS_PREF_KEY, backup)
    try:
        configure_backup_job()
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return backup_status()


@app.get("/api/settings/client-state")
def get_client_state():
    state = local_store.get_preference(CLIENT_STATE_PREF_KEY, {})
    return {"state": state if isinstance(state, dict) else {}}


@app.put("/api/settings/client-state")
def save_client_state(payload: dict[str, Any]):
    if not isinstance(payload, dict):
        raise HTTPException(status_code=400, detail="Client state must be an object")
    return local_store.set_preference(CLIENT_STATE_PREF_KEY, payload)


@app.get("/api/local/export")
def export_local_data():
    data = local_store.export_data()
    filename = f"portfolio-data-{data['exported_at'][:10]}.json"
    return Response(
        content=json.dumps(data, indent=2, default=str),
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.post("/api/local/import")
def import_local_data(payload: dict[str, Any]):
    try:
        result = local_store.import_data(payload or {})
        restore_backup_settings_from_preferences()
        company_outlook_report_checks.configure()
        holdings_outlook_runs.configure()
        local_store.capture_daily_snapshots()
        clear_portfolio_cache()
        return result
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/local/backups")
def list_local_backups():
    return {"backup": backup_status()}


@app.get("/api/local/backups.zip")
def download_local_backups_zip():
    return backup_archive_response()


def _require_same_origin_restore(request: Request) -> None:
    if request.headers.get("sec-fetch-site", "").lower() == "cross-site":
        raise HTTPException(status_code=403, detail="Cross-site full restore requests are not allowed")
    origin = request.headers.get("origin")
    if origin:
        expected = f"{request.url.scheme}://{request.url.netloc}"
        if origin.rstrip("/") != expected.rstrip("/"):
            raise HTTPException(status_code=403, detail="Full restore must be started from this application")


async def _full_backup_request_body(request: Request) -> bytes:
    content_length = request.headers.get("content-length")
    if content_length:
        try:
            if int(content_length) > MAX_FULL_BACKUP_COMPRESSED_BYTES:
                raise HTTPException(status_code=413, detail="The backup ZIP is larger than the supported restore limit")
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid Content-Length header")
    payload = await request.body()
    if len(payload) > MAX_FULL_BACKUP_COMPRESSED_BYTES:
        raise HTTPException(status_code=413, detail="The backup ZIP is larger than the supported restore limit")
    return payload


@app.post("/api/local/backups/inspect")
async def inspect_local_full_backup(request: Request):
    try:
        return inspect_full_backup(await _full_backup_request_body(request))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/local/backups/restore")
async def restore_local_full_backup(request: Request):
    _require_same_origin_restore(request)
    if request.headers.get("x-restore-confirm") != FULL_RESTORE_CONFIRMATION:
        raise HTTPException(status_code=400, detail="Explicit full-restore confirmation is required")
    payload = await _full_backup_request_body(request)
    try:
        return restore_full_backup(payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.get("/api/local/backups/{filename}")
def download_local_backup(filename: str):
    path = backup_download_path(filename)
    media_type = "application/zip" if path.suffix.lower() == ".zip" else "application/json"
    return FileResponse(path, media_type=media_type, filename=path.name)


@app.post("/api/local/backups")
def run_local_backup():
    backup = load_runtime_settings()["backup"]
    return write_runtime_backup(int(backup.get("keep") or 100))


MARKET_SCREENER_FINANCIAL_FILTERS = {
    "annualNetIncomeMoreThan",
    "profitMarketCapMoreThan",
    "profitMarketCapLowerThan",
    "priceEarningsLowerThan",
    "revenueGrowthMoreThan",
    "netIncomeGrowthMoreThan",
    "netMarginMoreThan",
    "freeCashFlowMoreThan",
    "freeCashFlowYieldMoreThan",
    "debtRevenueLowerThan",
    "currentRatioMoreThan",
}

MARKET_SCREENER_NUMERIC_FILTERS = {
    "priceMoreThan": ("price", "min", "minimum price"),
    "priceLowerThan": ("price", "max", "maximum price"),
    "marketCapMoreThan": ("market_cap", "min", "minimum market cap"),
    "marketCapLowerThan": ("market_cap", "max", "maximum market cap"),
    "dividendYieldMoreThan": ("dividend_yield_percent", "min", "minimum dividend yield"),
    "dividendYieldLowerThan": ("dividend_yield_percent", "max", "maximum dividend yield"),
    "annualNetIncomeMoreThan": ("annual_net_income", "min", "minimum annual net profit"),
    "profitMarketCapMoreThan": ("profit_market_cap_percent", "min", "minimum profit / market cap"),
    "profitMarketCapLowerThan": ("profit_market_cap_percent", "max", "maximum profit / market cap"),
    "priceEarningsLowerThan": ("price_earnings_ratio", "max", "maximum P/E"),
    "revenueGrowthMoreThan": ("revenue_growth_percent", "min", "minimum revenue growth"),
    "netIncomeGrowthMoreThan": ("net_income_growth_percent", "min", "minimum profit growth"),
    "netMarginMoreThan": ("net_margin_percent", "min", "minimum net margin"),
    "freeCashFlowMoreThan": ("free_cash_flow", "min", "minimum free cash flow"),
    "freeCashFlowYieldMoreThan": ("free_cash_flow_yield_percent", "min", "minimum free-cash-flow yield"),
    "debtRevenueLowerThan": ("debt_to_revenue_percent", "max", "maximum debt / revenue"),
    "currentRatioMoreThan": ("current_ratio", "min", "minimum current ratio"),
    "betaLowerThan": ("beta", "max", "maximum beta"),
    "volumeMoreThan": ("volume", "min", "minimum volume"),
}

MARKET_SCREENER_SORT_FIELDS = {
    "market_cap": "market_cap",
    "dividend_yield": "dividend_yield_percent",
    "annual_profit": "annual_net_income",
    "profit_market_cap": "profit_market_cap_percent",
    "revenue_growth": "revenue_growth_percent",
    "profit_growth": "net_income_growth_percent",
    "net_margin": "net_margin_percent",
    "free_cash_flow": "free_cash_flow",
    "price": "price",
    "beta": "beta",
    "symbol": "symbol",
}


def _market_screener_number(criteria: dict[str, Any], key: str) -> float | None:
    return _number_or_none(criteria.get(key))


def _market_screener_needs_financials(criteria: dict[str, Any]) -> bool:
    return bool(str(criteria.get("query") or "").strip()) or any(_market_screener_number(criteria, key) is not None for key in MARKET_SCREENER_FINANCIAL_FILTERS)


def _market_screener_annual_dividend(rows: list[dict[str, Any]]) -> float | None:
    dated: list[tuple[date, float]] = []
    undated: list[float] = []
    cutoff = date.today() - timedelta(days=370)
    for row in rows or []:
        amount = _number_or_none(row.get("amount") or row.get("dividend") or row.get("adjDividend"))
        if amount is None:
            continue
        paid_on = _parse_query_date(str(row.get("date") or row.get("paymentDate") or row.get("exDate") or ""))
        if paid_on:
            dated.append((paid_on, amount))
        else:
            undated.append(amount)
    if dated:
        recent = [amount for paid_on, amount in dated if paid_on >= cutoff]
        return sum(recent) if recent else None
    return sum(undated[:4]) if undated else None


def _enrich_market_screener_item(item: dict[str, Any], provider_hub: MarketDataHub, need_dividend_history: bool) -> tuple[dict[str, Any], bool]:
    enriched = dict(item)
    symbol = str(item.get("symbol") or "").upper().strip()
    if not symbol:
        return enriched, False
    report = _finance_report_payload(symbol, 2)
    latest = report.get("latest") or {}
    profile = report.get("profile") or {}
    price = _number_or_none(enriched.get("price"))
    market_cap = _number_or_none(enriched.get("market_cap"))
    quote: dict[str, Any] = {}
    if price is None or market_cap is None:
        quote, _quote_status = provider_hub.quote(symbol)
        price = price if price is not None else _number_or_none(quote.get("price"))
        market_cap = market_cap if market_cap is not None else _number_or_none(quote.get("market_cap") or quote.get("marketCap"))
    market_cap = market_cap if market_cap is not None else _number_or_none(profile.get("market_cap") or profile.get("marketCap") or profile.get("mktCap") or profile.get("marketCapitalization"))
    shares = _number_or_none(profile.get("shares_outstanding") or profile.get("sharesOutstanding"))
    if market_cap is None and price is not None and shares is not None:
        market_cap = price * shares
    annual_dividend = _number_or_none(enriched.get("dividend"))
    if annual_dividend is None and need_dividend_history:
        dividends, _dividend_status = provider_hub.dividends(symbol)
        annual_dividend = _market_screener_annual_dividend(dividends)
    annual_net_income = _number_or_none(latest.get("net_income"))
    free_cash_flow = _number_or_none(latest.get("free_cash_flow"))
    enriched.update(
        {
            "name": enriched.get("name") or profile.get("name") or quote.get("name"),
            "exchange": enriched.get("exchange") or profile.get("exchange") or quote.get("exchange"),
            "currency": enriched.get("currency") or profile.get("currency") or quote.get("currency") or "USD",
            "sector": enriched.get("sector") or profile.get("sector"),
            "industry": enriched.get("industry") or profile.get("industry"),
            "country": enriched.get("country") or profile.get("country"),
            "beta": _number_or_none(enriched.get("beta")) if _number_or_none(enriched.get("beta")) is not None else _number_or_none(profile.get("beta")),
            "price": price,
            "market_cap": market_cap,
            "annual_dividend": annual_dividend,
            "dividend_yield_percent": (annual_dividend / price * 100) if annual_dividend is not None and price not in (None, 0) else None,
            "fiscal_year": latest.get("fiscal_year"),
            "annual_revenue": _number_or_none(latest.get("revenue")),
            "annual_net_income": annual_net_income,
            "profit_market_cap_percent": (annual_net_income / market_cap * 100) if annual_net_income is not None and market_cap not in (None, 0) else None,
            "price_earnings_ratio": (market_cap / annual_net_income) if annual_net_income is not None and annual_net_income > 0 and market_cap is not None else None,
            "revenue_growth_percent": _number_or_none(latest.get("revenue_growth_percent")),
            "net_income_growth_percent": _number_or_none(latest.get("net_income_growth_percent")),
            "net_margin_percent": _number_or_none(latest.get("net_margin_percent")),
            "free_cash_flow": free_cash_flow,
            "free_cash_flow_yield_percent": (free_cash_flow / market_cap * 100) if free_cash_flow is not None and market_cap not in (None, 0) else None,
            "debt_to_revenue_percent": _number_or_none(latest.get("debt_to_revenue_percent")),
            "current_ratio": _number_or_none(latest.get("current_ratio")),
            "statement_coverage": report.get("statement_coverage") or {},
            "missing": report.get("missing") or [],
        }
    )
    has_financials = annual_net_income is not None or enriched.get("annual_revenue") is not None
    return enriched, has_financials


def _alert_current_price(analysis: Any) -> float | None:
    for period in ["1m", "6m", "1y", "3y", "5y"]:
        value = _number_or_none((analysis.price_ranges.get(period) or {}).get("current"))
        if value is not None:
            return value
    return _number_or_none((analysis.support_resistance.get("1m") or {}).get("current_price"))


def _portfolio_alert_source_items() -> tuple[list[dict[str, Any]], str]:
    """Use the dashboard's local analytics snapshot before doing provider work."""
    try:
        signature = portfolio_cache_signature()
    except (OSError, sqlite3.Error):
        # A transient SQLite lock/read-only state must not prevent a manual rule check.
        return [to_dict(analysis) for analysis in analyze_all()], "unavailable"
    with _portfolio_cache_lock:
        cached = _portfolio_cache or read_portfolio_cache()
    if cached and signature and cached.get("signature") == signature:
        payload = cached.get("payload") or {}
        items = payload.get("items") if isinstance(payload, dict) else None
        if isinstance(items, list):
            if float(cached.get("expires_at") or 0) <= time.time():
                schedule_portfolio_refresh()
                return items, "stale (refreshing in background)"
            return items, "hit"
    return [to_dict(analysis) for analysis in analyze_all()], "refreshed"


def _portfolio_alert_rows(required_metrics: set[str] | None = None, progress=None) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    if progress:
        progress("loading_saved_data")
    analyses, _cache_status = _portfolio_alert_source_items()
    investment_ids = {row["id"] for row in investments(local_store).list_accounts()}
    all_metrics = required_metrics is None
    required_metrics = required_metrics or set()
    needs_financials = all_metrics or bool(required_metrics & {
        "dividend_yield_percent", "market_cap_millions", "annual_net_income_millions",
        "profit_market_cap_percent", "price_earnings_ratio", "revenue_growth_percent",
        "net_income_growth_percent", "net_margin_percent", "free_cash_flow_millions",
        "free_cash_flow_yield_percent", "debt_to_revenue_percent", "current_ratio",
    })
    needs_dividend_history = all_metrics or "dividend_yield_percent" in required_metrics
    pattern_metrics = {key for key in required_metrics if key.startswith("technical_")}
    grouped: dict[str, dict[str, Any]] = {}
    for analysis in analyses:
        holding = analysis.get("holding") or {}
        asset_class = str(holding.get("asset_class") or holding.get("asset_sub_class") or "").upper()
        if holding.get("account_id") not in investment_ids or asset_class in {"STOCK_OPTION", "EMPLOYEE_STOCK_OPTION"}:
            continue
        symbol = str(holding.get("symbol") or "").upper().strip()
        if not symbol:
            continue
        group = grouped.setdefault(
            symbol,
            {
                "analysis": analysis,
                "name": holding.get("name") or symbol,
                "currency": holding.get("currency"),
                "market_value": 0.0,
                "cost_basis": 0.0,
                "unrealized_profit": 0.0,
                "accounts": set(),
                "missing": set(),
                "listings": set(),
            },
        )
        if pattern_metrics:
            market = _stock_market_key(holding.get("stock_market") or analysis.get("exchange") or holding.get("platform"))
            group["listings"].add((market, str(holding.get("currency") or "").upper(), asset_class,
                                   str(holding.get("secondary_symbol") or "").strip().upper()))
        group["market_value"] += float(holding.get("market_value") or 0)
        group["cost_basis"] += float(holding.get("cost_basis") or 0)
        group["unrealized_profit"] += float(holding.get("unrealized_profit") or 0)
        if holding.get("account"):
            group["accounts"].add(str(holding["account"]))
        group["missing"].update(analysis.get("missing") or [])
    provider_hub = hub()
    base_currency = str(config.dashboard.get("base_currency") or "ILS").upper()
    provider_errors: list[dict[str, str]] = []
    fx_rates: dict[str, float] = {base_currency: 1.0}
    for currency in sorted({str(group["currency"] or base_currency).upper() for group in grouped.values()}):
        if currency == base_currency:
            continue
        pair = f"{currency}/{base_currency}"
        try:
            quote, _status = provider_hub.fx(pair)
            rate = _number_or_none(quote.get("rate"))
        except Exception as exc:
            rate = None
            provider_errors.append({"symbol": pair, "error": type(exc).__name__})
        if rate is None or rate <= 0:
            if not any(error["symbol"] == pair for error in provider_errors):
                provider_errors.append({"symbol": pair, "error": "missing FX rate"})
            continue
        fx_rates[currency] = rate
    allocation_data_complete = all(str(group["currency"] or base_currency).upper() in fx_rates for group in grouped.values())
    total_market_value = sum(
        max(float(group["market_value"]), 0) * fx_rates.get(str(group["currency"] or base_currency).upper(), 0)
        for group in grouped.values()
    )
    rows: list[dict[str, Any]] = []
    enrichment_errors = 0
    total_symbols = len(grouped)
    for index, (symbol, group) in enumerate(grouped.items(), start=1):
        if progress:
            progress("loading_rule_data" if needs_financials else "evaluating", index - 1, total_symbols)
        analysis = group["analysis"]
        price_ranges = analysis.get("price_ranges") or {}
        moving_average_values = analysis.get("moving_averages") or {}
        technical_signal_values = analysis.get("technical_signals") or {}
        current_price = next((_number_or_none((price_ranges.get(period) or {}).get("current")) for period in ["1m", "6m", "1y", "3y", "5y"] if _number_or_none((price_ranges.get(period) or {}).get("current")) is not None), None)
        if current_price is None:
            current_price = _number_or_none(((analysis.get("support_resistance") or {}).get("1m") or {}).get("current_price"))
        holding = analysis.get("holding") or {}
        base = {
            "symbol": symbol,
            "name": group["name"],
            "currency": group["currency"],
            "price": current_price,
            "market_cap": analysis.get("market_cap"),
            "sector": holding.get("sector"),
            "industry": analysis.get("industry") or holding.get("industry"),
        }
        if needs_financials:
            try:
                row, _has_financials = _enrich_market_screener_item(base, provider_hub, needs_dividend_history)
            except Exception as exc:
                row = base
                enrichment_errors += 1
                provider_errors.append({"symbol": symbol, "error": type(exc).__name__})
        else:
            row = base
        # Other metrics aggregate by ticker. Never attach a chart event to a
        # blend of different listings, units, security types or share classes.
        if pattern_metrics and len(group["listings"]) == 1:
            market, quote_currency, asset, _ = next(iter(group["listings"]))
            if market and quote_currency == "USD" and asset in {"EQUITY", "STOCK", "ETF"}:
                from .technical_analysis import technical_alerts
                try:
                    values = technical_alerts(provider_hub, symbol, market)
                    row.update({key: values[key] for key in pattern_metrics if key in values})
                except Exception as exc:
                    provider_errors.append({"symbol": symbol, "error": type(exc).__name__})
        one_year = price_ranges.get("1y") or {}
        ma30 = moving_average_values.get("30") or {}
        breakout = technical_signal_values.get("confirmed_breakout") or {}
        market_cap = _number_or_none(row.get("market_cap"))
        annual_profit = _number_or_none(row.get("annual_net_income"))
        free_cash_flow = _number_or_none(row.get("free_cash_flow"))
        cost_basis = float(group["cost_basis"] or 0)
        currency = str(group["currency"] or base_currency).upper()
        normalized_market_value = float(group["market_value"]) * fx_rates.get(currency, 0)
        row.update(
            {
                "accounts": sorted(group["accounts"]),
                "market_value": float(group["market_value"]),
                "unrealized_profit": float(group["unrealized_profit"]),
                "unrealized_profit_percent": (float(group["unrealized_profit"]) / abs(cost_basis) * 100) if cost_basis else None,
                "holding_allocation_percent": (normalized_market_value / total_market_value * 100) if allocation_data_complete and total_market_value else None,
                "market_cap_millions": market_cap / 1_000_000 if market_cap is not None else None,
                "annual_net_income_millions": annual_profit / 1_000_000 if annual_profit is not None else None,
                "free_cash_flow_millions": free_cash_flow / 1_000_000 if free_cash_flow is not None else None,
                "dividend_growth_percent": _number_or_none((analysis.get("dividend_trend") or {}).get("percent_change")),
                "price_vs_ma30_percent": _number_or_none(ma30.get("price_vs_ma_percent")),
                "ma30_slope_percent": _number_or_none(ma30.get("slope_percent")),
                "relative_volume_20d": _number_or_none((analysis.get("volume") or {}).get("relative_20d")),
                "confirmed_breakout": 1.0 if breakout.get("state") == "ok" and breakout.get("triggered") else (0.0 if breakout.get("state") == "ok" else None),
                "price_from_high_1y_percent": _number_or_none(one_year.get("percent_from_high")),
                "price_from_high_3y_percent": _number_or_none((price_ranges.get("3y") or {}).get("percent_from_high")) if (price_ranges.get("3y") or {}).get("state") == "ok" else None,
                "price_from_high_5y_percent": _number_or_none((price_ranges.get("5y") or {}).get("percent_from_high")) if (price_ranges.get("5y") or {}).get("state") == "ok" else None,
                "missing": sorted(set(group["missing"]) | set(row.get("missing") or [])),
            }
        )
        rows.append(row)
        if progress:
            progress("evaluating", index, total_symbols)
    return rows, {
        "portfolio_symbols": len(grouped),
        "enriched_symbols": len(rows) - enrichment_errors,
        "provider_errors": provider_errors,
        "allocation_currency": base_currency,
    }


def _run_portfolio_alerts(rule_id: str | None = None, run_id: str | None = None) -> list[dict[str, Any]]:
    rules = alert_store.list_rules()
    if rule_id and not any(rule.get("id") == rule_id for rule in rules):
        raise ValueError("Alert rule not found")
    if not rule_id and not any(rule.get("enabled", True) for rule in rules):
        return alert_store.evaluate([], {"status": "no enabled rules", "portfolio_symbols": 0})
    try:
        selected_rules = [rule for rule in rules if (not rule_id or rule.get("id") == rule_id) and (rule_id or rule.get("enabled", True))]
        required_metrics = {condition.get("metric") for rule in selected_rules for condition in rule.get("conditions") or [] if condition.get("metric")}
        progress = (lambda phase, completed=0, total=0: alert_store.update_progress(run_id, {rule_id}, phase, completed, total)) if run_id and rule_id else None
        rows, metadata = _portfolio_alert_rows(required_metrics, progress)
        return alert_store.evaluate(rows, metadata, {rule_id} if rule_id else None, include_disabled=bool(rule_id), run_id=run_id)
    except Exception as exc:
        alert_store.record_failure(
            f"Rule check failed: {type(exc).__name__}",
            {"error_type": type(exc).__name__},
            {rule_id} if rule_id else None,
            include_disabled=bool(rule_id),
            run_id=run_id,
        )
        return []


def _start_portfolio_alert_run(rule_id: str) -> bool:
    """Start one rule in the background, retaining a durable UI state while it runs."""
    with _alert_run_lock:
        if rule_id in _alert_runs_in_progress:
            return False
        _alert_runs_in_progress.add(rule_id)
    run_id = alert_store.mark_running({rule_id}, include_disabled=True)

    def evaluate() -> None:
        try:
            _run_portfolio_alerts(rule_id, run_id)
        finally:
            with _alert_run_lock:
                _alert_runs_in_progress.discard(rule_id)

    Thread(target=evaluate, name=f"portfolio-alert-{rule_id[:8]}", daemon=True).start()
    return True


def _market_screener_basic_metrics(item: dict[str, Any]) -> dict[str, Any]:
    row = dict(item)
    price = _number_or_none(row.get("price"))
    annual_dividend = _number_or_none(row.get("annual_dividend") or row.get("dividend"))
    row["annual_dividend"] = annual_dividend
    row["dividend_yield_percent"] = (annual_dividend / price * 100) if annual_dividend is not None and price not in (None, 0) else None
    return row


def _market_screener_matches(item: dict[str, Any], criteria: dict[str, Any]) -> bool:
    include_missing = bool(criteria.get("includeMissing"))
    for criterion, (field, direction, _label) in MARKET_SCREENER_NUMERIC_FILTERS.items():
        threshold = _market_screener_number(criteria, criterion)
        if threshold is None:
            continue
        value = _number_or_none(item.get(field))
        if value is None:
            if not include_missing:
                return False
            continue
        if direction == "min" and value < threshold:
            return False
        if direction == "max" and value > threshold:
            return False
    for criterion, field in [("sector", "sector"), ("industry", "industry"), ("country", "country")]:
        expected = str(criteria.get(criterion) or "").strip().casefold()
        if not expected:
            continue
        actual = str(item.get(field) or "").strip().casefold()
        if not actual and include_missing:
            continue
        if expected not in actual:
            return False
    return True


def _market_screener_sort(items: list[dict[str, Any]], criteria: dict[str, Any]) -> list[dict[str, Any]]:
    raw_sort = str(criteria.get("sortBy") or "market_cap:desc").strip().lower()
    sort_name, _, sort_direction = raw_sort.partition(":")
    field = MARKET_SCREENER_SORT_FIELDS.get(sort_name, "market_cap")
    descending = sort_direction != "asc"
    if field == "symbol":
        return sorted(items, key=lambda item: str(item.get(field) or ""), reverse=descending)
    present = [item for item in items if _number_or_none(item.get(field)) is not None]
    missing = [item for item in items if _number_or_none(item.get(field)) is None]
    present.sort(key=lambda item: float(item[field]), reverse=descending)
    return present + missing


@app.post("/api/market/screener")
def market_screener(criteria: dict[str, Any]):
    criteria = criteria or {}
    requested_limit = min(max(int(_number_or_none(criteria.get("limit")) or 25), 1), 50)
    needs_financials = _market_screener_needs_financials(criteria)
    provider_criteria = {**criteria, "limit": min(max(requested_limit * (3 if needs_financials else 1), 10), 100)}
    provider_hub = hub()
    candidates, status = provider_hub.market_screener(provider_criteria)
    rows = [_market_screener_basic_metrics(item) for item in candidates]
    enrichment_limit = min(len(rows), 15 if needs_financials else 0)
    enriched_count = 0
    financial_rows = 0
    need_dividend_history = bool(str(criteria.get("query") or "").strip()) or any(
        _market_screener_number(criteria, key) is not None for key in {"dividendYieldMoreThan", "dividendYieldLowerThan"}
    )
    for index in range(enrichment_limit):
        rows[index], has_financials = _enrich_market_screener_item(rows[index], provider_hub, need_dividend_history)
        enriched_count += 1
        financial_rows += int(has_financials)
    matched = [item for item in rows if _market_screener_matches(item, criteria)]
    matched = _market_screener_sort(matched, criteria)
    filtered_count = len(matched)
    matched = matched[:requested_limit]
    active_filters = [label for key, (_field, _direction, label) in MARKET_SCREENER_NUMERIC_FILTERS.items() if _market_screener_number(criteria, key) is not None]
    if needs_financials:
        status = {**status, "financial_enrichment": f"ok ({financial_rows}/{enriched_count} with annual statements)"}
    return {
        "count": len(matched),
        "status": status,
        "items": matched,
        "meta": {
            "candidates": len(candidates),
            "matched_before_limit": filtered_count,
            "enriched": enriched_count,
            "financial_rows": financial_rows,
            "missing_financial_rows": max(enriched_count - financial_rows, 0),
            "filters_applied": active_filters,
            "include_missing": bool(criteria.get("includeMissing")),
            "latest_annual_reports": needs_financials,
        },
    }


@app.get("/api/assistant/market-screen")
def assistant_market_screen(request: Request):
    """GET equivalent of the existing read-only market calculation."""
    from .assistant_rest import validate_arguments
    arguments = dict(request.query_params)
    properties = ASSISTANT_READ_TOOLS["run_market_screener"]["parameters"]["properties"]
    try:
        for key, value in arguments.items():
            kind = properties.get(key, {}).get("type")
            if kind == "number":
                arguments[key] = float(value)
            elif kind == "integer":
                arguments[key] = int(value)
            elif kind == "boolean":
                if value.lower() not in {"true", "false"}:
                    raise ValueError("Invalid boolean argument")
                arguments[key] = value.lower() == "true"
        validate_arguments(arguments, ASSISTANT_READ_TOOLS["run_market_screener"]["parameters"])
    except (ValueError, TypeError) as exc:
        raise HTTPException(status_code=400, detail="Invalid market screen criteria.") from exc
    return market_screener(arguments)


@app.get("/api/trade-planner/context")
def trade_planner_context(
    symbol: Annotated[str, Query(min_length=1, max_length=80, pattern=r"^[A-Za-z0-9_^.=-]+$")],
    stock_market: str = "",
):
    """Current local ledger plus saved analytics; never creates a trade."""
    symbol = symbol.strip().upper()
    market = _stock_market_key(stock_market)
    if market and market not in SUPPORTED_STOCK_MARKETS:
        raise HTTPException(status_code=422, detail="unsupported_listing")
    signature = portfolio_cache_signature()
    payload = portfolio_payload(defer_enrichment=True)
    risk_revision = _risk_inputs_revision()
    payload["items"] = _enrich_risk_inputs(payload.get("items") or [], include_history=True)
    accounts = local_store.list_accounts()
    transactions = local_store.list_transactions()
    financial_funding = financial_risk_inputs.funding()
    financial_fx_history = financial_risk_inputs.fx_history()
    target, reason = planner_security(symbol, market, payload.get("items") or [], hub(), _stock_market_key, US_STOCK_MARKETS, local_store)
    quotes = fx()["quotes"]
    if target:
        target = _enrich_risk_inputs([target], include_history=True)[0]
    if signature != portfolio_cache_signature():
        raise HTTPException(status_code=409, detail="portfolio_changed")
    if risk_revision != _risk_inputs_revision():
        raise HTTPException(status_code=409, detail="portfolio_changed")
    return {"accounts": accounts, "transactions": transactions, "items": payload.get("items") or [],
            "security": target, "reason": reason, "fx_quotes": quotes,
            "base_currency": str(config.dashboard.get("base_currency") or "ILS").upper(),
            "financial_funding": financial_funding, "financial_fx_history": financial_fx_history,
            "signature": signature, "calculated_at": datetime.now(timezone.utc).isoformat(),
            "refresh_pending": payload.get("refresh_pending", False)}


@app.post("/api/trade-simulator/context")
def trade_simulator_context(payload: dict[str, Any]):
    """One consistent, read-only ledger snapshot for a multi-account basket."""
    requested = payload.get("securities")
    if not isinstance(requested, list) or not 1 <= len(requested) <= 100:
        raise HTTPException(status_code=422, detail="invalid_securities")
    listings = []
    for row in requested:
        if not isinstance(row, dict):
            raise HTTPException(status_code=422, detail="invalid_security")
        symbol = str(row.get("symbol") or "").strip().upper()
        market = _stock_market_key(str(row.get("stock_market") or ""))
        if not re.fullmatch(r"[A-Za-z0-9_^.=-]{1,80}", symbol):
            raise HTTPException(status_code=422, detail="invalid_symbol")
        if market and market not in SUPPORTED_STOCK_MARKETS:
            raise HTTPException(status_code=422, detail="unsupported_listing")
        if (symbol, market) not in listings:
            listings.append((symbol, market))
    signature = portfolio_cache_signature()
    snapshot = deepcopy(portfolio_payload(defer_enrichment=True))
    risk_revision = _risk_inputs_revision()
    snapshot["items"] = _enrich_risk_inputs(snapshot.get("items") or [], include_history=True)
    accounts = deepcopy(local_store.list_accounts())
    transactions = deepcopy(local_store.list_transactions())
    financial_funding = deepcopy(financial_risk_inputs.funding())
    financial_fx_history = deepcopy(financial_risk_inputs.fx_history())
    # Freeze one coherent local snapshot before potentially slow listing/FX
    # lookups. Later ledger updates belong to the next simulation, rather than
    # cancelling this already captured scenario.
    if signature != portfolio_cache_signature():
        raise HTTPException(status_code=409, detail="portfolio_changed")
    captured_at = datetime.now(timezone.utc).isoformat()
    base_currency = str(config.dashboard.get("base_currency") or "ILS").upper()
    securities = []
    for symbol, market in listings:
        security, reason = planner_security(symbol, market, snapshot.get("items") or [], hub(),
                                            _stock_market_key, US_STOCK_MARKETS, local_store,
                                            {"EQUITY", "RSU", "ETF", "BOND", "MUTUALFUND", "OPTION", "FUTURE"})
        if security:
            security = _enrich_risk_inputs([security], include_history=True)[0]
        securities.append({"symbol": symbol, "stock_market": market, "security": security, "reason": reason})
    quotes = deepcopy(fx()["quotes"])
    if risk_revision != _risk_inputs_revision():
        raise HTTPException(status_code=409, detail="portfolio_changed")
    all_account_ids = {str(account["id"]) for account in accounts}
    investment_accounts = [account for account in accounts if str(account.get("type") or "").upper() == "INVESTMENT"]
    investment_ids = {str(account["id"]) for account in investment_accounts}
    investment_items = [item for item in snapshot.get("items") or []
                        if str((item.get("holding") or {}).get("account_id")) in investment_ids
                        or (str((item.get("holding") or {}).get("account_id")) not in all_account_ids
                            and str((item.get("holding") or {}).get("account_type") or "").upper() not in {"BANK", "LONG-TERM SAVINGS", "ESOP"})]
    return {"accounts": investment_accounts,
            "transactions": [row for row in transactions if str(row.get("account_db_id")) in investment_ids], "items": investment_items,
            "securities": securities, "fx_quotes": quotes, "signature": signature,
            "base_currency": base_currency,
            "risk_model": risk_history.MODEL, "risk_revision": risk_revision[0], "financial_revision": risk_revision[1],
            "financial_model": FINANCIAL_RISK_MODEL,
            "financial_funding": financial_funding, "financial_fx_history": financial_fx_history,
            "calculated_at": captured_at,
            "refresh_pending": snapshot.get("refresh_pending", False)}


@app.get("/api/alerts")
def list_alerts():
    rules = alert_store.list_rules()
    if any(rule.get("signal") == "sell" and rule.get("last_matches") for rule in rules):
        # Saved matches can outlive a sale, deletion or import. Resolve sell
        # eligibility from the local ledger, independently of analytics caches
        # and provider availability; historical runs remain unchanged.
        held_symbols = {
            analysis.holding.symbol.strip().upper()
            for analysis in local_store.holdings()
            if abs(analysis.holding.quantity) > 1e-9
            and str(analysis.holding.account_type).upper() != "ESOP"
            and str(analysis.holding.asset_class).upper() not in {"RSU", "STOCK_OPTION", "EMPLOYEE_STOCK_OPTION"}
        }
        for rule in rules:
            if rule.get("signal") != "sell":
                continue
            previous_matches = rule.get("last_matches") or []
            rule["last_matches"] = [
                match for match in previous_matches
                if isinstance(match, dict) and str(match.get("symbol") or "").strip().upper() in held_symbols
            ]
            if len(rule["last_matches"]) != len(previous_matches):
                count = len(rule["last_matches"])
                rule["last_status"] = f"{count} match{'es' if count != 1 else ''}" if count else "No matches"
    runs = alert_store.list_runs()
    job = scheduler.get_job(ALERT_JOB_ID) if scheduler else None
    active_signals = [match for rule in rules if rule.get("enabled", True) for match in rule.get("last_matches") or [] if isinstance(match, dict)]
    return {
        "rules": rules,
        "runs": runs,
        "macro_monitor": _macro_monitor_status(),
        "company_report_alerts": company_outlook_report_checks.alerts(),
        "company_report_schedule_enabled": company_outlook_report_checks.schedule_enabled(),
        "active_signals": active_signals,
        "dismissal_days": alert_store.settings()["dismissal_days"],
        "dismissals": alert_store.list_dismissals(),
        "options": alert_rule_options(),
        "schedule": {
            "cron": str(config.alerts.get("schedule") or "0 7 * * *"),
            "timezone": str(config.alerts.get("timezone") or "UTC"),
            "next_run": job.next_run_time.isoformat() if job and job.next_run_time else None,
        },
    }


@app.get("/api/settings/alerts")
def alert_settings():
    return alert_store.settings()


@app.put("/api/settings/alerts")
def save_alert_settings(payload: dict[str, Any]):
    try:
        return alert_store.save_settings(payload or {})
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/alerts/dismiss")
def dismiss_alert_signal(payload: dict[str, Any]):
    try:
        dismissed = alert_store.dismiss_signal(payload or {})
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"dismissed": True, **dismissed, "state": list_alerts()}


@app.post("/api/alerts")
def create_alert(payload: dict[str, Any]):
    try:
        return alert_store.add_rule(payload or {})
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.put("/api/alerts/{rule_id}")
def update_alert(rule_id: str, payload: dict[str, Any]):
    try:
        rule = alert_store.update_rule(rule_id, payload or {})
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not rule:
        raise HTTPException(status_code=404, detail="Alert not found")
    return rule


@app.delete("/api/alerts/{rule_id}")
def delete_alert(rule_id: str):
    if not alert_store.delete_rule(rule_id):
        raise HTTPException(status_code=404, detail="Alert not found")
    return {"deleted": True}


@app.post("/api/alerts/run")
def run_alerts():
    results = _run_portfolio_alerts()
    return {"results": results, "state": list_alerts()}


@app.post("/api/alerts/{rule_id}/run")
def run_alert(rule_id: str):
    if not any(rule.get("id") == rule_id for rule in alert_store.list_rules()):
        raise HTTPException(status_code=404, detail="Alert rule not found")
    started = _start_portfolio_alert_run(rule_id)
    return {"started": started, "state": list_alerts()}


portfolio_mcp = create_portfolio_mcp_server(
    lambda: auth_store,
    lambda: local_store,
    clear_portfolio_cache,
    _with_local_valuation,
)
portfolio_mcp_app = portfolio_mcp.streamable_http_app(
    streamable_http_path="/",
    json_response=True,
    stateless_http=True,
    host="localhost",
    transport_security=TransportSecuritySettings(
        allowed_hosts=["localhost:*", "127.0.0.1:*", "[::1]:*", "testserver"],
        allowed_origins=["https://localhost:*", "https://127.0.0.1:*"],
    ),
)
app.mount("/mcp", portfolio_mcp_app, name="mcp")

web_dir = Path(__file__).resolve().parent.parent / "web"
app.mount("/", StaticFiles(directory=web_dir, html=True), name="web")
