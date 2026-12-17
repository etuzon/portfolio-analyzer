"""Recompute the rolling chip guidance comparison without importing its study code."""

from collections import Counter
from datetime import date, datetime, timedelta
from decimal import Decimal as D
from itertools import product
import json
import re
from statistics import mean, median
import sys

from contracts import HERE, TEMP, CHIP, records, stamp, hash_file, same
import quarterly as prior_qa

E = HERE / "events"
ARCHIVE = TEMP / "f011-cycle7-events"
ISSUERS = {"MCHP": "0000827054", "ON": "0001097864", "TXN": "0000097476"}
ISO = date.fromisoformat
M = D(1_000_000)
DIR = ("down", "flat", "up")


def table(name):
    return records(E / (name + ".csv"))


def index(name):
    rows = table(name)
    result = {r["accession"]: r for r in rows}
    assert len(rows) == len(result)
    return result


def full(name):
    before, after = table("inputs/" + name), table("closing-" + name)
    if name != "originals":
        assert all(r["filed"] <= "2025-12-31" for r in before)
        assert all("2025-12-31" < r["filed"] <= "2026-04-30" for r in after)
    return before + after


def samples():
    first, start, end = (stamp(E, k) for k in ["method", "predictions", "results"])
    assert first < start < end
    for n in range(2, 7):
        old = records(E.parents[1] / f"cycle-{n}/events/cases.csv")
        assert set(ISSUERS).isdisjoint(r["symbol"] for r in old)
    assert set(ISSUERS.values()) == CHIP
    for key in ["sources", "exhibits", "originals", "investor-relations"]:
        for row in table("inputs/" + key):
            assert first < datetime.fromisoformat(row["utc"]) < start
    # Treat the archived 2026 filings as known to the collector. The forecast inputs
    # deliberately end in December 2025, and some results later enter prior errors.
    return index("inputs/releases") | index("settlements")


def originals(releases):
    prior_qa.CACHE = ARCHIVE
    forms = {r["accession"]: r for r in full("periodic")}
    covers = index("inputs/filings") | index("inputs/updates")
    assert len(covers) == len(index("inputs/review")) + len(releases)
    assert set(covers) == releases.keys() | index("inputs/review").keys()
    for r in table("inputs/sources"):
        suffix = ".sub" if "submissions" in r["url"] else ".facts"
        assert hash_file(ARCHIVE / (r["symbol"] + suffix)) == r["sha256"]
    for r in full("originals"):
        suffix = "-" + r["url"].split("/")[-1] if r["doc"] == "exhibit" else ""
        assert hash_file(ARCHIVE / (r["accession"] + suffix)) == r["sha256"]
    matched = set()
    for symbol, cik in ISSUERS.items():
        submissions, facts = [
            json.loads((ARCHIVE / (symbol + f)).read_bytes()) for f in [".sub", ".facts"]
        ]
        assert int(submissions["cik"]) == int(cik) == int(facts["cik"])
        recent = submissions["filings"]["recent"]
        assert min(recent["filingDate"]) < "2020-06-01"
        for i, day in enumerate(recent["filingDate"]):
            form = recent["form"][i]
            acc = recent["accessionNumber"][i]
            if (
                form in ["10-K", "10-Q"]
                and "2020-06-01" <= day <= "2026-04-30"
                and recent["reportDate"][i] <= "2025-12-31"
            ):
                meta = forms[acc]
            elif (
                form in ["8-K", "8-K/A"]
                and "2022-01-01" <= day <= "2026-03-31"
                and set(recent["items"][i].split(",")) & {"7.01", "2.02"}
            ):
                meta = covers[acc]
            else:
                continue
            assert meta["symbol"] == symbol and meta["cik"] == cik
            assert meta["filed"] == day and meta["event"] == recent["reportDate"][i]
            assert meta["accepted_utc"] == recent["acceptanceDateTime"][i]
            matched.add(acc)
        for r in full("inline"):
            if r["symbol"] != symbol:
                continue
            values = facts["facts"]["us-gaap"][r["tag"]]["units"]["USD"]
            assert any(
                all(str(v.get(k)) == r[k] for k in ("accn", "filed", "start", "end", "form", "val"))
                for v in values
            )
            prior_qa.inline_data(r)
    assert matched == covers.keys() | forms.keys()
    assert {tuple(r.items()) for r in full("facts")} == {
        tuple((k, v) for k, v in r.items() if k not in ("original_usd", "context", "scale"))
        for r in full("inline")
    }
    for r in table("inputs/exhibits"):
        acc, stem = r["accession"], r["symbol"] + r["filed"]
        source = ARCHIVE / (stem + ".ex")
        cover = ARCHIVE / (stem + ".8k")
        assert hash_file(source) == r["sha256"] and hash_file(cover) == r["cover_sha256"]
        assert r["url"].split("/")[-1] in cover.read_text()
        assert re.search(r"Item\s*2\.02", prior_qa.words(cover), re.I)
        if acc not in releases:
            assert index("inputs/review")[acc]["status"] == "preliminary"
            continue
        data = releases[acc]
        assert data["released"] == r["filed"] == covers[acc]["filed"]
        text = prior_qa.words(source).lower().replace(",", "")
        matches = re.findall(
            r"consolidated statements of (?:income|operations).{0,325}?(?:net sales|revenue) ((?:\$ [0-9.]+ )+)",
            text,
        )
        (money,) = matches
        amounts = [D(x) * M for x in money.split() if x != "$"]
        assert amounts[0] == D(data["sales_usd"]) and amounts[2 if r["symbol"] == "ON" else 1] == D(
            data["prior_usd"]
        )
        if data["target"]:
            marker = {
                "ON": "total onsemi gaap",
                "MCHP": "consolidated guidance net sales",
                "TXN": "outlook is for revenue",
            }[r["symbol"]]
            region = text[text.index(marker) :][:175]
            (lo, unit, hi, scale) = re.search(
                r"\$([\d.]+) ?(million|billion)? to \$([\d.]+) (million|billion)", region
            ).groups()
            assert D(lo) * M * (1000 if (unit or scale) == "billion" else 1) == D(data["low_usd"])
            assert D(hi) * M * (1000 if scale == "billion" else 1) == D(data["high_usd"])
    print(
        len(matched), "SEC filings", len(full("inline")), "USD facts", len(releases), "earnings exhibits"
    )


def periods():
    out, rows = {}, full("facts")
    for r in rows:
        s, end, start = r["symbol"], r["end"], ISO(r["start"])
        value = D(r["val"]) / M
        days = (ISO(end) - start).days + 1
        if days < 75 or 105 < days < 335:
            continue
        minus = ""
        if days > 105:
            assert 335 <= days <= 395 and r["form"] == "10-K"
            candidates = [
                t
                for t in rows
                if t["symbol"] == s
                and t["tag"] == r["tag"]
                and t["start"] == r["start"]
                and t["form"] == "10-Q"
                and 75 <= (ISO(end) - ISO(t["end"])).days <= 105
            ]
            (nine,) = candidates
            value -= D(nine["val"]) / M
            start = ISO(nine["end"]) + timedelta(days=1)
            minus = nine["accn"]
        assert value > 0 and 75 <= 1 + (ISO(end) - start).days <= 105
        key = (s, end)
        if key in out:
            assert value == out[key][0]
            if minus:
                continue
        out[key] = (value, start, r["filed"], r["accn"], minus)
    return out


def direction(amount, prior):
    return "up" if 100 * amount > 101 * prior else "down" if 100 * amount < 99 * prior else "flat"


def replay(releases):
    assert len(releases) == 51
    filed = periods()
    calls, cases = index("predictions"), index("cases")
    assert calls.keys() == cases.keys() and len(calls) == 48
    errors = {}
    for ticker, cik in ISSUERS.items():
        rows = sorted(
            [r for r in releases.values() if r["symbol"] == ticker], key=lambda r: r["released"]
        )
        assert len(rows) == 17
        for r in rows:
            assert r["cik"] == cik
            current = r["quarter_end"]
            old = r["prior_end"]
            assert 350 <= (ISO(current) - ISO(old)).days <= 380
            assert D(r["sales_usd"]) == filed[ticker, current][0] * M
            assert D(r["prior_usd"]) == filed[ticker, old][0] * M
            assert current < r["released"] <= filed[ticker, current][2] <= "2026-04-30"
            assert r["released"] <= "2026-03-31"
        history = []
        for r, next_ in zip(rows, rows[1:]):
            a = r["accession"]
            c, g = calls[a], cases[a]
            issued = r["released"]
            phase = "early" if issued < "2024" else "final"
            assert g["phase"] == c["phase"] == phase and g["issued"] == c["issued"] == issued
            assert g["announced"] == next_["released"] and g["release"] == next_["accession"]
            end = next_["quarter_end"]
            actual, start, stamp_, report, _ = filed[ticker, end]
            assert start == ISO(r["quarter_end"]) + timedelta(days=1)
            assert start <= ISO(issued) < ISO(end)
            assert g["end"] == end and D(g["actual_m"]) == actual
            year, _, prior_filed, older, subtract = filed[ticker, next_["prior_end"]]
            assert prior_filed == c["year_filed"] < issued
            assert (c["year_report"], c["deduct_9m"]) == (older, subtract)
            for k, value in {
                "days_to_end": (ISO(end) - ISO(issued)).days,
                "days_to_result": (ISO(g["announced"]) - ISO(issued)).days,
                "period_days": (ISO(end) - start).days + 1,
                "filing_lag": (ISO(stamp_) - ISO(g["announced"])).days,
            }.items():
                assert int(g[k]) == value
            low, high = (D(r[x + "_usd"]) / M for x in ("low", "high"))
            assert 0 < low <= high
            assert g["position"] == ("above" if actual > high else "below" if actual < low else "inside")
            assert g["actual_direction"] == direction(actual, year)
            last, prior = [D(r[k]) / M for k in ("sales_usd", "prior_usd")]
            midpoint = (low + high) / 2
            estimates = dict(last=last, year=year, growth=last * year / prior, raw=midpoint)
            before = [(d, v) for d, v in history if d < issued][-4:]
            assert [d for d, v in before] == c["past_results"].split()
            if phase == "final":
                assert len(before) == 4
                ratio = median(v for d, v in before)
                same(c["median_ratio"], ratio, "1e-12")
                estimates["adjusted"] = midpoint / ratio
            history.append((g["announced"], midpoint / actual))
            assert g["always_up_direction"] == "up"
            for model, value in estimates.items():
                same(c[model + "_m"], value)
                assert g[model + "_direction"] == direction(value, year)
                errors[a, model] = 100 * (value - actual) / actual
                same(g[model + "_error_pct"], errors[a, model], "1e-10")
    return cases, errors


def summaries(cases, errors):
    averages = {}
    for row in table("summary"):
        model, group, phase = (row[k] for k in ("model", "group", "phase"))
        keys = [
            k
            for k, r in cases.items()
            if r["phase"] == phase
            and (
                r["symbol"] != group.split()[-1]
                if group.startswith("without ")
                else group in {"all", r["symbol"], r["issued"][:4], r["actual_direction"]}
            )
        ]
        assert len(keys) == int(row["n"])
        confusion = Counter((cases[k]["actual_direction"], cases[k][model + "_direction"]) for k in keys)
        for a, b in product(DIR, repeat=2):
            assert int(row[a + "_as_" + b]) == confusion[a, b]
        assert int(row["direction_hits"]) == sum(confusion[a, a] for a in DIR)
        assert int(row["reversals"]) == confusion["up", "down"] + confusion["down", "up"]
        if model != "always_up":
            err = [errors[k, model] for k in keys]
            averages[phase, group, model] = mean(map(abs, err))
            same(row["signed_pct"], mean(err))
            same(row["mape_pct"], averages[phase, group, model])
            assert int(row["abs_over_1pct"]) == sum(abs(v) > 1 for v in err)
            for baseline in ("raw", "growth"):
                assert int(row["beats_" + baseline]) == sum(
                    abs(errors[k, model]) < abs(errors[k, baseline]) for k in keys
                )
    for row in table("limits"):
        model = row["model"]

        def gain(g):
            raw = averages["final", g, "raw"]
            if model == "adjusted":
                return raw - averages["final", g, "adjusted"]
            return min(averages["final", g, key] for key in ("last", "year", "growth")) - raw

        wins = sum(gain(t) > 0 for t in ISSUERS)
        assert int(row["issuer_wins"]) == wins
        same(row["gain_pp"], gain("all"))
        assert row["passes"] == str(wins == 3 and gain("all") >= (D(".5") if model == "adjusted" else 1))
        print(model, "wins", wins, "improvement in points", round(gain("all"), 6))
    print(
        "Final errors",
        [
            (g, *(round(averages["final", g, k], 5) for k in ["raw", "adjusted"]))
            for g in ("all", *ISSUERS)
        ],
    )
    print(len(cases), "forecasts", len(table("summary")), "group comparisons")


def updates(cases):
    calls = index("predictions")
    # Independent online checks in the written review supply these figures in millions.
    for r in table("news"):
        lo, hi, quoted = {"TXN": (3450, 3750, 4060), "ON": (1350, 1450, 1690)}[r["symbol"]]
        c = calls[r["accession"]]
        assert (D(c["low_m"]), D(c["high_m"]), D(r["quoted_m"])) == (lo, hi, quoted)
        actual = D(cases[r["accession"]]["actual_m"])
        same(r["quoted_ape_pct"], 100 * abs(quoted - actual) / actual)
    for r in table("revisions"):
        c = calls[r["accession"]]
        orig = D(c["raw_m"])
        revised = D(1025) if r["revision"] == "2024-12-02" else D("1057.5")
        assert r["scenario_only"] == str(r["revision"] == "2024-12-02")
        actual = D(cases[r["accession"]]["actual_m"])
        gain = 100 * (abs(orig - actual) - abs(revised - actual)) / actual
        same(r["gain_pp"], gain)
        same(r["change_pct"], 100 * (revised - orig) / orig)


def supplement(cases, errors, sources):
    assert stamp(E, "results") < stamp(E, "audit-plan") < stamp(E, "audit")
    calls = index("predictions")
    expected = {
        "near_low": D(1025),
        "at_high": D(1149),
        "new_range": D("1057.5"),
        "reaffirmed": D(2156),
        "preliminary_level": D(1185),
        "preliminary_decline_pct": D("2254.3") * D(".78"),
    }
    dated = table("index")
    assert len(dated) == len({row["key"] for row in dated}) == 273
    assert {row["key"] for row in dated if row["update"] == "1"} == {r["key"] for r in table("notices")}
    if sources:
        for r in dated + table("notices"):
            path = ARCHIVE / ("MCHP-" + ("index-" + r["page"] if "page" in r else r["key"]))
            assert hash_file(path) == r["sha256"]
            if "release" in r:
                assert r["release"] in path.read_text()
    for row in table("issuer-revisions"):
        value = expected.pop(row["kind"])
        case, call = cases[row["accession"]], calls[row["accession"]]
        actual, initial = D(case["actual_m"]), D(call["raw_m"])
        assert call["issued"] < row["update"] < case["announced"]
        assert (
            bool(row["filing_duplicate"])
            == ("preliminary" in row["kind"])
            == (row["update"] > case["end"])
        )
        same(row["change_pct"], 100 * (value - initial) / initial)
        same(row["later_ape_pct"], 100 * abs(value - actual) / actual)
        if row["kind"] == "new_range":
            assert initial == D("1045")
            cited = D("1047.5")
            same(row["hypothetical_change_pct"], 100 * (value - cited) / cited)
    assert not expected
    for r in table("direction-errors"):
        rows = [row for row in cases.values() if row["phase"] == r["phase"]]
        actual = {t["accession"] for t in rows if t["actual_direction"] == r["direction"]}
        predicted = {t["accession"] for t in rows if t[r["model"] + "_direction"] == r["direction"]}
        assert (int(r["tp"]), int(r["fp"]), int(r["fn"])) == (
            len(actual & predicted),
            len(predicted - actual),
            len(actual - predicted),
        )
    final = {k: t for k, t in cases.items() if t["phase"] == "final"}
    annual = {r["accession"] for r in full("periodic") if r["form"] == "10-K"}
    reports = index("reconciliation")
    for r in table("sensitivity") + table("attribution"):
        group = r["group"]
        keys = [
            k
            for k, t in final.items()
            if group in ("all", t["actual_direction"], t["symbol"], t["position"])
        ]
        if group == "without 10-K results":
            keys = [k for k, t in final.items() if reports[t["release"]]["report"] not in annual]
        elif group == "without rounded terminal news":
            keys = list(final.keys() - {"0000827054-25-000182"})
        elif group == "no terminal releases":
            keys = [k for k, t in final.items() if t["announced"] < "2026"]
        elif group.startswith("draw "):
            keys = [
                k
                for x in group.split()[1:]
                for k, t in final.items()
                if x in (t["issued"][:4], t["symbol"])
            ]
        elif group.startswith("omit "):
            skip = group.split()[-1]
            if "largest" in group:
                skip = (min if skip == "upside" else max)(final, key=lambda k: errors[k, "raw"])
            keys = list(final.keys() - {skip})
        elif group.endswith(" midpoint"):
            keys = [k for k in final if (errors[k, "raw"] < 0) == group.startswith("above")]
        assert len(keys) == int(r["n"])
        diffs = [abs(errors[k, "raw"]) - abs(errors[k, "adjusted"]) for k in keys]
        assert sum(d > 0 for d in diffs) == int(r["wins"])
        same(mean(diffs), r["gain_pp"])
        if "contribution_24_pp" in r:
            same(sum(diffs) / 24, r["contribution_24_pp"])
    print("273 entries checked, six notices and all reported diagnostic subsets")


if __name__ == "__main__":
    data = samples()
    grades, errors = replay(data)
    summaries(grades, errors)
    updates(grades)
    supplement(grades, errors, "--sources" in sys.argv)
    if "--sources" in sys.argv:
        originals(data)
