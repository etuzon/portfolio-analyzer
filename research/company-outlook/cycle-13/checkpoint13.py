"""Inspect only the SEC histories of panels where an original can arrive by today."""

import gzip
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from threading import Lock

from files13 import PREV, RT, read, save, sha

ARCH = RT / "f011-cycle13-check"
DAY = "2026-12-13"
gate = Lock()
prev = 0


def refresh(k):
    url = "https://data.sec.gov/submissions/CIK" + k + ".json"
    p = ARCH / (k + ".gz")
    if sys.argv[1:] == ["--collect"] and not p.exists():
        import httpx

        global prev
        assert datetime.now(UTC).date().isoformat() == DAY
        for attempt in (0, 3, 10):
            time.sleep(attempt)
            with gate:
                time.sleep(max(0, prev + 0.42 - time.monotonic()))
                prev = time.monotonic()
            try:
                r = client.get(url)
                r.raise_for_status()
                assert str(r.json()["cik"]).zfill(10) == k
                p.with_suffix(".utc").write_text(datetime.now(UTC).isoformat())
                with p.open("xb") as f:
                    f.write(gzip.compress(r.content, mtime=0))
                break
            except httpx.HTTPError:
                continue
    raw = gzip.decompress(p.read_bytes())
    o = json.loads(raw)
    rec = o["filings"]["recent"]
    assert str(o["cik"]).zfill(10) == k
    latest = max(rec["acceptanceDateTime"])
    filed = max(rec["filingDate"])
    if (
        latest >= "2026-12-12T18:29:09"
        or filed >= "2026-12-12"
        or any(s["filingTo"] >= "2026-12-12" for s in o["filings"]["files"])
    ):
        raise ValueError("New activity requires independent reading " + k)
    return dict(
        cik=k,
        url=url,
        latest=latest,
        filed=filed,
        received=p.with_suffix(".utc").read_text(),
        sha256=sha(raw),
    )


if __name__ == "__main__":
    earlier = read(PREV / "prior_calls.csv")
    new = read(PREV / "forward/forecasts.csv")
    current = [r for r in earlier if r["panel"].startswith(("annual", "guidance"))]
    assert len(current) == 151 and len(earlier) == 409 and len(new) == 1702
    assert all(datetime.strptime(r["open"], "%d/%m/%Y").date().isoformat() > DAY for r in new)
    assert all(r["status"] == "pending" for r in earlier + new)
    ids = sorted({v for r in current for v in [r["cik"], *r["peers"].split()]})
    if sys.argv[1:] == ["--collect"]:
        import httpx

        ARCH.mkdir(exist_ok=True)
        with (
            httpx.Client(
                headers={
                    "User-Agent": os.getenv(
                        "SEC_USER_AGENT", "Accounts Manager public statement research"
                    )
                },
                timeout=30,
            ) as client,
            ThreadPoolExecutor(3) as pool,
        ):
            rows = list(pool.map(refresh, ids))
    else:
        rows = list(map(refresh, ids))
    save("checkpoint.csv", rows)
    print(len(ids), max(r["latest"] for r in rows), len(earlier) + len(new), "pending")
