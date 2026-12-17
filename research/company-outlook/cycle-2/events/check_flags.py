"""Post-hoc check of recent disclosure adjustments. Uses the two public SEC snapshots from cycle 1."""
import csv
import gzip
import hashlib
import json
import os
import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]


def check():
    from app import company_outlook_recent as recent

    assert recent.MODEL_VERSION == "recent-disclosures-v2"
    with (HERE / "inputs/sources.csv").open() as source:
        hashes = {r["symbol"]: r["sha256"] for r in csv.DictReader(source) if r["available_from"]}
    with (HERE / "inputs/filings.csv").open() as source:
        flags = [r for r in csv.DictReader(source) if "2.04" in r["items"].split(",")]
    assert len(flags) == 2
    for flag in flags:
        symbol = flag["symbol"]
        assert symbol in {"ADSK", "DLTR"}
        raw = gzip.decompress((ROOT / f".runtime/company-outlook-review-20261212/{symbol}.sub.gz").read_bytes())
        assert hashlib.sha256(raw).hexdigest() == hashes[symbol]
        submissions = json.loads(raw)
        assert submissions["cik"] == flag["cik"]
        start = date.fromisoformat(flag["filed"])
        for offset in range(-1, 31):
            day = start + timedelta(days=offset)
            filings, complete = recent._filings(submissions, flag["cik"], day)
            news, status, points = recent.disclosure_news(filings, submissions, day, complete=complete)
            active = 0 <= offset <= 29
            assert status == "available" and points == (-10 if active else 0)
            assert [item["accession"] for item in news if item["affects_rank"]] == (
                [flag["accession"]] if active else [])
        print(symbol, start.strftime("%d/%m/%Y"), "30 days at -10 points, both adjacent dates at zero")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as temp:
        os.environ.update(DATA_DIR=temp, CONFIG_PATH=str(ROOT / "config.example.yaml"))
        sys.path.insert(0, str(ROOT))
        check()
