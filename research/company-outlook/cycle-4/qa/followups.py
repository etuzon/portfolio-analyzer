"""Replay the post hoc lookback and the separately dated exploratory quarterly ledger."""
from datetime import datetime
import json
from decimal import Decimal as D
from statistics import mean, median
import sys
from unittest.mock import patch

from spec import C3, hash_file, records, same, stamp, verify
import guidance as audit

FUTURE = audit.EVENTS / "forward"
CACHE = audit.CACHE / "forward"
CUTOFF = "2026-12-12"


def transfer():
    for cycle, folder in (("3", C3/"events"), ("4", audit.EVENTS)):
        calls = records(folder / "predictions.csv")
        actual = {(r["symbol"], r["issued"]): r for r in records(folder / "cases.csv")}
        errors = []
        for c in calls:
            if c["issued"] < "2024-01-01":
                continue
            s = c["symbol"]
            prior = sorted((actual[s, p["issued"]]["announced"], D(p["raw_m"])/D(actual[s, p["issued"]]["actual_m"]))
                           for p in calls if p["symbol"] == s and actual[s, p["issued"]]["announced"] < c["issued"])
            ratios = [x for d, x in prior]
            assert len(ratios) >= 4
            raw, value = D(c["raw_m"]), D(actual[s, c["issued"]]["actual_m"])
            amounts = dict(raw=raw, growth=D(c["growth_m"]), rolling=raw/median(ratios[-4:]), expanding=raw/median(ratios))
            errors.append((s, {name: abs(amount-value)*100/value for name, amount in amounts.items()}))
        for row in records(audit.EVENTS / "transfer.csv"):
            if row["cycle"] != cycle:
                continue
            sample = [x for s, x in errors if row["issuer"] in ("all", s)]
            assert int(row["final_calls"]) == len(sample)
            for name in ("raw", "rolling", "expanding", "growth"):
                same(row[name+"_mape_pct"], mean(r[name] for r in sample), "1e-11")
                if name != "rolling":
                    assert int(row["rolling_beats_"+name]) == sum(r["rolling"] < r[name] for r in sample)
        print("Cycle", cycle, len(errors), "known outcomes checked for lookback sensitivity")


def forward():
    initial = stamp(FUTURE, "method")
    record = json.loads((FUTURE / "record.json").read_bytes())
    verify(FUTURE / "forecasts.sha256")
    assert record["manifest_sha256"] == hash_file(FUTURE / "forecasts.sha256")
    assert record["validation_credit"] == 0 and record["pending"] == 3
    assert record["filing_cutoff"] == "2027-04-30" and record["announcement_cutoff"] == "2027-03-31"
    frozen = datetime.fromisoformat(record["recorded_utc"])
    assert frozen.date().isoformat() == CUTOFF
    sealed = {r["symbol"]:r for r in records(FUTURE / "forecasts.csv")}
    assert sealed.keys() == audit.ISSUERS.keys()
    for source in (*audit.source_records("sources"), *audit.source_records("exhibits")):
        assert datetime.fromisoformat(source["utc"]) > initial
        assert datetime.fromisoformat(source["utc"]) < frozen
    if "--sources" in sys.argv:
        audit.source_check(forward=True)
    available = audit.quarters(CUTOFF)
    reports = audit.source_records("releases")
    since = audit.source_records("since-release")
    filings = audit.indexed("inputs/filings")
    assert len(filings) == len(reports) == 18
    forecasts = {}
    for s, cik in audit.ISSUERS.items():
        history = sorted((r for r in reports if r["symbol"] == s), key=lambda r: r["released"])
        assert len(history) == 6
        current = history[-1]
        assert [r["accession"] for r in since if r["symbol"] == s and r["form"].startswith("8-K")] == [current["accession"]]
        start = "2026-11-28" if s == "ADBE" else "2026-11-01"
        assert start <= current["released"] < CUTOFF and (audit.ISO(CUTOFF)-audit.ISO(start)).days < 74
        assert current["target"] == {"ADBE":"FY2027Q1", "ZM":"FY2027Q4", "DOCU":"2027-01-31"}[s]
        for r in history:
            filing = filings[r["accession"]]
            assert filing["cik"] == cik and filing["form"] == "8-K" and "2.02" in filing["items"]
            assert filing["filed"] == r["released"] <= CUTOFF
            if s == "ADBE" and r is current:
                assert max(end for symbol, end in available if symbol == s) < "2026-11-27"
                continue
            match, = [v for (symbol, end), v in available.items()
                      if symbol == s and 0 < (audit.ISO(r["released"])-audit.ISO(end)).days < 75]
            assert match[2] == int(r["sales_usd"])
        year = history[2]
        assert year["released"] < current["released"]
        previous, = [v for (symbol, end), v in available.items()
                     if symbol == s and v[2] == int(year["sales_usd"]) and v[3] < current["released"]]
        ratios = [(D(r["low_usd"])+D(r["high_usd"]))/(2*D(following["sales_usd"]))
                  for r, following in zip(history, history[1:]) if following["released"] < current["released"]]
        assert len(ratios) == 4
        raw = (D(current["low_usd"])+D(current["high_usd"]))/2/audit.MILLION
        last = D(current["sales_usd"])/audit.MILLION
        seasonal = D(previous[2])/audit.MILLION
        estimates = dict(last=last, year=seasonal, growth=seasonal*last*audit.MILLION/D(current["prior_usd"]),
                         raw=raw, adjusted=raw/median(ratios))
        forecasts[s] = estimates
        call = sealed[s]
        assert call["status"] == "pending" and call["recorded_utc"] == record["recorded_utc"]
        assert call["issued"] == current["released"] and call["accession"] == current["accession"]
        assert call["target_start"] == start and call["target"] == current["target"]
        assert call["year_report"] == previous[0] and call["deduct_9m"] == previous[1]
        assert call["year_filed"] == previous[3] and call["always_up_direction"] == "up"
        assert call["target_end"] == ("" if s == "ADBE" else "2027-01-31")
        assert int(call["extra_week"]) == int(call["last_periodic_pending"]) == (s=="ADBE")
        assert call["past_results"].split() == [r["released"] for r in history[1:5]]
        same(median(ratios), call["median_ratio"], "1e-12")
        lag = [r for r in records(FUTURE/"lagged-errors.csv") if r["symbol"] == s]
        for i, (entry, ratio) in enumerate(zip(lag, ratios, strict=True)):
            assert entry["accession"] == history[i]["accession"]
            assert entry["result_accession"] == history[i+1]["accession"]
            same(entry["ratio"], ratio, "1e-12")
            same(entry["error_pct"], (ratio-1)*100, "1e-10")
        for method, value in estimates.items():
            same(value, call[method+"_m"], "1e-10")
            assert audit.label(value, seasonal) == call[method+"_direction"]
        print(s, {k: round(float(v), 6) for k, v in estimates.items()})
    return forecasts


if __name__ == "__main__":
    transfer()
    with patch.multiple(audit, EVENTS=FUTURE, CACHE=CACHE):
        forward()
