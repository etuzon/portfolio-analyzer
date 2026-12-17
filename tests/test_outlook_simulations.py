"""Deterministic sensitivity checks, separate from any historical forecast results."""
from datetime import date
from decimal import Decimal
from itertools import product

import pytest

from app.company_outlook_recent import recent_outlook
from test_company_outlook_recent import CUTOFF, FilingSource


# A target against two unchanged issuers. Their median is exactly 0 on both
# measures in every comparison. Earnings and sales are dollars, margins are %.
SALES = (60, 80, 90, 100, 110, 120, 140)
MARGINS = (-2, 5, 8, 10, 12, 15, 22)
# Form, publication date, items, expected adjustment. The date of the earliest
# event precedes publication and may fall outside the 30-date window.
NEWS = (
    ("8-K", "2026-12-12", "2.02,9.01", 0),
    ("8-K", "2026-11-13", "1.03,2.04,5.02,8.01", -15),
    ("8-K", "2026-12-01", "2.04,4.02", -10),
    ("8-K", "2026-11-30", "4.02", -5),
    ("8-K", "2026-11-12", "1.03", 0),
    ("8-K", "2026-12-13", "1.03", 0),
    ("8-K/A", "2026-12-10", "1.03", 0),
    ("8-K", "2026-11-30", "2.02,broken", None),
)


class QuarterPanel(FilingSource):
    def __init__(self, sales, margin, form, filed, items):
        super().__init__({"AAA": [(form, filed, "2026-11-10", items)]}, sic=dict.fromkeys(self.issuers, "3674"))
        self.sales = sales
        self.income = sales * margin / 100

    def recent_company_facts(self, cik):
        target = int(cik) == 1
        def pair(now, before):
            return {"units": {"USD": [
                {"form": "10-Q", "filed": "2026-11-06", "accn": f"{cik}-26-000000",
                 "start": f"{year}-07-01", "end": f"{year}-09-30", "val": value}
                for year, value in ((2026, now), (2025, before))
            ]}}
        return {"cik": cik, "facts": {"us-gaap": {
            "Revenues": pair(self.sales if target else 100, 100),
            "NetIncomeLoss": pair(self.income if target else 10, 10),
        }}}


def simulate(sales, margin, news):
    form, filed, items, adjustment = news
    # Derive the two point effects directly from raw dollars and target margin.
    sales_points = min(25, max(-25, Decimal(sales - 100) * Decimal('1.25')))
    margin_points = min(25, max(-25, 5 * (margin - 10)))
    expected = float(max(0, 50 + sales_points + margin_points + adjustment)) if adjustment is not None else None
    rank = None if expected is None else 3 if expected < 50 else 1
    source = QuarterPanel(sales, margin, form, filed, items)
    result = recent_outlook(source, "AAA", ["BBB", "CCC"], CUTOFF, discover_peers=False)
    target, *peers = result["companies"]
    assert target["quarter"]["revenue_growth_percent"] == pytest.approx(sales - 100)
    assert target["quarter"]["net_margin_change_pp"] == pytest.approx(margin - 10)
    assert target["news_adjustment"] == adjustment
    assert (target["score"], target["rank"]) == (expected, rank)
    for peer in peers:
        assert peer["score"] == (50 if expected is not None else None)
        assert peer["rank"] == (None if expected is None else 2 if expected > 50 else 1)
    return {"sales": sales, "income": source.income, "margin": margin, "form": form, "filed": filed,
            "items": items, "deduction": adjustment, "expected": expected, "score": target["score"],
            "rank": rank, "as_of": CUTOFF.isoformat()}


@pytest.mark.parametrize("news", NEWS)
def test_quarter_and_disclosure_sensitivities(news):
    for sales, margin in product(SALES, MARGINS):
        simulate(sales, margin, news)


@pytest.mark.parametrize("column,invalid", [
    ("accessionNumber", "bad"), ("filingDate", "bad"), ("form", None), ("items", "2.04,?"),
    ("form", "8K"), ("form", "8-K/a?"), ("items", "9.99"), ("items", "9.01,1.06"),
])
def test_uncertain_disclosure_never_produces_a_clean_window(column, invalid):
    class Damaged(FilingSource):
        def recent_company_filings(self, symbol):
            ticker, data = super().recent_company_filings(symbol)
            if symbol == "AAA":
                data["filings"]["recent"][column][-1] = invalid
            return ticker, data
    source = Damaged({"AAA": [("8-K", "2026-12-09", "", "2.04")]})
    result = recent_outlook(source, "AAA", [], CUTOFF, discover_peers=True)
    target = result["companies"][0]
    assert target["quarter"] and target["news_status"] == "unavailable"
    assert target["news_adjustment"] is target["score"] is target["rank"] is None


def test_only_one_item_of_one_original_drives_the_adjustment():
    filings = [("8-K", "2026-11-13", "2026-11-10", "1.03,2.04,4.02"),
               ("8-K", "2026-11-24", "2026-11-23", "4.02"),
               ("8-K/A", "2026-12-12", "2026-11-10", "1.03")]
    result = recent_outlook(FilingSource({"AAA": filings}), "AAA", [], CUTOFF, discover_peers=True)
    target = result["companies"][0]
    assert target["score"] == 35
    assert [item["applied_item"] for item in target["news"] if item["affects_rank"]] == ["1.03"]
    assert target["news"][-1]["report_date"] == "2026-11-10"
    assert target["news"][-1]["filed"] == "2026-11-13"
    assert target["news"][-1]["accession"] == "0000000001-26-000001"
    assert target["risk_items"] == ["1.03", "2.04", "4.02"]


def test_public_newtek_quarter_and_financing_disclosure():
    # SEC 0001628280-26-071589 and 0001628280-26-074823, USD thousands.
    class Newtek(FilingSource):
        issuers = {"NEWT": 1587987}
        def recent_company_filings(self, symbol):
            ticker, data = super().recent_company_filings(symbol)
            data["filings"]["recent"]["accessionNumber"] = ["0001628280-26-071589", "0001628280-26-074823"]
            return ticker, data

        def recent_company_facts(self, cik):
            data = super().recent_company_facts(cik)
            for key, values in (("InterestIncomeExpenseNet", (18892, 14549)),
                                ("NoninterestIncome", (52893, 60388)), ("NetIncomeLoss", (10704, 17901))):
                for fact, value in zip(data["facts"]["us-gaap"][key]["units"]["USD"][1:], values):
                    fact.update(accn="0001628280-26-071589", val=value * 1000)
            return data

    source = Newtek({"NEWT": [("8-K", "2026-11-18", "2026-11-17", "2.03,8.01")]})
    result = recent_outlook(source, "NEWT", [], date(2026, 12, 12), discover_peers=False)
    target = result["companies"][0]
    assert target["quarter"]["revenue"] == 71_785_000
    assert target["quarter"]["prior_revenue"] == 74_937_000
    assert target["quarter"]["net_margin_change_pp"] == pytest.approx(-8.98, abs=.005)
    assert target["news"][0]["report_date"] == "2026-11-17"
    assert target["news_adjustment"] == 0 and target["rank"] is None
