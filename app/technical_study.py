"""F-014 historical study on verified, chronological segments of one listing.

Every segment restarts the 20-session lookback and sampling grid. The caller
supplies causal Wilder ATR14 and splits gaps before calling this module.
No prediction here is a live estimate or a model promotion decision.
"""

import hashlib
import json
import os
from bisect import insort
from dataclasses import dataclass, field
from decimal import Decimal
from math import sqrt
from statistics import fmean
from tempfile import NamedTemporaryFile

from .config import data_dir

HORIZONS = (5, 10, 20, 60)
EVENTS = ("alert", "up", "down", "flat", "post_up", "joint", "intraday_breach", "target_up", "target_down")
LOOKBACK = 20
WARMUP = 10
VERSION = "f014-replay-v1"


def _encode(obj):
    return json.dumps(obj, allow_nan=False, sort_keys=True, separators=(",", ":")).encode()


def _rate(hits, n):
    if not n:
        return {"hits": 0, "n": 0, "historical_pct": None, "wilson95_iid_pct": None}
    p, z = hits / n, 1.96
    mid = (hits + z * z / 2) / (n + z * z)
    half = z * sqrt(n * p * (1 - p) + z * z / 4) / (n + z * z)
    return {
        "hits": hits,
        "n": n,
        "historical_pct": 100 * p,
        "wilson95_iid_pct": [100 * max(0, mid - half), 100 * min(1, mid + half)],
    }


def _spread(ordered):
    if not ordered:
        return None

    def percentile(q):
        rank = (len(ordered) - 1) * q
        i = int(rank)
        return ordered[i] + (rank - i) * (ordered[min(i + 1, len(ordered) - 1)] - ordered[i])

    return [percentile(q) for q in (0.1, 0.5, 0.9)]


def _setup(bars, t, side):
    window = bars[t + 1 - LOOKBACK : t + 1]
    upper = max(b["high"] for b in window)
    lower = min(b["low"] for b in window)
    level = upper if side == "above" else lower
    close, atr = Decimal(str(bars[t]["close"])), bars[t].get("atr14")
    gap = group = None
    if atr and atr > 0:
        gap = round(float(abs(Decimal(str(level)) - close)) / atr, 12)
        group = "0-1" if gap <= 1 else "(1,2]" if gap <= 2 else ">2"
    # Avoid moving an inclusive threshold by a floating point multiplication.
    return {
        "level": level,
        "upper": upper,
        "lower": lower,
        "gap_atr": gap,
        "group": group,
        "target_up": float(close * Decimal("1.05")),
        "target_down": float(close * Decimal("0.95")),
    }


def _episode(bars, t, h, setup, side):
    future = bars[t + 1 : t + h + 1]
    high, low = max(b["high"] for b in future), min(b["low"] for b in future)
    level = setup["level"]
    above = side == "above"
    u = next(
        (i for i, b in enumerate(future, t + 1) if (b["close"] > level if above else b["close"] < level)), None
    )
    start, finish = bars[t]["close"], bars[t + h]["close"]
    post = None if u is None else 100 * (bars[u + h]["close"] / bars[u + 1]["open"] - 1)
    outcomes = {
        "alert": u is not None,
        "up": finish > start,
        "down": finish < start,
        "flat": finish == start,
        "post_up": None if post is None else post > 0,
        "joint": post is not None and post > 0,
        "intraday_breach": high > level if above else low < level,
        "target_up": high >= setup["target_up"],
        "target_down": low <= setup["target_down"],
    }
    return {
        "origin": bars[t]["date"],
        "end": bars[t + 2 * h]["date"],
        "level": level,
        "group": setup["group"],
        "first_alert": None if u is None else bars[u]["date"],
        "forward_pct": 100 * (finish / start - 1),
        "post_pct": post,
        "outcomes": outcomes,
    }


@dataclass
class _History:
    hits: dict = field(default_factory=lambda: dict.fromkeys(EVENTS, 0))
    forward: list = field(default_factory=list)
    post: list = field(default_factory=list)

    def add(self, row):
        for key, outcome in row["outcomes"].items():
            if outcome:
                self.hits[key] += 1
        insort(self.forward, row["forward_pct"])
        if row["post_pct"] is not None:
            insort(self.post, row["post_pct"])

    def count(self, key):
        return len(self.post if key == "post_up" else self.forward)

    def summary(self):
        return {
            **{key: _rate(self.hits[key], self.count(key)) for key in EVENTS},
            "forward_p10_p50_p90_pct": _spread(self.forward),
            "post_p10_p50_p90_pct": _spread(self.post),
        }

    def predict(self, base, row):
        events = {}
        for key in EVENTS:
            n = self.count(key)
            if n >= WARMUP:
                events[key] = {
                    "matched": self.hits[key] / n,
                    "base": base.hits[key] / base.count(key),
                    "n": n,
                    "base_n": base.count(key),
                    "actual": row["outcomes"][key],
                }
        return {k: v for k, v in row.items() if k != "outcomes"} | {
            "events": events,
            "range_pct": _spread(self.forward),
            "base_range_pct": _spread(base.forward),
        }


def _diagnostic(predictions, key):
    scored = [r for r in predictions if key in r["events"] and r["events"][key]["actual"] is not None]
    events = [r["events"][key] for r in scored]
    bins = []
    for i in range(5):
        bucket = [e for e in events if min(4, int(e["matched"] * 5)) == i]
        if bucket:
            bins.append(
                {
                    "lower_pct": 20 * i,
                    "mean_forecast_pct": 100 * fmean(e["matched"] for e in bucket),
                    "observed": _rate(sum(e["actual"] for e in bucket), len(bucket)),
                }
            )

    def brier(model):
        return fmean((e[model] - e["actual"]) ** 2 for e in events) if events else None

    return {
        "n": len(events),
        "first_origin": scored[0]["origin"] if scored else None,
        "last_end": scored[-1]["end"] if scored else None,
        "matched_brier": brier("matched"),
        "base_brier": brier("base"),
        "calibration": bins,
    }


def _return_diagnostic(rows):
    if not rows:
        return {"n": 0}
    below = sum(r["forward_pct"] < r["range_pct"][0] for r in rows)
    above = sum(r["forward_pct"] > r["range_pct"][2] for r in rows)
    return {
        "n": len(rows),
        "below": below,
        "above": above,
        "covered": len(rows) - below - above,
        "matched_mae_pct": fmean(abs(r["forward_pct"] - r["range_pct"][1]) for r in rows),
        "base_mae_pct": fmean(abs(r["forward_pct"] - r["base_range_pct"][1]) for r in rows),
        "zero_mae_pct": fmean(abs(r["forward_pct"]) for r in rows),
    }


def _horizon(prepared, side, h, current_group):
    stride = 2 * h
    base, groups, predictions = _History(), {}, []
    pending = no_group = 0
    first_origin = last_end = None
    # Compare offsets separately. Overlapping phases never enter the primary sample.
    phases = [_History() for _ in range(stride)]
    for bars, setups in prepared:
        for t, setup in enumerate(setups, LOOKBACK - 1):
            offset = (t - LOOKBACK + 1) % stride
            if t + stride >= len(bars):
                pending += int(offset == 0)
                continue
            group = setup["group"]
            comparable = group is not None and group == current_group
            if offset and not comparable:
                continue
            row = _episode(bars, t, h, setup, side)
            if comparable:
                phases[offset].add(row)
            if offset:
                continue
            first_origin = first_origin or row["origin"]
            last_end = row["end"]
            # All earlier grid labels (including a close at t) are now observable.
            # Save predictions for every bin before ingesting this row, then select
            # the latest bin only for the retrospective diagnostics.
            if group is not None:
                history = groups.setdefault(group, _History())
                if len(history.forward) >= WARMUP:
                    predictions.append(history.predict(base, row))
                history.add(row)
            else:
                no_group += 1
            base.add(row)
    scored = [r for r in predictions if r["group"] == current_group]
    return {
        "horizon": h,
        "follow": h,
        "first_origin": first_origin,
        "last_end": last_end,
        "pending": pending,
        "no_atr_group": no_group,
        "all_origins": base.summary(),
        "same_gap": phases[0].summary(),
        "predictions": predictions,
        "diagnostics": {key: _diagnostic(scored, key) for key in EVENTS},
        "return_diagnostic": _return_diagnostic(scored),
        "offset_alerts": [
            {"offset": i, "hits": p.hits["alert"], "n": len(p.forward)} for i, p in enumerate(phases)
        ],
    }


def technical_study(segments, side="above"):
    """Return descriptive statistics and a dated expanding replay, without writes."""
    if side not in ("above", "below"):
        raise ValueError("invalid study side")
    prepared = []
    previous = None
    for bars in segments:
        for bar in bars:
            if previous is not None and previous >= bar["date"]:
                raise ValueError("non-chronological study input")
            previous = bar["date"]
        prepared.append((bars, [_setup(bars, t, side) for t in range(LOOKBACK - 1, len(bars))]))
    setup = prepared[-1][1][-1] if prepared and prepared[-1][1] else None
    group = setup["group"] if setup else None
    return {
        "version": VERSION,
        "side": side,
        "as_of": previous,
        "setup": setup,
        "forecast": None,
        "input_sha256": hashlib.sha256(_encode(segments)).hexdigest(),
        "lookback": LOOKBACK,
        "warmup": WARMUP,
        "horizons": [_horizon(prepared, side, h, group) for h in HORIZONS],
    }


def archive_technical_study(study, provenance):
    """Append a complete server-produced replay snapshot on an authorized save.

    The content address includes source identity, segment boundaries (via input
    digest), model version, predictions, comparator and realized labels.
    """
    if study.get("version") != VERSION or not provenance:
        raise ValueError("invalid technical study snapshot")
    payload = _encode({"provenance": provenance, "study": study})
    if len(payload) > 8 * 1024 * 1024:
        raise ValueError("technical study snapshot too large")
    archive_id = hashlib.sha256(payload).hexdigest()
    folder = data_dir() / "technical-studies" / "v1"
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    path = folder / f"{archive_id}.json"
    with NamedTemporaryFile(dir=folder) as stream:
        stream.write(payload)
        stream.flush()
        os.fsync(stream.fileno())
        try:
            os.link(stream.name, path)
            created = True
        except FileExistsError:
            if path.stat().st_size != len(payload) or path.read_bytes() != payload:
                raise OSError("technical study archive conflict") from None
            created = False
    return {
        "archive_id": archive_id,
        "created": created,
        "prediction_count": sum(len(row["predictions"]) for row in study["horizons"]),
    }
