"""Remeasure the four known next-quarter sales panels. No data from forthcoming calls."""

import sys
from datetime import date
from decimal import Decimal as D
from itertools import pairwise
from statistics import mean, median

from checks import BASE, RUNTIME, close, digest, records, save

SCALE = D(10) ** 6
ARCHIVES = "--sources" in sys.argv


def gap(a, b):
    return (date.fromisoformat(b) - date.fromisoformat(a)).days


def direction(x, prior):
    return "up" if 100 * x > 101 * prior else "down" if 100 * x < 99 * prior else "flat"


def panel(n):
    path = BASE / f"cycle-{n}" / "events"
    cache = RUNTIME / f"f011-cycle{n}-events"

    def inputs(file):
        return records(path / "inputs" / file) + (
            records(path / ("closing-" + file)) if (path / ("closing-" + file)).is_file() else []
        )

    releases = inputs("releases.csv") + (records(path / "settlements.csv") if n in (6, 7) else [])
    originals = {x["accession"]: x for x in inputs("exhibits.csv")}
    reports = {x["accession"]: x for x in inputs("periodic.csv")}
    facts = inputs("facts.csv")
    if ARCHIVES:
        for x in inputs("sources.csv"):
            if "/companyfacts/" in x["url"]:
                assert digest(cache / (x["symbol"] + ".facts")) == x["sha256"]
        if n != 4:
            for x in inputs("originals.csv"):
                if x["doc"] in ("10-K", "10-Q"):
                    assert digest(cache / x["accession"]) == x["sha256"]
    if n != 4:
        assert {(x["accn"], x["tag"], x["start"], x["end"], x["val"]) for x in facts} == {
            (x["accn"], x["tag"], x["start"], x["end"], x["original_usd"]) for x in inputs("inline.csv")
        }
    out = {}
    for x in facts:
        r = reports[x["accn"]]
        assert x["cik"] == r["cik"] and r["form"] == x["form"] and r["filed"] == x["filed"]
        assert r["event"] == x["end"] and int(x["val"]) > 0
        assert x["tag"] in (
            "Revenues",
            "RevenueFromContractWithCustomerExcludingAssessedTax",
            "SalesRevenueNet",
        )
        span = gap(x["start"], x["end"]) + 1
        if 75 <= span <= 105:
            out[x["cik"], x["end"]] = (D(x["val"]), x["filed"], r["cover"], "")
    for x in facts:
        key = x["cik"], x["end"]
        if x["form"] != "10-K" or key in out or x["end"] < "2021-01-01":
            continue
        assert 335 <= gap(x["start"], x["end"]) + 1 <= 395
        (nine,) = [
            q
            for q in facts
            if q["cik"] == x["cik"]
            and q["tag"] == x["tag"]
            and q["form"] == "10-Q"
            and q["start"] == x["start"]
            and 75 <= gap(q["end"], x["end"]) <= 105
            and q["filed"] < x["filed"]
        ]
        out[key] = (
            D(x["val"]) - D(nine["val"]),
            x["filed"],
            reports[x["accn"]]["cover"],
            reports[nine["accn"]]["cover"],
        )
    sealed = {x["accession"]: x for x in records(path / "predictions.csv")}
    cases = {x["accession"]: x for x in records(path / "cases.csv")}
    events = {x["accession"]: x for x in records(path / "reconciliation.csv")}
    assert len(sealed) == len(cases) == 48 and len(events) == len(releases) == 51
    symbols = sorted({x["symbol"] for x in releases})
    assert len(symbols) == 3
    calls = []
    for s in symbols:
        seq = sorted((x for x in releases if x["symbol"] == s), key=lambda x: x["released"])
        assert len(seq) == 17
        for e in seq:
            source = originals[e["accession"]]
            rec = events[e["accession"]]
            assert e["symbol"] == source["symbol"] and e["released"] == rec["released"]
            assert out[e["cik"], rec["end"]][0] == D(e["sales_usd"])
            if ARCHIVES:
                ex = cache / (s + e["released"] + ".ex")
                assert digest(ex) == source["sha256"]
        for a, b in pairwise(seq):
            k = a["accession"]
            p, c = sealed[k], cases[k]
            issue, result = a["released"], b["released"]
            assert a["cik"] == b["cik"] and issue == p["issued"] == c["issued"]
            assert c["announced"] == result and b["accession"] == c["release"]
            end = events[b["accession"]]["end"]
            assert issue < end < result
            low, high = D(a["low_usd"]), D(a["high_usd"])
            assert 0 < low <= high
            mid = (low + high) / 2
            actual, filed, report, deduct = out[b["cik"], end]
            assert actual > 0 and D(c["actual_m"]) == actual / SCALE
            history = sorted(
                (stamp, sales)
                for (cik, stamp), (sales, dt, _, _) in out.items()
                if cik == a["cik"] and dt < issue
            )
            older, year = history[-3]
            assert 350 <= gap(older, end) <= 380
            last, prior = D(a["sales_usd"]), D(a["prior_usd"])
            growth = year * last / prior
            for name, value in [("raw", mid), ("growth", growth), ("year", year), ("last", last)]:
                close(p[name + "_m"], value / SCALE)
            ambiguous = s == "EBAY" and issue <= "2023-07-26"
            calls.append(
                {
                    "cycle": n,
                    "symbol": s,
                    "cik": a["cik"],
                    "issue": issue,
                    "result": result,
                    "end": end,
                    "phase": p["phase"],
                    "nominal": not ambiguous,
                    "low": low,
                    "high": high,
                    "raw": mid,
                    "last": last,
                    "year": year,
                    "growth": growth,
                    "actual": actual,
                    "prior": prior,
                    "original": originals[k]["url"],
                    "announced": originals[b["accession"]]["url"],
                    "filed": filed,
                    "report": report,
                    "deduct": deduct,
                    "reference": p,
                }
            )
    checks = []
    for row in calls:
        if row["phase"] != "final":
            continue
        s, issue = row["symbol"], row["issue"]
        pool = []
        for company in symbols:
            prior = [e for e in calls if e["symbol"] == company and e["result"] < issue and e["nominal"]][-4:]
            if company == s:
                own = prior
            else:
                pool.extend(prior)
        if len(own) < 4:
            assert n == 6 and s == "EBAY" and issue in ("2024-07-31", "2024-10-30")
            continue
        assert row["nominal"]
        issuer = row["raw"] / median([e["raw"] / e["actual"] for e in own])
        close(issuer / SCALE, row["reference"]["adjusted_m"])
        assert [e["result"] for e in own] == row["reference"]["past_results"].split()
        donor = row["raw"] / median([e["raw"] / e["actual"] for e in pool]) if len(pool) == 8 else None
        values = {k: row[k] for k in ("raw", "last", "year", "growth")}
        values.update(issuer=issuer, donor=donor)
        actual = row["actual"]
        temp = {k: row[k] for k in ("cycle", "symbol", "cik", "issue", "result", "end", "filed")}
        temp.update(
            actual_m=actual / SCALE,
            low_m=row["low"] / SCALE,
            high_m=row["high"] / SCALE,
            actual_direction=direction(actual, row["year"]),
            latest_growth_pct=100 * (row["last"] / row["prior"] - 1),
            outside=not row["low"] <= issuer <= row["high"],
            own_results=" ".join(e["result"] for e in own),
            other_results=" ".join(e["symbol"] + "@" + e["result"] for e in pool),
        )
        for name, x in values.items():
            temp[name + "_m"] = x / SCALE if x else ""
            temp[name + "_direction"] = direction(x, row["year"]) if x else ""
            temp[name + "_ape"] = 100 * abs(x - actual) / actual if x else ""
        temp.update({k: row[k] for k in ("original", "announced", "report", "deduct")})
        checks.append(temp)
    assert len(checks) == (22 if n == 6 else 24)
    return checks


def measure(rows):
    for n in (4, 5, 6, 7):
        current = [r for r in rows if r["cycle"] == n]
        subsets = {
            "paired": current,
            "donors_available": [r for r in current if r["donor_m"]],
            "outside_range": [r for r in current if r["outside"]],
            "inside_range": [r for r in current if not r["outside"]],
            "latest_increase": [r for r in current if r["latest_growth_pct"] > 0],
            "latest_flat_or_decline": [r for r in current if r["latest_growth_pct"] <= 0],
        }
        for s in sorted({r["symbol"] for r in current}):
            subsets[s] = [r for r in current if r["symbol"] == s]
        for key, subset in subsets.items():
            for model in ("raw", "issuer", "donor", "growth", "last", "year"):
                m = [r for r in subset if r[model + "_m"]]
                if not m:
                    continue
                errors = [r[model + "_ape"] for r in m]
                against = [r["raw_ape"] - r[model + "_ape"] for r in m]
                results = [(r["actual_direction"], r[model + "_direction"]) for r in m]
                yield {
                    "cycle": n,
                    "subset": key,
                    "model": model,
                    "n": len(m),
                    "mape": mean(errors),
                    "gain_pp_vs_raw": mean(against),
                    "wins": sum(d > 0 for d in against),
                    "losses": sum(d < 0 for d in against),
                    "direction_hits": sum(t == x for t, x in results),
                    "reversals": sum({t, x} == {"up", "down"} for t, x in results),
                }


if __name__ == "__main__":
    cases = [r for n in (4, 5, 6, 7) for r in panel(n)]
    save("guidance-cases.csv", cases)
    save("guidance-summary.csv", measure(cases))
    print("Reconciled four known panels of 48. Verified", len(cases), "paired final results.")
