"""Research-only additions to v6. Read sealed statements, never a live company or store."""

from datetime import date
from math import isfinite
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
SEVEN = HERE.parent / "cycle-7"
sys.path.insert(0, str(SEVEN))

# The older research harness isolates config and data and mocks the app stores.
from population import store, rows, annual, parsed
from periods import ids, amounts, compare, TAGS, INTERVALS
from engine import main, forecast, direction
from forecast7 import signals

store.HERE = HERE
INTERVALS["first"] = ("01-01", "03-31")
METHODS = ("v6", "third", "growth", "margin", "both", "persistence", "neutral", "nine")
CHECKS = ("flat_growth", "flat_margin", "flat_both")
OPEN = {"original": (2, "forward", 29), "screened": (3, "prospective", 31)}


def score(a, g, m):
    """a is the original sum of seven contributions. Both quarterly gaps are required."""
    if not all(type(v) in (int, float) and isfinite(v) for v in (a, g, m)) or not 0 <= a <= 45:
        return None
    growth = main._relative_points(g, 0, 12, 20)
    margin = main._relative_points(m, 0, 10, 20)
    result = dict(annual_points=a, growth_points=growth, margin_points=margin)
    for key, extra, weight in [
        ("v6", 0, 0),
        ("growth", growth, 12),
        ("margin", margin, 10),
        ("both", growth + margin, 22),
        ("flat_growth", 6, 12),
        ("flat_margin", 5, 10),
        ("flat_both", 11, 22),
    ]:
        value = round(round(a + extra, 1) / (45 + weight) * 100, 1)
        result[key + "_score"] = value
        result[key] = main._score_band(value)[1]
    return result


def calculate(reports, keys, day, g, m):
    """Calculate the annual comparison and recover raw point contributions before normalization."""
    live = forecast(reports, keys[0], keys[1:], day)
    if live["score"] is None:
        return None
    assert live["prediction_record"] is None and live["model_version"] == "report-outlook-v6"
    target, *peers = live["companies"]
    assert [p["symbol"] for p in peers] == keys[1:] and live["coverage"][
        "usable_peer_count"
    ] == len(peers)
    raw = []
    for key, weight, spread, debt in main.OUTLOOK_METRICS:
        baseline = main._median([p[key] for p in peers])
        assert baseline is not None and target[key] is not None
        pair = (baseline, target[key]) if debt else (target[key], baseline)
        raw.append(main._relative_points(*pair, weight, spread))
    result = score(round(sum(raw), 1), g, m)
    if result is not None:
        assert (result["v6_score"], result["v6"]) == (live["score"], live["direction"])
        result.update(
            persistence=direction(live["companies"]),
            neutral="neutral",
            annual_parts=" ".join(map(str, raw)),
        )
    return result


def predictions(panel):
    if panel == "history":
        calls = list(rows(SEVEN / "predictions.csv"))
        base = annual()
    else:
        n, label, size = OPEN[panel]
        calls = [r for r in rows(SEVEN / f"shadow-{panel}.csv") if r["third"]]
        originals = list(rows(SEVEN / f"q2-{panel}.csv"))
        assert len(calls) == len(originals) == size
        for c, r in zip(calls, originals, strict=True):
            assert all(
                c[k] == r[k]
                for k in (
                    "cik",
                    "peers",
                    "interim_accessions",
                    "third",
                    "v6",
                    "nine",
                    "persistence",
                    "neutral",
                )
            )
        base = store.read(HERE.parent / f"cycle-{n}/{label}-baseline.jsonl.gz")
    need = {(int(r["year"]), k) for r in calls for k in ids(r)}
    opening = {(r["year"], r["cik"]): r for r in base if (r["year"], r["cik"]) in need}
    assert set(opening) == need
    members = {key: parsed(row) for key, row in opening.items()}
    archive = {(r["year"], r["cik"]): r for r in store.read(SEVEN / "inputs.jsonl.gz")}
    assert len({(r["cik"], r["year"]) for r in calls}) == len(calls)
    for c in calls:
        year = int(c["year"])
        day = date(year, 12, 12)
        keys = ids(c)
        assert len(set(keys)) == len(keys) in (3, 4)
        assert c["as_of"] == day.strftime("%d/%m/%Y")
        reports = {k: members[year, k] for k in keys}
        for k in keys:
            assert opening[year, k]["filed"] <= day.isoformat()
            assert f"{year}-09-30" < archive[year, k]["filed"] <= day.isoformat()
        interim = signals(year, keys, archive)
        assert not interim["unavailable"]
        assert all(str(v) == c[k] for k, v in interim.items())
        result = calculate(reports, keys, day, interim["third_growth"], interim["third_margin"])
        assert result["v6_score"] == float(c["score"])
        assert all(result[k] == c[k] for k in ("v6", "persistence", "neutral"))
        common = ("year", "cik", "name", "sic", "as_of", "peers", "accession", "fiscal")
        row = dict(
            panel=panel,
            **{field: c[field] for field in common},
            annual_accessions=" ".join(opening[year, k]["accession"] for k in keys),
            **interim,
            **result,
            start=f"01/01/{year + 1}",
            end=f"31/03/{year + 1}",
            by=f"30/06/{year + 1}",
        )
        if panel == "history":
            row.update({k: c[k] for k in ("batch", "regrouped", "unemployment", "policy_upper")})
        else:
            row["status"] = "pending"
        yield row
