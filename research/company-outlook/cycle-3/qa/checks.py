"""Independent checks of the same-day ledger, synthetic statements and quarterly study."""

import csv
import html
import json
import re
import sys
from collections import Counter, defaultdict
from datetime import date, datetime
from decimal import Decimal as D
from hashlib import sha256
from pathlib import Path
from statistics import mean, median

ROOT = Path(__file__).resolve().parents[1]
PRIOR = ROOT.parent / "cycle-2"
EVENTS = ROOT / "events"
TEMP = ROOT.parents[2] / ".runtime"
DAY = date.fromisoformat


def records(path):
    with path.open(encoding="utf8", newline="") as f:
        return list(csv.DictReader(f))


def hash_file(path):
    return sha256(path.read_bytes()).hexdigest()


def verify(path):
    for line in path.read_text().splitlines():
        digest, name = line.split()
        assert hash_file(path.parent / name) == digest, name


def same(a, b, tolerance="0.000000051"):
    assert abs(D(str(a)) - D(str(b))) < D(tolerance), (a, b)


def ledger():
    verify(ROOT / "protocol.sha256")
    when, sig, path = (ROOT / "method.utc").read_text().split()
    assert hash_file(ROOT / path) == sig
    verify(PRIOR / "forward.sha256")
    receipt = json.loads((PRIOR / "forward-record.json").read_text())
    assert receipt["validation_credit"] == 0
    assert hash_file(PRIOR / "forward.py") == receipt["script_sha256"]
    assert hash_file(PRIOR / "forward.sha256") == receipt["forecast_sha256"]
    assert receipt["recorded_utc"] < when and receipt["recorded_utc"].startswith("2026-12-12")
    assert receipt["model"] == "report-outlook-v6" and receipt["outcome"] == "peer-revenue-margin-v1"
    calls = records(PRIOR / "forward-predictions.csv")
    ids = {x["cik"]: x for x in calls}
    pending = records(PRIOR / "forward-initial-check.csv")
    assert len(calls) == len(ids) == receipt["pending"] == len(pending) == 95
    assert set(ids) == {r["cik"] for r in pending}
    assert all(not r["actual"] and not r["outcome"] and r["status"].startswith("pending_") for r in pending)
    for row in calls:
        peers = row["peers"].split()
        assert len(peers) == len(set(peers)) in (2, 3)
        assert row["cik"] not in peers and all(ids[p]["sic"] == row["sic"] for p in peers)

        def parse(key):
            return datetime.strptime(row[key], "%d/%m/%Y").date()

        assert parse("fiscal") < parse("filed") <= parse("as_of") == DAY("2026-12-12")
        assert (parse("deadline") - parse("as_of")).days == 450
        assert row["margin"] in ("neutral", row["v6"]) and row["cash"] in ("neutral", row["v6"])
    print("Original ledger verified, all 95 pending")


def controls():
    verify(ROOT / "controls.sha256")
    inputs, results = (records(ROOT / f"{name}.csv") for name in ["simulations", "simulation-results"])
    seen = set()
    totals = Counter()
    for i, (r, v) in enumerate(zip(inputs, results, strict=True), 1):
        sales, profit, ops, capex, debt, assets, liab = raw = tuple(
            D(r[k]) for k in ("sales", "income", "ocf", "capex", "debt", "assets", "liabilities")
        )
        seen.add(raw)
        margin = 100 * profit / sales
        fcf = ops - abs(capex)
        deltas = [
            (sales / 10000 - 1) * 100,
            (profit / 1000 - 1) * 100,
            margin - 10,
            100 * fcf / sales - 10,
            30 - 100 * debt / sales,
            assets / liab - D("1.2"),
            margin - 10,
        ]
        weights, spans = (12, 10, 10, 5, 2, 1, 5), (20, 30, 20, 15, 30, D(".8"), 5)
        score = sum(
            round(w * max(0, min(D(2), 1 + d / s)) / D(2), 1) for w, s, d in zip(weights, spans, deltas)
        )
        score = round(100 * score / 45, 1)
        call = "negative" if score < 35 else "positive" if score >= 65 else "neutral"
        sign = {"positive": 1, "neutral": 0, "negative": -1}[call]
        expected = dict(
            score=str(score),
            v6=call,
            margin=call if sign * deltas[2] > D(".5") else "neutral",
            cash=call if sign * deltas[3] > 0 else "neutral",
            current_debt="neutral" if sign == 1 and fcf < 1000 else call,
        )
        assert int(v["case"]) == i and v["passed"] == "True"
        assert all(v[k] == r["expected_" + k] == val for k, val in expected.items()), (i, expected, v)
        totals[call] += 1
    assert len(seen) == len(inputs) == 1575
    print("Distinct synthetic statements", len(seen), dict(totals))


def exhibits():
    cache = TEMP / "f011-cycle3-events"
    filings = records(EVENTS / "inputs/filings.csv")
    raw = records(EVENTS / "inputs/exhibits.csv")
    assert len(raw) == len({r["accession"] for r in raw}) == 89
    releases = {r["accession"]: r for r in records(EVENTS / "inputs/releases.csv")}
    for symbol in {r["symbol"] for r in filings}:
        filing_history = json.loads((cache / (symbol + ".sub")).read_bytes())["filings"]
        subs = [filing_history["recent"]] + [
            json.loads((cache / s["name"]).read_bytes())
            for s in filing_history["files"]
            if s["filingTo"] >= "2022-01-01" and s["filingFrom"] <= "2026-03-31"
        ]
        scheduled = {
            a
            for sub in subs
            for a, day, kind, item in zip(
                sub["accessionNumber"], sub["filingDate"], sub["form"], sub["items"]
            )
            if "2022-01-01" <= day <= "2026-03-31" and kind == "8-K" and "2.02" in item
        }
        assert scheduled == {r["accession"] for r in filings if r["symbol"] == symbol}
        assert len(scheduled) == 17
    for r in raw:
        stem = cache / (r["symbol"] + r["filed"])
        assert hash_file(stem.with_suffix(".8k")) == r["cover_hash"]
        doc = stem.with_suffix(".ex")
        assert hash_file(doc) == r["sha256"]
        t = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", doc.read_text())).split())
        if r["accession"] not in releases:
            continue
        issue = releases[r["accession"]]
        assert issue["released"] == r["filed"] and issue["symbol"] == r["symbol"]
        for key in ("sales", "comparable_prior"):
            assert f"{int(issue[key]):,}" in t
        if not issue["next_low_m"]:
            continue
        values = list(re.finditer(r"\$\s*(\d+\.\d+)", t))
        pairs = [
            (D(a[1]) * 1000, D(b[1]) * 1000) for a, b in zip(values, values[1:]) if b.start() - a.start() < 32
        ]
        assert (D(issue["next_low_m"]), D(issue["next_high_m"])) in pairs, (stem, issue)
    print("Original exhibits, ranges, scheduled announcements and filing hashes verified")


def events():
    for name in ("predictions", "revisions"):
        verify(EVENTS / f"{name}.sha256")
    releases = records(EVENTS / "inputs/releases.csv")
    facts = records(EVENTS / "inputs/facts.csv")
    outcomes = {r["release"]: r for r in records(EVENTS / "cases.csv")}
    calls = {r["accession"]: r for r in records(EVENTS / "predictions.csv")}
    assert len(calls) == len(outcomes) == 80

    def unit(x, field="sales"):
        return D(x[field]) / (1000 if x["usd_unit"] == "thousands" else 1)

    def direction(val, ref):
        return "up" if 100 * val > 101 * ref else "down" if 100 * val < 99 * ref else "flat"

    errors = defaultdict(list)
    for symbol in ("ABNB", "JBL", "LULU", "CRM", "ACN"):
        timeline = sorted((r for r in releases if r["symbol"] == symbol), key=lambda r: r["released"])
        assert len(timeline) == 17
        past = []
        for left, right in zip(timeline, timeline[1:]):
            day = left["released"]
            p, o = calls[left["accession"]], outcomes[right["accession"]]
            assert (
                day
                == p["issued"]
                == o["issued"]
                < o["end"]
                < right["released"]
                == o["announced"]
                <= "2026-03-31"
            )
            assert p["split"] == o["split"] == ("early" if day < "2024-01-01" else "final")
            assert p["year_filed"] < day
            by_end = [
                f
                for f in facts
                if f["symbol"] == symbol
                and f["filed"] < day
                and 350 <= (DAY(o["end"]) - DAY(f["end"])).days <= 380
                and 0 <= (DAY(f["filed"]) - DAY(f["end"])).days <= 90
            ]

            def span(f):
                return (DAY(f["end"]) - DAY(f["start"])).days + 1

            quarter = [f for f in by_end if 75 <= span(f) <= 105]
            if quarter:
                (source,) = quarter
                year = D(source["val"]) / 1000000
            else:
                (source,) = (f for f in by_end if 335 <= span(f) <= 395)
                (prior,) = (
                    f
                    for f in facts
                    if f["symbol"] == symbol
                    and f["start"] == source["start"]
                    and f["filed"] < source["filed"]
                    and 250 <= span(f) <= 300
                )
                year = (D(source["val"]) - D(prior["val"])) / 1000000
                assert prior["accn"] == p["subtract_9m"]
            assert source["accn"] == p["year_report"] and source["filed"] == p["year_filed"]
            lo, hi = D(left["next_low_m"]), D(left["next_high_m"])
            amount = unit(right)
            assert amount == D(o["actual_m"]) and direction(amount, year) == o["actual_direction"]
            assert o["position"] == ("above" if amount > hi else "below" if amount < lo else "inside")
            models = dict(
                last=unit(left),
                year=year,
                growth=year * unit(left) / unit(left, "comparable_prior"),
                raw=(lo + hi) / 2,
            )
            settled = [value for stamp, value in past if stamp < day]
            assert len(settled) == int(p["prior_settled"])
            if p["split"] == "final":
                assert len(settled) >= 2
                models["corrected"] = models["raw"] / median(settled)
            else:
                assert not p["corrected_m"]
            for key, point in models.items():
                e = 100 * (point - amount) / amount
                same(point, p[key + "_m"])
                same(e, o[key + "_error_pct"])
                assert direction(point, year) == o[key + "_direction"]
                for group in (
                    "all",
                    symbol,
                    day[:4],
                    *["without " + s for s in ("ABNB", "JBL", "LULU", "CRM", "ACN") if s != symbol],
                ):
                    errors[p["split"], group, key].append(
                        (e, direction(amount, year), direction(point, year))
                    )
            past.append((right["released"], models["raw"] / amount))
    by_event = {(r["symbol"], r["issued"]): r for r in outcomes.values()}
    assert len(by_event) == len(outcomes)
    for revision, result in zip(
        records(EVENTS / "revisions.csv"), records(EVENTS / "update-results.csv"), strict=True
    ):
        source = by_event[revision["symbol"], revision["issued"]]
        assert revision["issued"] < revision["update"] == result["update"] < source["end"]
        assert int(result["days_left"]) == (DAY(source["end"]) - DAY(revision["update"])).days
        same(result["original_error"], source["raw_error_pct"])
        if revision["low_m"]:
            new = (D(revision["low_m"]) + D(revision["high_m"])) / 2
            same(result["revised_m"], new)
            same(result["revised_error"], 100 * (new / D(source["actual_m"]) - 1))
        else:
            assert not result["revised_m"] and not result["revised_error"]
    summary = records(EVENTS / "summary.csv")
    assert len(errors) == len(summary)
    mape = {}
    for s in summary:
        k = s["phase"], s["group"], s["model"]
        mat = Counter((a, p) for _, a, p in errors[k])
        assert int(s["n"]) == sum(mat.values())
        for (a, p), total in mat.items():
            assert total == int(s[a + "_pred_" + p])
        same(mean(e for e, _, _ in errors[k]), s["signed"])
        mape[k] = mean(abs(e) for e, _, _ in errors[k])
        same(mape[k], s["mape"])
        assert sum(n for (a, p), n in mat.items() if a == p) == int(s["direction_hits"])
        assert mat["up", "down"] + mat["down", "up"] == int(s["reversals"])
    gains = {}
    for s in ("all", "ABNB", "JBL", "LULU", "CRM", "ACN"):
        last, year, growth, raw, corrected = [
            mape["final", s, k] for k in ("last", "year", "growth", "raw", "corrected")
        ]
        gains[s] = (min(last, year, growth) - raw, raw - corrected)
    for i, row in enumerate(records(EVENTS / "limits.csv")):
        improvement = gains["all"][i]
        wins = sum(g[i] > 0 for k, g in gains.items() if k != "all")
        same(improvement, row["gain_pp"])
        assert wins == int(row["issuers"])
        assert row["passes"] == str(improvement >= [1, D(".5")][i] and wins >= [4, 5][i])
        print(
            row["model"],
            "MAPE improvement (pp)",
            round(improvement, 6),
            "issuers",
            wins,
            "pass",
            row["passes"],
        )


if __name__ == "__main__":
    ledger()
    controls()
    events()
    if "--archives" in sys.argv:
        exhibits()
