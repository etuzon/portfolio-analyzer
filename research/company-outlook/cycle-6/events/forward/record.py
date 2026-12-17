"""Recompute or make a one-time public, offline record. This never grades or refreshes."""
from datetime import datetime, UTC
from pathlib import Path
from statistics import median
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

from evidence import HERE, INPUT, CUTOFF, verify
from sources import CIKS, ROOT, day, read, save
from compare import direction
import predict
import study


def series(stamp):
    assert stamp.date() == day(CUTOFF)
    assert day("2026-10-01") <= stamp.date() < day("2026-12-14")  # 75th day
    assert study.digest_receipt("results") < stamp
    study.digest_receipt("predictions")
    study.digest_receipt("method")
    with patch.object(study, "ROOT", HERE), patch.object(predict, "ROOT", HERE):
        start = study.digest_receipt("method")
    for path in ("filings", "exhibits", "submissions"):
        assert all(start < datetime.fromisoformat(r["utc"]) < stamp for r in read(INPUT / f"{path}.csv"))
    filings = {r["accession"]: r for r in read(INPUT / "filings.csv")}
    assert all(datetime.fromisoformat(r["accepted_utc"]) < stamp for r in filings.values())
    releases = read(INPUT / "releases.csv")
    assert len(releases) == len(CIKS) == 3
    extra = set(filings) - {x for r in releases for x in (r["accession"], r["report"])}
    reviewed = read(INPUT / "review.csv")
    assert {r["accession"] for r in reviewed} == extra
    for row in reviewed:
        f = filings[row["accession"]]
        (r,) = (r for r in releases if r["symbol"] == f["symbol"])
        assert row["status"] == ("no change" if f["filed"] > r["released"] else "before forecast")
    history = read(ROOT / "cases.csv")
    calls = {r["accession"]: r for r in read(ROOT / "predictions.csv")}
    output, lagged = [], []
    for r in releases:
        symbol = r["symbol"]
        assert int(r["cik"]) == CIKS[symbol]
        assert r["target"] == "2026Q4" and r["quarter_end"] == "2026-09-30"
        issue = r["released"]
        assert "2026-10-01" <= issue < CUTOFF
        assert filings[r["accession"]]["filed"] == issue
        assert filings[r["report"]]["event"] == r["quarter_end"]
        assert issue <= filings[r["report"]]["filed"] <= CUTOFF
        (ir,) = (v for v in read(INPUT / "investor-relations.csv") if v["symbol"] == symbol)
        low, high = int(r["low_usd"]) / 1e6, int(r["high_usd"]) / 1e6
        assert 0 < low < high and (low, high, issue) == (float(ir["low_m"]), float(ir["high_m"]), ir["date"])
        latest = int(r["sales_usd"]) / 1e6
        prior = int(r["prior_usd"]) / 1e6
        known = predict.quarters(symbol, issue)
        assert [q["end"] for q in known[-4:]] == ["2025-09-30", "2025-12-31", "2026-03-31", "2026-06-30"]
        assert known[-4]["usd"] == int(r["prior_usd"]) and r["prior_end"] == known[-4]["end"]
        reference = known[-3]
        assert reference["filed"] < issue and reference["deduct_9m"] == known[-4]["report"]
        year = reference["usd"] / 1e6
        available = sorted((x for x in history if x["symbol"] == symbol and x["announced"] < issue),
                           key=lambda x: x["announced"])[-4:]
        assert [x["end"] for x in available] == [q["end"] for q in known[-4:]]
        ratios = []
        for x, q in zip(available, known[-4:], strict=True):
            raw = float(calls[x["accession"]]["raw_m"])
            actual = float(x["actual_m"])
            assert actual == q["usd"] / 1e6
            assert x["issued"] < x["announced"] <= q["filed"] < issue
            ratios.append(raw / actual)
            lagged.append(dict(symbol=symbol, target_end=x["end"], issued=x["issued"], accession=x["accession"],
                               announced=x["announced"], release=x["release"], report=q["report"],
                               midpoint_m=raw, actual_m=actual, ratio=raw / actual))
        (nine,) = (a for a in read(INPUT / "inline.csv") if a["accession"] == r["report"] and a["start"] == "2026-01-01")
        (half,) = (a for a in read(INPUT / "inline.csv") if a["accession"] == known[-1]["report"])
        assert int(nine["usd"]) == int(half["usd"]) + int(r["sales_usd"])
        delta = int(half["usd"]) - sum(q["usd"] for q in known[-2:])
        assert abs(delta) <= 10**int(half["scale"])
        mid = (low + high) / 2
        adj = mid / median(ratios)
        row = dict(symbol=symbol, cik=r["cik"], issued=issue, accession=r["accession"],
                   recorded_utc=stamp.isoformat(), status="pending", start="2026-10-01", end="2026-12-31",
                   announce_by="2027-03-31", confirm_by="2027-04-30", nine_month_report=r["report"],
                   nine_month_m=int(nine["usd"]) / 1e6, half_vs_sum_m=delta / 1e6, year_report=reference["report"],
                   year_deduct_9m=reference["deduct_9m"], low_m=low, high_m=high,
                   raw_m=mid, median_ratio=median(ratios), adjusted_m=adj, tie_m=(mid + adj) / 2,
                   last_m=latest, prior_m=prior, year_m=year, growth_m=year * latest / prior)
        for name in ("raw", "adjusted", "last", "year", "growth"):
            row[name + "_direction"] = direction(row[name + "_m"], year)
        row["always_up_direction"] = "up"
        output.append(row)
    return output, lagged


def run(record=False, sources=False):
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    receipt = HERE / "forecasts.utc"
    if record:
        assert not receipt.exists()
        stamp = datetime.now(UTC)
    else:
        with patch.object(study, "ROOT", HERE), patch.object(predict, "ROOT", HERE):
            sealed = study.digest_receipt("forecasts")
        stamp = datetime.fromisoformat(read(HERE / "forecasts.csv")[0]["recorded_utc"])
        assert stamp < sealed
    calls, ratios = series(stamp)
    with TemporaryDirectory() as tmp:
        for name, data in (("forecasts.csv", calls), ("lagged-errors.csv", ratios)):
            temp = Path(tmp) / name
            save(temp, data)
            if record:
                with (HERE / name).open("xb") as out:
                    out.write(temp.read_bytes())
            assert temp.read_bytes() == (HERE / name).read_bytes()
    if record:
        files = ["method.utc", "protocol.sha256", "evidence.py", "record.py", "forecasts.csv", "lagged-errors.csv"]
        with patch.object(predict, "ROOT", HERE):
            predict.seal("forecasts.sha256", files + sorted("inputs/" + p.name for p in INPUT.glob("*.csv")))
    if sources:
        verify()
    print("Verified 3 pending quarters and 12 lagged errors. No results checked.")


if __name__ == "__main__":
    run(sys.argv[1:] == ["--record"], sys.argv[1:] == ["--sources"])
