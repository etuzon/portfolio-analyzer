"""Independent chronological checks of the three-company guidance evidence, errors and limits."""

from collections import Counter
from datetime import date, datetime, timedelta
from decimal import Decimal as D
from html import unescape
import json
import re
import sys
from statistics import mean, median

from review6 import HERE, TEMP, hash_file, records, same, stamp

EVENTS = HERE / "events"
CACHE = TEMP / "f011-cycle6-events"
ISSUERS = {"AMZN": "0001018724", "EBAY": "0001065088", "META": "0001326801"}
ISO = date.fromisoformat
MILLION = D(1000000)


def source_records(name):
    return records(EVENTS / "inputs" / f"{name}.csv")


def indexed(name):
    lines = records(EVENTS / f"{name}.csv")
    index = {r["accession"]: r for r in lines}
    assert len(lines) == len(index)
    return index


def quarters(cutoff="2026-10-31"):
    result = {}
    metadata = indexed("inputs/periodic")
    facts = source_records("facts")
    for r in facts:
        symbol, end = r["symbol"], r["end"]
        meta = metadata[r["accn"]]
        assert (r["filed"], r["form"], r["end"], r["cik"]) == (
            meta["filed"],
            meta["form"],
            meta["event"],
            ISSUERS[symbol],
        )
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
        if r["end"] < "2021-01-01" or key in result or r["form"] != "10-K":
            continue
        assert 335 <= (ISO(r["end"]) - ISO(r["start"])).days + 1 <= 395
        (nine,) = [
            n
            for n in facts
            if n["symbol"] == r["symbol"]
            and n["start"] == r["start"]
            and n["form"] == "10-Q"
            and 250 <= (ISO(n["end"]) - ISO(n["start"])).days + 1 <= 300
        ]
        assert nine["filed"] < r["filed"] and nine["tag"] == r["tag"]
        start = ISO(nine["end"]) + timedelta(days=1)
        result[key] = (
            r["accn"],
            nine["accn"],
            int(r["val"]) - int(nine["val"]),
            r["filed"],
            start,
        )
    for (_, end), (_, _, value, filed, start) in result.items():
        assert (
            value > 0
            and end <= filed <= cutoff
            and 75 <= (ISO(end) - start).days + 1 <= 105
        )
    return result


def label(sales, prior):
    return (
        "up"
        if sales > D("1.01") * prior
        else "down"
        if sales < D(".99") * prior
        else "flat"
    )


def replay():
    releases, sales = indexed("inputs/releases") | indexed("settlements"), quarters()
    reconciled = indexed("reconciliation")
    forecasts, results = indexed("predictions"), indexed("cases")
    assert (
        len(releases) == len(reconciled) == 51 and len(forecasts) == len(results) == 48
    )
    audits = {}
    for symbol, cik in ISSUERS.items():
        series = sorted(
            [r for r in releases.values() if r["symbol"] == symbol],
            key=lambda x: x["released"],
        )
        assert len(series) == 17
        for row in series:
            entry = reconciled[row["accession"]]
            assert row["cik"] == cik and row["released"] <= "2026-09-30"
            end = max(e for s, e in sales if s == symbol and e < row["released"])
            (older,) = [
                e
                for s, e in sales
                if s == symbol and 350 <= (ISO(end) - ISO(e)).days <= 380
            ]
            for date_end, prefix in ((end, ""), (older, "prior_")):
                acc, deduct, amount, filed, start = sales[symbol, date_end]
                assert (
                    entry[prefix + "report"] == acc
                    and entry[prefix + "deduct_9m"] == deduct
                )
                assert entry[prefix + "end"] == date_end
                assert (
                    int(entry[prefix + "usd"])
                    == amount
                    == int(row[prefix + "usd" if prefix else "sales_usd"])
                )
                if not prefix:
                    assert (
                        entry["start"] == start.isoformat()
                        and entry["filed"] == filed >= row["released"]
                    )
                else:
                    assert int(entry["prior_days"]) == (ISO(older) - start).days + 1
        history = []
        for row, following in zip(series, series[1:]):
            acc = row["accession"]
            out, call = results[acc], forecasts[acc]
            current, target = reconciled[acc], reconciled[following["accession"]]
            issued = row["released"]
            phase = "early" if issued < "2024-07-01" else "final"
            assert (
                issued == call["issued"] == out["issued"]
                and call["phase"] == out["phase"] == phase
            )
            assert (
                following["released"] == out["announced"]
                and following["accession"] == out["release"]
            )
            assert (
                target["end"] == out["end"]
                and target["start"] <= issued < target["end"]
            )
            assert (ISO(target["start"]) - ISO(current["end"])).days == 1
            assert (
                int(out["period_days"])
                == (ISO(target["end"]) - ISO(target["start"])).days + 1
            )
            assert (
                int(out["current_days"])
                == (ISO(current["end"]) - ISO(current["start"])).days + 1
            )
            assert (
                out["year_days"] == target["prior_days"]
                and out["prior_days"] == current["prior_days"]
            )
            assert (
                row["quarter_end"] == current["end"]
                and row["prior_end"] == current["prior_end"]
            )
            assert (
                target["end"][:4] + "Q" + str(ISO(target["end"]).month // 3)
                == row["target"]
            )
            assert int(out["days_to_end"]) == (ISO(target["end"]) - ISO(issued)).days
            assert (
                int(out["days_to_result"]) == (ISO(out["announced"]) - ISO(issued)).days
            )
            assert (
                int(out["filing_lag"])
                == (ISO(target["filed"]) - ISO(out["announced"])).days
            )
            assert (
                call["year_report"] == target["prior_report"]
                and call["deduct_9m"] == target["prior_deduct_9m"]
            )
            assert call["year_end"] == target["prior_end"]
            assert call["year_filed"] == sales[symbol, target["prior_end"]][3] < issued
            last, prior = [D(row[k]) / MILLION for k in ("sales_usd", "prior_usd")]
            actual, year = [
                D(following[k]) / MILLION for k in ("sales_usd", "prior_usd")
            ]
            low, high = [D(row[k]) / MILLION for k in ("low_usd", "high_usd")]
            raw = (low + high) / 2
            assert 0 < low <= high and all(x > 0 for x in (actual, prior, year, last))
            assert (
                D(out["actual_m"]),
                D(call["prior_m"]),
                D(call["low_m"]),
                D(call["high_m"]),
            ) == (
                actual,
                prior,
                low,
                high,
            )
            assert out["position"] == (
                "below" if actual < low else "above" if actual > high else "inside"
            )
            assert out["guide"] == ("point" if low == high else "range")
            assert out["actual_direction"] == label(actual, year)
            known = [(d, ratio) for d, ratio in history if d < issued][-4:]
            assert call["past_results"].split() == [d for d, _ in known]
            estimates = dict(year=year, last=last, growth=year * last / prior, raw=raw)
            if phase == "final":
                assert len(known) == 4
                bias = median([v for _, v in known])
                same(bias, call["median_ratio"], "1e-12")
                estimates["adjusted"] = raw / bias
            else:
                assert not call["adjusted_m"] and not call["median_ratio"]
            history.append((following["released"], raw / actual))
            assert out["always_up_direction"] == "up" and not out["always_up_error_pct"]
            audit = {"always_up": ("up", None)}
            for model, amount in estimates.items():
                same(amount, call[model + "_m"], "1e-10")
                direction, error = label(amount, year), 100 * (amount - actual) / actual
                assert direction == out[model + "_direction"]
                same(error, out[model + "_error_pct"], "1e-10")
                audit[model] = (direction, error)
            audits[acc] = audit
    assert audits.keys() == forecasts.keys() == results.keys()
    rows = records(EVENTS / "summary.csv")
    assert len(rows) == 154 and len(
        {(r["model"], r["phase"], r["group"]) for r in rows}
    ) == len(rows)
    estimates = {}
    for summary in rows:
        model, group, phase = (summary[k] for k in ("model", "group", "phase"))

        def applies(r, group=group):
            if group.startswith("Q"):
                return ISO(r["end"]).month == int(group[1]) * 3
            if group.startswith("without "):
                return r["symbol"] != group.split()[-1]
            return group in ("all", r["symbol"], r["issued"][:4])

        covered = [r for r in results.values() if r["phase"] == phase and applies(r)]
        counts = Counter(
            (r["actual_direction"], audits[r["accession"]][model][0]) for r in covered
        )
        assert int(summary["n"]) == len(covered)
        for a in ("up", "down", "flat"):
            for b in ("up", "down", "flat"):
                assert int(summary[a + "_as_" + b]) == counts[a, b]
        assert int(summary["direction_hits"]) == sum(
            n for (a, b), n in counts.items() if a == b
        )
        assert int(summary["reversals"]) == counts["up", "down"] + counts["down", "up"]
        if model == "always_up":
            assert not summary["signed_pct"] and not summary["mape_pct"]
            continue
        errors = [audits[r["accession"]][model][1] for r in covered]
        diff = [
            abs(e) - abs(audits[r["accession"]]["raw"][1])
            for r, e in zip(covered, errors)
        ]
        average = mean(map(abs, errors))
        estimates[phase, group, model] = average
        same(average, summary["mape_pct"], "1e-10")
        same(mean(errors), summary["signed_pct"], "1e-10")
        same(mean(diff), summary["mape_minus_raw_pp"], "1e-10")
        assert int(summary["abs_over_1pct"]) == sum(abs(x) > 1 for x in errors)
        assert int(summary["beats_raw"]) == sum(x < 0 for x in diff)
        assert int(summary["ties_raw"]) == diff.count(0)
        growth = [
            abs(e) - abs(audits[r["accession"]]["growth"][1])
            for r, e in zip(covered, errors)
        ]
        assert int(summary["beats_growth"]) == sum(x < 0 for x in growth)
        assert int(summary["ties_growth"]) == growth.count(0)
    for limit in records(EVENTS / "limits.csv"):
        model = limit["model"]

        def gain(group, model=model):
            raw = estimates["final", group, "raw"]
            if model == "adjusted":
                return raw - estimates["final", group, model]
            return (
                min(estimates["final", group, k] for k in ("growth", "last", "year"))
                - raw
            )

        threshold = D(".5") if model == "adjusted" else D(1)
        wins = sum(gain(symbol) > 0 for symbol in ISSUERS)
        same(gain("all"), limit["gain_pp"], "1e-10")
        assert wins == int(limit["issuer_wins"]) and threshold == D(
            limit["required_pp"]
        )
        assert limit["passes"] == str(wins == 3 and gain("all") >= threshold)
        print(model, "gain (pp)", round(gain("all"), 6), "improved in", wins, "issuers")
    print(
        len(reconciled),
        "reconciled releases",
        len(audits),
        "forecasts",
        len(rows),
        "summaries",
    )


def words(file):
    return " ".join(unescape(re.sub("<[^>]*>", " ", file.read_text())).split())


def inline_data(item):
    f = CACHE / item["accn"]
    content = f.read_text()
    context = re.search(
        r'<xbrli:context id="'
        + re.escape(item["context"])
        + r'"[^>]*>(.*?)</xbrli:context>',
        content,
        re.I | re.S,
    )
    assert context and "segment" not in context[1] and "scenario" not in context[1]
    for key in ["start", "end"]:
        assert f"<xbrli:{key}Date>{item[key]}</xbrli:{key}Date>" in context[1]
    assert re.search(rf">0*{int(item['cik'])}</xbrli:identifier>", context[1])
    unit = re.findall(
        r'<xbrli:unit id="([^"]+)">\s*<xbrli:measure>iso4217:USD</xbrli:measure>\s*</xbrli:unit>',
        content,
    )
    money = []
    for tag, body in re.findall(
        r"<ix:nonFraction\b([^>]*)>(.*?)</ix:nonFraction>", content, re.S | re.I
    ):
        attributes = dict(re.findall(r'(\w+)="([^"]*)"', tag))
        if (
            attributes.get("contextRef") != item["context"]
            or attributes.get("name") != "us-gaap:" + item["tag"]
        ):
            continue
        assert attributes.get("unitRef") in unit and "sign" not in attributes
        amount = re.sub(r"<[^>]+>", "", body).replace(",", "")
        assert attributes.get("scale", "0") == item["scale"]
        money.append(D(amount) * 10 ** int(item["scale"]))
    assert set(money) == {D(item["val"])} and item["val"] == item["original_usd"]


def source_check():
    for r in source_records("sources"):
        f = CACHE / (r["symbol"] + (".facts" if "companyfacts" in r["url"] else ".sub"))
        if "-submissions-" in r["url"]:
            f = CACHE / r["url"].rsplit("/", 1)[-1]
        assert hash_file(f) == r["sha256"]
    filings, releases = (
        indexed("inputs/filings"),
        indexed("inputs/releases") | indexed("settlements"),
    )
    updates, periodic = indexed("inputs/updates"), indexed("inputs/periodic")
    all_rows = {**filings, **updates, **periodic}
    originals = [r for r in source_records("originals") if r["doc"] != "exhibit"]
    assert {r["accession"] for r in originals} == updates.keys() | periodic.keys()
    for r in source_records("originals"):
        suffix = "-" + r["url"].rsplit("/", 1)[-1] if r["doc"] == "exhibit" else ""
        assert hash_file(CACHE / (r["accession"] + suffix)) == r["sha256"]
    seen = set()
    for s, cik in ISSUERS.items():
        issuer = json.loads((CACHE / f"{s}.sub").read_bytes())
        facts = json.loads((CACHE / f"{s}.facts").read_bytes())
        assert int(issuer["cik"]) == int(facts["cik"]) == int(cik)
        recent = issuer["filings"]["recent"]
        for part in issuer["filings"]["files"]:
            if part["filingTo"] >= "2021-07-01":
                other = json.loads((CACHE / part["name"]).read_bytes())
                for k in (
                    "filingDate",
                    "accessionNumber",
                    "form",
                    "items",
                    "acceptanceDateTime",
                    "reportDate",
                ):
                    recent[k].extend(other[k])
        assert min(recent["filingDate"]) < "2021-07-01"
        for i, filed in enumerate(recent["filingDate"]):
            acc = recent["accessionNumber"][i]
            form = recent["form"][i]
            items = set(recent["items"][i].split(","))
            if (
                form in ("10-Q", "10-K")
                and "2021-07-01" <= filed <= "2026-10-31"
                and recent["reportDate"][i] <= "2026-06-30"
            ):
                assert acc in periodic
            elif form in ("8-K", "8-K/A") and "2022-07-01" <= filed <= "2026-09-30":
                if "2.02" in items and acc != EXTRA:
                    assert (
                        acc in filings
                        and filings[acc]["filed"] == releases[acc]["released"]
                    )
                elif acc == EXTRA:
                    assert acc in filings and acc not in releases
                elif "7.01" in items:
                    assert acc in updates
                else:
                    continue
            else:
                continue
            seen.add(acc)
            row = all_rows[acc]
            assert row["accepted_utc"] == recent["acceptanceDateTime"][i]
            assert (
                row["event"] == recent["reportDate"][i]
                and row["form"] == form
                and row["filed"] == filed
            )
            assert row["symbol"] == s and row["cik"] == cik
        for r in source_records("facts"):
            if r["symbol"] != s:
                continue
            found = {
                item["val"]
                for item in facts["facts"]["us-gaap"][r["tag"]]["units"]["USD"]
                if all(
                    item[k] == r[k] for k in ("form", "filed", "accn", "start", "end")
                )
            }
            assert found == {int(r["val"])}
    assert seen == all_rows.keys()
    for r in source_records("exhibits"):
        prefix = CACHE / (r["symbol"] + r["filed"])
        assert hash_file(prefix.with_suffix(".8k")) == r["cover_sha256"]
        assert hash_file(prefix.with_suffix(".ex")) == r["sha256"]
        assert r["url"].split("/")[-1] in prefix.with_suffix(".8k").read_text()
        assert re.search(r"Item\s*2\.02", words(prefix.with_suffix(".8k")), re.I)
        if r["accession"] == EXTRA:
            assert "higher end of the guidance" in words(prefix.with_suffix(".8k"))
        else:
            exhibit(prefix.with_suffix(".ex"), releases[r["accession"]])
    raw, inline = source_records("facts"), source_records("inline")
    for a, b in zip(raw, inline, strict=True):
        assert a.items() <= b.items()
        inline_data(b)
    print(
        "Archived releases",
        len(filings),
        "periodic reports",
        len(periodic),
        "inline amounts",
        len(raw),
    )


EXTRA = "0001552781-24-000014"


def exhibit(file, release):
    t = words(file)
    symbol = release["symbol"]
    stamp = ISO(release["released"])
    assert re.search(
        rf"(?:{stamp:%b}\.?|{stamp:%B}) 0?{stamp.day}, {stamp.year}", t[:2800], re.I
    )
    quarter = ISO(release["quarter_end"])
    amounts = [f"{int(release[k]) // 10**6:,}" for k in ("sales_usd", "prior_usd")]
    years = [str(quarter.year), str(quarter.year - 1)]
    if symbol == "AMZN":
        amounts.reverse()
        years.reverse()
    statements = re.findall(
        r"consolidated statements? of (?:income|operations).{1,500}", t, re.I
    )
    (statement,) = [s for s in statements if "three months ended" in s.lower()]
    assert "in millions" in statement.lower() and " ".join(years) in statement
    assert f"{quarter:%B} {quarter.day}," in statement
    assert re.search(
        r"(?:total net sales|(?:net )?revenues?) "
        + amounts[0]
        + " "
        + amounts[1]
        + r"\b",
        statement.replace("$ ", ""),
        re.I,
    ), file
    if not release["target"]:
        return
    q, y = int(release["target"][-1]), release["target"][:4]
    ordinal = ("first", "second", "third", "fourth")[q - 1]
    guide = {
        "META": rf"{ordinal} quarter {y} total revenue .{{1,60}}?\$([\d.]+)-([\d.]+) billion",
        "AMZN": rf"{ordinal} quarter {y} guidance .{{1,80}}?\$([\d.]+) billion and \$([\d.]+) billion",
        "EBAY": rf"in billions.{{1,80}}?Q{q} {y} guidance .{{0,50}}?Revenue \$([\d.]+) - \$([\d.]+)",
    }[symbol]
    (pair,) = re.findall(guide, t, re.I)
    assert [D(x) * 10**9 for x in pair] == [
        D(release[k]) for k in ("low_usd", "high_usd")
    ]


def updates():
    filings = indexed("inputs/updates")
    filings[EXTRA] = indexed("inputs/filings")[EXTRA]
    summary = indexed("updates")
    assert (
        len(filings) == 19
        and filings.keys() == indexed("inputs/review").keys() == summary.keys()
    )
    cases = indexed("cases")
    for acc, f in filings.items():
        row = summary[acc]
        assert row["replacement"] == "False" and row["source"] == f["cover"]
        (case,) = [
            c
            for c in cases.values()
            if c["symbol"] == f["symbol"] and c["issued"] < f["filed"] < c["announced"]
        ]
        assert (row["issued"], row["end"], row["filed"]) == (
            case["issued"],
            case["end"],
            f["filed"],
        )
        for field, date_key in (
            ("days_to_end", "end"),
            ("days_to_result", "announced"),
        ):
            assert int(row[field]) == (ISO(case[date_key]) - ISO(f["filed"])).days
    prices = {"AMZN": (140000, 148000, 155200), "META": (36500, 39000, 38290)}
    for r in records(EVENTS / "news.csv"):
        if r["symbol"] == "EBAY":
            assert r["accession"] == EXTRA and not r["quoted_m"]
            continue
        call = indexed("predictions")[r["accession"]]
        case = cases[r["accession"]]
        low, high, price = prices.pop(r["symbol"])
        assert (D(call["low_m"]), D(call["high_m"]), D(r["quoted_m"])) == (
            low,
            high,
            price,
        )
        actual, raw = D(case["actual_m"]), D(call["raw_m"])
        same(r["quoted_minus_midpoint_pct"], 100 * (price - raw) / raw)
        for prefix, x in (("midpoint", raw), ("quoted", price)):
            same(r[prefix + "_ape_pct"], 100 * abs(x - actual) / actual)
    assert not prices
    clean = [
        r
        for r in cases.values()
        if r["phase"] == "final"
        and (r["symbol"] != "EBAY" or r["issued"] > "2024-10-30")
    ]
    assert len(clean) == 22
    print("Sensitivity excluding eBay FX qualification and lagged effects")
    for symbol in ["all", "EBAY"]:
        chosen = [r for r in clean if r["symbol"] == symbol or symbol == "all"]
        print(
            symbol,
            len(chosen),
            [
                mean(abs(float(r[k + "_error_pct"])) for r in chosen)
                for k in ("raw", "adjusted")
            ],
        )


if __name__ == "__main__":
    initial, frozen, evaluated = [
        stamp(EVENTS, s) for s in ("method", "predictions", "results")
    ]
    assert initial < frozen < evaluated
    for entry in [
        *source_records("sources"),
        *source_records("exhibits"),
        *source_records("originals"),
    ]:
        for col in ("utc", "cover_utc"):
            if col in entry:
                assert initial < datetime.fromisoformat(entry[col]) < frozen
    replay()
    updates()
    if "--sources" in sys.argv:
        source_check()
