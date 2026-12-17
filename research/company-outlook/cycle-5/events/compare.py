"""Compare sealed earnings calls to originally announced sales. Default is a read-only replay."""

import sys
from collections import Counter
from datetime import datetime
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
from statistics import mean
from tempfile import TemporaryDirectory

from predict import check, quarters, replay, seal, span
from revisions import updates
from sources import CHECK, CIKS, END, ROOT, day, read, save

METHODS = ("last", "year", "growth", "raw", "adjusted", "always_up")
DIRECTIONS = ("up", "flat", "down")


def days(a, b):
    return (day(a) - day(b)).days


def reconciliation():
    covers = {r["accession"]: r for r in read(ROOT / "inputs/filings.csv")}
    exhibits = {r["accession"]: r for r in read(ROOT / "inputs/exhibits.csv")}
    releases = read(ROOT / "inputs/releases.csv")
    assert len(releases) == len(covers) == len(exhibits) == 51
    audit = []
    for symbol, cik in CIKS.items():
        reports = quarters(symbol, "2026-05-01")
        previous = None
        for r in (v for v in releases if v["symbol"] == symbol):
            stamp, accession = r["released"], r["accession"]
            filing = covers[accession]
            assert r["cik"] == filing["cik"] == f"{cik:010d}"
            assert exhibits[accession]["confirmed_item"] == "2.02"
            assert filing["form"] == "8-K" and filing["event"] <= stamp == filing["filed"] <= END
            assert exhibits[accession]["filed"] == stamp and exhibits[accession]["symbol"] == symbol
            (f,) = (v for v in reports if 0 < days(stamp, v["end"]) <= 75 and stamp <= v["filed"] <= CHECK)
            (old,) = (v for v in reports if 350 <= days(f["end"], v["end"]) <= 380)
            assert (f["end"], old["end"]) == (r["quarter_end"], r["prior_end"])
            assert f["usd"] == int(r["sales_usd"]) and old["usd"] == int(r["prior_usd"])
            assert not previous or days(f["start"], previous) == 1
            previous = f["end"]
            audit.append(
                dict(
                    symbol=symbol,
                    released=stamp,
                    accession=accession,
                    **f,
                    prior_report=old["report"],
                    prior_deduct_9m=old["deduct_9m"],
                    prior_end=old["end"],
                    prior_usd=old["usd"],
                    prior_days=span(old),
                    gap_usd=f["usd"] - int(r["sales_usd"]),
                    cover_lead=days(stamp, filing["event"]),
                )
            )
    return audit


def period(symbol, end):
    d = day(end)
    if symbol == "LRCX":
        return end
    if symbol == "AMAT":
        q = {1: 1, 4: 2, 5: 2, 7: 3, 8: 3, 10: 4, 11: 4}[d.month]
        return f"FY{d.year}Q{q}"
    assert symbol == "MU"
    q = {11: 1, 12: 1, 2: 2, 3: 2, 5: 3, 6: 3, 8: 4, 9: 4}[d.month]
    return f"FY{d.year + (q == 1)}Q{q}"


def direction(x, year):
    diff = Decimal(str(x)) * 100 - Decimal(str(year)) * 100
    return "up" if diff > Decimal(str(year)) else "down" if diff < -Decimal(str(year)) else "flat"


def grade(calls, reports):
    releases = {r["accession"]: r for r in read(ROOT / "inputs/releases.csv")}
    cases = []
    for c in calls:
        symbol, stamp, acc = c["symbol"], c["issued"], c["accession"]
        issue = releases[acc]
        assert (symbol, stamp) == (issue["symbol"], issue["released"])
        (current,) = (r for r in reports if r["accession"] == acc)
        (result,) = (r for r in reports if r["symbol"] == symbol and days(r["start"], current["end"]) == 1)
        assert period(symbol, result["end"]) == issue["target"]
        assert (
            c["year_filed"] < stamp and result["start"] <= stamp < result["end"] < result["released"] <= END
        )
        assert result["prior_end"] == c["year_end"] and result["prior_report"] == c["year_report"]
        assert result["prior_deduct_9m"] == c["deduct_9m"]
        dates = c["past_results"].split()
        assert all(s < stamp for s in dates) and (c["phase"] != "final" or len(dates) == 4)
        year, actual = float(c["year_m"]), result["usd"] / 1e6
        lo, hi = float(c["low_m"]), float(c["high_m"])
        row = {
            "symbol": symbol,
            "issued": stamp,
            "phase": c["phase"],
            "accession": acc,
            "announced": result["released"],
            "release": result["accession"],
            "end": result["end"],
            "period_days": span(result),
            "year_days": result["prior_days"],
            "current_days": span(current),
            "prior_days": current["prior_days"],
            "days_to_end": days(result["end"], stamp),
            "days_to_result": days(result["released"], stamp),
            "filing_lag": days(result["filed"], result["released"]),
            "actual_m": actual,
            "guide": "point" if lo == hi else "range",
            "position": "below" if actual < lo else "above" if actual > hi else "inside",
            "actual_direction": direction(actual, year),
        }
        for m in METHODS:
            if m == "always_up":
                row[m + "_direction"] = "up"
                row[m + "_error_pct"] = None
                continue
            estimate = c[m + "_m"]
            assert bool(estimate) == (m != "adjusted" or c["phase"] == "final")
            row[m + "_direction"] = direction(float(estimate), year) if estimate else None
            row[m + "_error_pct"] = 100 * (float(estimate) - actual) / actual if estimate else None
        cases.append(row)
    assert len(cases) == len({(r["symbol"], r["end"]) for r in cases}) == 48
    return cases


def summarize(phase, group, rows, model):
    pairs = Counter((r["actual_direction"], r[model + "_direction"]) for r in rows)
    counts = {f"{a}_as_{p}": pairs[a, p] for a in DIRECTIONS for p in DIRECTIONS}
    res = dict(
        phase=phase,
        group=group,
        model=model,
        n=len(rows),
        direction_hits=sum(pairs[d, d] for d in DIRECTIONS),
        reversals=pairs["down", "up"] + pairs["up", "down"],
        **counts,
    )
    if model != "always_up":
        err = [r[model + "_error_pct"] for r in rows]
        diff = [abs(e) - abs(r["raw_error_pct"]) for e, r in zip(err, rows, strict=True)]
        res.update(
            signed_pct=mean(err),
            mape_pct=mean(map(abs, err)),
            beats_raw=sum(d < 0 for d in diff),
            ties_raw=sum(d == 0 for d in diff),
            mape_minus_raw_pp=mean(diff),
            abs_over_1pct=sum(abs(x) > 1 for x in err),
            beats_growth=sum(abs(x) < abs(r["growth_error_pct"]) for x, r in zip(err, rows, strict=True)),
            ties_growth=sum(abs(x) == abs(r["growth_error_pct"]) for x, r in zip(err, rows, strict=True)),
        )
    return res


def compare(cases):
    metrics = []
    for phase in ("early", "final"):
        rows = [r for r in cases if r["phase"] == phase]
        assert len(rows) == 24
        groups = {"all": rows}
        for symbol in CIKS:
            groups[symbol] = [r for r in rows if r["symbol"] == symbol]
            groups["without " + symbol] = [r for r in rows if r["symbol"] != symbol]
        for year in sorted({r["issued"][:4] for r in rows}):
            groups[year] = [r for r in rows if r["issued"].startswith(year)]
        groups["ordinary prior quarter"] = [r for r in rows if r["prior_days"] <= 92]
        groups["all four 13-week periods"] = [
            r for r in rows if all(r[k] == 91 for k in ("prior_days", "period_days", "current_days", "year_days"))
        ]
        for group, subset in groups.items():
            for method in METHODS:
                if phase == "early" and method == "adjusted":
                    continue
                metrics.append(summarize(phase, group, subset, method))
    return metrics


def decide(rows):
    s = {
        (r["group"], r["model"]): r["mape_minus_raw_pp"]
        for r in rows
        if r["phase"] == "final" and r["model"] != "always_up"
    }
    limits = []
    for method, target in (("adjusted", 0.5), ("raw", 1)):

        def gain(k, method=method):
            if method == "adjusted":
                return -s[k, "adjusted"]
            return min(s[k, m] for m in METHODS[:3])

        wins = sum(gain(k) > 0 for k in CIKS)
        limits.append(
            {
                "model": method,
                "gain_pp": gain("all"),
                "required_pp": target,
                "issuer_wins": wins,
                "required": len(CIKS),
                "passes": wins == len(CIKS) and gain("all") >= target,
            }
        )
    return limits


def receipts():
    def read_receipt(stem):
        stamp, checksum, filename = (ROOT / f"{stem}.utc").read_text().strip().split("  ")
        assert sha256((ROOT / filename).read_bytes()).hexdigest() == checksum
        return datetime.fromisoformat(stamp)

    method = read_receipt("method")
    locked = read_receipt("predictions")
    assert method < locked
    supplemental = read_receipt("updates")
    assert method < supplemental < locked
    for name, keys in (("sources", ["utc"]), ("originals", ["utc"]), ("exhibits", ["utc", "cover_utc"])):
        for r in read(ROOT / f"inputs/{name}.csv"):
            start = supplemental if r.get("doc") in ("8-K", "exhibit") else method
            assert all(start < datetime.fromisoformat(r[k]) < locked for k in keys)
    if (ROOT / "results.utc").exists():
        assert read_receipt("results") >= locked


def run(freeze):
    replay()
    receipts()
    if not freeze:
        check("results.sha256")
    audit = reconciliation()
    calls = read(ROOT / "predictions.csv")
    cases = grade(calls, audit)
    summary = compare(cases)
    limits = decide(summary)
    files = ["predictions.sha256", "predictions.utc"]
    with TemporaryDirectory() as folder:
        for name, rows in (
            ("reconciliation", audit),
            ("cases", cases),
            ("summary", summary),
            ("limits", limits),
            ("revisions", updates(calls, cases)),
        ):
            file = Path(folder) / f"{name}.csv"
            save(file, rows)
            if freeze:
                with (ROOT / file.name).open("xb") as out:
                    out.write(file.read_bytes())
            assert (ROOT / file.name).read_bytes() == file.read_bytes()
            files.append(file.name)
    if freeze:
        seal("results.sha256", files)
    receipts()
    print("Compared", len(cases), "next-quarter sales forecasts.", limits)


if __name__ == "__main__":
    run(sys.argv[1:] == ["--freeze"])
