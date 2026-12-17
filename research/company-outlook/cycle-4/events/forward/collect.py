"""Acquire a separate dated source snapshot. Never mutate the historical panel."""

import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
import sources
from sources import CIKS, day, read, save

CUTOFF = "2026-12-12"


def snapshot(cache, out):
    with patch.multiple(sources, END=CUTOFF, CHECK=CUTOFF):
        sources.collect(cache, out)
    subset = []
    remaining = []
    rows = read(out / "filings.csv")
    for symbol in CIKS:
        last = [r for r in rows if r["symbol"] == symbol][-6:]
        assert len(last) == 6 and all(r["form"] == "8-K" for r in last)
        subset += last
        recent = json.loads((cache / (symbol + ".sub")).read_bytes())["filings"]["recent"]
        assert min(recent["filingDate"]) < last[0]["filed"]
        for i, date in enumerate(recent["filingDate"]):
            if last[-1]["filed"] <= date <= CUTOFF:
                remaining.append(
                    {
                        "symbol": symbol,
                        "day": date,
                        "form": recent["form"][i],
                        "items": recent["items"][i],
                        "accession": recent["accessionNumber"][i],
                    }
                )
    save(out / "filings.csv", subset)
    save(out / "since-release.csv", remaining)
    sources.exhibits(cache, out)


if __name__ == "__main__":
    if (ROOT / "forecasts.sha256").exists() or (ROOT / "record.json").exists():
        raise ValueError("Recorded. Use the audit instead.")
    assert datetime.now(UTC).date() == day(CUTOFF)
    snapshot(Path(sys.argv[1]), ROOT / "inputs")
