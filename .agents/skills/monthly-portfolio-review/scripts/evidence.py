"""Collect the monthly review's explicitly authorized read-only investment evidence."""
from __future__ import annotations

from bisect import bisect_right
from collections import defaultdict
from contextlib import ExitStack, closing
from datetime import date, datetime, timedelta, timezone
from functools import lru_cache
import json
import math
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
from zoneinfo import ZoneInfo

POSITION_ACTIONS = {"ADD", "BUY", "SELL", "SHORT", "REMOVE"}
CASH_ACTIONS = {"DIVIDEND", "INTEREST", "FEE", "CASH_IN", "CASH_OUT"}
KNOWN_SOURCES = {"external_import", "manual", "dividend_scan", "cash_adjustment", "cash_activity", "account_loan"}
SIMPLE_ASSETS = {"EQUITY", "STOCK", "MUTUALFUND", "ETF"}
CASH_CLASSES = {
    "deposit": "CASH_IN", "external_in": "CASH_IN", "withdrawal": "CASH_OUT", "external_out": "CASH_OUT",
    "transfer": "CASH_OUT", "transfer_in": "CASH_IN", "dividend": "DIVIDEND", "interest": "INTEREST",
    "other_income": "INTEREST", "tax_refund": "INTEREST", "fee": "FEE", "tax": "FEE", "investment_expense": "FEE",
}
LOCAL_ZONE = ZoneInfo("Asia/Jerusalem")


def _finite(value):
    return value if type(value) in (int, float) and math.isfinite(value) else None


def _source(value):
    return value if value in KNOWN_SOURCES else "other"


def _change(qty, tx):
    action, n = tx["action"], tx["quantity"]
    if action in CASH_ACTIONS:
        return qty
    if qty is None or n is None or n < 0 or action not in POSITION_ACTIONS:
        return None
    if action in {"BUY", "ADD"}:
        return qty + n
    if action in {"SELL", "SHORT"}:
        return qty - n
    if action == "REMOVE":
        return math.copysign(max(abs(qty) - n, 0), qty)
    return qty


def _local_collect(root, end, starts):
    with ExitStack() as stack:
        def read(name):
            path = (root / "data" / name).resolve()
            conn = stack.enter_context(closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=10)))
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA query_only=ON")
            conn.execute("BEGIN")
            return conn

        ledger = read("local-portfolio.sqlite3")
        market = read("market-cache.sqlite3")
        accounts = {}
        for i, row in enumerate(ledger.execute("""
            SELECT id,currency FROM accounts WHERE type='Investment' ORDER BY created_at,id
        """), 1):
            accounts[row["id"]] = {"account": f"A{i}", "currency": row["currency"]}
        # Establish a read snapshot on each source. SQLite serializes each source
        # independently; there is no cross-provider atomic revision.
        market.execute("SELECT date FROM price_cache LIMIT 1").fetchone()
        return _extract(ledger, market, accounts, end, starts)


def _extract(ledger, market, accounts, end, starts):
    cutoff = end.isoformat()
    start_day = min(starts).isoformat()
    rows = list(ledger.execute("""
        SELECT t.id,t.account_db_id,t.trade_date,t.action,t.asset_class,t.symbol,t.stock_market,
               t.currency,t.location,t.security_id,t.quantity,t.price,t.source,
               substr(t.created_at,1,10) AS recorded,
               (t.source='external_import' AND t.action='ADD' AND
                t.comments LIKE 'Imported quantity -%') AS uncertain_short,
               CASE WHEN t.source='cash_activity' AND json_valid(t.comments)
                    THEN json_extract(t.comments,'$.cash_action')
                    WHEN t.source='cash_adjustment' AND json_valid(t.comments)
                    THEN json_extract(t.comments,'$.classified_action') END AS cash_class,
               CASE WHEN t.source='cash_activity' AND json_valid(t.comments)
                    THEN json_extract(t.comments,'$.counterparty_account_id') END AS counterparty,
               CASE WHEN t.source='cash_activity' AND json_valid(t.comments)
                    THEN json_extract(t.comments,'$.transfer_id') END AS transfer_id
        FROM transactions t JOIN accounts a ON a.id=t.account_db_id
        WHERE a.type='Investment' AND t.trade_date<=? ORDER BY t.trade_date,t.created_at,t.id
    """, (cutoff,)))
    ids = defaultdict(set)
    for r in rows:
        if r["security_id"]:
            ids[(r["symbol"], r["stock_market"], r["currency"], r["asset_class"])].add(r["security_id"])

    instruments, history, first_seen, trade_lookup = {}, defaultdict(list), {}, {}
    transfer_rows = []
    first_foreign_currency = {}
    timeline = []
    for row in rows:
        acct = accounts[row["account_db_id"]]["account"]
        day = row["trade_date"]
        first_seen.setdefault(acct, day)
        if row["quantity"] != 0 and row["currency"] != accounts[row["account_db_id"]]["currency"]:
            first_foreign_currency.setdefault(acct, day)
        key = (row["symbol"], row["stock_market"], row["currency"], row["asset_class"])
        possible_ids = ids[key]
        underlying = row["security_id"] or (next(iter(possible_ids)) if len(possible_ids) == 1 else "")
        instrument = None
        if row["symbol"]:
            full_key = (*key, underlying)
            if full_key not in instruments:
                instruments[full_key] = {
                    "id": f"S{len(instruments)+1}", "symbol": row["symbol"], "market": row["stock_market"],
                    "currency": row["currency"], "asset_class": row["asset_class"],
                    "location": row["location"], "ambiguous_listing": len(possible_ids) > 1,
                }
            instrument = instruments[full_key]["id"]
        event = {"account": acct, "instrument": instrument, "date": day, "action": row["action"],
                 "currency": row["currency"], "quantity": _finite(row["quantity"]),
                 "unit_price": _finite(row["price"]), "source": _source(row["source"])}
        if row["recorded"] and row["recorded"] > day:
            event["entered_later"] = row["recorded"]
        if row["uncertain_short"]:
            event["ambiguous_import_quantity"] = True
        if instrument:
            history[(acct, instrument)].append(event)
        if day >= start_day:
            if row["action"] in CASH_ACTIONS:
                classification = row["cash_class"]
                if isinstance(classification, str) and CASH_CLASSES.get(classification) == row["action"]:
                    event["cash_class"] = classification
                    if classification in {"transfer", "transfer_in"}:
                        event["transfer_status"] = "unpaired"
                        if row["counterparty"] in accounts:
                            event["counterparty_account"] = accounts[row["counterparty"]]["account"]
                        transfer_rows.append((event, row["id"], row["transfer_id"]))
                elif row["source"] == "account_loan":
                    event["cash_class"] = "loan_cash_movement"
                elif row["source"] == "cash_adjustment":
                    event["cash_class"] = "unclassified_balance_adjustment"
                elif row["action"] in {"CASH_IN", "CASH_OUT"}:
                    event["cash_class"] = "unclassified"
            trade_lookup[row["id"]] = len(timeline)
            timeline.append(event)
    outgoing = {tx_id: event for event, tx_id, _ in transfer_rows if event["cash_class"] == "transfer"}
    incoming = defaultdict(list)
    for event, _, transfer_id in transfer_rows:
        if event["cash_class"] == "transfer_in" and transfer_id in outgoing:
            incoming[transfer_id].append(event)
    for index, (transfer_id, legs) in enumerate(incoming.items(), 1):
        debit = outgoing[transfer_id]
        if len(legs) == 1:
            credit = legs[0]
            if (credit["account"] == debit.get("counterparty_account")
                    and debit["account"] == credit.get("counterparty_account")
                    and credit["date"] == debit["date"]):
                for event in (debit, credit):
                    event.update(transfer_status="paired", transfer_ref=f"T{index}")
    definitions = {v["id"]: v for v in instruments.values()}

    # There is no venue or currency on a price_cache row. Use only exact provider
    # tickers with positive dated reference evidence and the app's valuation rules.
    @lru_cache(maxsize=None)
    def verified_yahoo_equity(symbol, day):
        from app.providers import _valuation_listing_matches

        next_day = date.fromisoformat(day) + timedelta(days=1)
        reference_cutoff = datetime.combine(next_day, datetime.min.time(), LOCAL_ZONE).timestamp()
        rows = market.execute("""
            SELECT provider, json_extract(value,'$.symbol') AS symbol, json_extract(value,'$.currency') AS currency,
                   json_extract(value,'$.source_currency') AS source_currency, json_extract(value,'$.exchange') AS exchange,
                   json_extract(value,'$.instrument_type') AS instrument_type, json_extract(value,'$.quote_unit') AS quote_unit
            FROM security_snapshot WHERE symbol=? AND data_type IN ('profile','quote') AND json_valid(value)
            AND provider IN ('yahoo_finance','financial_modeling_prep','alpha_vantage','sec_company_facts','nasdaq_quote')
            AND updated_at < ?
        """, (symbol, reference_cutoff))
        evidence = [(row["provider"], dict(row)) for row in rows]
        kinds = {str(row["instrument_type"]).upper() for _, row in evidence if row["instrument_type"]}
        has_currency = any(row["currency"] == "USD" for _, row in evidence)
        return (bool(kinds) and kinds <= {"STOCK", "EQUITY"} and has_currency
                and _valuation_listing_matches(symbol, "YAHOO", "USD", evidence))

    @lru_cache(maxsize=None)
    def price_at(sid, day):
        sec = definitions[sid]
        if sec["ambiguous_listing"]:
            return None
        local = ledger.execute("""
            SELECT price_date,price FROM price_history
            WHERE symbol=? AND stock_market=? AND currency=? AND asset_class=? AND price_date<=?
            ORDER BY price_date DESC,created_at DESC,id DESC LIMIT 1
        """, (sec["symbol"], sec["market"], sec["currency"], sec["asset_class"], day)).fetchone()
        quotes = []
        if local and _finite(local["price"]) is not None and local["price"] > 0:
            quotes.append({"date":local["price_date"], "price":local["price"], "source":"local_normalized_price"})
        if (sec["market"] == "YAHOO" and sec["currency"] == "USD" and sec["location"] == "USA"
                and sec["asset_class"] in {"EQUITY", "STOCK"} and re.fullmatch(r"[A-Z]+(?:[.\-][AB])?", sec["symbol"])
                and verified_yahoo_equity(sec["symbol"], day)):
            cached = market.execute("""
                SELECT date,close FROM price_cache WHERE provider='yahoo_finance' AND symbol=? AND date<=?
                ORDER BY date DESC LIMIT 1
            """, (sec["symbol"], day)).fetchone()
            if cached and _finite(cached["close"]) is not None and cached["close"] > 0:
                quotes.append({"date":cached["date"], "price":cached["close"], "source":"yahoo_unadjusted_close"})
        if not quotes:
            return None
        # Prefer exact local evidence on a tie. Keep the age relative to the requested boundary.
        mark = max(quotes, key=lambda q:q["date"])
        return {**mark, "age_days":(date.fromisoformat(day)-date.fromisoformat(mark["date"])).days}

    @lru_cache(maxsize=None)
    def snapshot(account_db_id, day):
        r = ledger.execute("""
            SELECT snapshot_date,lower(source) AS source,value,cash FROM account_snapshots WHERE account_db_id=? AND snapshot_date<=?
            ORDER BY snapshot_date DESC LIMIT 1
        """, (account_db_id, day)).fetchone()
        if r is None:
            return None
        account = accounts[account_db_id]
        source = r["source"] if r["source"] in {"daily", "manual", "statement", "broker statement"} else "other"
        captured = r["snapshot_date"]
        result = {"date": captured, "age_days": (date.fromisoformat(day) - date.fromisoformat(captured)).days,
                  "source": source, "currency": account["currency"], "cash": None, "value": None}
        if source == "daily":
            mixed_since = first_foreign_currency.get(account["account"])
            result["quality"] = ("mixed_transaction_currencies" if mixed_since and mixed_since <= captured
                                 else "generated_values_unverified")
        elif source == "other" or not re.fullmatch(r"[A-Z]{3}", account["currency"] or ""):
            result["quality"] = "unverified_source_or_currency"
        else:
            result.update(value=_finite(r["value"]), cash=_finite(r["cash"]), quality="recorded_account_currency")
        return result

    periods = []
    for start in starts:
        opening = (start - timedelta(days=1)).isoformat()
        window = {"from":start.isoformat(), "through":cutoff, "accounts":[], "positions":[]}
        for db_id, account in accounts.items():
            acct = account["account"]
            inception = first_seen.get(acct)
            window["accounts"].append({**account, "first_ledger_record":inception,
                                       "opening_snapshot":snapshot(db_id, opening), "closing_snapshot":snapshot(db_id, cutoff)})
        for (acct, sid), events in history.items():
            base = max(opening, first_seen[acct])
            entry = _position_period(events, definitions[sid], base, cutoff, price_at)
            if entry:
                window["positions"].append(entry)
        periods.append(window)

    journal = []
    for tx_id, events_json in ledger.execute("""
        SELECT substr(key,length('trading_journal_v1:')+1),
               json_extract(CASE WHEN json_valid(value) THEN value END,'$.reason_history')
        FROM app_preferences WHERE substr(key,1,length('trading_journal_v1:'))='trading_journal_v1:'
    """):
        if tx_id not in trade_lookup or not events_json:
            continue
        for item in json.loads(events_json):
            if not isinstance(item,dict):
                continue
            try:
                timestamp = datetime.fromisoformat(item["recorded_at"])
                if timestamp.tzinfo is None:
                    timestamp = timestamp.replace(tzinfo=timezone.utc)
                recorded = timestamp.astimezone(LOCAL_ZONE).date().isoformat()
            except (KeyError, TypeError, ValueError):
                continue
            if recorded <= cutoff:
                journal.append({"transaction_index":trade_lookup[tx_id], "recorded":recorded,
                                "reason": str(item.get("reason") or "")[:320], "thesis": str(item.get("thesis") or "")[:480]})
    excluded = dict(ledger.execute("""
        SELECT type,count(*) FROM accounts WHERE type IN ('ESOP','Long-Term Savings') GROUP BY type
    """))
    return {"as_of":cutoff, "scope":"Investment accounts", "accounts":list(accounts.values()),
            "excluded_account_counts_at_collection": excluded,
            "instruments":list(definitions.values()), "transactions":timeline, "journal":journal, "windows":periods,
            "method": [
                "Ledger rows are retrospectively reconstructed, including explicitly dated later entries. Journal reasons are user-supplied and must be checked against decision dates.",
                "Opening positions include earlier ledger rows. ADD and REMOVE are inventory movements. Only explicitly classified deposits, withdrawals and external cash are identified external flows. Matched transfers share a transfer_ref. Unknown movements must remain unclassified.",
                "Each position measurement begins at prior month-end or, if later, the account's first recorded ledger day after that day's entries. First record does not establish inception.",
                "price_pnl is closing value minus opening value plus gross sales less purchases. It is offered only for simple long equities/funds; an in-period inventory transfer, ambiguous state or boundary mark older than seven days makes it unavailable.",
                "Income and fees are only amounts explicitly recorded in this position and interval. They exclude earlier or unrecorded cash events. Investor-currency returns, tax treatment, corporate actions, derivatives, fund look-through and household value are unverified.",
                "Source SQLite snapshots are read-only and consistent within each file. Price dates identify observations rather than ingestion. Account statement values retain their recording currency and date. Raw daily estimates have no independently verified NAV or cash value. No issuer disclosures or household spending plans are supplied."
            ]}


def _position_period(events, sec, base, end, price_at):
    qty = 0.0
    split = bisect_right([e["date"] for e in events], base)
    for e in events[:split]:
        qty = None if e.get("ambiguous_import_quantity") else _change(qty,e)
    opening = qty
    if qty == 0 and split == len(events):
        return None
    unsupported = sec["asset_class"] not in SIMPLE_ASSETS or sec["ambiguous_listing"] or qty is None or qty < 0
    trades = income = fees = 0.0
    for e in events[split:]:
        qty = None if e.get("ambiguous_import_quantity") else _change(qty,e)
        action = e["action"]
        if action in {"ADD","REMOVE","SHORT"} or qty is None or qty < -1e-9:
            unsupported = True
        value = None if None in (e["unit_price"],e["quantity"]) else e["unit_price"]*e["quantity"]
        if action in {"BUY","SELL"}:
            if value is None:
                unsupported = True
            else:
                trades += value if action == "SELL" else -value
        elif action in {"DIVIDEND","INTEREST"}:
            income = None if income is None or value is None else income + value
        elif action == "FEE":
            fees = None if fees is None or value is None else fees + value
    opening_mark = price_at(sec["id"],base) if opening else None
    closing_mark = price_at(sec["id"],end) if qty else None

    def valued(n, mark):
        if n == 0:
            return 0.0
        if n is not None and mark and mark["age_days"] <= 7:
            return n*mark["price"]
        return None

    v0,v1=valued(opening,opening_mark),valued(qty,closing_mark)
    pnl = None if unsupported or v0 is None or v1 is None else round(v1-v0+trades, 4)
    return {"account":events[0]["account"], "instrument":sec["id"], "from_close":base,
            "opening_qty":opening, "closing_qty":qty, "opening_mark":opening_mark, "closing_mark":closing_mark,
            "price_pnl":pnl, "recorded_income":income, "recorded_fees":fees}


def collect(root: Path, end: date, starts: list[date]) -> dict:
    """Read root/data using fixed queries. Return JSON-compatible sanitized review evidence."""
    root = Path(root).resolve()
    if not starts or any(start > end for start in starts):
        raise ValueError("Review starts must precede or equal the review cutoff")
    try:
        return _local_collect(root, end, starts)
    except sqlite3.OperationalError as error:
        if getattr(error, "sqlite_errorcode", 0) & 255 != sqlite3.SQLITE_READONLY:
            raise
    # The deployed directory is usually owned by root. A read-only WAL reader
    # sometimes needs access to SQLite's transient shared-memory coordination.
    # Use the same read-only connection in the existing container, retaining
    # normal SQLite locking and WAL visibility. Never use immutable=1 here.
    mount = subprocess.check_output(["docker","inspect","--format",
        '{{range .Mounts}}{{if eq .Destination "/app/data"}}{{println .Source}}{{end}}{{end}}',"accounts-manager"],
        text=True,timeout=15).strip()
    if not mount or Path(mount).resolve() != (root/"data").resolve():
        raise RuntimeError("The container data mount does not match this portfolio")
    proc = subprocess.run(["docker","exec","-i","accounts-manager","python","-",end.isoformat(),
                           *(day.isoformat() for day in starts)], input=Path(__file__).read_bytes(),
                          stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=120)
    if proc.returncode:
        raise RuntimeError("The container could not collect the read-only portfolio evidence")
    return json.loads(proc.stdout)


if __name__ == "__main__":
    # This branch is used only by the fixed docker exec fallback.
    print(json.dumps(_local_collect(Path("/app"),date.fromisoformat(sys.argv[1]),
                                    [date.fromisoformat(value) for value in sys.argv[2:]]),
                     ensure_ascii=False,allow_nan=False))
