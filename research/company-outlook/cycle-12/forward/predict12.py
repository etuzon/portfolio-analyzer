"""Isolated no-network direction and lag engine. Input one dated group per target only."""

import json
import math
import sys
from statistics import median

HORIZONS = (
    "Q4_2026",
    "Q1_2027",
    "Q2_2027",
    "Q3_2027",
    "Q4_2027",
    "Q1_2028",
    "Q2_2028",
    "Q3_2028",
    "FY_2026",
    "FY_2027",
)
TOL = 1e-10
TERMS = ("sales", "prior_sales", "net_income", "profit_loss")
METHODS = (
    "third",
    "nine",
    "persistence",
    "v6",
    "second",
    "accel",
    "strict",
    "agreement",
    "neutral",
    "growth",
    "margin",
    "both",
)


def direction(g, m):
    if not math.isfinite(g) or not math.isfinite(m):
        raise ValueError("nonfinite signal")
    if g > 1 + TOL and m > 0.5 + TOL:
        return "positive"
    if g < -1 - TOL and m < -0.5 - TOL:
        return "negative"
    return "neutral"


def signal(rows, prefix="", strict=False):
    if len(rows) < 3:
        raise ValueError("incomplete group")
    growth = []
    margin = []
    for r in rows:
        s, p, n, profit = (r[prefix + t] for t in TERMS)
        if strict:
            if profit is None:
                return None, None, None
            n = profit
        if min(s, p) <= 0 or not all(type(v) in (int, float) and math.isfinite(v) for v in (s, p, n)):
            raise ValueError("invalid financial input")
        growth.append(100 * (s / p - 1))
        margin.append(100 * n / s)
    g = growth[0] - median(growth[1:])
    m = margin[0] - median(margin[1:])
    return direction(g, m), g, m


def dates(horizon):
    term, y = horizon.split("_")
    following = int(y) + 1
    parts = {
        "Q1": ("01/01", "31/03", "01/04", "30/06"),
        "Q2": ("01/04", "30/06", "01/07", "30/09"),
        "Q3": ("01/07", "30/09", "01/10", "31/12"),
        "Q4": ("01/10", "31/12", "01/01", "30/06"),
        "FY": ("01/01", "31/12", "01/01", "30/06"),
    }
    a, b, c, d = parts[term]
    window = following if term in {"Q4", "FY"} else y
    return {
        "start": f"{a}/{y}",
        "end": f"{b}/{y}",
        "open": f"{c}/{window}",
        "deadline": f"{d}/{window}",
    }


def predict(group):
    data, blocked, legacy, foreign = group
    assert all(
        set(x) == {p + "_" + t for t in TERMS for p in ("q3", "q2", "nine", "annual")} for x in data
    )
    calls = dict.fromkeys(METHODS)
    calls.update(legacy)
    calls["neutral"] = "neutral"
    calls["persistence"], _, _ = signal(data, "annual_")
    if not foreign:
        calls["third"], g, m = signal(data, "q3_")
        calls["nine"], _, _ = signal(data, "nine_")
        calls["second"], g2, _ = signal(data, "q2_")
        calls["accel"] = direction(g + 0.5 * (g - g2), m)
        calls["agreement"] = calls["third"] if calls["third"] == calls["nine"] else None
    for h in HORIZONS:
        if h in blocked or (foreign and not h.startswith("FY")):
            continue
        if foreign:
            a, b, t = "persistence", "neutral", "annual"
        elif h == "FY_2026":
            a, b, t = "nine", "persistence", "nine"
        elif h == "FY_2027":
            a, b, t = "persistence", "nine", "annual"
        else:
            a, b, t = "third", "nine", "q3"
        calls["strict"], _, _ = signal(data, t + "_", strict=True)
        yield dict(
            horizon=h,
            **dates(h),
            primary=calls[a],
            benchmark=calls[b],
            primary_method=a,
            benchmark_method=b,
            **calls,
        )


if __name__ == "__main__":
    print(json.dumps([list(predict(g)) for g in json.load(sys.stdin)], allow_nan=False))
