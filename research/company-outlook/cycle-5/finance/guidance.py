"""Verify paired sales forecasts directly from dated releases and original inline facts."""

from collections import Counter, defaultdict
from datetime import datetime
from decimal import Decimal as D
from itertools import pairwise
from statistics import mean, median

from recording import verify
from review import DAY, ROOT, read

EVENTS = ROOT / "events"
INPUTS = EVENTS / "inputs"
M = D(1_000_000)
# USD millions, observed separately in the six SEC earnings exhibits linked from guidance.md.
READINGS = {
    "0000006951-25-000005": ("6700", "7500", "0000006951-25-000017", "7100"),
    "0000707549-25-000082": ("4900", "5500", "0000707549-26-000006", "5344.791"),
    "0000723125-25-000044": ("18300", "19100", "0000723125-26-000004", "23860"),
}


def span(r):
    return (DAY(r["end"]) - DAY(r["start"])).days + 1


def same(a, b):
    return abs(D(a) - D(b)) < D("1e-8")


def records():
    periodic = {r["accession"]: r for r in read(INPUTS / "periodic.csv")}
    data = read(INPUTS / "inline.csv")
    full = {}
    for r in data:
        filing = periodic[r["accn"]]
        assert (r["symbol"], r["cik"], r["end"], r["form"], r["filed"]) == (
            filing["symbol"],
            filing["cik"],
            filing["event"],
            filing["form"],
            filing["filed"],
        )
        assert D(r["val"]) == D(r["original_usd"]) > 0
        amount = D(r["original_usd"])
        when = span(r)
        if 335 <= when <= 395 and r["end"] >= "2021-01-01":
            (nine,) = [
                x
                for x in data
                if x["cik"] == r["cik"]
                and x["start"] == r["start"]
                and x["tag"] == r["tag"]
                and 250 <= span(x) <= 300
                and x["form"] == "10-Q"
            ]
            assert nine["filed"] < r["filed"] and r["form"] == "10-K"
            amount -= D(nine["original_usd"])
            when -= span(nine)
        elif not 75 <= when <= 105:
            continue
        assert 75 <= when <= 105 and amount > 0
        key = r["symbol"], r["end"]
        assert key not in full
        full[key] = (amount, r["filed"], r["accn"], when)
    return full


def direction(amount, reference):
    gap = (amount - reference) * 100
    return "up" if gap > reference else "down" if gap < -reference else "flat"


def midpoint(r):
    return (D(r["low_usd"]) + D(r["high_usd"])) / 2


def test():
    prev = None
    for name in ("method", "predictions", "results"):
        timestamp, digest, manifest = (EVENTS / f"{name}.utc").read_text().strip().split("  ")
        assert digest == verify(EVENTS, manifest.removesuffix(".sha256"))
        assert prev is None or prev < datetime.fromisoformat(timestamp)
        prev = datetime.fromisoformat(timestamp)
    reports = records()
    displays = {r["accession"]: r for r in read(INPUTS / "exhibits.csv")}
    by_symbol = defaultdict(list)
    for r in read(INPUTS / "releases.csv"):
        symbol = r["symbol"]
        exhibit = displays[r["accession"]]
        assert exhibit["filed"] == r["released"] and exhibit["confirmed_item"] == "2.02"
        assert exhibit["symbol"] == symbol and r["accession"].replace("-", "") in exhibit["url"]
        by_symbol[symbol].append(r)
        end, prior = r["quarter_end"], r["prior_end"]
        now = reports[symbol, end]
        old = reports[symbol, prior]
        assert D(r["sales_usd"]) == now[0] and D(r["prior_usd"]) == old[0]
        assert old[1] < r["released"] <= now[1] <= "2026-04-30"
        assert 350 <= (DAY(end) - DAY(prior)).days <= 380
    expected = {r["accession"]: r for r in read(EVENTS / "predictions.csv")}
    results = {r["accession"]: r for r in read(EVENTS / "cases.csv")}
    assert len(expected) == len(results) == 48 and set(expected) == set(results)
    details = []
    for symbol, sequence in by_symbol.items():
        seq = sorted(sequence, key=lambda r: r["released"])
        assert len(seq) == 17
        for i, (guide, actual) in enumerate(pairwise(seq)):
            issue = guide["released"]
            case = results[guide["accession"]]
            estimate = expected[guide["accession"]]
            final = issue >= "2024-01-01"
            assert case["issued"] == issue and case["release"] == actual["accession"]
            assert case["phase"] == ("final" if final else "early")
            assert issue < actual["quarter_end"] < actual["released"] <= "2026-03-31"
            observed = D(actual["sales_usd"])
            low, high = D(guide["low_usd"]), D(guide["high_usd"])
            if guide["accession"] in READINGS:
                a, b, c, d = READINGS[guide["accession"]]
                assert (low, high, actual["accession"], observed) == (D(a) * M, D(b) * M, c, D(d) * M)
            period = reports[symbol, actual["quarter_end"]]
            assert (DAY(actual["quarter_end"]) - DAY(guide["quarter_end"])).days == period[-1]
            assert period[0] == observed and observed == D(case["actual_m"]) * M
            base, published, accession, _ = reports[symbol, actual["prior_end"]]
            assert published < issue and estimate["year_report"] == accession
            raw = (low + high) / 2
            latest = D(guide["sales_usd"])
            growth = base * latest / D(guide["prior_usd"])
            forecasts = {"raw": raw, "year": base, "last": latest, "growth": growth}
            if final:
                lag = seq[i - 5 : i]
                assert len(lag) == 5 and all(p["released"] < issue for p in lag)
                assert estimate["past_results"].split() == [r["released"] for r in lag[1:]]
                ratio = median(midpoint(lag[j]) / D(lag[j + 1]["sales_usd"]) for j in range(4))
                forecasts["adjusted"] = raw / ratio
                assert same(estimate["median_ratio"], ratio)
            assert direction(observed, base) == case["actual_direction"]
            pos = "above" if observed > high else "below" if observed < low else "inside"
            assert case["position"] == pos
            row = {"symbol": symbol, "phase": case["phase"], "position": pos}
            for name, value in forecasts.items():
                assert same(estimate[name + "_m"], value / M)
                assert direction(value, base) == case[name + "_direction"]
                err = 100 * (value - observed) / observed
                assert same(case[name + "_error_pct"], err)
                row[name] = abs(err)
            if final:
                row["within"] = low <= forecasts["adjusted"] <= high
                row["raised"] = forecasts["adjusted"] > raw
                row["adjustment_won"] = row["adjusted"] < row["raw"]
            details.append(row)
    assert READINGS.keys() <= set(results)
    summarize(details, by_symbol)


def summarize(details, symbols):
    final = [r for r in details if r["phase"] == "final"]
    assert len(final) == 24
    published = {(r["phase"], r["group"], r["model"]): r for r in read(EVENTS / "summary.csv")}
    all_values = {}
    for group in ("all", *symbols):
        subset = [r for r in final if group == "all" or r["symbol"] == group]
        errors = {m: mean(r[m] for r in subset) for m in ("raw", "adjusted", "last", "growth", "year")}
        all_values[group] = errors
        for m, x in errors.items():
            assert same(published["final", group, m]["mape_pct"], x)
        print(
            group,
            len(subset),
            {m: round(x, 4) for m, x in errors.items()},
            {k: sum(r[k] for r in subset) for k in ("raised", "within", "adjustment_won")},
        )
    outside = [r for r in final if not r["within"]]
    print(
        "Adjustment outside range (issuer, actual position, correction helped)",
        Counter((r["symbol"], r["position"], r["adjustment_won"]) for r in outside),
    )
    decisions = {r["model"]: r for r in read(EVENTS / "limits.csv")}
    for model, target in (("adjusted", D(".5")), ("raw", D(1))):
        gain = {}
        for group, v in all_values.items():
            if model == "adjusted":
                gain[group] = v["raw"] - v["adjusted"]
            else:
                gain[group] = min(v[k] for k in ("growth", "last", "year")) - v["raw"]
        passed = all(gain[k] > 0 for k in symbols) and gain["all"] >= target
        assert same(decisions[model]["gain_pp"], gain["all"])
        assert decisions[model]["passes"] == str(passed)
        print(model, "passes", passed)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable Python assertions.")
    test()
