"""Application-owned, cache-only evidence for dimensional financial risk.

Local assumptions never become verified facts. Reads do not fetch providers or
change source ledgers; identity/revision fences protect every local edit.
"""
from __future__ import annotations

from copy import deepcopy
from datetime import date, datetime, timedelta, timezone
import hashlib
import json
import math
import re
from typing import Callable

from fastapi import APIRouter, HTTPException, Request

from .credit_ratings import _url
from .optimization_data import _history as saved_price_history
from .providers import SEC_FUNDAMENTALS_PARSER_VERSION
from .security_enrichment import security_key
from .stress_risk_inputs import EVIDENCE_PREFIX as STRESS_EVIDENCE_PREFIX, StressRiskInputs
from .var_fx import load_fx_histories


MODEL = "financial-risk-assessment-v1"
PREFIX = "financial-risk-inputs-v1:"
FUNDING_PREFIX = "financial-risk-funding-v1:"
POSITION_VALUE_FIELDS = frozenset({"unsettled_pnl", "margin_posted", "margin_in_cash", "margin_account_id",
                                   "premium_fully_paid", "market_value_basis"})
POSITION_SCOPED_FIELDS = POSITION_VALUE_FIELDS - {"market_value_basis"}
POSITION_BINDING_FIELDS = frozenset({"position_signature", "position_latest_trade_date"})
POSITION_TRADE_ACTIONS = frozenset({"ADD", "REMOVE", "BUY", "SELL", "SHORT"})
POSITION_TRADE_FIELDS = ("id", "action", "quantity", "price_input", "price", "currency", "trade_date",
                         "security_id", "symbol", "stock_market", "asset_class", "location", "purchase_price",
                         "strike_price", "transition_id", "vest_date")
MAX_POSITION_ACCOUNTS = 1000
MAX_HISTORY = 5000
METRICS = frozenset({"revenue", "net_income", "operating_income", "interest_expense",
    "operating_cash_flow", "capital_expenditures", "cash", "current_assets", "current_liabilities",
    "long_term_debt", "total_debt", "debt_due_12m", "committed_facilities"})
SPECIALIZED = frozenset({"cet1_ratio", "tier1_ratio", "nonperforming_assets_ratio", "liquidity_coverage_ratio",
    "net_interest_margin", "solvency_ratio", "combined_ratio", "ffo", "debt_to_ebitda", "occupancy_rate",
    "unencumbered_assets", "regulated_capital", "capital_requirement", "technical_reserves"})
PROVENANCE = frozenset({"as_of", "source_url", "notes"})
COMPANY = PROVENANCE | {"fiscal_date", "filing_date", "period_start", "currency", "sector", "industry",
    "metrics", "business_exposures", "specialized"}
CONTRACT = PROVENANCE | {"kind", "underlying_key", "underlying_price", "multiplier", "maturity_date",
    "option_type", "strike", "exercise_style", "settlement", "implied_volatility", "risk_free_rate",
    "dividend_yield", "premium_fully_paid", "quote_basis", "futures_price", "market_value_basis", "margin_posted",
    "margin_in_cash", "margin_account_id", "underlying_currency", "unsettled_pnl"}
FUNDING = PROVENANCE | {"cash_status", "annual_rate", "repayment_date", "eligible_collateral",
    "maintenance_requirement", "available_cash", "transferable", "currency"}


def _digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, default=str, allow_nan=False).encode()).hexdigest()


def _number(value):
    try:
        return type(value) in (int, float) and math.isfinite(value)
    except OverflowError:
        return False


def normalize_current_derivative(item):
    """Normalize only a copied current snapshot, never its recorded ledger.

    Saved price ranges already use normalized currency quote units. An option
    multiplier applies to the quote, not again to an existing market value.
    Futures settlement prices are never substituted for a cash equity asset.
    """
    holding = item.get("holding") or {}
    evidence = item.get("financial_risk") or {}
    contract = evidence.get("contract") or {}
    classes = {str(holding.get(field) or "").upper() for field in
               ("asset_class", "asset_sub_class", "instrument_type")}
    kind = "option" if "OPTION" in classes else "future" if "FUTURE" in classes else contract.get("kind")
    if kind not in {"option", "future"}:
        return item
    quantity, currency = holding.get("quantity"), str(holding.get("currency") or "").upper()
    value = {"model": "current-derivative-valuation-v1", "status": "unavailable", "kind": kind,
             "basis": contract.get("market_value_basis"), "quantity": quantity, "currency": currency,
             "account_id": str(holding.get("account_id") or ""), "observed_at": None,
             "as_of": str(evidence.get("as_of") or "")[:10], "original_market_value": holding.get("market_value"),
             "quote": None, "quote_basis": contract.get("quote_basis"), "multiplier": contract.get("multiplier"),
             "value": None, "profit_status": "unavailable_recorded_cost_units", "reason": None}
    evidence["valuation"] = value
    item["financial_risk"] = evidence
    holding["unrealized_profit"] = None

    def unavailable(reason):
        value["reason"] = reason
        holding["market_value"] = None
        return item

    def observation(raw):
        try:
            parsed = date.fromisoformat(raw) if isinstance(raw, str) else None
            return parsed if parsed is not None and parsed.isoformat() == raw else None
        except ValueError:
            return None

    cutoff = observation(str(evidence.get("as_of") or "")[:10])
    if cutoff is None or not _number(quantity) or not re.fullmatch(r"[A-Z]{3}", currency):
        return unavailable("derivative_valuation_inputs")
    # A registered lookup with zero contracts has no position. This does not
    # invent a premium or an unsettled-P&L amount for any held future.
    if quantity == 0:
        value.update(status="ok", basis="no_position", value=0.0)
        holding["market_value"] = 0.0
        return item
    if contract.get("kind") != kind:
        return unavailable("derivative_contract_kind")
    if classes & {"OPTION", "FUTURE"} == {"OPTION", "FUTURE"}:
        return unavailable("derivative_contract_kind")
    if not classes & {"OPTION", "FUTURE"}:
        return unavailable("derivative_classification_conflict")
    source_date = observation(contract.get("as_of"))
    if (source_date is None or source_date > cutoff or (cutoff - source_date).days > 7
            or not any(isinstance(contract.get(field), str) and contract[field].strip()
                       for field in ("source_url", "notes"))):
        return unavailable("derivative_contract_stale")
    if kind == "option":
        multiplier = contract.get("multiplier")
        if (not _number(multiplier) or multiplier <= 0 or contract.get("quote_basis") not in {"per_unit", "per_contract"}
                or contract.get("market_value_basis") != "market_value"):
            return unavailable("option_mark_convention")
        quotes = []
        for period in ("5y", "3y", "1y", "6m", "1m"):
            row = (item.get("price_ranges") or {}).get(period) or {}
            stamp, quote = observation(row.get("current_date")), row.get("current")
            if (stamp is None or stamp > cutoff or (cutoff - stamp).days > 7 or not _number(quote) or quote < 0
                    or row.get("state") in {"missing", "pending", "error"}):
                continue
            if row.get("currency") and str(row["currency"]).upper() != currency:
                return unavailable("option_quote_currency")
            quotes.append((stamp, quote))
        if not quotes:
            return unavailable("option_current_quote")
        latest = max(stamp for stamp, _ in quotes)
        latest_quotes = {quote for stamp, quote in quotes if stamp == latest}
        if len(latest_quotes) != 1:
            return unavailable("option_quote_conflict")
        quote = next(iter(latest_quotes))
        normalized = quantity * quote * (multiplier if contract["quote_basis"] == "per_unit" else 1)
        if not _number(normalized):
            return unavailable("derivative_valuation_overflow")
        value.update(status="ok", value=normalized, observed_at=latest.isoformat(), quote=quote)
    else:
        if not value["account_id"] or str(contract.get("margin_account_id") or "") != value["account_id"]:
            return unavailable("future_valuation_account")
        basis = contract.get("market_value_basis")
        if basis in {"market_value", "unsettled_pnl"}:
            normalized = contract.get("unsettled_pnl")
            if not _number(normalized):
                return unavailable("future_unsettled_pnl")
        elif basis == "posted_margin":
            margin, included = contract.get("margin_posted"), contract.get("margin_in_cash")
            if not _number(margin) or margin < 0 or type(included) is not bool:
                return unavailable("future_collateral_basis")
            normalized = 0.0 if included else margin
        else:
            return unavailable("future_valuation_basis")
        value.update(status="ok", value=normalized, observed_at=source_date.isoformat())
    holding["market_value"] = value["value"]
    return item


def _day(value, field, *, cutoff=None):
    if not isinstance(value, str):
        raise ValueError("financial_risk_invalid_" + field)
    try:
        parsed = date.fromisoformat(value)
        if parsed.isoformat() != value:
            raise ValueError
    except ValueError:
        try:
            parsed = datetime.strptime(value, "%d/%m/%Y").date()
        except ValueError:
            raise ValueError("financial_risk_invalid_" + field) from None
    if cutoff is not None and parsed > cutoff:
        raise ValueError("financial_risk_invalid_" + field)
    return parsed.isoformat()


def _text(value, field, limit=500):
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError("financial_risk_invalid_" + field)
    return value.strip()


def _evidence(value, allowed):
    if not isinstance(value, dict) or set(value) - allowed:
        raise ValueError("financial_risk_invalid_evidence")
    result = {key: deepcopy(val) for key, val in value.items() if val is not None and val != ""}
    if not result:
        return {}
    result["as_of"] = _day(result.get("as_of"), "as_of", cutoff=date.today())
    if "source_url" in result:
        result["source_url"] = _url(_text(result["source_url"], "source_url", 2500))
    if "notes" in result:
        result["notes"] = _text(result["notes"], "notes", 4000)
    if not result.get("source_url") and not result.get("notes"):
        raise ValueError("financial_risk_source_required")
    if "currency" in result:
        if not isinstance(result["currency"], str) or not re.fullmatch(r"[A-Za-z]{3}", result["currency"]):
            raise ValueError("financial_risk_invalid_currency")
        result["currency"] = result["currency"].upper()
    # This status is server assigned, never accepted as an assertion from clients.
    result["verification_status"] = "user_entered"
    return result


def normalize_company(value):
    out = _evidence(value, COMPANY)
    if not out:
        return out
    for key in ("fiscal_date", "filing_date", "period_start"):
        if key in out:
            out[key] = _day(out[key], key, cutoff=date.today())
    for key in ("sector", "industry"):
        if key in out:
            out[key] = _text(out[key], key)
    for key, allowed in (("metrics", METRICS), ("specialized", SPECIALIZED)):
        rows = out.get(key, {})
        if not isinstance(rows, dict) or set(rows) - allowed:
            raise ValueError("financial_risk_invalid_" + key)
        out[key] = {name: val for name, val in rows.items() if val is not None and val != ""}
        if any(not _number(val) for val in out[key].values()):
            raise ValueError("financial_risk_invalid_" + key)
    nonnegative = {"cash", "current_assets", "current_liabilities", "long_term_debt", "total_debt",
                   "debt_due_12m", "committed_facilities", "interest_expense"}
    if any(out["metrics"].get(key, 0) < 0 for key in nonnegative):
        raise ValueError("financial_risk_invalid_metrics")
    if out.get("period_start") and out.get("fiscal_date"):
        duration = (date.fromisoformat(out["fiscal_date"]) - date.fromisoformat(out["period_start"])).days + 1
        if not 335 <= duration <= 395:
            raise ValueError("financial_risk_invalid_annual_period")
    if out.get("filing_date") and out.get("fiscal_date") and out["filing_date"] < out["fiscal_date"]:
        raise ValueError("financial_risk_invalid_filing_date")
    rows = out.get("business_exposures", [])
    if not isinstance(rows, list) or len(rows) > 100:
        raise ValueError("financial_risk_invalid_business_exposures")
    dimensions = {}
    for row in rows:
        if not isinstance(row, dict) or set(row) != {"dimension", "key", "weight"}:
            raise ValueError("financial_risk_invalid_business_exposures")
        if not isinstance(row["dimension"], str) or row["dimension"] not in {"customer", "supplier", "segment", "sector", "country", "currency"}:
            raise ValueError("financial_risk_invalid_business_exposures")
        row["key"] = _text(row["key"], "business_exposure", 200)
        if not _number(row["weight"]) or not 0 <= row["weight"] <= 1:
            raise ValueError("financial_risk_invalid_business_exposures")
        dimensions[row["dimension"]] = dimensions.get(row["dimension"], 0) + row["weight"]
    if any(weight > 1 + 1e-8 for weight in dimensions.values()):
        raise ValueError("financial_risk_invalid_business_exposures")
    out["business_exposures"] = rows
    return out


def normalize_contract(value):
    out = _evidence(value, CONTRACT)
    if not out:
        return out
    choices = {"kind": {"option", "future"}, "option_type": {"call", "put"},
        "exercise_style": {"european", "american"}, "settlement": {"cash", "physical"},
        "quote_basis": {"per_unit", "per_contract"},
        "market_value_basis": {"market_value", "unsettled_pnl", "posted_margin"}}
    for key, allowed in choices.items():
        if key in out and (not isinstance(out[key], str) or out[key] not in allowed):
            raise ValueError("financial_risk_invalid_" + key)
    if not isinstance(out.get("kind"), str) or out["kind"] not in choices["kind"]:
        raise ValueError("financial_risk_invalid_kind")
    for key in ("underlying_price", "multiplier", "strike", "implied_volatility", "risk_free_rate",
                "dividend_yield", "futures_price", "margin_posted", "unsettled_pnl"):
        if key in out and not _number(out[key]):
            raise ValueError("financial_risk_invalid_" + key)
    for key in ("underlying_price", "multiplier", "strike", "futures_price"):
        if key in out and out[key] <= 0:
            raise ValueError("financial_risk_invalid_" + key)
    for key in ("implied_volatility", "margin_posted"):
        if key in out and out[key] < 0:
            raise ValueError("financial_risk_invalid_" + key)
    for key in ("premium_fully_paid", "margin_in_cash"):
        if key in out and type(out[key]) is not bool:
            raise ValueError("financial_risk_invalid_" + key)
    for key in ("underlying_key", "underlying_currency", "margin_account_id"):
        if key in out:
            out[key] = _text(out[key], key, 300)
    if "underlying_currency" in out:
        if not re.fullmatch(r"[A-Za-z]{3}", out["underlying_currency"]):
            raise ValueError("financial_risk_invalid_underlying_currency")
        out["underlying_currency"] = out["underlying_currency"].upper()
    if "maturity_date" in out:
        out["maturity_date"] = _day(out["maturity_date"], "maturity_date")
    return out


def normalize_funding(value):
    out = _evidence(value, FUNDING)
    if not out:
        return out
    if not isinstance(out.get("cash_status", "unknown"), str) or out.get("cash_status", "unknown") not in {"confirmed_borrowing", "settlement_timing", "unknown"}:
        raise ValueError("financial_risk_invalid_cash_status")
    for key in ("annual_rate", "eligible_collateral", "maintenance_requirement", "available_cash"):
        if key in out and (not _number(out[key]) or out[key] < 0):
            raise ValueError("financial_risk_invalid_" + key)
    if "transferable" in out and type(out["transferable"]) is not bool:
        raise ValueError("financial_risk_invalid_transferable")
    if "repayment_date" in out:
        out["repayment_date"] = _day(out["repayment_date"], "repayment_date")
    return out


class FinancialRiskInputs:
    def __init__(self, *, store: Callable, inventory: Callable, cached_hub: Callable, annual_rows: Callable,
                 changed: Callable | None = None):
        self._store, self._inventory, self._cached_hub, self._annual_rows = store, inventory, cached_hub, annual_rows
        self._changed = changed or (lambda: None)

    def inventory(self):
        return list({row["security_key"]: deepcopy(row) for row in self._inventory()}.values())

    def candidate(self, key):
        key = str(key or "").strip().upper()
        row = next((row for row in self.inventory() if row["security_key"].upper() == key), None)
        if row is None:
            raise HTTPException(404, "financial_risk_security_not_found")
        return row

    @staticmethod
    def identity(candidate):
        base = StressRiskInputs.identity(candidate)
        classes = {str(candidate.get(key) or "").upper() for key in
                   ("asset_class", "asset_sub_class", "instrument_type")}
        if not classes & {"OPTION", "FUTURE", "STOCK_OPTION", "EMPLOYEE_STOCK_OPTION"}:
            return base
        # A stable ticker alone does not establish an unchanged derivative:
        # strike/underlying/expiry/deliverable can be edited in registration.
        fields = ("instrument_type", "underlying_symbol", "public_symbol", "public_market",
                  "expiration_date", "maturity_date", "strike_price", "option_type", "contract_multiplier")
        terms = {key: candidate.get(key) for key in fields}
        return _digest({"identity": base, "registered_derivative_terms": terms})

    def _saved(self, candidate):
        saved = self._store().get_preference(PREFIX + _digest(candidate["security_key"]))
        if not isinstance(saved, dict) or saved.get("identity_token") != self.identity(candidate):
            return {}
        data = saved.get("data")
        if (type(saved.get("revision")) is not int or saved["revision"] < 0 or not isinstance(data, dict)
                or set(data) - {"company", "contract"} or any(not isinstance(row, dict) for row in data.values())):
            return {}
        if "position_values" in saved and (not isinstance(saved["position_values"], dict)
                                            or len(saved["position_values"]) > MAX_POSITION_ACCOUNTS):
            return {}
        return saved

    @staticmethod
    def _position_values(saved):
        """Validate internal account facts without accepting a client map."""
        data = saved.get("data") if isinstance(saved, dict) else None
        shared = data.get("contract") if isinstance(data, dict) else None
        if not isinstance(shared, dict):
            return {}
        if shared.get("kind") not in {"option", "future"}:
            return {}
        rows = saved.get("position_values")
        if rows is None:
            # Legacy single-account evidence is eligible only for its exact
            # declared owner, never a second account holding the same ticker.
            account_id = shared.get("margin_account_id")
            rows = {account_id: {key: deepcopy(value) for key, value in shared.items()
                                if key in POSITION_VALUE_FIELDS | PROVENANCE | {"verification_status"}}} if account_id else {}
        if not isinstance(rows, dict) or len(rows) > MAX_POSITION_ACCOUNTS:
            return {}
        result = {}
        for account_id, row in rows.items():
            if (not isinstance(account_id, str) or not account_id or len(account_id) > 300
                    or not isinstance(row, dict) or set(row) - POSITION_VALUE_FIELDS - PROVENANCE - POSITION_BINDING_FIELDS - {"verification_status"}
                    or row.get("margin_account_id") != account_id
                    or row.get("verification_status", "user_entered") != "user_entered"):
                continue
            try:
                if "position_signature" in row and (not isinstance(row["position_signature"], str)
                        or not re.fullmatch(r"[a-f0-9]{64}", row["position_signature"])):
                    continue
                if "position_latest_trade_date" in row:
                    _day(row["position_latest_trade_date"], "position_latest_trade_date")
                combined = {key: deepcopy(value) for key, value in shared.items() if key in CONTRACT}
                for key in POSITION_SCOPED_FIELDS | PROVENANCE:
                    combined.pop(key, None)
                combined.update({key: deepcopy(value) for key, value in row.items()
                                 if key not in POSITION_BINDING_FIELDS | {"verification_status"}})
                validated = normalize_contract(combined)
            except (ValueError, TypeError, OverflowError):
                continue
            result[account_id] = {key: deepcopy(value) for key, value in validated.items()
                                  if key in POSITION_VALUE_FIELDS | PROVENANCE | {"verification_status"}}
            result[account_id].update({key: row[key] for key in POSITION_BINDING_FIELDS if key in row})
        return result

    def _position_ledger_state(self, key, account_id, transactions=None):
        """Bind absolute observations to financial position records, not notes."""
        transactions = self._store().list_transactions() if transactions is None else transactions
        rows = [{field: deepcopy(tx.get(field)) for field in POSITION_TRADE_FIELDS}
                for tx in transactions if str(tx.get("account_db_id") or "") == account_id
                and str(tx.get("action") or "").upper() in POSITION_TRADE_ACTIONS and security_key(tx) == key]
        rows.sort(key=lambda row: str(row.get("id") or ""))
        dates = [row.get("trade_date") for row in rows]
        try:
            latest = max((_day(value, "trade_date") for value in dates), default=None)
            signature = _digest({"account_id": account_id, "security_key": key, "trades": rows})
        except (ValueError, TypeError, OverflowError):
            return {"signature": None, "latest_trade_date": None}
        return {"signature": signature, "latest_trade_date": latest}

    def _position_binding(self, key, account_id, position, transactions=None):
        current = self._position_ledger_state(key, account_id, transactions)
        if not position.get("position_signature") or position["position_signature"] != current["signature"]:
            return "position_trades_changed"
        if current["latest_trade_date"] and str(position.get("as_of") or "") < current["latest_trade_date"]:
            return "position_observation_predates_trade"
        return None

    def company_applicable(self, candidate):
        classes = {str(candidate.get(key) or "").upper() for key in ("asset_class", "asset_sub_class", "instrument_type")}
        if classes & {"ETF", "FUND", "MUTUALFUND", "MUTUAL_FUND", "MONEY_MARKET_FUND", "BOND_FUND",
                      "OPTION", "FUTURE", "STOCK_OPTION", "EMPLOYEE_STOCK_OPTION"}:
            return False
        kind = candidate.get("instrument_kind")
        evidence = self._store().get_preference(STRESS_EVIDENCE_PREFIX + _digest(candidate["security_key"]))
        if isinstance(evidence, dict) and evidence.get("identity_token") == self.identity(candidate):
            fields = evidence.get("fields") if isinstance(evidence.get("fields"), dict) else {}
            row = fields.get("instrument_kind") if isinstance(fields.get("instrument_kind"), dict) else {}
            kind = row.get("value") or kind
        assumptions = self._store().get_preference(StressRiskInputs.preference_key(candidate))
        if isinstance(assumptions, dict) and assumptions.get("identity_token") == self.identity(candidate):
            parameters = assumptions.get("parameters") if isinstance(assumptions.get("parameters"), dict) else {}
            kind = parameters.get("instrument_kind") or kind
        return kind != "sovereign_bond" and bool(classes & {"EQUITY", "STOCK", "RSU", "BOND", "BONDS", "FIXED_INCOME"})

    def _company(self, candidate, as_of):
        if not self.company_applicable(candidate):
            return None
        if not candidate.get("issuer_identity_verified"):
            return None
        context = {"stock_market": candidate.get("stock_market", ""), "secondary_symbol": candidate.get("secondary_symbol") or ""}
        data, provider_status = self._cached_hub().fundamentals(candidate["symbol"], **context)
        if not isinstance(data, dict):
            return None
        rows = self._annual_rows(data, 1, as_of=as_of)
        if not rows:
            return None
        report = rows[0]
        profile = data.get("profile") or data.get("overview") or {}
        if not isinstance(profile, dict):
            profile = {}
        source = data.get("source_url") or profile.get("profile_source") or ""
        match = re.search(r"https://data\.sec\.gov/submissions/CIK(\d+)\.json", str(source))
        if match and data.get("fundamentals_parser_version") in ("sec-periods-v2", SEC_FUNDAMENTALS_PARSER_VERSION):
            source = "https://data.sec.gov/api/xbrl/companyfacts/CIK" + match.group(1) + ".json"
        if source:
            try:
                source = _url(source)
            except (TypeError, ValueError):
                source = ""
        return {"as_of": report.get("filing_date"), "fiscal_date": report.get("fiscal_date"),
            "filing_date": report.get("filing_date"), "period_start": report.get("period_start"),
            "currency": report.get("currency"), "sector": profile.get("sector") or profile.get("Sector"),
            "industry": profile.get("industry") or profile.get("Industry"), "source_url": source,
            "source_kind": "sec_companyfacts" if match else "provider_cache", "provider_status": provider_status,
            "verification_status": "provider_cached", "metrics": {key: report.get(key) for key in METRICS},
            "business_exposures": [], "specialized": {}}

    def _history(self, candidate, as_of):
        cache = self._cached_hub()
        if callable(getattr(cache, "cached_view", None)):
            cache = cache.cached_view()
        captured = []
        captured_sources = set()
        # Reuse the application's qualified history join. This adapter exposes
        # only cached methods, so that helper cannot fetch a provider even when
        # this service is passed an ordinary MarketDataHub by mistake.
        class SavedHub:
            def cached_view(self):
                return cache
            def cached_prices(self, *args, **kwargs):
                rows, status = cache.prices(*args, **kwargs)
                captured.extend(rows or [])
                captured_sources.update(key for key, state in (status or {}).items() if state == "cached")
                return rows, status
        asset = {key: deepcopy(candidate.get(key) or "") for key in
                 ("symbol", "stock_market", "currency", "asset_class", "secondary_symbol")}
        raw, adjusted = saved_price_history(self._store(), SavedHub(), asset, as_of - timedelta(days=7305), as_of)
        volume_by_day = {row.date: row.volume for row in captured if isinstance(getattr(row, "date", None), date)
                         and _number(getattr(row, "volume", None)) and row.volume >= 0}
        use_adjusted = asset.get("adjusted_available") is True
        points = [{"date": stamp.isoformat(), "close": value,
                   "adjusted_close": adjusted.get(stamp) if use_adjusted else None,
                   **({"volume": volume_by_day[stamp], "volume_date": stamp.isoformat(),
                       "volume_source": ",".join(sorted(captured_sources))} if stamp in volume_by_day else {})}
                  for stamp, value in sorted(raw.items())][-MAX_HISTORY:]
        return {"basis": "adjusted_close" if use_adjusted else "close",
            "source": asset.get("source") if points else "",
            "from": points[0]["date"] if points else None, "to": points[-1]["date"] if points else None,
            "prices": points, "currency": candidate.get("currency"), "status": "saved" if points else "missing",
            "history_identity": asset.get("history_identity"), "resolved_stock_market": asset.get("resolved_stock_market")}

    def read(self, candidate, *, include_history=False, as_of=None):
        try:
            cutoff = date.fromisoformat(str(as_of or date.today())[:10])
        except ValueError:
            raise HTTPException(422, "financial_risk_invalid_as_of") from None
        cutoff = min(cutoff, date.today())
        saved = self._saved(candidate)
        local = saved.get("data") or {}
        result = {"model": MODEL, "security_key": candidate["security_key"], "as_of": cutoff.isoformat(),
            "identity_token": self.identity(candidate), "revision": int(saved.get("revision") or 0),
            "company": deepcopy(local.get("company")) if "company" in local else self._company(candidate, cutoff),
            "contract": deepcopy(local.get("contract")), "local_data": deepcopy(local),
            "updated_at": saved.get("updated_at")}
        result["position_values"] = {account_id: row for account_id, row in self._position_values(saved).items()
                                     if str(row.get("as_of") or "") <= cutoff.isoformat()}
        if result["position_values"]:
            transactions = self._store().list_transactions()
            for account_id, row in result["position_values"].items():
                reason = self._position_binding(candidate["security_key"], account_id, row, transactions)
                row["binding_status"] = "unavailable" if reason else "ok"
                row["binding_reason"] = reason
        result["company_applicable"] = self.company_applicable(candidate)
        if not result["company_applicable"]:
            result["company"] = None
        # Publication cutoffs apply to local evidence too. Saving cannot make an
        # observation available before its actual observation/publication date.
        for key in ("company", "contract"):
            evidence = result[key]
            if evidence and (str(evidence.get("as_of") or "") > cutoff.isoformat()
                             or str(evidence.get("filing_date") or "") > cutoff.isoformat()):
                result[key] = None
        if include_history:
            result["history"] = self._history(candidate, cutoff)
        return result

    def enrich(self, items, *, include_history=False, as_of=None):
        result = deepcopy(items)
        inventory = {row["security_key"]: row for row in self.inventory()}
        memo = {}
        for item in result:
            key = security_key(item.get("holding") or {})
            candidate = inventory.get(key)
            if candidate:
                if key not in memo:
                    memo[key] = self.read(candidate, include_history=include_history, as_of=as_of)
                item["financial_risk"] = deepcopy(memo[key])
            else:
                item["financial_risk"] = {"model": MODEL, "security_key": key, "company": None,
                    "contract": None, "as_of": str(as_of or date.today())[:10], "gaps": ["security_identity"]}
            evidence = item["financial_risk"]
            shared = evidence.get("contract")
            if isinstance(shared, dict):
                scoped = {key: deepcopy(value) for key, value in shared.items() if key not in POSITION_SCOPED_FIELDS}
                position = evidence.get("position_values", {}).get(str((item.get("holding") or {}).get("account_id") or ""))
                if position and position.get("binding_status") == "ok":
                    scoped.update({key: deepcopy(value) for key, value in position.items() if key in POSITION_VALUE_FIELDS})
                    # Editing shared terms cannot refresh an older account's
                    # own current valuation evidence or source description.
                    scoped["as_of"] = min(str(shared.get("as_of") or ""), str(position.get("as_of") or ""))
                    for key in ("source_url", "notes"):
                        scoped.pop(key, None)
                        if key in position:
                            scoped[key] = position[key]
                    evidence["position_valuation"] = deepcopy(position)
                elif position:
                    evidence["position_valuation"] = {**deepcopy(position), "status": "unavailable",
                                                       "reason": position.get("binding_reason")}
                evidence["contract"] = scoped
            normalize_current_derivative(item)
            stale_position = evidence.get("position_valuation") or {}
            if (stale_position.get("status") == "unavailable" and (evidence.get("contract") or {}).get("kind") == "future"
                    and isinstance(evidence.get("valuation"), dict)):
                evidence["valuation"].update(status="unavailable", value=None,
                                             reason=stale_position.get("reason") or "position_trades_changed")
                (item.get("holding") or {})["market_value"] = None
        return result

    def update(self, payload, actor, *, clear=False):
        allowed = {"security_key", "expected_identity", "expected_revision"} | (set() if clear else {"data"})
        if not isinstance(payload, dict) or set(payload) - allowed or type(payload.get("expected_revision")) is not int or payload["expected_revision"] < 0:
            raise HTTPException(422, "financial_risk_invalid_request")
        candidate = self.candidate(payload.get("security_key"))
        identity = self.identity(candidate)
        if payload.get("expected_identity") != identity:
            raise HTTPException(409, "financial_risk_identity_changed")
        data = payload.get("data")
        try:
            if clear:
                clean = {}
            elif not isinstance(data, dict) or set(data) - {"company", "contract"}:
                raise ValueError("financial_risk_invalid_data")
            else:
                clean = {key: (normalize_company(value) if key == "company" else normalize_contract(value))
                         for key, value in data.items() if value is not None}
                clean = {key: val for key, val in clean.items() if val}
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from None
        if clean.get("company") and not self.company_applicable(candidate):
            raise HTTPException(422, "financial_risk_company_not_applicable")
        bound = (clean.get("contract") or {}).get("margin_account_id")
        if bound and not any(str(row.get("id")) == bound for row in self._store().list_accounts()):
            raise HTTPException(422, "financial_risk_position_account")
        self._write(PREFIX + _digest(candidate["security_key"]), identity, payload["expected_revision"], clean, actor,
                    lambda: self.identity(self.candidate(candidate["security_key"])), keep_positions=not clear,
                    position_security_key=candidate["security_key"])
        self._changed()
        return self.read(candidate)

    def _write(self, key, identity, expected, data, actor, current_identity, *, keep_positions=False, position_security_key=None):
        target_store = self._store()
        def edit(saved):
            if current_identity() != identity:
                raise HTTPException(409, "financial_risk_identity_changed")
            saved = saved if (isinstance(saved, dict) and saved.get("identity_token") == identity
                              and type(saved.get("revision")) is int and saved["revision"] >= 0) else {}
            revision = int(saved.get("revision") or 0)
            if revision != expected:
                raise HTTPException(409, "financial_risk_revision_conflict")
            result = {"identity_token": identity, "revision": revision + 1, "data": data,
                      "updated_at": datetime.now(timezone.utc).isoformat(), "updated_by": actor.get("id")}
            if keep_positions:
                shared = data.get("contract") or {}
                positions = self._position_values(saved)
                previous_data = saved.get("data")
                previous_contract = previous_data.get("contract") if isinstance(previous_data, dict) else None
                previous_kind = previous_contract.get("kind") if isinstance(previous_contract, dict) else None
                if shared.get("kind") not in {"option", "future"} or previous_kind != shared.get("kind"):
                    positions = {}
                account_id = shared.get("margin_account_id")
                if account_id:
                    if account_id not in positions and len(positions) >= MAX_POSITION_ACCOUNTS:
                        raise HTTPException(422, "financial_risk_position_limit")
                    current = self._position_ledger_state(position_security_key, account_id, target_store.list_transactions())
                    if current["signature"] is None:
                        raise HTTPException(422, "financial_risk_position_ledger_unavailable")
                    if current["latest_trade_date"] and str(shared.get("as_of") or "") < current["latest_trade_date"]:
                        raise HTTPException(422, "financial_risk_position_observation_predates_trade")
                    positions[account_id] = {field: deepcopy(value) for field, value in shared.items()
                                             if field in POSITION_VALUE_FIELDS | PROVENANCE | {"verification_status"}}
                    positions[account_id]["position_signature"] = current["signature"]
                    if current["latest_trade_date"]:
                        positions[account_id]["position_latest_trade_date"] = current["latest_trade_date"]
                result["position_values"] = positions
            return result
        target_store.update_preference(key, edit)

    def _account(self, account_id):
        account = next((row for row in self._store().list_accounts() if str(row.get("id")) == str(account_id)), None)
        if account is None:
            raise HTTPException(404, "financial_risk_account_not_found")
        return account

    @staticmethod
    def _account_identity(account):
        return _digest({key: account.get(key) for key in ("id", "type", "currency", "management_company", "account_id")})

    def read_funding(self, account):
        saved = self._store().get_preference(FUNDING_PREFIX + _digest(str(account["id"])))
        identity = self._account_identity(account)
        saved = saved if (isinstance(saved, dict) and saved.get("identity_token") == identity
                          and isinstance(saved.get("data"), dict) and type(saved.get("revision")) is int
                          and saved["revision"] >= 0) else {}
        return {"account_id": str(account["id"]), "identity_token": identity, "revision": int(saved.get("revision") or 0),
            "currency": account.get("currency"), "data": deepcopy(saved.get("data") or {}), "updated_at": saved.get("updated_at")}

    def funding(self):
        return {str(account["id"]): {**self.read_funding(account)["data"], "account_id": str(account["id"]),
            "currency": account.get("currency")} for account in self._store().list_accounts()}

    def update_funding(self, payload, actor, *, clear=False):
        allowed = {"account_id", "expected_identity", "expected_revision"} | (set() if clear else {"data"})
        if not isinstance(payload, dict) or set(payload) - allowed or type(payload.get("expected_revision")) is not int or payload["expected_revision"] < 0:
            raise HTTPException(422, "financial_risk_invalid_request")
        account = self._account(payload.get("account_id"))
        identity = self._account_identity(account)
        if payload.get("expected_identity") != identity:
            raise HTTPException(409, "financial_risk_identity_changed")
        try:
            data = {} if clear else normalize_funding(payload.get("data"))
            if data.get("currency", account.get("currency")) != account.get("currency"):
                raise ValueError("financial_risk_invalid_currency")
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from None
        self._write(FUNDING_PREFIX + _digest(str(account["id"])), identity, payload["expected_revision"], data, actor,
                    lambda: self._account_identity(self._account(account["id"])))
        self._changed()
        return self.read_funding(account)

    def fx_history(self):
        return {currency: {**deepcopy(row), "pair": currency + "/ILS", "rates": deepcopy(row.get("rates", []))[-MAX_HISTORY:]}
                for currency, row in load_fx_histories(self._store()).items()}

    def revision(self):
        return _digest([[row["security_key"], self.identity(row), self._saved(row), self._company(row, date.today())]
                        for row in self.inventory()]
                       + [["funding", self.funding()], ["historical_fx", self.fx_history()]])

    def router(self):
        router = APIRouter(tags=["financial risk evidence"])
        def user(request, write=False):
            actor = getattr(request.state, "auth_user", None)
            if not isinstance(actor, dict):
                raise HTTPException(401, "authentication_required")
            if write and actor.get("role") not in {"Admin", "Operator"}:
                raise HTTPException(403, "read_only")
            return actor
        @router.get("/api/financial-risk/inputs")
        def read(request: Request, security_key: str, include_history: bool = False):
            user(request)
            return self.read(self.candidate(security_key), include_history=include_history)
        @router.put("/api/financial-risk/inputs")
        def update(request: Request, payload: dict):
            return self.update(payload, user(request, True))
        @router.delete("/api/financial-risk/inputs")
        def clear(request: Request, payload: dict):
            return self.update(payload, user(request, True), clear=True)
        @router.get("/api/financial-risk/funding")
        def funding(request: Request, account_id: str):
            user(request)
            return self.read_funding(self._account(account_id))
        @router.put("/api/financial-risk/funding")
        def update_funding(request: Request, payload: dict):
            return self.update_funding(payload, user(request, True))
        @router.delete("/api/financial-risk/funding")
        def clear_funding(request: Request, payload: dict):
            return self.update_funding(payload, user(request, True), clear=True)
        return router
