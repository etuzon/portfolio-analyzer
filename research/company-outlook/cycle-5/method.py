"""Pure direction rules. All spreads in percentage points. Missing is never neutral."""

from math import isfinite

PRIMARY = "cash_persistence"
MAIN = ("v6", PRIMARY, "neutral", "persistence")
TOLERANCE = 1e-10
SIGN = {"positive": 1, "neutral": 0, "negative": -1}


def filtered(persistence, spread):
    if (persistence not in SIGN or type(spread) not in (int, float) or not isfinite(spread)):
        return None
    return "neutral" if SIGN[persistence] * spread < -TOLERANCE else persistence


def opposed(persistence, v6):
    return "neutral" if SIGN[persistence] * SIGN[v6] == -1 else persistence


def overlap(latest):
    """Quarantine exact complete coincidences. This does not establish control."""
    groups = {}
    for cik, report in latest.items():
        key = tuple(report.get(k) for k in ("fiscal_date", "revenue", "net_income", "operating_cash_flow"))
        if None not in key and key[1] > 0:
            groups.setdefault(key, []).append(cik)
    return {k: " ".join(sorted(g)) for g in groups.values() if len(g) > 1 for k in g}
