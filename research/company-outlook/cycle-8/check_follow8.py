"""Isolated snapshots for both dates and both annual readers. All responses are fabricated."""

from contextlib import redirect_stdout, ExitStack
from datetime import UTC, datetime
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import follow8 as trial
from model8 import ids, store, SEVEN, OPEN, METHODS
from check_follow import fixture, AnnualClock, fake, invalid, main


def annual(panel):
    shadow = trial.previous.shadow
    module, _, _ = shadow.PANELS[panel]
    calls = trial.ledger(panel, "annual")
    missing = calls[0]["peers"].split()[0]
    recast = calls[-1]["cik"]
    bad = {missing} if panel == "original" else {missing, recast}
    expected = [c for c in calls if bad.isdisjoint(ids(c))]
    with TemporaryDirectory() as tmp, ExitStack() as stack:
        stack.enter_context(patch.object(module, "HISTORY", Path(tmp)))
        for m in (trial, module, shadow, main):
            stack.enter_context(patch.object(m, "datetime", AnnualClock))
        log = stack.enter_context(redirect_stdout(io.StringIO()))
        if panel == "original":
            with (
                patch.object(module, "retrieve", lambda keys, folder: dict.fromkeys(keys)),
                patch.object(module, "observation", lambda k, *a: fake(k, missing, recast)),
            ):
                module.run(refresh=True)
        else:
            with patch.object(
                module, "observe", lambda client, folder, k, *a: fake(k, missing, recast)
            ):
                module.check(True)
        trial.inspect(panel, "annual")
        result = json.loads(log.getvalue().strip().splitlines()[-1].split(" ", 3)[3])
        assert result["mechanical"] == len(expected) and not result["verified"]
        for m in METHODS:
            assert result["methods"][m]["hits"] == sum(r[m] == "neutral" for r in expected)
        (folder,) = Path(tmp).iterdir()
        (folder / "grades.csv").write_bytes(b"corrupt")
        invalid(lambda: trial.inspect(panel, "annual"))
    print(panel, len(expected), "eligible synthetic FY outcomes, corrupt snapshot rejected")


def generated(k, quarter):
    if quarter == 2:
        return fixture(k)
    records = [
        ["amended", "2027-04-10", "10-Q/A", "", "2027-03-31", "a.htm"],
        ["late", "2027-07-02", "10-Q", "", "2027-03-31", "bad.htm"],
        ["event", "2027-03-22", "8-K/A", "5.01", "2027-03-20", "x.htm"],
        ["original", "2027-06-30", "10-Q", "", "2027-03-31", "b.htm"],
    ]
    idx = dict(cik=k, filings=dict(files=[], recent=dict(zip(trial.KEYS, zip(*records)))))
    data = {}
    for tag in ("Revenues", "NetIncomeLoss"):
        entries = []
        for year in (2026, 2027):
            entries.append(
                dict(
                    accn="original",
                    filed="2027-06-30",
                    form="10-Q",
                    fp="Q1",
                    start=f"{year}-01-01",
                    end=f"{year}-03-31",
                    val=100 if tag == "Revenues" else 10,
                )
            )
        data[tag] = dict(units=dict(USD=entries))
    return idx, dict(cik=k, facts={"us-gaap": data})


def quarter(panel, q):
    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2027, 3 * q + 3, 30, tzinfo=UTC)

    horizon = f"q{q}"
    calls = trial.ledger(panel, horizon)
    module = trial if q == 1 else trial.previous
    with (
        TemporaryDirectory() as tmp,
        patch.object(module, "datetime", Clock),
        patch.object(trial, "datetime", Clock),
        patch.object(module, "CACHE" if q == 1 else "Q2", Path(tmp)),
        patch.object(module.time, "sleep"),
        patch.object(module.httpx, "Client") as fake_client,
    ):

        def reply(url):
            cik = url.rsplit("CIK", 1)[1].split(".")[0]
            return module.httpx.Response(
                200,
                request=module.httpx.Request("GET", url),
                json=generated(cik, q)[int("companyfacts" in url)],
            )

        fake_client.return_value.__enter__.return_value.get.side_effect = reply
        if q == 1:
            trial.collect(panel)
        else:
            with patch.object(store, "HERE", SEVEN):
                trial.previous.quarter(panel)
        (folder,) = (Path(tmp) / panel).iterdir()
        result = trial.inspect_quarter(panel, horizon, folder, Clock.now().date())
        assert not result["verified"] and result["mechanical"] == len(calls)
        assert result["methods"]["neutral"]["hits"] == len(calls)
        assert all(
            result["methods"][m]["hits"] == sum(r[m] == "neutral" for r in calls) for m in METHODS
        )
        assert all(r["status"] == "manual_review" for r in trial.rows(folder / "mechanical.csv"))
        next(folder.glob("*-companyfacts.gz")).write_bytes(b"changed")
        invalid(lambda: trial.inspect_quarter(panel, horizon, folder, Clock.now().date()))
    print(panel, horizon, "synthetic collection, raw replay and corruption checks passed")


if __name__ == "__main__":
    for panel in OPEN:
        annual(panel)
        for q in (1, 2):
            quarter(panel, q)
