"""Independent guidance arithmetic from the exhibits' recorded values and inline sales rows."""

from datetime import date
from decimal import Decimal as D
from itertools import pairwise
from statistics import mean, median

from oversight import HERE, read, save

DIR = HERE.parent / "events"
UNIT = D(1000000)


def days(early, late):
    return (date.fromisoformat(late) - date.fromisoformat(early)).days


def close(x, y):
    assert abs(D(x) - D(y)) < D("1e-9"), (x, y)


def quarters():
    facts = read(DIR / "inputs/inline.csv") + read(DIR / "closing-inline.csv")
    for r in facts:
        assert r["val"] == r["original_usd"] and D(r["val"]) > 0
        assert r["tag"] in {
            "RevenueFromContractWithCustomerExcludingAssessedTax",
            "Revenues",
        }
        n = days(r["start"], r["end"]) + 1
        if 75 <= n <= 105:
            yield r, D(r["val"]), ""
        elif 350 <= n <= 380:
            (prev,) = [
                x
                for x in facts
                if x["cik"] == r["cik"]
                and x["start"] == r["start"]
                and x["tag"] == r["tag"]
                and 75 <= days(x["end"], r["end"]) <= 105
            ]
            assert (
                r["form"] == "10-K"
                and prev["form"] == "10-Q"
                and prev["filed"] < r["filed"]
            )
            if not any(
                x["cik"] == r["cik"]
                and x["end"] == r["end"]
                and x["start"] > prev["end"]
                for x in facts
            ):
                yield r, D(r["val"]) - D(prev["val"]), prev["accn"]


def trend(v, base):
    x = 100 * (v / base - 1)
    return "up" if x > 1 else "down" if x < -1 else "flat"


def check():
    actuals = list(quarters())
    calls = {r["accession"]: r for r in read(DIR / "predictions.csv")}
    results = {r["accession"]: r for r in read(DIR / "cases.csv")}
    exhibits = read(DIR / "inputs/releases.csv") + read(DIR / "settlements.csv")
    assert len(calls) == len(results) == 48 and len(exhibits) == 51
    for symbol in ("MCHP", "ON", "TXN"):
        seq = sorted(
            (r for r in exhibits if r["symbol"] == symbol), key=lambda r: r["released"]
        )
        assert len(seq) == 17
        settled = {}
        for x, y in pairwise(seq):
            p, q = calls[x["accession"]], results[x["accession"]]
            t, end = x["released"], y["quarter_end"]
            assert t == p["issued"] == q["issued"] and q["end"] == end
            assert t < end < y["released"] == q["announced"]
            assert x["cik"] == y["cik"] and y["accession"] == q["release"]
            dy = days(x["quarter_end"], end)
            assert 75 <= dy <= 105 and dy == int(q["period_days"])
            current, previous = D(x["sales_usd"]), D(x["prior_usd"])
            lo, hi = D(x["low_usd"]), D(x["high_usd"])
            assert 0 < lo <= hi
            midpoint = (lo + hi) / 2
            firm = [(r, v, k) for r, v, k in actuals if r["cik"] == x["cik"]]
            ((year, prior, k),) = [
                (r, v, k) for r, v, k in firm if 350 <= days(r["end"], end) <= 380
            ]
            assert (
                year["end"] == p["year_end"] == y["prior_end"]
                and year["filed"] == p["year_filed"] < t
            )
            assert p["year_report"] == year["accn"] and k == p["deduct_9m"]
            assert prior == D(y["prior_usd"])
            ((latest, actual, _),) = [(r, v, k) for r, v, k in firm if r["end"] == end]
            assert actual == D(y["sales_usd"]) == D(q["actual_m"]) * UNIT
            assert latest["filed"] >= y["released"] and q["actual_direction"] == trend(
                actual, prior
            )
            assert q["position"] == (
                "below" if actual < lo else "above" if actual > hi else "inside"
            )
            guesses = {
                "last": current,
                "year": prior,
                "growth": prior * current / previous,
                "raw": midpoint,
            }
            eligible = sorted(d for d in settled if d < t)[-4:]
            assert p["past_results"].split() == eligible
            final = t >= "2024-01-01"
            assert final == (p["phase"] == "final") == (q["phase"] == "final")
            if final:
                assert len(eligible) == 4
                bias = median(settled[d] for d in eligible)
                close(p["median_ratio"], bias)
                guesses["adjusted"] = midpoint / bias
            settled[y["released"]] = midpoint / actual
            for name, value in guesses.items():
                close(p[name + "_m"], value / UNIT)
                close(q[name + "_error_pct"], 100 * (value - actual) / actual)
                assert q[name + "_direction"] == trend(value, prior)
            yield dict(
                symbol=symbol,
                phase=p["phase"],
                issued=t,
                end=end,
                actual=q["actual_direction"],
                **{
                    name: 100 * abs(value - actual) / actual
                    for name, value in guesses.items()
                },
            )


def main():
    rows = list(check())
    data = []
    for phase in ("early", "final"):
        for symbol in ("MCHP", "ON", "TXN", "all"):
            selected = [
                r
                for r in rows
                if r["phase"] == phase and symbol in (r["symbol"], "all")
            ]
            assert len(selected) == (24 if symbol == "all" else 8)
            metrics = {
                n: mean(x[n] for x in selected)
                for n in ("last", "year", "growth", "raw", "adjusted")
                if n in selected[0]
            }
            for key, value in metrics.items():
                (check_row,) = [
                    r
                    for r in read(DIR / "summary.csv")
                    if (r["group"], r["phase"], r["model"]) == (symbol, phase, key)
                ]
                close(check_row["mape_pct"], value)
            data.append(
                dict(
                    phase=phase,
                    symbol=symbol,
                    n=len(selected),
                    down=sum(x["actual"] == "down" for x in selected),
                    **{"adjusted": None, **metrics},
                    adjusted_gain_pp=metrics["raw"] - metrics["adjusted"]
                    if "adjusted" in metrics
                    else None,
                    raw_min_gain_pp=min(metrics[n] for n in ("last", "year", "growth"))
                    - metrics["raw"],
                )
            )
    assert data[-1]["down"] == 19 and data[-1]["adjusted_gain_pp"] < D("0.5")
    assert sum(x["adjusted_gain_pp"] > 0 for x in data[-4:-1]) == 2
    assert data[-1]["raw_min_gain_pp"] > 1 and all(
        x["raw_min_gain_pp"] > 0 for x in data[-4:-1]
    )
    save("guidance.csv", data)
    for r in read(DIR / "revisions.csv"):
        init, update, sales = map(
            D, [r["initial_m"], r["updated_or_scenario_m"], r["actual_m"]]
        )
        close(r["gain_pp"], 100 * (abs(sales - init) - abs(sales - update)) / sales)
    print("Rechecked", len(rows), "guidance cases.", data[-1])


if __name__ == "__main__":
    main()
