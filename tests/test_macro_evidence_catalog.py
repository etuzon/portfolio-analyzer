import json
import subprocess
from datetime import date
from pathlib import Path

import pytest

from app import macro_probability_research as research


ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def catalog():
    result = subprocess.run(
        ["node", "-e", "process.stdout.write(JSON.stringify(require('./web/macro-evidence.js')))"],
        cwd=ROOT, capture_output=True, text=True, check=True,
    )
    return json.loads(result.stdout)


def test_observed_direction_has_no_default_probability_or_price_forecast(catalog):
    workflows = {row["id"]: row for row in catalog["workflows"]}
    assert set(workflows) == {
        "us_recession_easing", "israel_mortgage_tightening", "israel_usd_margin",
        "israel_deescalation", "uk_pension_liquidity", "pandemic_travel",
    }
    for workflow in workflows.values():
        nodes = {node["id"]: node for node in workflow["nodes"]}
        assert workflow["requiredArrowIds"] == list(nodes)
        assert workflow["evidenceScore"] == min(node["evidence"]["score"] for node in nodes.values())
        for node in nodes.values():
            assert node["source"] == "unestimated"
            assert node["probability"] is None and node["impactMagnitude"] is None
            assert node["horizon"] and node["lag"]
            assert node["evidence"]["score"] == 3 and node["evidence"]["basis"] == "edge"
            assert node["parent"] == "" or node["parent"] in nodes
            if node["id"] == "usrec_equities":
                assert node["impactKind"] == "price" and node["exposureType"] == "usEquityIndex"
            else:
                assert node["impactKind"] == "qualitative"

    recession = workflows["us_recession_easing"]
    assert [node["id"] for node in recession["nodes"]] == ["usrec_easing", "usrec_equities", "usrec_spreads"]
    assert all(node["parent"] == "" for node in recession["nodes"])
    mortgage = workflows["israel_mortgage_tightening"]
    assert "next scheduled decision" in mortgage["triggerLabel"]
    assert mortgage["nodes"][-1]["parent"] == "ilmort_payment"


def test_displayed_graded_propositions_and_source_names_have_hebrew_copy(catalog):
    texts = set()
    reviews = list(catalog["existingEdges"].values())
    for workflow in catalog["workflows"]:
        texts.update((workflow["label"], workflow["triggerLabel"], workflow["category"]))
        for node in workflow["nodes"]:
            texts.update((node["label"], node["group"], node["horizon"], node["lag"]))
            reviews.append(node["evidence"])
    for example in catalog["observedAlternatives"]:
        texts.update((example["title"], example["note"]))
        reviews.extend(example["edges"])
    for review in reviews:
        assert review["basis"] in {"component", "edge"}
        assert review["score"] in {0, 1, 2, 3}
        assert review["sources"]
        texts.update((review["scope"], review["note"]))
        for source in review["sources"]:
            assert source["url"].startswith("https://")
            texts.add(source["label"])
    assert all(any("א" <= char <= "ת" for char in catalog["translations"][text]) for text in texts)
    assert catalog["existingEdges"]["aip_quantum"]["score"] == 0
    assert catalog["existingEdges"]["cht_chips"]["basis"] == "component"


def test_historical_alternatives_are_scored_at_the_observed_scope(catalog):
    cases = {case["id"]: case for case in catalog["observedAlternatives"]}
    assert {key: case["workflows"] for key, case in cases.items()} == {
        "fed_hike_repricing": ["increase"], "fed_cut_repricing": ["decrease"],
        "fed_hold_repricing": ["unchanged", "quiet_hold"], "treasury_cash_sales": ["global_credit", "japan_carry"],
    }
    for case in cases.values():
        assert len(case["edges"]) == 2 and "probability" not in case
        for arrow in case["edges"]:
            assert (arrow["basis"], arrow["score"]) == ("edge", 3)
            assert arrow["sources"] and "probability" not in arrow and "impactMagnitude" not in arrow
    assert "unobserved" in cases["fed_hold_repricing"]["note"]
    assert "US dollar funding stress" in cases["treasury_cash_sales"]["note"]


def validate_publication(scope, quote, *, document=None, probability=26, byline=None):
    day = date(2026, 12, 8)
    horizon = date(2027, 1, 4)
    answer = {
        "method": "published_probability", "quote": quote, "source_index": 0,
        "observed_on": day.isoformat(), "horizon": horizon.isoformat(), "percentages": {scope: probability},
    }
    if byline:
        answer["observation_quote"] = byline
    return research._validate_answer(scope, answer, [{"url": "https://example.org/forecast", "text": document or quote}],
                                     day, horizon if scope == research.BOI_HIKE else None)


def published_forecast(scope, event, *, probability=26, numeric_phrase="26% chance that", date_text="January 4, 2027"):
    quote = f"Published on December 8, 2026: a {numeric_phrase} {event} by {date_text}."
    return validate_publication(scope, quote, probability=probability)


@pytest.mark.parametrize("scope", [
    "us_recession_easing", "israel_mortgage_tightening", "israel_usd_margin", "israel_deescalation",
    "uk_pension_liquidity", "pandemic_travel",
])
def test_each_trigger_accepts_its_own_published_odds_and_checks_the_number_date_and_scope(scope, catalog):
    trigger = next(item["triggerLabel"] for item in catalog["workflows"] if item["id"] == scope)
    assert research.EVENTS[scope] == trigger
    assert published_forecast(scope, trigger)["probabilities"] == {scope: .26}
    assert published_forecast(scope, trigger, numeric_phrase="0% chance that", probability=0)["probabilities"] == {scope: 0}
    assert published_forecast(scope, trigger, probability=23) is None
    assert published_forecast(scope, trigger, date_text="February 22, 2027") is None
    assert published_forecast(scope, trigger, numeric_phrase="less than 26% chance that") is None
    assert published_forecast(scope, trigger + " if global growth falls") is None


@pytest.mark.parametrize(("scope", "event"), [
    ("us_recession_easing", "the US economic outlook deteriorates"),
    ("us_recession_easing", "the US economic outlook improves and credit conditions tighten"),
    ("us_recession_easing", "the US economic outlook deteriorates and credit stress eases"),
    ("us_recession_easing", "the US economic outlook deteriorates or credit conditions tighten"),
    ("us_recession_easing", "the US economic outlook deteriorates if credit conditions tighten"),
    ("us_recession_easing", "the US economic outlook deteriorates and bank credit standards tighten"),
    (research.BOI_HIKE, "the Bank of Israel cuts its policy rate at the next meeting"),
    (research.BOI_HIKE, "the Bank of Israel raises its policy rate by 25 basis points"),
    (research.BOI_HIKE, "the Bank of Israel holds its rate while another central bank hikes"),
    ("israel_usd_margin", "US equity prices fall sharply while Israeli institutions hold short US equity futures settled in dollars"),
    ("israel_usd_margin", "US equity prices fall sharply while Israeli institutions hold long US equity futures settled in euros"),
    ("israel_usd_margin", "US equity prices rise sharply while Israeli institutions hold long US equity futures settled in dollars"),
    ("israel_usd_margin", "US equity prices fall sharply while Israeli institutions hold long German equity futures settled in dollars"),
    ("israel_usd_margin", "US equity prices decline slightly while Israeli institutions hold long US equity futures settled in dollars"),
    ("israel_usd_margin", "the S&P 500 drops sharply while Israeli institutions hold long US equity futures settled in dollars"),
    ("israel_deescalation", "Israel's security outlook improves while fiscal spending rises"),
    ("israel_deescalation", "Israel's security outlook worsens alongside fiscal restraint"),
    ("israel_deescalation", "Israel's security outlook improves and fiscal restraint ends"),
    ("uk_pension_liquidity", "long-term UK gilt yields jump while pension funds hold unleveraged liability hedges"),
    ("uk_pension_liquidity", "short-term UK gilt yields jump while pension funds hold leveraged liability hedges"),
    ("uk_pension_liquidity", "30-year UK gilt yields jump while pension funds hold leveraged liability hedges"),
    ("uk_pension_liquidity", "long-term UK gilt yields fall while pension funds hold leveraged liability hedges"),
    ("uk_pension_liquidity", "long-term Canadian bond yields surge while UK pension funds hold leveraged liability hedges"),
    ("pandemic_travel", "pandemic travel restrictions end and US passengers avoid flying"),
    ("pandemic_travel", "pandemic travel restrictions take effect and US passengers resume flying"),
    ("pandemic_travel", "pandemic travel restrictions take effect and Australian passengers avoid flying"),
    ("pandemic_travel", "pandemic travel restrictions take effect or US passengers avoid flying"),
])
def test_nearby_marginal_and_reversed_events_do_not_supply_joint_odds(scope, event):
    assert published_forecast(scope, event) is None


@pytest.mark.parametrize(("scope", "extra_outcome"), [
    ("us_recession_easing", "the Fed cuts rates"),
    (research.BOI_HIKE, "the US dollar appreciates"),
    ("israel_usd_margin", "the shekel depreciates"),
    ("israel_deescalation", "domestic output rebounds"),
    ("uk_pension_liquidity", "pension funds fail"),
    ("pandemic_travel", "an airline files for bankruptcy"),
])
def test_joint_forecast_for_root_and_one_extra_outcome_cannot_supply_root_odds(scope, extra_outcome):
    event = research.EVENTS[scope]
    for composite in (f"{event} and {extra_outcome}", f"{extra_outcome} and {event}",
                      f"{event}, provided that {extra_outcome}", f"{extra_outcome} or {event}",
                      f"it is false that {event}"):
        assert published_forecast(scope, composite) is None

    byline = "Published on December 8, 2026"
    dated_event = f"{event} by January 4, 2027"
    full = f"{byline}: the probability of {dated_event} is 26%."
    assert validate_publication(scope, full)["probabilities"] == {scope: .26}
    assert validate_publication(scope, f"{byline}: the odds are 26% for {dated_event}.")["probabilities"] == {scope: .26}
    assert validate_publication(scope, f"{byline}: by January 4, 2027, there is a 26% chance that {event}.")
    assert validate_publication(scope, f"{byline}: the probability of {dated_event} is 26% if {extra_outcome}.") is None
    assert validate_publication(scope, f"{byline}: the probability of {dated_event} is below 26%.") is None

    # The proposed excerpt itself passes. Its original sentence discloses a
    # third outcome after the horizon, a conditional prefix, or a bound.
    clipped = f"a 26% chance that {dated_event}"
    assert validate_publication(scope, clipped, document=f"{byline}. {clipped}.", byline=byline)
    for text in (f"{clipped} and {extra_outcome}.", f"If {extra_outcome}, there is {clipped}.",
                 f"{clipped}. This probability assumes {extra_outcome}.",
                 f"Under a scenario in which {extra_outcome}: {clipped}.",
                 f"All forecasts are conditional on further intervention. {clipped}."):
        assert validate_publication(scope, clipped, document=f"{byline}. {text}", byline=byline) is None
    amount_first = f"26% chance that {dated_event}"
    assert validate_publication(scope, amount_first, document=f"{byline}. There is at most a {amount_first}.", byline=byline) is None
    assert validate_publication(scope, f"An unrelated event occurred on December 8, 2026. The {amount_first}.") is None


def test_exact_published_odds_require_a_common_horizon_and_leverage_the_dated_decision():
    scope = "us_recession_easing"
    byline = "Published on Dec. 8, 2026: "
    assert validate_publication(scope, byline + "a 26% chance that credit conditions tighten and the U.S. economic outlook deteriorates by Jan. 4, 2027.")
    assert validate_publication(scope, byline + "a 26% chance that the US economic outlook deteriorates by Jan. 4, 2027 while credit conditions tighten.") is None
    assert validate_publication(scope, byline + "a 26% chance that the US economic outlook deteriorates by Jan. 4, 2027 while credit conditions tighten by Feb. 1, 2027.") is None
    assert validate_publication(research.BOI_HIKE, byline + "the probability of a rate hike by the Bank of Israel at its Jan. 4, 2027 meeting is 26%.")
    assert validate_publication(research.BOI_HIKE, byline + "the probability of a Bank of Israel rate hike by Jan. 4, 2027 is 26%.") is None
    assert validate_publication(research.BOI_HIKE, byline + "the probability of a Bank of Israel rate hike at its second meeting by Jan. 4, 2027 is 26%.") is None
