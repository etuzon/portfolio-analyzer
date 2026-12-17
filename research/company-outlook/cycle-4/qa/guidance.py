"""Independent chronological checks of the three-company guidance evidence, errors and limits."""
from collections import Counter
from datetime import date, datetime, timedelta
from decimal import Decimal as D
from html import unescape
import json
import re
import sys
from statistics import mean, median

from spec import C4, TEMP, hash_file, records, same, stamp

EVENTS = C4 / "events"
CACHE = TEMP / "f011-cycle4-events"
ISSUERS = {"ADBE": "0000796343", "DOCU": "0001261333", "ZM": "0001585521"}
ISO = date.fromisoformat
MILLION = D(1000000)


def source_records(name):
    return records(EVENTS / "inputs" / f"{name}.csv")


def indexed(name):
    lines = records(EVENTS / f"{name}.csv")
    index = {r["accession"]: r for r in lines}
    assert len(lines) == len(index)
    return index


def source_check(forward=False):
    for r in source_records("sources"):
        file = CACHE / (r["symbol"] + (".facts" if "companyfacts" in r["url"] else ".sub"))
        assert hash_file(file) == r["sha256"]
    filings, releases = indexed("inputs/filings"), indexed("inputs/releases")
    for symbol, cik in ISSUERS.items():
        issuer = json.loads((CACHE / f"{symbol}.sub").read_bytes())
        facts = json.loads((CACHE / f"{symbol}.facts").read_bytes())
        assert int(issuer["cik"]) == int(facts["cik"]) == int(cik)
        recent = issuer["filings"]["recent"]
        assert min(recent["filingDate"]) < "2020-11-01"
        all_accessions = set()
        for i, filed in enumerate(recent["filingDate"]):
            if not ("2025-08-01" if forward else "2022-01-01") <= filed <= ("2026-12-12" if forward else "2026-03-31") or "2.02" not in recent["items"][i].split(","):
                continue
            assert recent["form"][i] == "8-K"
            acc = recent["accessionNumber"][i]
            all_accessions.add(acc)
            assert filings[acc]["accepted_utc"] == recent["acceptanceDateTime"][i]
            assert filings[acc]["filed"] == releases[acc]["released"] == filed
        assert len(all_accessions) == (6 if forward else 17)
        assert all_accessions == {k for k, v in filings.items() if v["symbol"] == symbol}
        for r in source_records("facts"):
            if r["symbol"] != symbol:
                continue
            found = {item["val"] for item in facts["facts"]["us-gaap"][r["tag"]]["units"]["USD"]
                     if all(item[k] == r[k] for k in ("form", "filed", "accn", "start", "end"))}
            assert found == {int(r["val"])}
    for r in source_records("exhibits"):
        symbol = r["symbol"]
        stem = CACHE / (symbol + r["filed"])
        assert hash_file(stem.with_suffix(".8k")) == r["cover_sha256"]
        assert hash_file(stem.with_suffix(".ex")) == r["sha256"]
        assert r["url"].split("/")[-1] in stem.with_suffix(".8k").read_text()
        t = " ".join(unescape(re.sub("<[^>]+>", " ", stem.with_suffix(".ex").read_text())).split())
        release = releases[r["accession"]]
        factor = 1000000 if symbol == "ADBE" else 1000
        this, last = [f"{int(release[k]) // factor:,}" for k in ("sales_usd", "prior_usd")]
        match = re.search(rf"revenue (?:\$ )?{this} (?:\$ )?{last}\b", t, re.I)
        assert match, stem
        assert ("millions" if factor == 1000000 else "thousands") in t[match.start()-650:match.start()].lower()
        if release["target"]:
            unit = 1000000 if symbol == "DOCU" else 1000000000
            lo, hi = [D(release[k]) / unit for k in ("low_usd", "high_usd")]
            # Read only the first reported sales amount(s) in each guidance line.
            segments = [m for m in re.finditer("(?:total )?revenue", t, re.I)
                        if "quarter" in t[m.start()-140:m.start()].lower() or
                        "three months" in t[m.start()-140:m.start()].lower()]
            guides = []
            for seg in segments:
                line = t[seg.end():seg.end()+110]
                values = re.match(r"[^$\d]{0,42}(?:\[1\] )?\$([\d.]+)(?: (?:billion )?(?:to|and) \$([\d.]+))?", line)
                if values:
                    guides.append((D(values[1]), D(values[2] or values[1])))
            assert (lo, hi) in guides, (stem, lo, hi, guides)
    print(len(filings), "archived original releases, USD amounts, guidance and source hashes verified")


def quarters(cutoff="2026-04-30"):
    result = {}
    metadata = indexed("inputs/periodic")
    facts = source_records("facts")
    for r in facts:
        symbol, end = r["symbol"], r["end"]
        meta = metadata[r["accn"]]
        assert (r["filed"], r["form"], r["end"], r["cik"]) == (meta["filed"], meta["form"], meta["event"], ISSUERS[symbol])
        start = ISO(r["start"])
        duration = (ISO(end) - start).days + 1
        value = int(r["val"])
        if not 75 <= duration <= 105:
            continue
        key = (symbol, end)
        assert key not in result
        result[key] = (r["accn"], "", value, r["filed"], start)
    for r in facts:
        key = (r["symbol"], r["end"])
        if key in result or r["form"] != "10-K":
            continue
        assert 335 <= (ISO(r["end"]) - ISO(r["start"])).days + 1 <= 395
        nine, = [n for n in facts if n["symbol"] == r["symbol"] and n["start"] == r["start"]
                 and n["form"] == "10-Q" and 250 <= (ISO(n["end"])-ISO(n["start"])).days+1 <= 300]
        assert nine["filed"] < r["filed"] and nine["tag"] == r["tag"]
        start = ISO(nine["end"]) + timedelta(days=1)
        result[key] = (r["accn"], nine["accn"], int(r["val"]) - int(nine["val"]), r["filed"], start)
    for (_, end), (_, _, value, filed, start) in result.items():
        assert value > 0 and end <= filed <= cutoff and 75 <= (ISO(end) - start).days+1 <= 105
    return result


def label(sales, prior):
    return "up" if sales > D("1.01") * prior else "down" if sales < D(".99") * prior else "flat"


def replay():
    releases, sales = indexed("inputs/releases"), quarters()
    reconciled = indexed("reconciliation")
    forecasts, results = indexed("predictions"), indexed("cases")
    assert len(releases) == len(reconciled) == 51 and len(forecasts) == len(results) == 48
    audits = {}
    for symbol, cik in ISSUERS.items():
        series = sorted([r for r in releases.values() if r["symbol"] == symbol], key=lambda x: x["released"])
        assert len(series) == 17
        for row in series:
            entry = reconciled[row["accession"]]
            assert row["cik"] == cik and row["released"] <= "2026-03-31"
            end = max(e for s, e in sales if s == symbol and e < row["released"])
            older, = [e for s, e in sales if s == symbol and 350 <= (ISO(end)-ISO(e)).days <= 380]
            for date_end, prefix in ((end, ""), (older, "prior_")):
                acc, deduct, amount, filed, start = sales[symbol, date_end]
                assert entry[prefix + "report"] == acc and entry[prefix + "deduct_9m"] == deduct
                assert entry[prefix + "end"] == date_end
                assert int(entry[prefix + "usd"]) == amount == int(row[prefix + "usd" if prefix else "sales_usd"])
                if not prefix:
                    assert entry["start"] == start.isoformat() and entry["filed"] == filed >= row["released"]
                else:
                    assert int(entry["prior_days"]) == (ISO(older) - start).days + 1
        history = []
        for row, following in zip(series, series[1:]):
            acc = row["accession"]
            out, call = results[acc], forecasts[acc]
            current, target = reconciled[acc], reconciled[following["accession"]]
            issued = row["released"]
            phase = "early" if issued < "2024-01-01" else "final"
            assert issued == call["issued"] == out["issued"] and call["phase"] == out["phase"] == phase
            assert following["released"] == out["announced"] and following["accession"] == out["release"]
            assert target["end"] == out["end"] and target["start"] <= issued < target["end"]
            assert (ISO(target["start"]) - ISO(current["end"])).days == 1
            assert int(out["period_days"]) == (ISO(target["end"]) - ISO(target["start"])).days+1
            assert out["prior_days"] == current["prior_days"]
            assert int(out["days_to_end"]) == (ISO(target["end"]) - ISO(issued)).days
            assert int(out["days_to_result"]) == (ISO(out["announced"]) - ISO(issued)).days
            assert int(out["filing_lag"]) == (ISO(target["filed"]) - ISO(out["announced"])).days
            assert call["year_report"] == target["prior_report"] and call["deduct_9m"] == target["prior_deduct_9m"]
            assert call["year_end"] == target["prior_end"]
            assert call["year_filed"] == sales[symbol, target["prior_end"]][3] < issued
            last, prior = [D(row[k]) / MILLION for k in ("sales_usd", "prior_usd")]
            actual, year = [D(following[k]) / MILLION for k in ("sales_usd", "prior_usd")]
            low, high = [D(row[k]) / MILLION for k in ("low_usd", "high_usd")]
            raw = (low+high)/2
            assert 0 < low <= high and all(x > 0 for x in (actual, prior, year, last))
            assert (D(out["actual_m"]), D(call["prior_m"]), D(call["low_m"]), D(call["high_m"])) == (actual, prior, low, high)
            assert out["position"] == ("below" if actual < low else "above" if actual > high else "inside")
            assert out["guide"] == ("point" if low == high else "range")
            assert out["actual_direction"] == label(actual, year)
            known = [(d, ratio) for d, ratio in history if d < issued][-4:]
            assert call["past_results"].split() == [d for d, _ in known]
            estimates = dict(year=year, last=last, growth=year*last/prior, raw=raw)
            if phase == "final":
                assert len(known) == 4
                bias = median([v for _, v in known])
                same(bias, call["median_ratio"], "1e-12")
                estimates["adjusted"] = raw/bias
            else:
                assert not call["adjusted_m"] and not call["median_ratio"]
            history.append((following["released"], raw/actual))
            assert out["always_up_direction"] == "up" and not out["always_up_error_pct"]
            audit = {"always_up": ("up", None)}
            for model, amount in estimates.items():
                same(amount, call[model + "_m"], "1e-10")
                direction, error = label(amount, year), 100*(amount - actual)/actual
                assert direction == out[model + "_direction"]
                same(error, out[model+"_error_pct"], "1e-10")
                audit[model] = (direction, error)
            audits[acc] = audit
    assert audits.keys() == forecasts.keys() == results.keys()
    rows = records(EVENTS / "summary.csv")
    assert len(rows) == 110
    estimates = {}
    for summary in rows:
        model, group, phase = (summary[k] for k in ("model", "group", "phase"))

        def applies(r):
            if group == "ordinary prior quarter":
                return int(r["prior_days"]) <= 92
            if group.startswith("without "):
                return r["symbol"] != group.split()[-1]
            return group in ("all", r["symbol"], r["issued"][:4])

        covered = [r for r in results.values() if r["phase"] == phase and applies(r)]
        counts = Counter((r["actual_direction"], audits[r["accession"]][model][0]) for r in covered)
        assert int(summary["n"]) == len(covered)
        for a in ("up", "down", "flat"):
            for b in ("up", "down", "flat"):
                assert int(summary[a + "_as_" + b]) == counts[a, b]
        assert int(summary["direction_hits"]) == sum(n for (a, b), n in counts.items() if a == b)
        assert int(summary["reversals"]) == counts["up", "down"] + counts["down", "up"]
        if model == "always_up":
            assert not summary["signed_pct"] and not summary["mape_pct"]
            continue
        errors = [audits[r["accession"]][model][1] for r in covered]
        diff = [abs(e)-abs(audits[r["accession"]]["raw"][1]) for r, e in zip(covered, errors)]
        average = mean(map(abs, errors))
        estimates[phase, group, model] = average
        same(average, summary["mape_pct"], "1e-10")
        same(mean(errors), summary["signed_pct"], "1e-10")
        same(mean(diff), summary["mape_minus_raw_pp"], "1e-10")
        assert int(summary["abs_over_1pct"]) == sum(abs(x) > 1 for x in errors)
        assert int(summary["beats_raw"]) == sum(x < 0 for x in diff)
        assert int(summary["ties_raw"]) == diff.count(0)
    for limit in records(EVENTS / "limits.csv"):
        model = limit["model"]
        def gain(group):
            raw = estimates["final", group, "raw"]
            if model == "adjusted":
                return raw - estimates["final", group, model]
            return min(estimates["final", group, k] for k in ("growth", "last", "year")) - raw
        threshold = D(".5") if model == "adjusted" else D(1)
        wins = sum(gain(symbol) > 0 for symbol in ISSUERS)
        same(gain("all"), limit["gain_pp"], "1e-10")
        assert wins == int(limit["issuer_wins"]) and threshold == D(limit["required_pp"])
        assert limit["passes"] == str(wins == 3 and gain("all") >= threshold)
        print(model, "gain (pp)", round(gain("all"), 6), "improved in", wins, "issuers")
    print(len(reconciled), "reconciled releases", len(audits), "forecasts", len(rows), "summaries")


if __name__ == "__main__":
    initial, frozen, evaluated = [stamp(EVENTS, s) for s in ("method", "predictions", "results")]
    assert initial < frozen < evaluated
    for entry in [*source_records("sources"), *source_records("exhibits")]:
        for col in ("utc", "cover_utc"):
            if col in entry:
                assert initial < datetime.fromisoformat(entry[col]) < frozen
    replay()
    if "--sources" in sys.argv:
        source_check()
