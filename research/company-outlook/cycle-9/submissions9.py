"""Public submissions supplement for the weekend check. No application imports."""
import csv
import gzip
import json
import os
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path
import time

import httpx

HERE = Path(__file__).resolve().parent
RUNTIME = HERE.parents[2] / ".runtime"
DAY = "2026-12-13"
ARCHIVE = RUNTIME / "f011-cycle9" / DAY
CHECKS = {
    "original": RUNTIME / "f011-cycle2/followups/20261213T182303Z",
    "screened": RUNTIME / "f011-cycle3/prospective/followups/20261213T182414723352Z",
}


def rows(name):
    with Path(name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def issuer_list():
    panels = {}
    for panel, source in [
        ("original", "cycle-2/forward-predictions.csv"),
        ("screened", "cycle-3/prospective-predictions.csv"),
        ("software", "cycle-4/events/forward/forecasts.csv"),
        ("holiday", "cycle-6/events/forward/forecasts.csv"),
    ]:
        data = rows(HERE.parent / source)
        ids = {r["cik"] for r in data}
        assert all(set(r.get("peers", "").split()) <= ids for r in data)
        for r in data:
            panels.setdefault(r["cik"], {})[panel] = r["accession"]
    return panels


def address(cik):
    return f"https://data.sec.gov/submissions/CIK{cik}.json"


def fetch():
    if datetime.now(UTC).date().isoformat() != DAY:
        raise ValueError("This retrieval belongs to 13/12/2026 only. Use the archived responses.")
    ARCHIVE.mkdir(parents=True, exist_ok=True)
    agent = os.environ.get("SEC_USER_AGENT", "Accounts Manager public financial research")
    with httpx.Client(headers={"User-Agent": agent}, timeout=45) as client:
        for cik, roles in sorted(issuer_list().items()):
            # Reuse the same-day responses already archived by the original cycle 3 reader.
            source = CHECKS["screened"] / (cik + "-submissions.gz")
            if "screened" in roles and source.exists():
                continue
            path = ARCHIVE / (cik + ".gz")
            if path.exists():
                continue
            time.sleep(0.4)
            r = client.get(address(cik))
            r.raise_for_status()
            assert str(r.json()["cik"]).zfill(10) == cik
            raw = r.content
            stamp = datetime.now(UTC).isoformat()
            with path.open("xb") as f:
                f.write(gzip.compress(raw, mtime=0))
            with (ARCHIVE / "receipt.csv").open("a", newline="") as f:
                csv.writer(f).writerow([cik, stamp, address(cik), sha256(raw).hexdigest()])
    print("Supplementary SEC downloads", len(list(ARCHIVE.glob("*.gz"))))


if __name__ == "__main__":
    fetch()
