"""Cross-check the research observation against the frozen candidate sets.

The optional same-day SEC check independently verifies source content and dates.
The default checks the portable observation and its technical receipts.
"""
from datetime import UTC, date, datetime
import hashlib
import os
import sys
import time

from filings import HERE, ROOT, read, verify
from ledgers import FREEZE, OBSERVE, SPECS, index, members


def day(value):
    return datetime.strptime(value, "%d/%m/%Y").date()


def expected():
    for cycle, prefix, panel, n, q in SPECS:
        for h, table in (("annual", f"cycle-{cycle}/{prefix}-predictions.csv"),
                         ("q1", f"cycle-8/q1-{panel}.csv"), ("q2", f"cycle-7/q2-{panel}.csv")):
            rows = read(ROOT / table)
            assert len(rows) == (n if h == "annual" else q)
            for r in rows:
                yield (h, panel, r["cik"]), members(r)[1:]
    for cycle, panel in ((4, "software"), (6, "holiday")):
        for r in read(ROOT / f"cycle-{cycle}/events/forward/forecasts.csv"):
            yield ("guidance", panel, r["cik"]), []


def source_check(rows):
    import httpx
    if datetime.now(UTC).date() != OBSERVE:
        raise ValueError("Use portable checks for a previous observation date.")
    with httpx.Client(timeout=35, headers={"User-Agent":os.environ.get(
            "SEC_USER_AGENT", "Accounts Manager public financial research")}) as client:
        for cik, r in sorted(rows.items()):
            url = f"https://data.sec.gov/submissions/CIK{cik}.json"
            assert url == r["url"]
            time.sleep(.6)
            response = client.get(url)
            response.raise_for_status()
            moment = datetime.now(UTC)
            assert moment.date() == OBSERVE
            data = response.json()
            assert str(data["cik"]).zfill(10) == cik
            raw = hashlib.sha256(response.content).hexdigest()
            assert raw == r["sha256"], cik
            filings = data["filings"]
            assert all(date.fromisoformat(f["filingTo"]) <= FREEZE for f in filings["files"])
            recent = filings["recent"]
            dates = [date.fromisoformat(d) for d in recent["filingDate"]]
            assert max(dates) == day(r["latest_filed"]) <= FREEZE
            assert len(dates) == len(recent["form"]) == len(recent["reportDate"])
            for form, end in zip(recent["form"], recent["reportDate"], strict=True):
                if end and form == "10-K" and set(r["panels"].split()) & {"original","screened"}:
                    assert not 335 <= (date.fromisoformat(end) - date(2025, 12, 31)).days <= 395
            yield dict(cik=cik, second_check_utc=moment.isoformat(), sha256=raw, rows=len(dates))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled.")
    calls = dict(expected())
    rows = read(HERE.parent / "status.csv")
    observed = {(r["horizon"], r["panel"], r["cik"]):r["peers"].split() for r in rows}
    assert calls == observed and len(calls) == len(rows) == 271
    assert all(r["status"] == "pending" and not r["actual"] and day(r["as_of"]) == OBSERVE for r in rows)
    sources = index(read(HERE.parent / "sec.csv"))
    assert len(sources) == 149
    assert {k for _,_,k in calls} | {p for grp in calls.values() for p in grp} == sources.keys()
    assert all(r["post_freeze"] == "0" and day(r["latest_filed"]) <= FREEZE for r in sources.values())
    path = HERE / "sec-confirmation.csv"
    if sys.argv[1:] == ["--sources"]:
        verify(path, list(source_check(sources)))
    confirmation = index(read(path))
    assert set(confirmation) == set(sources)
    for cik, r in confirmation.items():
        assert r["sha256"] == sources[cik]["sha256"] and int(r["rows"]) > 0
        assert datetime.fromisoformat(r["second_check_utc"]).date() == OBSERVE
    print("149 EDGAR receipts reconciled across 271 rows. No eligible new filing.")
