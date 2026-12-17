"""Reconstruct both additional margin signals using the dated USD statements."""

from datetime import datetime
from decimal import Decimal as D
import json

from review6 import (
    C2,
    C3,
    C4,
    DAY,
    HERE,
    PRIMARY,
    data,
    filtered,
    inputs,
    label,
    records,
    same,
    score,
    spread,
    stamp,
)


def check():
    method, frozen = (stamp(HERE, x) for x in ("method", "shadow"))
    assert method < frozen and frozen.date().isoformat() == "2026-12-12"
    seen = set()
    for study, old, panel, n in [
        (C2, "forward", "original", 95),
        (C3, "prospective", "screened", 50),
    ]:
        date = json.loads((study / f"{old}-record.json").read_text())["recorded_utc"]
        assert datetime.fromisoformat(date) < method
        source = records(study / f"{old}-predictions.csv")
        new = records(HERE / f"shadow-{panel}.csv")
        ids = {r["cik"] for r in source}
        assert len(source) == len(ids) == len(new) == n and ids.isdisjoint(seen)
        seen.update(ids)
        raw = inputs(study / f"{old}-baseline.jsonl.gz")
        calculated = {
            r["cik"]: data(dict(roster_end=r["end"]) | r)
            for r in raw
            if r["cik"] in ids
        }
        conflicts = 0
        for original, updated in zip(source, new, strict=True):
            assert {
                k: v for k, v in updated.items() if k not in (PRIMARY, "change_spread")
            }.items() <= original.items()
            assert not {"actual", "grade", "outcome"}.intersection(updated)
            assert (
                updated["deadline"] == "06/03/2028" and updated["as_of"] == "12/12/2026"
            )
            values = [
                calculated[k] for k in [updated["cik"], *updated["peers"].split()]
            ]
            assert score(values) == (float(updated["score"]), updated["v6"])
            assert label(values) == updated["persistence"]
            gap = spread(values, "change")
            same(gap, updated["change_spread"], "1e-10")
            assert updated[PRIMARY] == filtered(label(values), gap)
            conflicts += updated[PRIMARY] != label(values)
        print(panel, n, "pending, conflicts with repetition", conflicts)


def quarterly():
    forecasts = records(C4 / "events/forward/forecasts.csv")
    index = {r["symbol"]: r for r in forecasts}
    thresholds = records(HERE / "quarterly-thresholds.csv")
    assert len(thresholds) == len(forecasts) == 3
    for row in thresholds:
        source = index.pop(row["symbol"])
        assert all(
            source[k] == row[k]
            for k in [
                "cik",
                "recorded_utc",
                "low_m",
                "high_m",
                "growth_m",
                "adjusted_m",
                "extra_week",
                "status",
            ]
        )
        assert row["status"] == "pending" and row["validation_credit"] == "0"
        assert (
            DAY(row["as_of"]) == datetime.fromisoformat(source["recorded_utc"]).date()
        )
        if source["target_end"]:
            assert DAY(row["fiscal_end"]).isoformat() == source["target_end"]
        else:
            assert (
                row["symbol"] == "ADBE"
                and row["fiscal_end"] == "FY2027Q1"
                and row["extra_week"] == "1"
            )
        high, low = D(source["high_m"]), D(source["low_m"])
        assert (high + low) / 2 == D(source["raw_m"]) == D(row["midpoint_m"])
        adjusted = D(source["adjusted_m"])
        for ref in ("midpoint", "growth"):
            prediction = D(row[ref + "_m"])
            tie = (adjusted + prediction) / 2
            same(tie, row["tie_with_" + ref + "_m"], "1e-11")
            assert (
                abs(tie - prediction) == abs(tie - adjusted) and adjusted > prediction
            )
            if ref == "midpoint":
                same(tie - high, row["above_high_m"], "1e-11")
                assert tie > high
    assert not index
    print("Three separate quarterly thresholds and pending states verified")


if __name__ == "__main__":
    check()
    quarterly()
