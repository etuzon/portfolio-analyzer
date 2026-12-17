"""Offline descriptive equity study. One verified, consecutive, completed daily series."""
import argparse
import csv
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
import json
from math import isfinite, sqrt
from statistics import fmean, pstdev


@dataclass(frozen=True)
class Bar:
    day: date
    open: float
    high: float
    low: float
    close: float
    volume: float | None


def read_bars(path):
    bars = []
    with open(path, newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        cols = ["date", "open", "high", "low", "close"]
        if reader.fieldnames not in (cols, cols + ["volume"]):
            raise ValueError("expected date,open,high,low,close[,volume]")
        for row in reader:
            if None in row or None in row.values():
                raise ValueError(f"wrong field count at line {reader.line_num}")
            day = date.fromisoformat(row["date"])
            if bars and day <= bars[-1].day:
                raise ValueError(f"duplicate or out of order at {day}")
            o, h, l, c = (float(row[k]) for k in cols[1:])
            v = float(row["volume"]) if row.get("volume") else None
            if not (0 < l <= min(o, c) <= max(o, c) <= h and
                    all(map(isfinite, (o, h, l, c)))):
                raise ValueError(f"invalid OHLC at {day}")
            if v is not None and (not isfinite(v) or v < 0):
                raise ValueError(f"invalid volume at {day}")
            bars.append(Bar(day, o, h, l, c, v))
    if not bars:
        raise ValueError("no completed bars")
    return bars


def smooth(values, n, alpha):
    """SMA seed. Keep unavailable leading entries aligned to input."""
    out = [None] * min(n - 1, len(values))
    if len(values) >= n:
        out.append(fmean(values[:n]))
        for x in values[n:]:
            out.append(out[-1] + alpha * (x - out[-1]))
    return out


def distance(a, b):
    """Subtract quoted decimals before converting the small distance to float."""
    return float(abs(Decimal(str(a)) - Decimal(str(b))))


def indicators(bars):
    closes = [b.close for b in bars]
    delta = [b - a for a, b in zip(closes, closes[1:])]
    tr = [distance(max(b.high, prev.close), min(b.low, prev.close))
          for prev, b in zip(bars, bars[1:])]
    atr = [None] + smooth(tr, 14, 1 / 14)
    gain = smooth([max(x, 0) for x in delta], 14, 1 / 14)
    loss = smooth([max(-x, 0) for x in delta], 14, 1 / 14)
    rsi = None
    if gain and gain[-1] is not None and gain[-1] + loss[-1]:
        rsi = 100 * gain[-1] / (gain[-1] + loss[-1])
    fast = smooth(closes, 12, 2 / 13)
    slow = smooth(closes, 26, 2 / 27)
    macd = [x - y for x, y in zip(fast, slow) if y is not None]
    signal = smooth(macd, 9, 2 / 10)
    bands = None
    if len(closes) >= 20:
        mid, sd = fmean(closes[-20:]), pstdev(closes[-20:])
        bands = [mid - 2 * sd, mid, mid + 2 * sd]
    vols = [b.volume for b in bars[-21:-1]]
    base = fmean(vols) if len(vols) == 20 and None not in vols else None
    v = bars[-1].volume
    return atr, dict(close=closes[-1], atr14=atr[-1], rsi14=rsi,
                     macd=macd[-1] if macd else None,
                     signal=signal[-1] if signal else None,
                     bands20=bands, volume_vs_prior20=v / base if base and v is not None else None,
                     **{f"sma{n}": fmean(closes[-n:]) if len(closes) >= n else None
                        for n in (20, 50, 200)})


def rate(flags):
    """Wilson interval is a reference under independence, not a forecast bound."""
    n = len(flags)
    k = sum(flags)
    if not n:
        return dict(hits=0, n=0, historical_pct=None, wilson95_iid_pct=None)
    p, z = k / n, 1.95996398454
    mid = (k + z*z / 2) / (n + z*z)
    half = z * sqrt(n * p * (1-p) + z*z / 4) / (n + z*z)
    return dict(hits=k, n=n, historical_pct=100*p,
                wilson95_iid_pct=[100*max(0, mid-half), 100*min(1, mid+half)])


def spread(xs):
    if not xs:
        return None
    xs = sorted(xs)
    def quantile(q):
        pos = (len(xs) - 1) * q
        i = int(pos)
        return xs[i] + (pos - i) * (xs[min(i+1, len(xs)-1)] - xs[i])
    return [100 * quantile(q) for q in (.1, .5, .9)]


def setup(bars, atr, t, lookback, side):
    window = bars[t-lookback+1:t+1]
    level = max(b.high for b in window) if side == "above" else min(b.low for b in window)
    # Normalize smoothing noise at bucket edges only, never for price crossings.
    gap = round(distance(level, bars[t].close) / atr[t], 12) if atr[t] else None
    group = None if gap is None else ("0-1" if gap <= 1 else "(1,2]" if gap <= 2 else ">2")
    return dict(level=level, gap_atr=gap, group=group)


def episode(bars, t, horizon, follow, side, state):
    def crosses(p):
        return p > state["level"] if side == "above" else p < state["level"]
    future = range(t + 1, t + horizon + 1)
    wick = any(crosses(bars[j].high if side == "above" else bars[j].low) for j in future)
    hit = next((j for j in future if crosses(bars[j].close)), None)
    post = bars[hit + follow].close / bars[hit + 1].open - 1 if hit else None
    forward = bars[t + horizon].close / bars[t].close - 1
    return dict(origin=bars[t].day, **state, intraday_breach=wick, alert=hit is not None,
                first_alert=bars[hit].day if hit else None, end=bars[t+horizon+follow].day,
                forward=forward, up=forward > 0, post=post,
                post_up=post > 0 if hit else None, joint=hit is not None and post > 0)


EVENTS = ("intraday_breach", "alert", "up", "post_up", "joint")


def summarize(rows):
    return {**{key: rate([r[key] for r in rows if r[key] is not None]) for key in EVENTS},
            "forward_p10_p50_p90_pct": spread([r["forward"] for r in rows]),
            "post_p10_p50_p90_pct": spread([r["post"] for r in rows if r["alert"]])}


def walk_forward(rows, group, key):
    """Evaluate expanding frequencies against past base rates at identical origins."""
    total = hits = matched = successes = 0
    scores = []
    for r in rows:
        y = r[key]
        if y is None:
            continue
        if r["group"] == group:
            if matched >= 10:
                scores.append((successes / matched, hits / total, int(y)))
            matched += 1
            successes += y
        hits += y
        total += 1
    if not scores:
        return {"n": 0}
    bins = []
    for i in range(5):
        bucket = [(p, y) for p, _, y in scores if min(4, int(p*5)) == i]
        if bucket:
            bins.append(dict(lower_pct=i*20, mean_forecast_pct=100*fmean(p for p, _ in bucket),
                             observed=rate([y for _, y in bucket])))
    return dict(n=len(scores), matched_brier=fmean((p-y)**2 for p, _, y in scores),
                base_brier=fmean((b-y)**2 for _, b, y in scores), calibration=bins)


def study(bars, lookback=20, horizon=5, follow=5, side="above", offset=0, audit=False):
    stride = horizon + follow
    if min(lookback, horizon, follow) < 1 or side not in ("above", "below") or not 0 <= offset < stride:
        raise ValueError("positive windows, side above/below and offset in [0,H+K) required")
    atr, current = indicators(bars)
    result = dict(first=bars[0].day, as_of=bars[-1].day, bars=len(bars), snapshot=current,
                  lookback=lookback, horizon=horizon, follow=follow, side=side, offset=offset,
                  status="Historical frequencies only. Verify sessions, adjustments and dependence.")
    if len(bars) < lookback:
        return dict(result, setup=None, reason="insufficient level history")
    state = setup(bars, atr, len(bars)-1, lookback, side)
    result["setup"] = state
    rows = []
    pending = []
    for t in range(max(14, lookback-1) + offset, len(bars), stride):
        if t + stride >= len(bars):
            pending.append(bars[t].day)
            continue
        past = setup(bars, atr, t, lookback, side)
        rows.append(episode(bars, t, horizon, follow, side, past))
    group = state["group"]
    matched = [r for r in rows if r["group"] == group] if group else []
    result.update(grid_pending=pending, no_atr_group=sum(r["group"] is None for r in rows),
                  all_origins=summarize(rows), same_gap=summarize(matched),
                  diagnostics={key: walk_forward(rows, group, key) for key in EVENTS} if group else {})
    if audit:
        result["episodes"] = rows
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv")
    parser.add_argument("--side", choices=("above", "below"), default="above")
    parser.add_argument("--lookback", type=int, default=20)
    parser.add_argument("--horizon", type=int, default=5)
    parser.add_argument("--follow", type=int, default=5)
    parser.add_argument("--offset", type=int, default=0)
    parser.add_argument("--audit", action="store_true")
    args = vars(parser.parse_args())
    try:
        output = study(read_bars(args.pop("csv")), **args)
        print(json.dumps(output, default=str, allow_nan=False, indent=2))
    except (ValueError, OSError, ArithmeticError, csv.Error) as exc:
        parser.error(str(exc))
