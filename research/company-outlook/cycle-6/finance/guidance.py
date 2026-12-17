"""Independent decimal verification of annual-minus-nine-month and quarterly sales estimates."""

from collections import defaultdict
from datetime import datetime
from decimal import Decimal as D
from hashlib import sha256
from itertools import pairwise
from statistics import mean, median
from sys import argv

from documents import CACHE, Prose
from gaps import DAY, HERE, read, save

BASE = HERE.parent / "events"
INPUTS = BASE / "inputs"
MM = D(10**6)
# Final quarter, as observed in the SEC 8-K exhibits in USD millions.
EXAMPLES = {
    "AMZN": (194000, 199000, 200606),
    "META": (58000, 61000, 60801),
    "EBAY": (2970, 3030, 3134),
}


def verify():
    prev = None
    for name in ("method", "predictions", "results"):
        time, digest, manifest = (BASE / f"{name}.utc").read_text().strip().split("  ")
        item = BASE / manifest
        assert sha256(item.read_bytes()).hexdigest() == digest
        for line in item.read_text().splitlines():
            raw, path = line.split("  ", 1)
            assert sha256((BASE / path).read_bytes()).hexdigest() == raw
        now = datetime.fromisoformat(time)
        assert prev is None or prev < now
        prev = now


def quarters():
    records = read(INPUTS / "inline.csv")
    covers = {r["accession"]: r for r in read(INPUTS / "periodic.csv")}
    values = {}
    for r in records:
        cover = covers[r["accn"]]
        assert (r["symbol"], r["cik"], r["filed"], r["end"], r["form"]) == (
            cover["symbol"],
            cover["cik"],
            cover["filed"],
            cover["event"],
            cover["form"],
        )
        amount = D(r["original_usd"])
        assert amount == D(r["val"]) > 0
        start, end = DAY(r["start"]), DAY(r["end"])
        nine = ""
        if r["form"] == "10-K" and (end - start).days + 1 >= 335:
            (part,) = [
                s
                for s in records
                if s["cik"] == r["cik"]
                and s["tag"] == r["tag"]
                and s["start"] == r["start"]
                and s["form"] == "10-Q"
                and 250 <= (DAY(s["end"]) - start).days + 1 <= 300
            ]
            assert part["filed"] < r["filed"] and 335 <= (end - start).days + 1 <= 395
            amount -= D(part["original_usd"])
            length = (end - DAY(part["end"])).days
            nine = part["accn"]
        else:
            length = (end - start).days + 1
            if length > 105:
                continue
        assert amount > 0 and 75 <= length <= 105
        key = r["cik"], r["end"]
        if key in values:
            assert values[key][:4] == (amount / MM, r["filed"], r["accn"], length)
            if nine:
                continue
        values[key] = amount / MM, r["filed"], r["accn"], length, nine
    return values


def direction(x, base):
    return "up" if 100 * x > 101 * base else "down" if 100 * x < 99 * base else "flat"


def mid(r):
    return (D(r["low_usd"]) + D(r["high_usd"])) / (2 * MM)


def compare(a, b):
    assert abs(D(a) - D(b)) < D("1e-8"), (a, b)


def replay():
    by_symbol = defaultdict(list)
    periodic = quarters()
    exhibits = {r["accession"]: r for r in read(INPUTS / "exhibits.csv")}
    for r in read(INPUTS / "releases.csv") + read(BASE / "settlements.csv"):
        k = r["cik"]
        doc = exhibits[r["accession"]]
        assert doc["symbol"] == r["symbol"] and doc["confirmed_item"] == "2.02"
        assert (
            doc["filed"] == r["released"]
            and r["accession"].replace("-", "") in doc["url"]
        )
        if "--archives" in argv:
            data = (
                CACHE.parent / "f011-cycle6-events" / f"{r['symbol']}{r['released']}.ex"
            ).read_bytes()
            assert sha256(data).hexdigest() == doc["sha256"]
            if r["released"] >= "2026-04-29":
                parser = Prose()
                parser.feed(data.decode())
                low, high, actual = EXAMPLES[r["symbol"]]
                if r["released"] == "2026-04-29":
                    assert any(
                        all(
                            str(v / 1000).removesuffix(".0") in line
                            for v in (low, high)
                        )
                        for line in parser.lines()
                    )
                else:
                    assert any(f"{actual:,}" in line for line in parser.lines())
        current, past = periodic[k, r["quarter_end"]], periodic[k, r["prior_end"]]
        assert (
            current[0] == D(r["sales_usd"]) / MM and past[0] == D(r["prior_usd"]) / MM
        )
        assert past[1] < r["released"] <= current[1] <= "2026-10-31"
        assert 350 <= (DAY(r["quarter_end"]) - DAY(r["prior_end"])).days <= 380
        by_symbol[r["symbol"]].append(r)
    cases = {r["accession"]: r for r in read(BASE / "cases.csv")}
    calls = {r["accession"]: r for r in read(BASE / "predictions.csv")}
    assert set(by_symbol) == set(EXAMPLES) and len(cases) == len(calls) == 48
    rows = []
    for symbol, seq in sorted(by_symbol.items()):
        assert len(seq) == 17 and len({r["cik"] for r in seq}) == 1
        history = []
        for r, a in pairwise(sorted(seq, key=lambda r: r["released"])):
            issue = r["released"]
            case = cases.pop(r["accession"])
            call = calls.pop(r["accession"])
            assert (
                case["issued"] == issue == call["issued"]
                and case["release"] == a["accession"]
            )
            final = issue >= "2024-07-01"
            assert case["phase"] == ("final" if final else "early") == call["phase"]
            assert "2022-07-01" <= issue <= "2026-06-30"
            assert issue < a["quarter_end"] < a["released"] <= "2026-09-30"
            result = periodic[a["cik"], a["quarter_end"]]
            assert result[3] == (DAY(a["quarter_end"]) - DAY(r["quarter_end"])).days
            actual = result[0]
            assert actual == D(case["actual_m"])
            seasonal, filed, acc, _, deduct = periodic[a["cik"], a["prior_end"]]
            assert (
                call["year_report"] == acc
                and filed < issue
                and call["deduct_9m"] == deduct
            )
            latest = D(r["sales_usd"]) / MM
            low, high = D(r["low_usd"]) / MM, D(r["high_usd"]) / MM
            assert 0 < low <= high
            assert case["position"] == (
                "above" if actual > high else "below" if actual < low else "inside"
            )
            if issue == "2026-04-29":
                assert (low, high, actual) == EXAMPLES[symbol]
            forecast = {
                "last": latest,
                "year": seasonal,
                "growth": latest * seasonal * MM / D(r["prior_usd"]),
                "raw": mid(r),
            }
            if final:
                previous = [(day, ratio) for day, ratio in history if day < issue][-4:]
                assert len(previous) == 4 and call["past_results"].split() == [
                    d for d, _ in previous
                ]
                ratio = median(x for _, x in previous)
                compare(ratio, call["median_ratio"])
                forecast["adjusted"] = mid(r) / ratio
            history.append((a["released"], mid(r) / actual))
            row = {
                "symbol": symbol,
                "issued": issue,
                "phase": case["phase"],
                "above_high": int(actual > high),
                "upper_error": 100 * (high - actual) / actual,
            }
            assert direction(actual, seasonal) == case["actual_direction"]
            for m, value in forecast.items():
                compare(value, call[m + "_m"])
                assert direction(value, seasonal) == case[m + "_direction"]
                row[m] = 100 * (value - actual) / actual
                compare(row[m], case[m + "_error_pct"])
            if final:
                row["outside"] = int(not low <= forecast["adjusted"] <= high)
                row["raised"] = int(forecast["adjusted"] > mid(r))
                row["helped"] = int(abs(row["adjusted"]) < abs(row["raw"]))
            rows.append(row)
    assert not cases and not calls
    return rows


def run():
    verify()
    observations = replay()
    values = {
        (r["phase"], r["group"], r["model"]): r for r in read(BASE / "summary.csv")
    }
    summary = []
    for group in ("all", *EXAMPLES):
        rows = [
            r
            for r in observations
            if r["phase"] == "final" and group in ("all", r["symbol"])
        ]
        assert len(rows) == (24 if group == "all" else 8)
        item = {
            "group": group,
            "n": len(rows),
            "above_mid": sum(r["raw"] < 0 for r in rows),
        }
        item.update(
            {
                k: sum(r[k] for r in rows)
                for k in ("above_high", "outside", "raised", "helped")
            }
        )
        for model in ("last", "year", "growth", "raw", "adjusted", "upper_error"):
            mape = mean(abs(r[model]) for r in rows)
            if model != "upper_error":
                compare(mape, values["final", group, model]["mape_pct"])
            item[model] = round(mape, 6)
        summary.append(item)
    save("guidance.csv", summary)
    print("Verified", len(observations), "quarterly comparisons.", summary[0])


if __name__ == "__main__":
    run()
