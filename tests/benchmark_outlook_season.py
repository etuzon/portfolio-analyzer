"""Whole-season, intentionally discontinuous offline replay of invented SEC publications."""
from collections import Counter
from datetime import date, datetime, timedelta
import json
from pathlib import Path
from zoneinfo import ZoneInfo

from collector.journal import ZERO, digest, encode
from collector.monitor import Monitor, load_orders

CALENDAR = Path(__file__).resolve().parents[1] / "docs/outlook-acceptance/calendar.json"


def publication(web, window, number):
    """One artificial shared root per calendar key. No real source or issuer mapping."""
    key = window["key"]
    guidance = bool(window["announcement"])
    day = date.fromisoformat(window["open"] or ("2026-12-22" if guidance else "2027-01-01"))
    while day.weekday() >= 5 or day.day == 1:
        day += timedelta(days=1)
    issued = day.isoformat() + "T15:00:00Z"
    eastern = datetime.fromisoformat(issued).astimezone(ZoneInfo("America/New_York"))
    cik = f"{number:010d}"
    accession = f"{cik}-{day.year % 100:02d}-{number:06d}"
    horizon = "FY2026" if window["horizon"] == "base" else window["horizon"]
    end = {"Q1": "03-31", "Q2": "06-30", "Q3": "09-30"}.get(horizon.split()[0])
    form = "8-K" if guidance else "10-Q" if end else "20-F" if "foreign" in key else "10-K"
    period = "2026-12-20" if guidance else horizon[-4:] + "-" + (end or "12-31")
    names = ["original.htm", "financial.htm"]
    recent = dict(accessionNumber=[accession], form=[form], filingDate=[day.isoformat()],
                  acceptanceDateTime=[issued], reportDate=[period], primaryDocument=[names[0]],
                  items=["2.02" if guidance else ""])
    web[f"https://data.sec.gov/submissions/CIK{cik}.json"] = encode(
        dict(cik=cik, filings=dict(recent=recent, files=[])))
    path = f"/Archives/edgar/data/{number}/{accession.replace('-', '')}"
    root = f"https://www.sec.gov{path}/"
    text = accession + ".txt"
    header = f"""<SEC-DOCUMENT>{text}
<SEC-HEADER>
<ACCEPTANCE-DATETIME>{eastern.strftime('%Y%m%d%H%M%S')}
ACCESSION NUMBER: {accession}
CONFORMED SUBMISSION TYPE: {form}
PUBLIC DOCUMENT COUNT: 2
CONFORMED PERIOD OF REPORT: {period.replace('-', '')}
FILED AS OF DATE: {day.strftime('%Y%m%d')}
FILER:
   COMPANY DATA:
     CENTRAL INDEX KEY: {cik}
</SEC-HEADER>
"""
    for i, name in enumerate(names, 1):
        payload = f"<html>invented {key} {name}</html>"
        web[root + name] = payload.encode()
        header += f"""<DOCUMENT>
<TYPE>{form if i == 1 else "EX-99"}
<SEQUENCE>{i}
<FILENAME>{name}
<TEXT>
{payload}
</TEXT>
</DOCUMENT>
"""
    web[root + text] = (header + "</SEC-DOCUMENT>\n").encode()
    web[root + accession + "-index.html"] = f"<html>{accession}</html>".encode()
    web[root + "index.json"] = encode(dict(directory=dict(name=path, item=[dict(name=n) for n in names + [text]])))
    web[f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json"] = encode(
        dict(cik=cik, facts={"synthetic": {"value": 1}}))
    return cik, day.isoformat(), accession


def test_season_first_and_late_receipts_across_restarts(tmp_path):
    calendar = CALENDAR.read_bytes()
    rows = json.loads(calendar)
    web, orders, releases = {}, [], {}
    for i, window in enumerate(rows, 1):
        cik, first, accession = publication(web, window, i)
        releases[window["key"]] = first, accession
        for _ in range(window["count"]):
            orders.append(dict(id=f"{len(orders)+1:032x}", cik=cik, window=window["key"], source="sec",
                               hosts=["www.sec.gov", "data.sec.gov"],
                               recorded=None if window["open"] else "2026-12-12T17:00:00Z"))
    raw = encode(orders)
    plan = load_orders(calendar, raw, digest(raw))
    assert len(plan) == 2654
    elapsed = 0
    alarms = Counter()

    def advance(delay):
        nonlocal elapsed
        elapsed += delay

    def request(url, agent):
        if "/submissions/" in url:
            response = json.loads(web[url])
            recent = response["filings"]["recent"]
            if recent["filingDate"][0] > day:
                response["filings"]["recent"] = {k: [] for k in recent}
            return 200, {}, encode(response)
        return 200, {}, web[url]

    pin = dict(sequence=0, head=ZERO)
    dates = {first for first, _ in releases.values()}
    dates.update((date.fromisoformat(r["close"]) + timedelta(days=1)).isoformat() for r in rows)
    assert len(dates) == 17
    monitor = None
    for day in sorted(dates):
        if not monitor or day in ("2027-07-01", "2028-07-01", "2029-01-01"):
            if monitor:
                monitor.j.close()
                pin = dict(sequence=monitor.j.n, head=monitor.j.head)
            monitor = Monitor(tmp_path, pin, plan, "Synthetic", 9, 180, lambda a: alarms.update([a]),
                              now=lambda: day + "T16:00:00Z", request=request,
                              sleep=advance, monotonic=lambda: elapsed)
        expected = [(o["id"], releases[o["window"]][1]) for o in orders if releases[o["window"]][0] <= day]
        monitor.run(expected)
        assert not monitor.pending and not any(monitor.missing.values())
        assert len(monitor.complete) == len(expected)
    monitor.j.close()
    collected, deadlines, late = set(), [], set()
    for path in sorted((tmp_path / "batches").glob("*.json")):
        for event in json.loads(path.read_bytes())["events"]:
            if event["kind"] == "deadline":
                deadlines.append((event["ref"], event["boundary"]))
            if event["kind"] != "bundle":
                continue
            ref = event["ref"]
            if ref not in collected:
                assert not event["exceptions"] and len(event["files"]) == 6
                collected.add(ref)
            elif "late_receipt" in event["exceptions"]:
                late.add(ref)
    assert not alarms["scan_incomplete"] and not alarms["bundle_incomplete"]
    assert alarms["coverage_gap"] == 10633
    assert collected == late == set(plan)
    assert len(set(deadlines)) == len(deadlines) == 2660
