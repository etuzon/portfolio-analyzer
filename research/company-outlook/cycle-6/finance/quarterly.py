"""Apply currency scope to the sealed guidance arithmetic. Verify the later three calls."""

from collections import defaultdict
from decimal import Decimal as D
from hashlib import sha256
from statistics import mean, median
from sys import argv

from documents import CACHE, Prose
from guidance import (
    BASE,
    EXAMPLES,
    INPUTS,
    MM,
    compare,
    direction,
    mid,
    quarters,
    replay,
    verify,
)
from review import manifest, read, save

ARCHIVE = CACHE.parent / "f011-cycle6-events"
FORWARD = BASE / "forward"
# Independent review of eBay release footnotes, through second-quarter results in July 2023.
EXCLUDE = {"2022-08-03", "2022-11-02", "2023-02-22", "2023-04-26", "2023-07-26"}


def ambiguous(data):
    parser = Prose()
    parser.feed(data.decode())
    return any(
        "revenue guidance is provided on an fx-neutral basis" in s.lower()
        for s in parser.lines()
    )


def nominal():
    verify()
    receipt = (BASE / "scope.utc").read_text().strip().split("  ")
    assert manifest(BASE, receipt[2]) == receipt[1]
    checks = {r["accession"]: r for r in read(BASE / "scope.csv")}
    calls = {r["accession"]: r for r in read(BASE / "predictions.csv")}
    records = read(BASE / "cases.csv")
    basis_errors = {
        r["accession"]
        for r in records
        if r["symbol"] == "EBAY" and r["issued"] in EXCLUDE
    }
    if "--archives" in argv:
        assert basis_errors == {
            r["accession"]
            for r in records
            if ambiguous((ARCHIVE / f"{r['symbol']}{r['issued']}.ex").read_bytes())
        }
    assert len(basis_errors) == 5
    prior = defaultdict(list)
    decisions = {}
    for r in sorted(records, key=lambda x: x["issued"]):
        symbol, acc, day = r["symbol"], r["accession"], r["issued"]
        lagged = []
        if r["phase"] == "final":
            lagged = [a for d, a in prior[symbol] if d < day][-4:]
            assert len(lagged) == 4
        strict = acc not in basis_errors and basis_errors.isdisjoint(lagged)
        assert str(acc not in basis_errors) == checks[acc]["nominal_available"]
        assert str(strict) == checks[acc]["eligible_for_paired_test"]
        if strict:
            decisions[symbol, day] = (
                D(calls[acc]["raw_m"]) / D(r["actual_m"]),
                r["announced"],
            )
        prior[symbol].append((r["announced"], acc))
    assert len(decisions) == 41
    final = [
        r
        for r in replay()
        if r["phase"] == "final" and (r["symbol"], r["issued"]) in decisions
    ]
    assert len(final) == 22
    fixed = {
        k: median(
            v
            for (symbol, day), (v, release) in decisions.items()
            if release < "2024-07-01" and k in ("all", symbol)
        )
        for k in ("all", *EXAMPLES)
    }
    check = {(r["group"], r["method"]): r for r in read(BASE / "bias-summary.csv")}
    rows = []
    for k in ("all", *EXAMPLES):
        sample = [r for r in final if k in ("all", r["symbol"])]
        item = {
            "group": k,
            "n": len(sample),
            "above_mid": sum(r["raw"] < 0 for r in sample),
        }
        item.update(
            {
                m: sum(r[m] for r in sample)
                for m in ("above_high", "raised", "outside", "helped")
            }
        )
        for model in (
            "last",
            "year",
            "growth",
            "raw",
            "adjusted",
            "upper_error",
            "pooled",
            "fixed",
        ):
            if model in ("pooled", "fixed"):
                errors = [
                    100
                    * (
                        decisions[r["symbol"], r["issued"]][0]
                        / fixed["all" if model == "pooled" else r["symbol"]]
                        - 1
                    )
                    for r in sample
                ]
            else:
                errors = [r[model] for r in sample]
            average = mean(abs(x) for x in errors)
            if model in {"raw", "adjusted", "upper_error", "pooled", "fixed"}:
                field = {"adjusted": "rolling", "upper_error": "high"}.get(model, model)
                compare(average, check[k, field]["mape_pct"])
            item[model] = round(average, 6)
        rows.append(item)
    save("nominal.csv", rows)
    print(rows[0])


def pending():
    issues = read(FORWARD / "inputs/releases.csv")
    forecasts = {r["symbol"]: r for r in read(FORWARD / "forecasts.csv")}
    assert set(forecasts) == set(EXAMPLES) and len(issues) == 3
    for name in ("method", "forecasts"):
        stamp, digest, file = (FORWARD / f"{name}.utc").read_text().strip().split("  ")
        assert manifest(FORWARD, file) == digest
    history = read(INPUTS / "releases.csv")
    past = {r["accession"]: r for r in read(FORWARD / "lagged-errors.csv")}
    filings = quarters()
    flows = read(FORWARD / "inputs/inline.csv")
    for guide in issues:
        k, cik, day = guide["symbol"], guide["cik"], guide["released"]
        rec = forecasts[k]
        assert (
            rec["cik"] == cik
            and rec["accession"] == guide["accession"]
            and rec["issued"] == day
        )
        assert (
            day
            < rec["recorded_utc"][:10]
            == stamp[:10]
            == "2026-12-12"
            < rec["end"]
            == "2026-12-31"
        )
        assert (
            rec["status"] == "pending"
            and rec["announce_by"] == "2027-03-31"
            and rec["confirm_by"] == "2027-04-30"
        )
        if "--archives" in argv:
            (exhibit,) = [
                x
                for x in read(FORWARD / "inputs/exhibits.csv")
                if x["url"] == guide["url"]
            ]
            data = (
                ARCHIVE / "forward" / (guide["accession"] + "-" + exhibit["file"])
            ).read_bytes()
            assert sha256(data).hexdigest() == exhibit["sha256"] and not ambiguous(data)
        cases = sorted(
            [r for r in history if r["cik"] == cik and r["released"] < day],
            key=lambda r: r["released"],
        )
        ratios = []
        for r in cases[-4:]:
            a = past.pop(r["accession"])
            value, filed, acc, _, _ = filings[cik, a["target_end"]]
            assert a["announced"] < day and acc == a["report"] and filed < day
            assert value == D(a["actual_m"]) and mid(r) == D(a["midpoint_m"])
            assert r["released"] not in EXCLUDE
            ratios.append(mid(r) / value)
            compare(a["ratio"], ratios[-1])
        ratio = median(ratios)
        q1 = filings[cik, "2026-03-31"][0]
        q2 = filings[cik, "2026-06-30"][0]
        quarter = {
            (r["start"], r["end"]): D(r["usd"]) / MM for r in flows if r["symbol"] == k
        }
        half, current, nine = (
            quarter[p]
            for p in [
                ("2026-01-01", "2026-06-30"),
                ("2026-07-01", "2026-09-30"),
                ("2026-01-01", "2026-09-30"),
            ]
        )
        assert half + current == nine == D(rec["nine_month_m"])
        assert half - q1 - q2 == D(rec["half_vs_sum_m"]) == (-1 if k == "META" else 0)
        assert (
            current == D(guide["sales_usd"]) / MM
            and filings[cik, "2025-09-30"][0] == D(guide["prior_usd"]) / MM
        )
        assert filings[cik, "2025-12-31"][2] == rec["year_report"]
        assert filings[cik, "2025-12-31"][4] == rec["year_deduct_9m"]
        base = filings[cik, "2025-12-31"][0]
        pred = {
            "raw": mid(guide),
            "adjusted": mid(guide) / ratio,
            "last": current,
            "year": base,
            "growth": base * current * MM / D(guide["prior_usd"]),
        }
        for m, v in pred.items():
            compare(rec[m + "_m"], v)
            assert rec[m + "_direction"] == direction(v, base)
        compare(rec["median_ratio"], ratio)
        compare(rec["tie_m"], (pred["raw"] + pred["adjusted"]) / 2)
        print(
            k, "pending. Tie and high USD m", round(D(rec["tie_m"]), 3), rec["high_m"]
        )
    assert not past


if __name__ == "__main__":
    nominal()
    pending()
