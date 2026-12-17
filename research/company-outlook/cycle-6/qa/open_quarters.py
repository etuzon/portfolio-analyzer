"""Recalculate the three new frozen Q4 estimates, including four strictly prior ratios."""

from datetime import datetime
from statistics import median
import sys
from unittest.mock import patch

import quarterly as qa
from quarterly import (
    CACHE,
    D,
    EVENTS,
    ISSUERS,
    MILLION,
    exhibit,
    hash_file,
    indexed,
    label,
    quarters,
    records,
    same,
    stamp,
)


def check():
    directory = EVENTS / "forward"
    path = CACHE / "forward"
    start, locked = [stamp(directory, k) for k in ("method", "forecasts")]
    assert stamp(EVENTS, "results") < start < locked
    forecasts = indexed("forward/forecasts")
    releases = indexed("forward/inputs/releases")
    assert len(forecasts) == len(releases) == 3 and releases.keys() == forecasts.keys()
    history = indexed("cases")
    calls = indexed("predictions")
    ratios = indexed("forward/lagged-errors")
    valid = indexed("scope")
    fiscal = quarters()
    values = records(directory / "inputs/inline.csv")
    if "--sources" in sys.argv:
        for name in ("filings", "exhibits"):
            for row in records(directory / f"inputs/{name}.csv"):
                f = path / (
                    row["accession"] + ("-" + row["file"] if name == "exhibits" else "")
                )
                assert hash_file(f) == row["sha256"]
                if (
                    row["accession"] in releases
                    and row["url"] == releases[row["accession"]]["url"]
                ):
                    exhibit(f, releases[row["accession"]])
        for item in values:
            location = CACHE if item["end"] == "2026-06-30" else path
            with patch.object(qa, "CACHE", location):
                qa.inline_data(
                    dict(
                        item,
                        accn=item["accession"],
                        cik=ISSUERS[item["symbol"]],
                        val=item["usd"],
                        original_usd=item["usd"],
                    )
                )
    for acc, forecast in forecasts.items():
        r = releases[acc]
        symbol = forecast["symbol"]
        assert symbol == r["symbol"] and ISSUERS[symbol] == forecast["cik"] == r["cik"]
        assert (
            forecast["status"] == "pending"
            and start < datetime.fromisoformat(forecast["recorded_utc"]) < locked
        )
        assert forecast["issued"] == r["released"] < "2026-12-12"
        assert (forecast["start"], forecast["end"]) == ("2026-10-01", "2026-12-31")
        assert (forecast["announce_by"], forecast["confirm_by"]) == (
            "2027-03-31",
            "2027-04-30",
        )
        current, prior, low, high = [
            D(r[k + "_usd"]) / MILLION for k in ("sales", "prior", "low", "high")
        ]
        assert prior == D(fiscal[symbol, "2025-09-30"][2]) / MILLION
        assert D(forecast["low_m"]) == low and D(forecast["high_m"]) == high
        year_report, nine, amount, *_ = fiscal[symbol, "2025-12-31"]
        assert (year_report, nine) == (
            forecast["year_report"],
            forecast["year_deduct_9m"],
        )
        records_usd = {
            (v["start"], v["end"]): D(v["usd"]) / MILLION
            for v in values
            if v["symbol"] == symbol
        }
        jan, jun, jul, sep = ("2026-01-01", "2026-06-30", "2026-07-01", "2026-09-30")
        assert records_usd[jul, sep] == current and records_usd[
            jan, jun
        ] + current == records_usd[jan, sep] == D(forecast["nine_month_m"])
        rounded = records_usd[jan, jun] - sum(
            D(fiscal[symbol, e][2]) / MILLION for e in ("2026-03-31", jun)
        )
        assert (
            rounded == D(forecast["half_vs_sum_m"]) == (-1 if symbol == "META" else 0)
        )
        prior_calls = sorted(
            (c["announced"], k)
            for k, c in history.items()
            if c["symbol"] == symbol and c["announced"] < r["released"]
        )
        earlier = []
        for day, k in prior_calls[-4:]:
            assert valid[k]["nominal_available"] == "True"
            v = ratios.pop(k)
            assert v["announced"] == day and v["release"] == history[k]["release"]
            ratio = D(calls[k]["raw_m"]) / D(history[k]["actual_m"])
            same(ratio, v["ratio"])
            earlier.append(ratio)
        bias = median(earlier)
        same(bias, forecast["median_ratio"])
        year, raw = D(amount) / MILLION, (low + high) / 2
        for model, x in dict(
            last=current,
            raw=raw,
            year=year,
            adjusted=raw / bias,
            growth=year * current / prior,
        ).items():
            same(x, forecast[model + "_m"], "1e-9")
            assert label(x, year) == forecast[model + "_direction"]
        assert forecast["always_up_direction"] == "up"
        same((raw + raw / bias) / 2, forecast["tie_m"], "1e-9")
        print(
            symbol,
            "pending",
            round(raw / bias, 2),
            "tie",
            round((raw + raw / bias) / 2, 2),
        )
    assert not ratios


if __name__ == "__main__":
    check()
