"""Exact, read-only reference data for the manual instrument editor."""
import csv
from datetime import date
from io import StringIO
import re

from .providers import stock_market_key
from .security_identifiers import valid_cusip
from .security_market_data import SecurityMarketData, normalize_identifier
from .security_research_tools import ResearchFailure, fetch_research_document
from .security_source_context import context_records

PUBLIC_REFERENCE_HOST = "https://public.com"
UNSPECIFIED_MARKETS = {"", "MANUAL", "US", "USA"}
US_BOND_REFERENCE_MARKETS = UNSPECIFIED_MARKETS | {"BOND", "FINRA", "OTC", "TREASURY"}
US_EXCHANGES = {"A": "AMEX", "N": "NYSE", "P": "NYSEARCA", "Z": "CBOE", "V": "IEX"}


def lookup_instrument(market_data, symbol: str, market: str, instrument_type: str) -> dict:
    market = stock_market_key(market)
    if instrument_type not in {"STOCK", "BOND", "ETF", "MUTUALFUND"}:
        return {}
    try:
        identifier, identifier_type = normalize_identifier(symbol, "auto", instrument_type.lower())
    except ValueError:
        return {}

    if identifier_type in {"cusip", "isin"}:
        if instrument_type in {"ETF", "MUTUALFUND"} and identifier_type == "isin" and identifier.startswith("US"):
            return _fund_reference(market_data, identifier, instrument_type, market)
        if instrument_type not in {"STOCK", "BOND"} or market not in US_BOND_REFERENCE_MARKETS:
            return {}
        cusip = identifier if identifier_type == "cusip" else identifier[2:11] if identifier.startswith("US") else ""
        return _public_bond_reference(market_data.cache, cusip) if valid_cusip(cusip) else {}

    # A share search cannot resolve an unidentified fixed-income issue.
    if instrument_type == "BOND":
        return {}
    if instrument_type == "STOCK" and market in {"", "TASE"} and re.fullmatch(r"[1-9][0-9]{4,7}", identifier):
        return _tase_reference(market_data.cache, identifier)
    if instrument_type in {"STOCK", "ETF"} and market in UNSPECIFIED_MARKETS | {"NASDAQ", *US_EXCHANGES.values()}:
        reference = _listed_us_reference(market_data.cache, identifier, market)
        if reference and (instrument_type == "STOCK" or reference["instrument_type"] == instrument_type):
            return reference
    if instrument_type in {"ETF", "MUTUALFUND"}:
        return _fund_reference(market_data, identifier, instrument_type, market)
    rows, _ = market_data.market_screener({"query": identifier, "limit": 50})
    candidates = set()
    for row in rows:
        exchange = stock_market_key(row.get("exchange"))
        if str(row.get("symbol") or "").upper() != identifier or not row.get("name"):
            continue
        if market not in UNSPECIFIED_MARKETS and exchange != market:
            continue
        currency = str(row.get("currency") or "").upper() if exchange != "SEC" else ""
        candidates.add((str(row["name"]).strip(), "" if exchange == "SEC" else exchange, currency))
    if len(candidates) != 1:
        return {}
    name, exchange, currency = candidates.pop()
    fields = {"name": name}
    if exchange and exchange not in UNSPECIFIED_MARKETS:
        fields["stock_market"] = exchange
    if currency in {"USD", "ILS", "EUR"}:
        fields["currency"] = currency
    return fields


def _fund_reference(market_data, identifier: str, instrument_type: str, market: str) -> dict:
    if market not in UNSPECIFIED_MARKETS:
        return {}
    kind = "etf" if instrument_type == "ETF" else "fund"
    result = SecurityMarketData(market_data.config, market_data.cache).fetch(identifier, kind)
    security = result.get("security") or {}
    return {"name": security["name"], "instrument_type": instrument_type} if security.get("name") else {}


def _tase_reference(cache, identifier: str) -> dict:
    key = f"instrument-reference:tase-stock-v1:{identifier}"
    saved = cache.get(key, require_fresh=True)
    if saved is not None:
        return saved
    url = f"https://finance.themarker.com/stock/{identifier}"
    document = fetch_research_document(url, {"reader": "auto"})
    candidate = {"symbol": identifier, "stock_market": "TASE", "asset_class": "EQUITY", "currency": "ILS"}
    names = {record["value"] for record in context_records({**document, "source_id": identifier}, candidate)
             if record["kind"] == "profile" and record["field"] == "name"}
    if len(names) != 1:
        return {}
    reference = {"name": names.pop(), "stock_market": "TASE", "instrument_type": "STOCK"}
    cache.set(key, reference)
    return reference


def _listed_us_reference(cache, ticker: str, market: str) -> dict:
    directories = []
    if market in UNSPECIFIED_MARKETS | {"NASDAQ"}:
        directories.append(("nasdaqlisted", "Symbol"))
    if market in UNSPECIFIED_MARKETS | set(US_EXCHANGES.values()):
        directories.append(("otherlisted", "ACT Symbol"))
    for file, symbol_column in directories:
        key = f"instrument-reference:nasdaq-directory-v1:{file}"
        records = cache.get(key, require_fresh=True)
        if records is None:
            url = f"https://www.nasdaqtrader.com/dynamic/SymDir/{file}.txt"
            try:
                page = fetch_research_document(url, {"reader": "direct"})
            except (ResearchFailure, OSError):
                continue
            records = {}
            for row in csv.DictReader(StringIO(page["text"]), delimiter="|"):
                symbol, name = row.get(symbol_column), row.get("Security Name")
                exchange = "NASDAQ" if file == "nasdaqlisted" else US_EXCHANGES.get(row.get("Exchange"))
                if symbol and name and exchange and row.get("Test Issue") == "N" and row.get("ETF") in {"Y", "N"}:
                    kind = "ETF" if row["ETF"] == "Y" else "STOCK"
                    records[symbol] = {"name": name.removesuffix(" - Common Stock"), "stock_market": exchange,
                                       "instrument_type": kind}
            if not records:
                continue
            cache.set(key, records)
        record = records.get(ticker)
        if record and (market in UNSPECIFIED_MARKETS or record["stock_market"] == market):
            return record
    return {}


def _public_bond_reference(cache, cusip: str) -> dict:
    # The fixed public URL comes only from a checksum-validated CUSIP. Reuse
    # the bounded source reader, with a single read and no browser redirects.
    cache_key = f"instrument-reference:public-bond-v2:{cusip}"
    saved = cache.get(cache_key, require_fresh=True)
    if saved is not None:
        return saved
    url = f"{PUBLIC_REFERENCE_HOST}/bonds/{cusip.lower()}"
    document = fetch_research_document(url, {"reader": "compatible"})
    rows = [
        row for row in document.get("structured_data", [])
        if isinstance(row, dict) and row.get("cusip") == cusip and row.get("symbol") == f"{cusip}-BOND"
        and row.get("bondType") and isinstance(row.get("description"), str) and row["description"].strip()
    ]
    if len(rows) != 1:
        return {}
    row = rows[0]
    fields = {"name": row["description"].strip()[:200], "instrument_type": "BOND", "source_url": url}
    maturity = row.get("maturityDate")
    if isinstance(maturity, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", maturity):
        try:
            maturity_day = date.fromisoformat(maturity)
            fields["maturity_date"] = maturity_day.isoformat()
            # The page uses a US date suffix. The form displays the exact
            # verified date separately in the active UI date format.
            fields["name"] = fields["name"].removesuffix(maturity_day.strftime(", %m/%d/%Y"))
        except ValueError:
            pass
    cache.set(cache_key, fields)
    return fields
