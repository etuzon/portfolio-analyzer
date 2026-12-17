"""Synthetic follow-up with original, missing, late, amended, conflicted and recovered SEC data."""
from datetime import datetime, timedelta, timezone
from collections import Counter
import logging
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import httpx

import settle
from settle import FORWARD, DEADLINE, HERE, END, first_annual, frozen, verified_history
from engine import main
from evidence import digest
from sources import csv_rows


class Clock(datetime):
    stamp = datetime(2027, 4, 30, tzinfo=timezone.utc)

    @classmethod
    def now(cls, tz=None):
        return cls.stamp


def filings(cik, filed="2027-02-28", end="2026-12-31"):
    recent = dict(form=["10-K/A", "10-K", "10-K"], reportDate=[end, end, END],
                  filingDate=["2027-03-12", filed, "2026-03-12"],
                  accessionNumber=["revision", "original", "old"])
    return dict(cik=int(cik), filings=dict(recent=recent))


def facts(cik, flag):
    def row(start, end, val):
        return dict(fp="FY", form="10-K", accn="original", filed="2027-02-28", val=val, start=start, end=end)
    before = row("2025-01-01", END, 10000)
    now = row("2026-01-01", "2026-12-31", 10000)
    later = dict(now, val=20000, form="10-K/A", accn="revision", filed="2027-03-12")
    gaap = {"Revenues": [before, now, later], "NetIncomeLoss": [dict(now, val=1000)]}
    if flag in ("bad", "restored"):
        gaap["InvestmentIncomeNet"] = [before]
    if flag == "bad":
        gaap["Revenues"] = [now]
    if flag == "conflict":
        gaap["SalesRevenueNet"] = [dict(now, val=5050)]
    return dict(cik=cik, facts={"us-gaap": {tag: {"units": {"USD": rows}} for tag, rows in gaap.items()}})


def reject(func, *args):
    try:
        func(*args)
    except ValueError:
        return
    raise AssertionError("invalid input accepted")


def test():
    calls = frozen()
    focus = calls[0]["peers"].split()[0]
    checksum = digest(HERE / "prospective-predictions.csv")
    assert not first_annual(filings(focus), focus, FORWARD)
    assert first_annual(filings(focus), focus, DEADLINE)["accession"] == "original"
    assert first_annual(filings(focus, DEADLINE.isoformat()), focus, DEADLINE)
    assert not first_annual(filings(focus, (DEADLINE+timedelta(days=1)).isoformat()), focus, DEADLINE+timedelta(days=2))
    assert not first_annual(filings(focus, end="2026-09-30"), focus, DEADLINE)
    reject(first_annual, filings(focus), "9999999999", DEADLINE)
    reject(first_annual, filings(focus, FORWARD.isoformat(), "2026-12-10"), focus, DEADLINE)
    observed = []
    client_factory = httpx.Client
    partial, conflicted, offline = [r["cik"] for r in reversed(calls[-3:])]
    timeout = calls[10]["cik"]
    state = {focus:"missing", partial:"bad", conflicted:"conflict", offline:"outage", timeout:"timeout"}
    assert len(state) == 5

    def handler(request):
        path = request.url.path
        cik = path.split("CIK")[-1].split(".")[0]
        observed.append(cik)
        if "submissions" in path:
            if state.get(cik) == "timeout":
                raise httpx.ReadTimeout("synthetic interruption")
            payload = filings(cik, "2027-12-31") if state.get(cik) == "missing" else filings(cik)
        else:
            if state.get(cik) == "outage":
                return httpx.Response(503)
            payload = facts(cik, state.get(cik))
        return httpx.Response(200, json=payload)

    def run():
        with patch.object(httpx, "Client", lambda **kw: client_factory(transport=httpx.MockTransport(handler))):
            settle.check(True)

    with (TemporaryDirectory() as temp, patch.object(settle, "HISTORY", Path(temp)),
          patch.object(settle, "datetime", Clock), patch.object(main, "datetime", Clock),
          patch.object(settle.time, "sleep", lambda _:None)):
        Clock.stamp = datetime(2026, 12, 12, tzinfo=timezone.utc)
        reject(run)
        assert not observed
        Clock.stamp = datetime(2027, 3, 30, tzinfo=timezone.utc)
        run()
        initial = verified_history(Path(temp))
        assert len(initial) == len(calls)-2 and initial[offline]["accession"] == "original"
        assert not settle.complete(initial[partial]) and not settle.complete(initial[conflicted])
        assert not settle.consistent(initial[partial], dict(initial[partial], accession="revision"))
        prior, = Path(temp).glob("*/grades.csv")
        first = list(csv_rows(prior))
        assert first[0]["status"] == "pending_peer_no_verified_annual"
        assert first[-1]["status"] == "pending_target_unsupported_sales"
        assert first[-2]["status"] == "pending_target_conflicting_sales"
        assert first[10]["status"] == "pending_target_submissions_unavailable"
        del state[focus], state[offline], state[timeout]
        state[partial] = "restored"
        observed.clear()
        Clock.stamp += timedelta(days=1)
        run()
        assert Counter(observed) == Counter([focus, focus, partial, conflicted, offline, timeout, timeout])
        del state[partial]
        recovered = verified_history(Path(temp))
        assert len(recovered) == len(calls)
        assert all(settle.complete(recovered[k]) for k in (focus, partial, offline))
        assert not settle.consistent(recovered[partial], initial[partial])
        current = list(csv_rows(sorted(Path(temp).glob("*/grades.csv"))[-1]))
        for call, result in zip(calls, current, strict=True):
            blocked = bool(set(state) & {call["cik"], *call["peers"].split()})
            assert result["actual"] == ("" if blocked else "neutral")
        assert current[0]["status"] == "graded" and list(csv_rows(prior)) == first
        observed.clear()
        # A backfilled extract that drops one of two disagreeing facts cannot settle the issuer.
        del state[conflicted]
        Clock.stamp = datetime(2028, 3, 7, tzinfo=timezone.utc)
        run()
        assert observed == [conflicted]
        last = list(csv_rows(sorted(Path(temp).glob("*/grades.csv"))[-1]))
        assert last[-2]["status"] == "target_conflicting_sales" and not last[-2]["actual"]
        prior.write_text("synthetic damage")
        reject(verified_history, Path(temp))
    assert checksum == digest(HERE / "prospective-predictions.csv")
    print("Synthetic follow-up checks passed")


if __name__ == "__main__":
    logging.getLogger("httpx").setLevel(logging.WARNING)
    test()
