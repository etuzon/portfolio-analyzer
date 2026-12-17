"""Margin trend test on last year's relative direction. Gaps are percentage points."""
from math import isfinite

PRIMARY = "change_persistence"
MAIN = ("v6", PRIMARY, "neutral", "persistence")
SIGNS = {"positive": 1, "neutral": 0, "negative": -1}


def confirm(direction, gap):
    if direction not in SIGNS or type(gap) not in (int, float) or not isfinite(gap):
        return None
    return "neutral" if SIGNS[direction] * gap < -1e-10 else direction


def duplicates(latest):
    """Same fiscal date and same positive sales within SIC. Flag, do not infer control."""
    groups = {}
    for k, r in latest.items():
        if r.get("fiscal_date") and (r.get("revenue") or 0) > 0:
            groups.setdefault((r["fiscal_date"], r["revenue"]), []).append(k)
    return {k: " ".join(sorted(ids)) for ids in groups.values() if len(ids) > 1 for k in ids}
