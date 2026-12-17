"""Comparable quarterly figures and material disclosures from SEC EDGAR."""

from datetime import date, timedelta
import re
from statistics import median
from xml.etree.ElementTree import ParseError

import httpx

from .providers import ProviderError, _float_or_none, _provider_date, _sec_directory


MODEL_VERSION = "recent-disclosures-v2"
NEWS_DAYS = 30
QUARTER_MAX_AGE_DAYS = 150
PEER_ALIGNMENT_DAYS = 45
MINIMUM_PEERS = 2
NEWS_PENALTIES = {"1.03": 15, "2.04": 10, "4.02": 5}
# Current Form 8-K, sections 1–9. A new or damaged item needs review before
# treating a filing as clean. https://www.sec.gov/files/form8-k.pdf
FORM_8K_ITEMS = frozenset({
    "1.01", "1.02", "1.03", "1.04", "1.05",
    "2.01", "2.02", "2.03", "2.04", "2.05", "2.06",
    "3.01", "3.02", "3.03", "4.01", "4.02",
    "5.01", "5.02", "5.03", "5.04", "5.05", "5.06", "5.07", "5.08",
    "6.01", "6.02", "6.03", "6.04", "6.05", "6.06", "7.01", "8.01", "9.01",
})
QUARTER_FORMS = {"10-Q", "10-Q/A"}
NEWS_FORMS = {"8-K", "8-K/A", "6-K", "6-K/A"}
REVENUE_CONCEPTS = (
    "RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues", "SalesRevenueNet",
)
INCOME_CONCEPTS = ("NetIncomeLoss", "ProfitLoss")
BANK_SIC = {"6021", "6022", "6029"}
SEC_ERRORS = (httpx.HTTPError, ProviderError, ValueError)


def _sec_date(value):
    return _provider_date(value) if isinstance(value, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value) else None


def _filings(submissions, cik, as_of):
    """Keep usable filings even when the disclosure window cannot be verified."""
    container = submissions.get("filings")
    recent = container.get("recent") if isinstance(container, dict) else None
    keys = ("accessionNumber", "form", "filingDate", "reportDate")
    if not isinstance(recent, dict) or not all(isinstance(recent.get(k), list) for k in keys):
        return [], False
    if len({len(recent[key]) for key in keys}) != 1:
        return [], False
    items = recent.get("items")
    complete = isinstance(items, list) and len(items) == len(recent["form"])
    if not complete:
        items = [None] * len(recent["form"])
    start = as_of - timedelta(days=NEWS_DAYS - 1)
    filings = {}
    conflicts = set()
    for accession, form, file_date, report_date, raw_items in zip(*(recent[key] for key in keys), items):
        filed = _sec_date(file_date)
        if filed and filed > as_of:
            continue
        if not isinstance(form, str) or not form.strip():
            if not filed or filed >= start:
                complete = False
            continue
        form = form.strip().upper()
        in_scope = not filed or filed >= start
        if in_scope and form not in NEWS_FORMS and re.match(r"^(?:FORM\s*)?[68][^A-Z0-9]*K", form):
            complete = False
            continue
        relevant = form in NEWS_FORMS and in_scope
        if not filed or not isinstance(accession, str) or not re.fullmatch(r"[0-9]{10}-[0-9]{2}-[0-9]{6}", accession):
            if relevant:
                complete = False
            continue
        codes = [code.strip() for code in raw_items.split(",")] if isinstance(raw_items, str) else []
        # Partial matches could silently turn a damaged adverse disclosure into
        # a clean 8-K. Never infer 8-K items from a foreign issuer's 6-K.
        valid = bool(codes) and FORM_8K_ITEMS.issuperset(codes)
        if relevant and form in {"8-K", "8-K/A"} and not valid:
            complete = False
        digits = accession.replace("-", "")
        row = {
            "accession": accession, "form": form, "filed": filed, "period_end": _sec_date(report_date),
            "items": sorted(set(codes)) if valid and form in {"8-K", "8-K/A"} else [],
            "source_url": f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{digits}/{accession}-index.htm",
        }
        old = filings.setdefault(accession, row)
        if old != row:
            conflicts.add(accession)
            if relevant or (old["form"] in NEWS_FORMS and old["filed"] >= start):
                complete = False
    return [row for key, row in filings.items() if key not in conflicts], complete


def _quarter_values(facts, filing, concepts):
    values = {}
    us_gaap = (facts.get("facts") or {}).get("us-gaap") or {}
    for concept in concepts:
        units = (us_gaap.get(concept) or {}).get("units") or {}
        for currency, rows in units.items():
            if not re.fullmatch(r"[A-Z]{3}", currency):
                continue
            by_period = {}
            ambiguous = set()
            for row in rows:
                if (row.get("accn") != filing["accession"] or row.get("form") != filing["form"]
                        or row.get("filed") != filing["filed"].isoformat()):
                    continue
                start, end = _provider_date(row.get("start")), _provider_date(row.get("end"))
                amount = _float_or_none(row.get("val")) if not isinstance(row.get("val"), bool) else None
                if amount is None or not start or not end or not 75 <= (end - start).days + 1 <= 105:
                    continue
                period = (start, end)
                if period in by_period and by_period[period] != amount:
                    ambiguous.add(period)
                by_period[period] = amount
            values[concept, currency] = {period: amount for period, amount in by_period.items() if period not in ambiguous}
    return values


def comparative_quarter(facts, filings, sic, as_of):
    eligible = [row for row in filings if row["form"] in QUARTER_FORMS and row["period_end"]
                and row["period_end"] <= row["filed"] and 0 <= (as_of - row["period_end"]).days <= QUARTER_MAX_AGE_DAYS]
    if not eligible:
        return None
    latest_end = max(row["period_end"] for row in eligible)
    bank = sic in BANK_SIC
    revenue_concepts = ("InterestIncomeExpenseNet", "NoninterestIncome") if bank else REVENUE_CONCEPTS
    for filing in sorted((row for row in eligible if row["period_end"] == latest_end),
                         key=lambda row: (row["filed"], row["accession"]), reverse=True):
        values = _quarter_values(facts, filing, revenue_concepts + INCOME_CONCEPTS)
        for revenue_concept in revenue_concepts[:1] if bank else revenue_concepts:
            for (concept, currency), reported_revenue in values.items():
                if concept != revenue_concept:
                    continue
                if bank:
                    fee_income = values.get(("NoninterestIncome", currency), {})
                    reported_revenue = {period: amount + fee_income[period] for period, amount in reported_revenue.items()
                                        if period in fee_income}
                for income_concept in INCOME_CONCEPTS:
                    income = values.get((income_concept, currency), {})
                    periods = {period for period in reported_revenue.keys() & income.keys()
                               if reported_revenue[period] > 0}
                    current = [period for period in periods if period[1] == latest_end]
                    if len(current) != 1:
                        continue
                    current = current[0]
                    prior = [period for period in periods
                             if 350 <= (current[0] - period[0]).days <= 380
                             and 350 <= (current[1] - period[1]).days <= 380]
                    if len(prior) != 1:
                        continue
                    prior = prior[0]
                    revenue, prior_revenue = reported_revenue[current], reported_revenue[prior]
                    net_income, prior_net_income = income[current], income[prior]
                    growth = _float_or_none((revenue / prior_revenue - 1) * 100)
                    change = _float_or_none((net_income / revenue - prior_net_income / prior_revenue) * 100)
                    if growth is None or change is None:
                        continue
                    return {
                        "period_end": latest_end.isoformat(), "prior_period_end": prior[1].isoformat(),
                        "filed": filing["filed"].isoformat(), "source_url": filing["source_url"],
                        "revenue_growth_percent": growth, "net_margin_change_pp": change,
                        "currency": currency, "revenue": revenue, "prior_revenue": prior_revenue,
                        "net_income": net_income, "prior_net_income": prior_net_income,
                        "revenue_basis": "bank_operating_revenue" if bank else "reported_revenue",
                    }
    return None


def disclosure_news(filings, submissions, as_of, *, complete):
    start = as_of - timedelta(days=NEWS_DAYS - 1)
    container = submissions.get("filings")
    older_pages = container.get("files") if isinstance(container, dict) else None
    complete = complete and isinstance(older_pages, list) and all(
        isinstance(page, dict) and (end := _sec_date(page.get("filingTo"))) is not None and end < start
        for page in older_pages
    )
    # Foreign-issuer disclosures remain evidence, without comparable 8-K items.
    foreign = any(row["form"] in {"20-F", "40-F", "6-K", "6-K/A"} for row in filings) and not any(
        row["form"] in QUARTER_FORMS for row in filings
    )
    eligible = complete and not foreign
    in_window = [row for row in filings if row["form"] in NEWS_FORMS and start <= row["filed"] <= as_of]
    news = []
    winner = None
    penalty = 0
    for row in sorted(in_window, key=lambda item: (item["filed"], item["accession"]), reverse=True):
        report_date = row["period_end"]
        item = {
            **{key: row[key] for key in ("accession", "form", "items", "source_url")},
            "filed": row["filed"].isoformat(),
            "report_date": report_date.isoformat() if report_date and report_date <= row["filed"] else None,
            "affects_rank": False, "applied_item": None,
        }
        news.append(item)
        if eligible and item["form"] == "8-K":
            for code in item["items"]:
                if NEWS_PENALTIES.get(code, 0) > penalty:
                    penalty = NEWS_PENALTIES[code]
                    winner = item, code
    if winner:
        item, code = winner
        item.update(affects_rank=True, applied_item=code)
    return news, ("unsupported" if foreign else "available" if eligible else "unavailable"), -penalty if eligible else None


def _empty_evidence(symbol):
    return {
        "symbol": symbol, "name": symbol, "status": "unavailable", "quarter": None, "news": [],
        "news_status": "unavailable", "news_adjustment": None, "score": None, "rank": None,
    }


def company_evidence(provider, symbol, as_of, *, read_quarter=True, read_news=True):
    row = _empty_evidence(symbol)
    if provider is None:
        return {**row, "status": "unsupported", "news_status": "unsupported"}
    try:
        ticker, submissions = provider.recent_company_filings(symbol)
    except SEC_ERRORS:
        return row
    if not ticker:
        return {**row, "status": "unsupported", "news_status": "unsupported"}
    cik = str(ticker.get("cik") or "")
    if not re.fullmatch(r"[0-9]{1,10}", cik) or not int(cik) or not isinstance(submissions, dict):
        return row
    cik = cik.zfill(10)
    if str(submissions.get("cik") or "").lstrip("0") != cik.lstrip("0"):
        return row
    sic = str(submissions.get("sic") or "")
    row.update(name=submissions.get("name") or ticker.get("title") or symbol, cik=cik,
               sic=sic if re.fullmatch(r"[0-9]{4}", sic) and int(sic) else "")
    filings, complete = _filings(submissions, cik, as_of)
    if read_news:
        row["news"], row["news_status"], row["news_adjustment"] = disclosure_news(
            filings, submissions, as_of, complete=complete)
    if not read_quarter:
        return row
    if any(item["form"] in QUARTER_FORMS for item in filings):
        try:
            facts = provider.recent_company_facts(cik)
            if str(facts.get("cik") or "").lstrip("0") == cik.lstrip("0"):
                row["quarter"] = comparative_quarter(facts, filings, row["sic"], as_of)
        except SEC_ERRORS:
            pass
    else:
        row["status"] = "unsupported"
    if row["quarter"]:
        row["status"] = "available"
    return row


def recent_outlook(provider, symbol, peer_symbols, as_of, *, discover_peers, load_evidence=company_evidence):
    target = load_evidence(provider, symbol, as_of)
    if discover_peers and target.get("sic"):
        try:
            candidates = provider.market_screener({"sic": target["sic"], "exclude_symbol": symbol, "limit": 6})
            peer_symbols = [row["symbol"].upper() for row in candidates if row["symbol"].upper() != symbol]
        except SEC_ERRORS + (KeyError, ParseError):
            peer_symbols = []
    companies = [target, *(load_evidence(provider, peer, as_of)
                           for peer in list(dict.fromkeys(peer_symbols))[:6] if peer != symbol)]
    count = rank_companies(companies)
    for row in companies:
        row["risk_items"] = sorted({code for item in row["news"] for code in item["items"] if code in NEWS_PENALTIES})
        row.pop("cik", None)
        row.pop("sic", None)
    return {
        "symbol": symbol, "as_of": as_of.isoformat(), "window_days": NEWS_DAYS,
        "model_version": MODEL_VERSION, "ranked_count": count,
        "rank_status": "ranked" if count else "insufficient_comparison", "companies": companies,
    }


HOLDINGS_EVIDENCE_PREFIX = "holding-outlook:"


def _holding_input_key(kind, symbol):
    return f"{HOLDINGS_EVIDENCE_PREFIX}{kind}:{symbol}"


def _holding_evidence(cache, symbol, as_of, news):
    quarter = cache.get(_holding_input_key("quarter", symbol)) or {}
    row = _empty_evidence(symbol)
    identity = news if news.get("cik") else quarter
    for field in ("cik", "sic", "name"):
        if identity.get(field):
            row[field] = identity[field]
    if row.get("cik") and quarter.get("cik") == row["cik"] and quarter.get("sic") == row.get("sic"):
        for quarterly in (quarter.get("quarter") or {}, quarter.get("previous") or {}):
            end = _provider_date(quarterly.get("period_end"))
            filed = _provider_date(quarterly.get("filed"))
            if end and filed and end <= filed <= as_of and 0 <= (as_of - end).days <= QUARTER_MAX_AGE_DAYS:
                row.update(quarter=quarterly, status="available")
                break
    for field in ("news", "news_status", "news_adjustment"):
        if field in news:
            row[field] = news[field]
    return row


def holdings_recent_snapshot(cache, symbol, today):
    snapshot = cache.get(_holding_input_key("news", symbol)) or {}
    if snapshot.get("model_version") != MODEL_VERSION:
        return None
    companies = snapshot.get("companies")
    as_of = _provider_date(snapshot.get("as_of"))
    if not isinstance(companies, dict) or symbol not in companies or not as_of or not 0 <= (today - as_of).days < NEWS_DAYS:
        return None
    issuers = _sec_directory(cache)

    def load_saved(_, ticker, cutoff):
        row = _holding_evidence(cache, ticker, cutoff, companies[ticker])
        if issuers is not None and (not issuers.get(ticker) or issuers[ticker] != row.get("cik")):
            return _empty_evidence(ticker)
        return row

    return recent_outlook(None, symbol, list(companies), as_of, discover_peers=False, load_evidence=load_saved)


def refresh_holdings_recent_input(provider, symbol, as_of, *, reports):
    # Financial and disclosure inputs are written independently. The score is
    # read from the pair, so one schedule cannot overwrite the other's data.
    cache = provider.cache
    fetched = {}

    def refresh(source, ticker, cutoff):
        row = company_evidence(source, ticker, cutoff, read_quarter=reports, read_news=not reports)
        fetched[ticker] = row.copy()
        if reports and row["quarter"]:
            key = _holding_input_key("quarter", ticker)
            snapshot = {
                **{field: row.get(field) for field in ("cik", "sic", "name", "quarter")}, "as_of": cutoff.isoformat(),
            }
            old = cache.get(key) or {}
            if old.get("cik") == row["cik"]:
                previous = old.get("quarter")
                snapshot["previous"] = previous if previous != row["quarter"] else old.get("previous")
            cache.set(key, snapshot)
        return row

    # Discover the same industry cohort used by an on-demand analysis.
    recent_outlook(provider, symbol, [], as_of, discover_peers=True, load_evidence=refresh)
    target = fetched[symbol]
    if reports:
        return {"status": "scored" if target["quarter"] else "unavailable",
                "reason": "" if target["quarter"] else "quarterly_reports_unavailable"}
    fields = ("cik", "sic", "name", "news", "news_status", "news_adjustment")
    cache.set(_holding_input_key("news", symbol), {
        "as_of": as_of.isoformat(), "model_version": MODEL_VERSION,
        "companies": {ticker: {field: row.get(field) for field in fields} for ticker, row in fetched.items()},
    })
    if target["news_status"] != "available":
        return {"status": "unavailable", "reason": "news_unavailable"}
    result = holdings_recent_snapshot(cache, symbol, as_of)
    if result and result["ranked_count"]:
        target_score = result["companies"][0]["score"]
        return {"status": "scored", "reason": "", "score": target_score, "date": result["as_of"]}
    return {"status": "unavailable", "reason": "quarterly_comparison_unavailable"}


def rank_companies(companies):
    target = companies[0]
    target_quarter = target["quarter"]
    if not target_quarter or target["news_adjustment"] is None or not target.get("sic"):
        return 0
    end = date.fromisoformat(target_quarter["period_end"])
    seen = {target["cik"]}
    cohort = [target]
    for peer in companies[1:]:
        quarter = peer["quarter"]
        if (not quarter or peer["news_adjustment"] is None or peer.get("sic") != target["sic"]
                or peer["cik"] in seen or abs((date.fromisoformat(quarter["period_end"]) - end).days) > PEER_ALIGNMENT_DAYS):
            continue
        cohort.append(peer)
        seen.add(peer["cik"])
    if len(cohort) < MINIMUM_PEERS + 1:
        return 0
    growth_median = median(row["quarter"]["revenue_growth_percent"] for row in cohort)
    margin_median = median(row["quarter"]["net_margin_change_pp"] for row in cohort)
    for row in cohort:
        growth = (row["quarter"]["revenue_growth_percent"] - growth_median) / 20
        margin = (row["quarter"]["net_margin_change_pp"] - margin_median) / 5
        base = 50 + 25 * max(-1, min(1, growth)) + 25 * max(-1, min(1, margin))
        row["score"] = round(max(0, base + row["news_adjustment"]), 1)
    for row in cohort:
        row["rank"] = 1 + sum(peer["score"] > row["score"] for peer in cohort)
    return len(cohort)
