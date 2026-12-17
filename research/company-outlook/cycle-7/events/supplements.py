"""Additional issuer announcements identified by reviewing later earnings releases."""

from datetime import UTC, datetime
from hashlib import sha256
import json

import httpx

from sources import ROOT, CACHE, save, words

BASE = "https://ir.microchip.com/news-events/press-releases/detail/"
PAGES = {
    "2024-12-02": "1277/microchip-technology-updates-december-2024-quarter-revenue-guidance-and-announces-manufacturing-restructuring-plans",
    "2025-05-29": "1315/microchip-technology-raises-financial-guidance-for-sales-and-eps-for-first-quarter-of-fiscal-year-2026",
}


def issuer():
    for stamp, path in PAGES.items():
        file = CACHE / ("IR" + stamp)
        receipt = file.with_suffix(".receipt")
        url = BASE + path
        if not file.is_file() and not (ROOT / "predictions.sha256").exists():
            response = httpx.get(url, timeout=30, headers={"User-Agent": "AccountsManager-Research/1.0"})
            response.raise_for_status()
            body = response.content
            file.write_bytes(body)
            receipt.write_text(json.dumps(dict(utc=datetime.now(UTC).isoformat(), url=url, sha256=sha256(body).hexdigest())))
        body = file.read_bytes()
        source = json.loads(receipt.read_text())
        assert source["url"] == url and source["sha256"] == sha256(body).hexdigest()
        text = words(body)
        if stamp == "2024-12-02":
            assert "close to the low end of our original guidance which is $1.025 billion" in text
            metadata = dict(issued="2024-11-05", target="2024-12-31", kind="near_low", low_m="", high_m="", reference_m=1025)
        else:
            assert "between $1.045 billion and $1.070 billion" in text
            metadata = dict(issued="2025-05-08", target="2025-06-30", kind="range", low_m=1045, high_m=1070, reference_m="")
        yield dict(symbol="MCHP", date=stamp, **metadata, **source)


if __name__ == "__main__":
    if (ROOT / "predictions.sha256").exists():
        raise SystemExit("Run study.py --sources to check the archive.")
    save(ROOT / "inputs/investor-relations.csv", list(issuer()))
