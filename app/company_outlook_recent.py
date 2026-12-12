"""Comparable quarterly figures and material disclosures from SEC EDGAR."""

from datetime import date, timedelta
import re
from statistics import median
from xml.etree.ElementTree import ParseError

import httpx

from .providers import ProviderError, _float_or_none, _provider_date


MODEL_VERSION = "recent-disclosures-v1"
NEWS_DAYS = 30
QUARTER_MAX_AGE_DAYS = 150
PEER_ALIGNMENT_DAYS = 45
MINIMUM_PEERS = 2
NEWS_PENALTIES = {"1.03": 15, "2.04": 10, "4.02": 5}
QUARTER_FORMS = {"10-Q", "10-Q/A"}
NEWS_FORMS = {"8-K", "8-K/A", "6-K", "6-K/A"}
REVENUE_CONCEPTS = (
    "RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues", "SalesRevenueNet",
)
INCOME_CONCEPTS = ("NetIncomeLoss", "ProfitLoss")
BANK_SIC = {"6021", "6022", "6029"}
SEC_ERRORS = (httpx.HTTPError, ProviderError, ValueError)


def _filings(submissions, cik, as_of):
    recent = (submissions.get("filings") or {}).get("recent") or {}
    keys = ("accessionNumber", "form", "filingDate", "reportDate", "items")
    if not all(isinstance(recent.get(key), list) for key in keys):
        return None
    if len({len(recent[key]) for key in keys}) != 1:
        return None
    filings = []
    for accession, form, file_date, report_date, items in zip(*(recent[key] for key in keys)):
        filed = _provider_date(file_date)
        if not filed or filed > as_of or not re.fullmatch(r"\d{10}-\d{2}-\d{6}", str(accession)):
            continue
        digits = accession.replace("-", "")
        filings.append({
            "accession": accession, "form": form, "filed": filed, "period_end": _provider_date(report_date),
            "items": sorted(set(re.findall(r"\b\d\.\d{2}\b", str(items)))),
            "source_url": f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{digits}/{accession}-index.htm",
        })
    return filings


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


def disclosure_news(filings, submissions, as_of):
    start = as_of - timedelta(days=NEWS_DAYS - 1)
    in_window = [row for row in filings if row["form"] in NEWS_FORMS and start <= row["filed"] <= as_of]
    older_pages = (submissions.get("filings") or {}).get("files")
    complete = isinstance(older_pages, list) and all(
        (end := _provider_date(page.get("filingTo"))) is not None and end < start for page in older_pages
    )
    # A 6-K feed can provide useful announcements but does not carry comparable 8-K items.
    foreign = any(row["form"] in {"20-F", "40-F", "6-K"} for row in filings) and not any(
        row["form"] in QUARTER_FORMS for row in filings
    )
    missing_items = any(row["form"] in {"8-K", "8-K/A"} and not row["items"] for row in in_window)
    eligible = complete and not foreign and not missing_items
    news = [
        {"filed": row["filed"].isoformat(), "form": row["form"], "items": row["items"],
         "source_url": row["source_url"], "affects_rank": eligible and row["form"] == "8-K"
         and bool(NEWS_PENALTIES.keys() & set(row["items"]))}
        for row in sorted(in_window, key=lambda item: (item["filed"], item["accession"]), reverse=True)
    ]
    penalty = max((NEWS_PENALTIES.get(item, 0) for row in news if row["affects_rank"] for item in row["items"]), default=0)
    return news, ("available" if eligible else "unsupported" if foreign else "unavailable"), -penalty if eligible else None


def company_evidence(provider, symbol, as_of):
    row = {
        "symbol": symbol, "name": symbol, "status": "unavailable", "quarter": None, "news": [],
        "news_status": "unavailable", "news_adjustment": None, "score": None, "rank": None,
    }
    if provider is None:
        return {**row, "status": "unsupported", "news_status": "unsupported"}
    try:
        ticker, submissions = provider.recent_company_filings(symbol)
    except SEC_ERRORS:
        return row
    if not ticker:
        return {**row, "status": "unsupported", "news_status": "unsupported"}
    cik = ticker.get("cik")
    if not cik or str(submissions.get("cik") or "").lstrip("0") != cik.lstrip("0"):
        return row
    row.update(name=submissions.get("name") or ticker.get("title") or symbol, cik=cik,
               sic=str(submissions.get("sic") or ""))
    filings = _filings(submissions, cik, as_of)
    if filings is None:
        return row
    row["news"], row["news_status"], row["news_adjustment"] = disclosure_news(filings, submissions, as_of)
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


def recent_outlook(provider, symbol, peer_symbols, as_of, *, discover_peers):
    target = company_evidence(provider, symbol, as_of)
    if discover_peers and target.get("sic"):
        try:
            candidates = provider.market_screener({"sic": target["sic"], "exclude_symbol": symbol, "limit": 6})
            peer_symbols = [row["symbol"].upper() for row in candidates if row["symbol"].upper() != symbol]
        except SEC_ERRORS + (KeyError, ParseError):
            peer_symbols = []
    companies = [target, *(company_evidence(provider, peer, as_of)
                           for peer in list(dict.fromkeys(peer_symbols))[:6] if peer != symbol)]
    count = rank_companies(companies)
    for row in companies:
        row.pop("cik", None)
        row.pop("sic", None)
    return {
        "symbol": symbol, "as_of": as_of.isoformat(), "window_days": NEWS_DAYS,
        "model_version": MODEL_VERSION, "ranked_count": count,
        "rank_status": "ranked" if count else "insufficient_comparison", "companies": companies,
    }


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
