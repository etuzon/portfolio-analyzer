"""Recheck guidance without using the preparation or calculation code of the earnings study."""
from collections import defaultdict
from datetime import date
from decimal import Decimal as D
from hashlib import sha256
from statistics import mean, median

from filings import HERE, MILLION, output, read

EVENTS = HERE.parent / "events"
DAY = date.fromisoformat


def amounts(symbol, folder=EVENTS):
    rows = [r for r in read(folder / "inputs/facts.csv") if r["symbol"] == symbol]
    result = {}
    for r in rows:
        span = (DAY(r["end"]) - DAY(r["start"])).days + 1
        if 75 <= span <= 105:
            v = D(r["val"])
        elif 335 <= span <= 395:
            ytd = [f for f in rows if f["start"] == r["start"] and f["filed"] < r["filed"]
                   and 75 <= (DAY(r["end"]) - DAY(f["end"])).days <= 105 and f["form"] == "10-Q"]
            if len(ytd) != 1:
                continue
            assert r["tag"] == ytd[0]["tag"] and r["form"] == "10-K"
            v = D(r["val"]) - D(ytd[0]["val"])
        else:
            continue
        result[r["end"]] = r["filed"], v
    return result


def direction(value, last_year):
    return "up" if value * 100 > 101 * last_year else "down" if value * 100 < 99 * last_year else "flat"


def main():
    for filename in ["predictions.sha256", "results.sha256"]:
        for line in (EVENTS / filename).read_text().splitlines():
            check, path = line.split("  ", 1)
            assert sha256((EVENTS / path).read_bytes()).hexdigest() == check
    calls = {r["accession"]: r for r in read(EVENTS / "predictions.csv")}
    results = {r["accession"]: r for r in read(EVENTS / "cases.csv")}
    receipts = {r["accession"]: r for r in read(EVENTS / "inputs/exhibits.csv")}
    reported = {(r["group"], r["model"]): r for r in read(EVENTS / "summary.csv") if r["phase"] == "final"}
    output_rows = []
    errors = defaultdict(list)
    for symbol, low_m, high_m, actual_m in (("ADBE", "6250", "6300", "6398"), ("DOCU", "825", "829", "836.860"),
                                          ("ZM", "1230", "1235", "1246.992")):
        quarters = amounts(symbol)
        releases = sorted((r for r in read(EVENTS / "inputs/releases.csv") if r["symbol"] == symbol),
                          key=lambda r: r["released"])
        assert len(releases) == 17
        for field, expected in [("low_usd", low_m), ("high_usd", high_m)]:
            assert D(releases[-2][field]) == D(expected) * MILLION
        assert D(releases[-1]["sales_usd"]) == D(actual_m) * MILLION
        ratios = {}
        for r, nxt in zip(releases[:-1], releases[1:], strict=True):
            observed = results[r["accession"]]
            saved = calls[r["accession"]]
            day, known = r["released"], nxt["released"]
            assert observed["issued"] == day and observed["announced"] == known and day < known <= "2026-03-31"
            assert r["accession"] in receipts and nxt["accession"] in receipts
            assert observed["release"] == nxt["accession"]
            end = max(x for x in quarters if x < known)
            assert observed["end"] == end and day < end < known
            earlier = max(x for x in quarters if x < day)
            last_year, = [x for x in quarters if 350 <= (DAY(end) - DAY(x)).days <= 380]
            comparison, = [x for x in quarters if 350 <= (DAY(earlier) - DAY(x)).days <= 380]
            actual = D(nxt["sales_usd"])
            assert actual == quarters[end][1] and D(r["sales_usd"]) == quarters[earlier][1]
            assert D(r["prior_usd"]) == quarters[comparison][1]
            assert quarters[last_year][0] < day
            year = quarters[last_year][1]
            last = D(r["sales_usd"])
            midpoint = (D(r["low_usd"]) + D(r["high_usd"])) / 2
            models = dict(raw=midpoint, growth=last * year / D(r["prior_usd"]), last=last, year=year)
            if day >= "2024-01-01":
                resolved = sorted(x for x in ratios if x < day)[-4:]
                assert len(resolved) == 4 and resolved == saved["past_results"].split()
                factor = median(ratios[x] for x in resolved)
                models["adjusted"] = midpoint / factor
                assert abs(D(saved["median_ratio"]) - factor) < D("1e-13")
            for method, forecast in models.items():
                assert abs(D(saved[method + "_m"]) - forecast / MILLION) < D("1e-8")
                err = 100 * (forecast - actual) / actual
                assert abs(D(observed[method + "_error_pct"]) - err) < D("1e-8")
                assert observed[method + "_direction"] == direction(forecast, year)
                assert observed["actual_direction"] == direction(actual, year)
                if "adjusted" in models:
                    for group in ("all", symbol):
                        errors[group, method].append(abs(err))
            ratios[known] = midpoint / actual
        output_rows.append(dict(symbol=symbol, issue=day, resolution=known, low_m=low_m, high_m=high_m,
                                factor=round(factor, 10), corrected_m=round(models["adjusted"]/MILLION, 6),
                                actual_m=actual_m, source=receipts[r["accession"]]["url"],
                                published=receipts[nxt["accession"]]["url"]))
    for key, values in errors.items():
        assert len(values) == int(reported[key]["n"])
        assert abs(mean(values) - D(reported[key]["mape_pct"])) < D("1e-10")
    for name in ("all", "ADBE", "DOCU", "ZM"):
        average = {metric: mean(values) for (group, metric), values in errors.items() if group == name}
        print(name, {m: round(float(v), 6) for m, v in average.items()})
        assert average["adjusted"] < average["raw"]
        if name == "all":
            assert average["raw"] - average["adjusted"] >= D(".5")
            assert average["growth"] < average["raw"]
    output("guidance-examples.csv", output_rows)


if __name__ == "__main__":
    main()
