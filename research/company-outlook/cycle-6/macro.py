"""Archive and inspect first-release US labor data and target ranges for December dates."""

import hashlib
import os
import re
from datetime import UTC, date, datetime
import httpx
from universe6 import SLOTS, HERE, CACHE, origin, rows

# November unemployment (seasonally adjusted, first publication) and December FOMC.
DEC = {
    2012: (7, 7.7, 12, 0.25),
    2013: (6, 7, 18, 0.25),
    2014: (5, 5.8, 17, 0.25),
    2015: (4, 5, 16, 0.5),
    2016: (2, 4.6, 14, 0.75),
    2017: (8, 4.1, 13, 1.5),
    2018: (7, 3.7, 19, 2.5),
    2019: (6, 3.5, 11, 1.75),
    2021: (3, 4.2, 15, 0.25),
    2022: (2, 3.7, 14, 4.5),
    2023: (8, 3.7, 13, 5.5),
    2024: (6, 4.2, 18, 4.5),
}


def get(url, output):
    if not output.exists():
        r = httpx.get(
            url,
            timeout=25,
            headers={
                "User-Agent": os.environ.get("SEC_USER_AGENT", "Accounts Manager public financial research")
            },
            follow_redirects=True,
        )
        r.raise_for_status()
        output.write_bytes(r.content)
    raw = output.read_bytes()
    body = " ".join(re.sub(r"<[^>]*>", " ", raw.decode("utf-8", "replace")).split())
    for pattern in (
        (
            r"unemployment rate(?=.{0,88} percent)",
            r"target range for the federal funds rate(?=.{0,65} percent)",
            r"0 to 1/4 percent",
        )
        if output.name.startswith("bls")
        else (r"target range for the federal funds rate(?=.{0,65} percent)", r"0 to 1/4 percent")
    ):
        hit = re.search(pattern, body, re.IGNORECASE)
        if hit:
            print(output.name, body[hit.start() : hit.end() + 117])
            break
    else:
        raise ValueError(url)
    return hashlib.sha256(raw).hexdigest(), datetime.fromtimestamp(output.stat().st_mtime, UTC).isoformat()


def collect():
    june = {int(r["year"]): r for n in (3, 5) for r in rows(HERE.parent / f"cycle-{n}/conditions.csv")}
    for slot in SLOTS:
        year, month = divmod(slot, 100)
        entry = june[year]
        if month == 6:
            yield {
                "period": slot,
                "labor_month": 5,
                "unemployment": entry["may_unemployment_sa_pct"],
                "release": entry["released_et_0830"],
                "bls_url": entry["bls_url"],
                "policy": entry["fed_target_upper_pct"],
                "decision": entry["decision"],
                "fomc_url": entry["fomc_url"],
                "fomc_sha256": entry["fomc_sha256"],
            }
        else:
            day, rate, meeting, ceiling = DEC[year]
            bls, fed = date(year, 12, day), date(year, 12, meeting)
            assert bls <= fed <= origin(slot)
            b = f"https://www.bls.gov/news.release/archives/empsit_{bls:%m%d%Y}.htm"
            f = f"https://www.federalreserve.gov/newsevents/pressreleases/monetary{fed:%Y%m%d}a.htm"
            fh, ft = get(f, CACHE / f"fed{year}.htm")
            bh, bt = get(b, CACHE / f"bls{year}.htm")
            yield {
                "period": slot,
                "labor_month": 11,
                "unemployment": rate,
                "release": bls.strftime("%d/%m/%Y"),
                "bls_url": b,
                "policy": ceiling,
                "decision": fed.strftime("%d/%m/%Y"),
                "fomc_url": f,
                "fomc_sha256": fh,
                "bls_sha256": bh,
                "bls_utc": bt,
                "fomc_utc": ft,
            }


if __name__ == "__main__":
    from forecast import save_rows
    import sys

    lines = list(collect())
    if sys.argv[1:] == ["save"]:
        save_rows(HERE / "conditions.csv", lines)
