"""Record once at true UTC time or verify the frozen public, quarterly shadow forecasts offline."""

import itertools
import json
import sys
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(1, str(Path(__file__).resolve().parents[1]))
import predict
from compare import days, direction, period
from sources import CIKS, day, read, save

from collect import CUTOFF, ROOT

LAST = {"ADBE": "2026-11-27", "DOCU": "2026-10-31", "ZM": "2026-10-31"}
TARGET = {"ADBE": "FY2027Q1", "DOCU": "2027-01-31", "ZM": "FY2027Q4"}


def digest(name):
    return sha256((ROOT / name).read_bytes()).hexdigest()


def verify_sources(stamp):
    t, h, name = (ROOT / "method.utc").read_text().strip().split("  ")
    assert name == "protocol.sha256" and digest(name) == h
    predict.check(name)
    assert stamp.date() == day(CUTOFF)
    for filename, cols in (("quarter", ["utc"]), ("sources", ["utc"]), ("exhibits", ["utc", "cover_utc"])):
        for r in read(ROOT / f"inputs/{filename}.csv"):
            for k in cols:
                assert datetime.fromisoformat(t) < datetime.fromisoformat(r[k]) < stamp


def generate(stamp):
    verify_sources(stamp)
    out, trace = [], []
    releases = read(ROOT / "inputs/releases.csv")
    filings = {r["accession"]: r for r in read(ROOT / "inputs/filings.csv")}
    for symbol, cik in CIKS.items():
        history = [v for v in releases if v["symbol"] == symbol]
        assert len(history) == 6 and all(int(r["cik"]) == cik for r in history)
        latest = history[-1]
        since = [
            v
            for v in read(ROOT / "inputs/since-release.csv")
            if v["symbol"] == symbol and v["form"].startswith("8-K")
        ]
        assert [v["accession"] for v in since] == [latest["accession"]]
        assert latest["target"] == TARGET[symbol]
        start = day(LAST[symbol]) + timedelta(days=1)
        earliest = start + timedelta(days=74)
        assert start <= day(latest["released"]) <= stamp.date() < earliest
        end = None if symbol == "ADBE" else "2027-01-31"
        if end:
            assert 75 <= (day(end) - start).days + 1 <= 105
        reports = predict.quarters(symbol, (stamp.date() + timedelta(days=1)).isoformat())
        assert reports[-1]["end"] <= LAST[symbol]
        assert all(
            v["event"] <= LAST[symbol] for v in read(ROOT / "inputs/periodic.csv") if v["symbol"] == symbol
        )
        annual_pending = symbol == "ADBE"
        previous = None
        for i, r in enumerate(history):
            source = filings[r["accession"]]
            assert source["filed"] == r["released"] and source["cik"] == r["cik"]
            assert datetime.fromisoformat(source["accepted_utc"]) < stamp
            if i == 5 and annual_pending:
                report_end = LAST[symbol]
                assert 75 <= days(report_end, previous) <= 105 and reports[-1]["end"] == previous
            else:
                (f,) = (
                    v
                    for v in reports
                    if 0 < days(r["released"], v["end"]) <= 75 and r["released"] <= v["filed"]
                )
                assert f["usd"] == int(r["sales_usd"]) and (not previous or days(f["start"], previous) == 1)
                report_end = f["end"]
            (prior,) = (v for v in reports if 350 <= days(report_end, v["end"]) <= 380)
            assert prior["usd"] == int(r["prior_usd"]) and prior["filed"] < r["released"]
            if previous:
                assert period(symbol, report_end) == history[i - 1]["target"]
            previous = report_end
        assert previous == LAST[symbol]
        call = predict.forecast(history)
        del call["phase"]
        ratios = []
        for r, actual in itertools.pairwise(history[:-1]):
            assert r["released"] < actual["released"] < latest["released"]
            ratio = predict.midpoint(r) / int(actual["sales_usd"])
            ratios.append(ratio)
            trace.append(
                {
                    "symbol": symbol,
                    "issued": r["released"],
                    "accession": r["accession"],
                    "resolved": actual["released"],
                    "result_accession": actual["accession"],
                    "midpoint_usd": int(predict.midpoint(r)),
                    "reported_usd": actual["sales_usd"],
                    "ratio": ratio,
                    "error_pct": (ratio - 1) * 100,
                }
            )
        assert len(ratios) == 4 and median(ratios) == call["median_ratio"]
        out.append(
            dict(
                **call,
                cik=latest["cik"],
                recorded_utc=stamp.isoformat(),
                target=latest["target"],
                target_start=start.isoformat(),
                target_end=end,
                extra_week=int(symbol == "ADBE"),
                last_periodic_pending=int(annual_pending),
                status="pending",
                **{
                    k + "_direction": direction(call[k + "_m"], call["year_m"])
                    for k in ("raw", "adjusted", "last", "year", "growth")
                },
                always_up_direction="up",
            )
        )
    return {"forecasts.csv": out, "lagged-errors.csv": trace}


def run(record):
    if not __debug__:
        raise RuntimeError("Enable Python assertions.")
    meta = ROOT / "record.json"
    if record:
        stamp = datetime.now(UTC)
        if meta.exists() or stamp.date() != day(CUTOFF):
            raise ValueError("This collection may be recorded only once, on the original day.")
    else:
        data = json.loads(meta.read_text())
        assert digest("forecasts.sha256") == data["manifest_sha256"]
        stamp = datetime.fromisoformat(data["recorded_utc"])
        predict.check("forecasts.sha256")
    ledger = generate(stamp)
    with TemporaryDirectory() as directory:
        for name, rows in ledger.items():
            file = Path(directory) / name
            save(file, rows)
            if record:
                with (ROOT / name).open("xb") as f:
                    f.write(file.read_bytes())
            assert file.read_bytes() == (ROOT / name).read_bytes()
    if record:
        files = [
            "protocol.sha256",
            "method.utc",
            "issuer-checks.md",
            "collect.py",
            "evidence.py",
            "record.py",
            *ledger,
        ]
        files += sorted(str(p.relative_to(ROOT)) for p in (ROOT / "inputs").glob("*.csv"))
        with (ROOT / "forecasts.sha256").open("x") as f:
            for name in files:
                print(digest(name), name, sep="  ", file=f)
    predict.check("forecasts.sha256")
    expected = {
        "recorded_utc": stamp.isoformat(),
        "pending": len(ledger["forecasts.csv"]),
        "validation_credit": 0,
        "announcement_cutoff": "2027-03-31",
        "filing_cutoff": "2027-04-30",
        "manifest_sha256": digest("forecasts.sha256"),
    }
    if record:
        with meta.open("x") as f:
            print(json.dumps(expected, indent=2), file=f)
    assert json.loads(meta.read_text()) == expected
    print(
        "Verified",
        expected["pending"],
        "pending quarterly forecasts,",
        len(ledger["lagged-errors.csv"]),
        "strictly earlier results",
    )


if __name__ == "__main__":
    predict.check("predictions.sha256")
    predict.check("results.sha256")
    with patch.object(predict, "ROOT", ROOT):
        run(sys.argv[1:] == ["--record"])
