"""Produce as-of sales forecasts before opening paired metrics. No application state."""

import itertools
import sys
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory

from sources import CIKS, ROOT, day, read, save


def check(name):
    for row in (ROOT / name).read_text().splitlines():
        digest, file = row.split("  ", 1)
        if sha256((ROOT / file).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Changed {file}")


def seal(name, paths):
    text = "".join(f"{sha256((ROOT / p).read_bytes()).hexdigest()}  {p}\n" for p in paths)
    with (ROOT / name).open("x") as f:
        f.write(text)
    check(name)
    key = sha256(text.encode()).hexdigest()
    with (ROOT / (name.split(".")[0] + ".utc")).open("x") as f:
        print(datetime.now(UTC).isoformat(), key, name, sep="  ", file=f)


def span(f):
    return (day(f["end"]) - day(f["start"])).days + 1


def quarters(symbol, before):
    """Only original US GAAP filings strictly before the given cutoff."""
    idx = {
        r["accession"]: r
        for r in read(ROOT / "inputs/periodic.csv")
        if r["symbol"] == symbol and r["filed"] < before
    }
    facts = [r for r in read(ROOT / "inputs/facts.csv") if r["symbol"] == symbol and r["filed"] < before]
    interim = {}
    for f in facts:
        source = idx[f["accn"]]
        assert f["cik"] == source["cik"] == f"{CIKS[symbol]:010d}"
        assert (f["filed"], f["end"], f["form"]) == (source["filed"], source["event"], source["form"])
        assert int(f["val"]) > 0 and 0 <= (day(f["filed"]) - day(f["end"])).days <= 90
        if 75 <= span(f) <= 105:
            assert f["end"] not in interim
            interim[f["end"]] = {
                "start": f["start"],
                "end": f["end"],
                "filed": f["filed"],
                "report": f["accn"],
                "deduct_9m": "",
                "usd": int(f["val"]),
            }
    for f in facts:
        if span(f) < 335 or f["end"] in interim or f["end"] < "2021-01-01":
            continue
        (nine,) = (r for r in facts if r["start"] == f["start"] and 250 <= span(r) <= 300)
        assert (f["form"], nine["form"]) == ("10-K", "10-Q")
        assert f["tag"] == nine["tag"] and nine["filed"] < f["filed"] and span(f) <= 395
        start = (day(nine["end"]) + timedelta(days=1)).isoformat()
        interim[f["end"]] = {
            "start": start,
            "end": f["end"],
            "filed": f["filed"],
            "report": f["accn"],
            "deduct_9m": nine["accn"],
            "usd": int(f["val"]) - int(nine["val"]),
        }
    out = [r for _, r in sorted(interim.items())]
    assert all(75 <= span(r) <= 105 and r["usd"] > 0 for r in out)
    for a, b in itertools.pairwise(out):
        assert (day(b["start"]) - day(a["end"])).days == 1
    return out


def midpoint(release):
    return (int(release["low_usd"]) + int(release["high_usd"])) / 2


def forecast(history):
    issue = history[-1]
    symbol, stamp = issue["symbol"], issue["released"]
    assert all(r["symbol"] == symbol and r["released"] < stamp for r in history[:-1])
    known = quarters(symbol, stamp)
    # Align the previous three filed quarters, excluding the just-released quarter.
    # A 10-Q can be filed the same day as an 8-K and cannot be assumed to be earlier.
    assert 90 <= (day(stamp) - day(known[-1]["end"])).days <= 170
    seasonal = known[-3]
    assert 255 <= (day(stamp) - day(seasonal["end"])).days <= 345
    settled = [
        (b["released"], midpoint(a) / int(b["sales_usd"]))
        for a, b in itertools.pairwise(history)
        if b["released"] < stamp
    ][-4:]
    phase = "early" if stamp < "2024-01-01" else "final"
    adj = median([r for d, r in settled]) if phase == "final" and len(settled) == 4 else None
    last, year, prior = int(issue["sales_usd"]) / 1e6, seasonal["usd"] / 1e6, int(issue["prior_usd"]) / 1e6
    raw = midpoint(issue) / 1e6
    assert min(last, year, prior, raw) > 0
    return {
        "symbol": symbol,
        "issued": stamp,
        "accession": issue["accession"],
        "phase": phase,
        "year_end": seasonal["end"],
        "year_filed": seasonal["filed"],
        "year_report": seasonal["report"],
        "deduct_9m": seasonal["deduct_9m"],
        "last_m": last,
        "prior_m": prior,
        "year_m": year,
        "growth_m": year * last / prior,
        "low_m": int(issue["low_usd"]) / 1e6,
        "high_m": int(issue["high_usd"]) / 1e6,
        "raw_m": raw,
        "past_results": " ".join(d for d, r in settled),
        "median_ratio": adj,
        "adjusted_m": raw / adj if adj else None,
    }


def predict():
    check("protocol.sha256")
    for name in ("originals", "inline"):
        assert (ROOT / f"inputs/{name}.csv").exists()
    releases = read(ROOT / "inputs/releases.csv")
    predictions = []
    for symbol in CIKS:
        history = []
        for issue in sorted(
            (r for r in releases if r["symbol"] == symbol and r["released"] < "2026-01-01"),
            key=lambda r: r["released"],
        ):
            history.append(issue)
            predictions.append(forecast(history))
        assert len(history) == 16
    return predictions


def replay(freeze=False):
    if not __debug__:
        raise RuntimeError("Enable Python assertions")
    if not freeze:
        check("predictions.sha256")
    with TemporaryDirectory() as directory:
        path = Path(directory) / "predictions.csv"
        save(path, predict())
        if freeze:
            with (ROOT / path.name).open("xb") as stream:
                stream.write(path.read_bytes())
            paths = [
                "protocol.md",
                "protocol.sha256",
                "method.utc",
                "sources.py",
                "updates.md",
                "updates.utc",
                "originals.py",
                "inline.py",
                "revisions.py",
                "normalize.py",
                "predict.py",
                "compare.py",
                "predictions.csv",
                "../../cycle-3/events/extract.py",
                "../../cycle-3/events/exhibits.py",
            ]
            paths.extend(sorted(str(p.relative_to(ROOT)) for p in (ROOT / "inputs").glob("*.csv")))
            seal("predictions.sha256", paths)
        assert path.read_bytes() == (ROOT / path.name).read_bytes()
        print(len(read(path)), "sealed calls reproduced")


if __name__ == "__main__":
    replay(sys.argv[1:] == ["--freeze"])
