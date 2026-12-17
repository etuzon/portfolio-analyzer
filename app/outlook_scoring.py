"""Versioned, deterministic financial-comparison policy (not a fitted model)."""

import math
import re
from statistics import median


OUTLOOK_MODEL_VERSION = "report-outlook-v6"
FROZEN_PEER_MODELS = {"report-outlook-v5", OUTLOOK_MODEL_VERSION}
OUTLOOK_EVALUATION_VERSION = "peer-revenue-margin-v1"
OUTLOOK_FISCAL_ALIGNMENT_DAYS = 120
OUTLOOK_MINIMUM_PEERS = 2
OUTLOOK_MINIMUM_RANK_WEIGHT = 32

# Weights retain their financial proportions; context and evidence counts do
# not add points. Unobserved weights are never redistributed to other metrics.
OUTLOOK_METRICS = (
    ("revenue_growth_percent", 12, 20, False),
    ("net_income_growth_percent", 10, 30, False),
    ("profit_margin_percent", 10, 20, False),
    ("free_cash_flow_margin_percent", 5, 15, False),
    ("debt_to_revenue_percent", 2, 30, True),
    ("current_ratio", 1, 0.8, False),
    ("net_margin_change_percent", 5, 5, False),
)
OUTLOOK_TOTAL_WEIGHT = sum(metric[1] for metric in OUTLOOK_METRICS)


def evaluation_contract() -> dict:
    return {
        "version": OUTLOOK_EVALUATION_VERSION,
        "target": "peer_relative_revenue_growth_and_net_margin",
        "minimum_peers": OUTLOOK_MINIMUM_PEERS,
        "require_full_cohort": True,
        "revenue_tolerance_pp": 1.0,
        "margin_tolerance_pp": 0.5,
        "report_selection": "next_annual",
        "fiscal_alignment_days": OUTLOOK_FISCAL_ALIGNMENT_DAYS,
        "baseline_comparable": True,
    }


def issuer_cik(profile: dict) -> str | None:
    """Earlier SEC profiles retain the submissions URL instead of a CIK field."""
    raw = str(profile.get("cik") or "").strip()
    if not raw:
        match = re.fullmatch(r"https://data\.sec\.gov/submissions/CIK([0-9]{10})\.json", str(profile.get("profile_source") or ""))
        raw = match[1] if match else ""
    return raw.zfill(10) if re.fullmatch("[0-9]{1,10}", raw) and int(raw) else None


def issuer_key(company: dict, symbol: str = "") -> str:
    cik = issuer_cik(company)
    return f"cik:{cik}" if cik else f"ticker:{str(company.get('symbol') or symbol).strip().upper()}"


def exceeds_tolerance(difference: float, tolerance: float) -> bool:
    # Ratio arithmetic can turn an exact 1 pp boundary into 1.000000000000002.
    return difference > tolerance and not math.isclose(difference, tolerance, rel_tol=0, abs_tol=1e-10)


def observed_direction(target: dict, peers: list[dict], contract: dict) -> str | None:
    """Derive the v6 outcome from reported percentages, including at validation."""
    differences = []
    if len(peers) < OUTLOOK_MINIMUM_PEERS:
        return None
    for key in ("revenue_growth_percent", "net_margin_percent"):
        values = [company.get(key) for company in (target, *peers)]
        if any(type(v) not in (int, float) or not math.isfinite(v) for v in values):
            return None
        differences.append(values[0] - median(values[1:]))
    limits = (contract["revenue_tolerance_pp"], contract["margin_tolerance_pp"])
    if all(exceeds_tolerance(delta, limit) for delta, limit in zip(differences, limits)):
        return "positive"
    if all(exceeds_tolerance(-delta, limit) for delta, limit in zip(differences, limits)):
        return "negative"
    return "neutral"
