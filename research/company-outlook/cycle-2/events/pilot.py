"""Offline replay for protocol.md. USD millions except raw SEC facts in USD."""
import csv
import hashlib
import re
from collections import Counter
from datetime import date
from itertools import pairwise
from pathlib import Path
from statistics import mean, median

HERE = Path(__file__).resolve().parent
ISSUERS = {"AMD": "0000002488", "NVDA": "0001045810"}
DAY = date.fromisoformat


def display(stamp):
    return DAY(stamp).strftime("%d/%m/%Y")


def read(name):
    with (HERE / "inputs" / f"{name}.csv").open() as file:
        return list(csv.DictReader(file))


def save(name, rows):
    with (HERE / f"{name}.csv").open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: round(v, 6) if isinstance(v, float) else v for k, v in row.items()})


def disclosures():
    since = {r["symbol"]: r["available_from"] for r in read("sources") if r["available_from"]}
    assert len(since) == 58
    filings = {}
    for row in read("filings"):
        assert "2020-01-01" <= row["filed"] <= "2021-12-31"
        assert re.fullmatch(r"\d\.\d\d(,\d\.\d\d)*", row["items"])
        key = row["cik"], row["accession"]
        previous = filings.setdefault(key, row)
        assert row == previous
    result = []
    for year in ("2020", "2021"):
        names = {s for s in since if since[s] <= year + "-01-01"}
        events = [r for r in filings.values() if r["symbol"] in names and r["filed"].startswith(year)]
        days = {(r["cik"], r["filed"]) for r in events}
        counts = Counter(item for r in events for item in set(r["items"].split(",")))
        earnings = {(r["cik"], r["filed"]) for r in events if "2.02" in r["items"].split(",")}
        result.append(dict(year=year, covered=len(names), unavailable=" ".join(sorted(since.keys() - names)),
                           original_8k=len(events), issuer_days=len(days), earnings_days=len(earnings),
                           **{k: counts[k] for k in ("2.02", "1.03", "2.04", "4.02")}))
    save("incidence", result)
    return filings


def span(row):
    return (DAY(row["end"]) - DAY(row["start"])).days + 1


def reported(facts, release):
    """Reconcile the announced figure against the earliest matching periodic filing."""
    exact = [r for r in facts if r["start"] == release["start"] and r["end"] == release["end"]]
    if exact:
        fact = min(exact, key=lambda r: r["filed"])
        amount = int(fact["val"])
    else:
        # NVIDIA's FY2021 10-K gives the year total. Subtract the filed nine months.
        assert release["symbol"] == "NVDA" and release["quarter"] == "FY2021Q4"
        fact, = (r for r in facts if r["end"] == release["end"] and r["form"] == "10-K" and span(r) == 371)
        nine = min((r for r in facts if r["start"] == fact["start"] and span(r) == 273
                    and (DAY(release["start"]) - DAY(r["end"])).days == 1), key=lambda r: r["filed"])
        assert nine["filed"] < fact["filed"]
        amount = int(fact["val"]) - int(nine["val"])
    assert amount == int(release["revenue_m"]) * 1_000_000 > 0
    assert release["released"] <= fact["filed"] < "2022-01-01"
    return fact


def direction(value, base):
    return "up" if 100 * value > 101 * base else "down" if 100 * value < 99 * base else "flat"


def error(value, actual):
    return 100 * (value - actual) / actual


def run(symbol, filings):
    cik = ISSUERS[symbol]
    rows = sorted((r for r in read("releases") if r["symbol"] == symbol), key=lambda r: r["start"])
    facts = [r for r in read("revenues") if r["cik"] == cik and r["symbol"] == symbol]
    assert len(rows) == len({r["end"] for r in rows}) == 8
    for release in rows:
        assert span(release) in (91, 98) and release["end"] < release["released"]
        filing, = (r for r in filings.values() if r["cik"] == cik and r["filed"] == release["released"]
                   and "2.02" in r["items"].split(","))
        assert filing["event"] == release["released"]
        assert f"/{int(cik)}/{filing['accession'].replace('-', '')}/" in release["exhibit"]
        release["report"] = reported(facts, release)

    outputs, history = [], []
    for n, (issue, outcome) in enumerate(pairwise(rows), start=1):
        issued, realized = issue["released"], outcome["released"]
        assert (DAY(outcome["start"]) - DAY(issue["end"])).days == 1
        assert outcome["start"] <= issued < outcome["end"] < realized
        # The latest release is known at issue. Use a prior-year comparison already filed before issue.
        # Match the same fiscal quarter by the already published previous quarter's end.
        prior = [r for r in facts if r["filed"] < issued and 75 <= span(r) <= 105 and
                 350 <= (DAY(issue["end"]) - DAY(r["start"])).days + 1 <= 380]
        assert len({(r["start"], r["end"], r["val"]) for r in prior}) == 1
        year = min(prior, key=lambda r: r["filed"])
        base = int(year["val"]) / 1_000_000
        last, actual = int(issue["revenue_m"]), int(outcome["revenue_m"])
        midpoint, width = int(issue["next_mid_m"]), int(issue["half_width"])
        assert base > 0 and midpoint > 0 and width > 0 and issue["unit"] in ("USDm", "pct")
        if issue["unit"] == "pct":
            width = width * midpoint / 100
        delta = error(midpoint, actual)
        settled = [e for day, e in history if day < issued]
        bias = median(settled) if n > 4 and len(settled) >= 2 else None
        adjusted = midpoint / (1 + bias / 100) if bias is not None else None
        report = outcome["report"]
        outputs.append(dict(
            symbol=symbol, quarter=outcome["quarter"], split="first four" if n <= 4 else "final three",
            issued=display(issued), announced=display(realized), filed=display(report["filed"]),
            report_accession=report["accn"], days_to_release=(DAY(realized) - DAY(issued)).days,
            days_to_end=(DAY(outcome["end"]) - DAY(issued)).days,
            days_filing_lag=(DAY(report["filed"]) - DAY(realized)).days,
            year_accession=year["accn"], prior_year_m=base, prior_quarter_m=last, midpoint_m=midpoint,
            low_m=midpoint-width, high_m=midpoint+width, actual_m=actual,
            in_range=int(abs(midpoint-actual) <= width), forecast_direction=direction(midpoint, base),
            actual_direction=direction(actual, base), prior_quarter_direction=direction(last, base),
            error_pct=delta, year_error_pct=error(base, actual), quarter_error_pct=error(last, actual),
            earlier_calls=len(settled), correction_pct=bias, corrected_m=adjusted,
            corrected_error_pct=error(adjusted, actual) if adjusted is not None else None,
        ))
        history.append((realized, delta))
    return outputs


def summary(cases):
    rows = []
    for symbol in (*ISSUERS, "Both"):
        for split in ("first four", "final three", "all"):
            group = [r for r in cases if symbol in (r["symbol"], "Both") and split in (r["split"], "all")]
            metric = dict(symbol=symbol, split=split, n=len(group), inside=sum(r["in_range"] for r in group),
                          mean_error_pct=mean(r["error_pct"] for r in group),
                          actual_up=sum(r["actual_direction"] == "up" for r in group),
                          correct_direction=sum(r["forecast_direction"] == r["actual_direction"] for r in group),
                          prior_quarter_correct=sum(r["prior_quarter_direction"] == r["actual_direction"] for r in group))
            for key in ("midpoint", "quarter", "year", "corrected"):
                column = "error_pct" if key == "midpoint" else key + "_error_pct"
                aligned = [r for r in group if r[column] is not None and (key != "corrected" or split == "final three")]
                metric[key + "_mape"] = mean(abs(r[column]) for r in aligned) if aligned else None
                if key in ("year", "quarter"):
                    metric["beats_" + key] = sum(abs(r["error_pct"]) < abs(r[column]) for r in aligned)
            rows.append(metric)
    return rows


if __name__ == "__main__":
    assert hashlib.sha256((HERE / "protocol.md").read_bytes()).hexdigest() == (
        HERE / "protocol.sha256").read_text().split()[0]
    events = disclosures()
    cases = [row for symbol in ISSUERS for row in run(symbol, events)]
    save("cases", cases)
    save("summary", summary(cases))
    for field in ("days_to_release", "days_to_end", "days_filing_lag"):
        days = [row[field] for row in cases]
        print(field, "min/median/max", min(days), median(days), max(days), "above zero", sum(d > 0 for d in days))
